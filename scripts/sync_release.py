#!/usr/bin/env python3
"""Sync docs/source.json with the latest published ZLibrary for iOS GitHub Release.

This repository is the standalone SideStore / AltStore / FlareStore / Feather source. It has no
build secrets and no write access to the app repository. It only reads the public GitHub Releases
API, downloads the published IPA to read its real Info.plist and byte size, and commits the
updated source metadata when something changed.

    GITHUB_TOKEN=... python3 scripts/sync_release.py --repository ashbruh/zlibrary-ios
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import plistlib
import re
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = ROOT / "docs" / "source.json"
PAGES = "https://ashbruh.github.io/zlibrary-altstore"
USER_AGENT = "zlibrary-altstore-sync/1.0"


def api_get(url: str, token: str | None = None) -> bytes:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def download_asset(url: str) -> bytes:
    # Release assets on a public repository are downloadable without credentials. Avoid sending
    # the store repository's GITHUB_TOKEN to the redirect target (objects.githubusercontent.com).
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def clean_notes(text: str) -> str:
    """Turn GitHub's Markdown release notes into plain text that AltStore renders cleanly."""
    if not text:
        return ""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"https://github\.com/\S+/compare/\S+", "", text)
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if "Full Changelog" in line or line.startswith("**Full Changelog**"):
            continue
        if re.match(r"^#{1,6}\s+", line):
            heading = re.sub(r"^#{1,6}\s+", "", line).strip()
            if heading.lower() in {"what's changed", "whats changed", "new contributors"}:
                continue
            lines.append(heading)
            continue
        line = re.sub(r"^[-*]\s+", "• ", line)
        lines.append(line)
    return "\n".join(lines).strip()


def read_info_plist(ipa: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(ipa)) as archive:
        name = next(
            (n for n in archive.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)),
            None,
        )
        if name is None:
            raise SystemExit("Published IPA does not contain Payload/<App>.app/Info.plist")
        return plistlib.loads(archive.read(name))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repository", default="ashbruh/zlibrary-ios", help="owner/repo that publishes the IPA")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="AltStore-format source.json to update")
    parser.add_argument("--api-url", default="https://api.github.com", help="GitHub API base, overridable for tests")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    release_url = f"{args.api_url.rstrip('/')}/repos/{args.repository}/releases/latest"
    try:
        release = json.loads(api_get(release_url, token))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            print(f"No published release found yet for {args.repository}; nothing to sync.")
            return 0
        raise

    tag = release.get("tag_name", "")
    assets = release.get("assets") or []
    ipas = [a for a in assets if a.get("name", "").startswith("ZLibrary-") and a.get("name", "").endswith(".ipa")]
    if not ipas:
        print(f"Latest release {tag!r} has no ZLibrary-*.ipa asset yet.", file=sys.stderr)
        return 1
    expected_name = f"ZLibrary-{tag.lstrip('v')}.ipa"
    asset = next((a for a in ipas if a["name"] == expected_name), ipas[0])
    download_url = asset["browser_download_url"]
    print(f"Latest published release: {tag} · {asset['name']} · {asset.get('size')} bytes (API)")

    ipa = download_asset(download_url)
    info = read_info_plist(ipa)
    bundle_id = info["CFBundleIdentifier"]
    version = str(info["CFBundleShortVersionString"])
    build = str(info["CFBundleVersion"])
    minimum_os = str(info.get("MinimumOSVersion", "17.0"))
    actual_sha = hashlib.sha256(ipa).hexdigest()
    expected_digest = asset.get("digest") or ""
    if expected_digest.startswith("sha256:") and expected_digest.split(":", 1)[1] != actual_sha:
        print("SHA-256 of downloaded IPA does not match the release asset digest.", file=sys.stderr)
        return 1

    source = json.loads(args.source.read_text(encoding="utf-8"))
    app = next((a for a in source.get("apps", []) if a.get("bundleIdentifier") == bundle_id), None)
    if app is None:
        print(f"No app entry for bundle id {bundle_id} in {args.source}", file=sys.stderr)
        return 1

    date = release.get("published_at") or release.get("created_at") or asset.get("updated_at")
    if not date:
        from datetime import datetime, timezone
        date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    notes = clean_notes(release.get("body") or "") or f"ZLibrary {version}"
    entry = {
        "version": version,
        "buildVersion": build,
        "date": date,
        "localizedDescription": notes,
        "downloadURL": download_url,
        "size": len(ipa),
        "minOSVersion": minimum_os,
    }
    versions = [
        v for v in app.get("versions", [])
        if (str(v.get("version")), str(v.get("buildVersion"))) != (version, build)
    ]
    app["versions"] = [entry, *versions]

    # Legacy single-version fields read by older AltStore builds, ESign, FlareStore, etc.
    app.update({
        "version": version,
        "versionDate": date,
        "versionDescription": notes,
        "downloadURL": download_url,
        "size": len(ipa),
    })

    source["news"] = [{
        "identifier": f"zlibrary-ios-{version}",
        "title": f"ZLibrary {version} is available",
        "caption": "A native SwiftUI client with mirror discovery and offline downloads.",
        "date": date[:10],
        "tintColor": app.get("tintColor", "#D45D32"),
        "imageURL": f"{PAGES}/screenshots/01-discover.jpg",
        "appID": bundle_id,
        "notify": False,
    }]

    rendered = json.dumps(source, indent=2, ensure_ascii=False) + "\n"
    previous = args.source.read_text(encoding="utf-8")
    if rendered == previous:
        print(f"Source already up to date: {version} ({build}), {len(ipa)} bytes, sha256 {actual_sha}")
        return 0
    args.source.write_text(rendered, encoding="utf-8")
    print(f"Synced source: {version} ({build}), minOS {minimum_os}, {len(ipa)} bytes, sha256 {actual_sha}")
    print(f"Notes: {notes[:180].replace(chr(10), ' / ')}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
