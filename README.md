# ZLibrary for iOS — SideStore / AltStore / FlareStore source

This is the dedicated store source repository for **[ZLibrary for iOS](https://github.com/ashbruh/zlibrary-ios)**, a native SwiftUI port of the KOReader Z-Library plugin. It is intentionally separate from the app source repository.

<p align="center">
  <img src="docs/icon.png" width="96" alt="ZLibrary app icon">
</p>

<p align="center">
  <a href="https://ashbruh.github.io/zlibrary-altstore/add/sidestore/"><img src="https://img.shields.io/badge/Add_to-SideStore-7c3aed?style=for-the-badge&logo=apple&logoColor=white" alt="Add to SideStore"></a>
  <a href="https://ashbruh.github.io/zlibrary-altstore/add/altstore/"><img src="https://img.shields.io/badge/Add_to-AltStore-0f9d8a?style=for-the-badge&logo=apple&logoColor=white" alt="Add to AltStore"></a>
  <a href="https://ashbruh.github.io/zlibrary-altstore/add/flarestore/"><img src="https://img.shields.io/badge/Add_to-FlareStore-f97316?style=for-the-badge&logo=apple&logoColor=white" alt="Add to FlareStore"></a>
</p>

## Add the source

**Source URL**

```text
https://ashbruh.github.io/zlibrary-altstore/source.json
```

Open the [install page](https://ashbruh.github.io/zlibrary-altstore/) for one-tap buttons.

| Tool | How to add |
|---|---|
| **SideStore** | Tap **Add to SideStore** above, or open SideStore → Sources → `+` and paste the source URL. |
| **AltStore / AltStore PAL-compatible clients** | Tap **Add to AltStore**, or add the URL under Sources. |
| **FlareStore** | Open the [FlareStore page](https://ashbruh.github.io/zlibrary-altstore/add/flarestore/), copy the source URL, then paste it in FlareStore → Sources / Repositories → `+`. |
| **Feather / ESign / Scarlet / other AltStore-format clients** | Import the same `source.json` URL or download the IPA directly from the app repository’s Releases. |

The source uses the [AltStore source format](https://faq.altstore.io/developers/make-a-source): both the modern `versions` array and the legacy single-version fields (`version`, `versionDate`, `versionDescription`, `downloadURL`, `size`) are populated so older readers and newer clients agree.

## What gets installed

- **App:** ZLibrary (`com.ahmedrazak.zlibrary`)
- **Version:** see [source.json](docs/source.json) or the [latest app release](https://github.com/ashbruh/zlibrary-ios/releases/latest)
- **Minimum OS:** iOS/iPadOS 17.0
- **Artifact:** unsigned arm64 `ZLibrary-<version>.ipa` built by the app repository’s GitHub Actions
- **Signing:** performed on your device by your sideloading tool with your own Apple ID. This repository holds no certificates, provisioning profiles, or private keys.

<p align="center">
  <img src="docs/screenshots/01-discover.jpg" width="22%" alt="Discover">
  <img src="docs/screenshots/02-search.jpg" width="22%" alt="Search">
  <img src="docs/screenshots/03-book-details.jpg" width="22%" alt="Book details">
  <img src="docs/screenshots/06-library.jpg" width="22%" alt="Library">
</p>

*Screenshots are from the app repository’s end-to-end simulator test against its local mock API, using public-domain titles and generated artwork.*

## How syncing works

[`scripts/sync_release.py`](scripts/sync_release.py) runs in [`.github/workflows/sync.yml`](.github/workflows/sync.yml) every 30 minutes and on manual dispatch:

1. Reads the latest published GitHub Release of `ashbruh/zlibrary-ios`.
2. Downloads its `ZLibrary-*.ipa` asset over public HTTPS (no cross-repo token).
3. Reads the IPA’s real `Info.plist` for version, build number, bundle ID, and minimum OS.
4. Uses the IPA’s actual byte length and verifies GitHub’s SHA-256 asset digest when present.
5. Updates `docs/source.json` — including release notes, version history, and the news card — only when needed, then commits the change. GitHub Pages republishes automatically.

Test the sync locally:

```bash
GITHUB_TOKEN=$(gh auth token) python3 scripts/sync_release.py --repository ashbruh/zlibrary-ios
python3 -m json.tool docs/source.json >/dev/null
```

The repository contains only static metadata, screenshots, HTML, and the sync script. App source, issues, and build releases live at **[ashbruh/zlibrary-ios](https://github.com/ashbruh/zlibrary-ios)**.

## Important

Unofficial project. Not affiliated with, sponsored by, or endorsed by Z-Library, KOReader, SideStore, AltStore, FlareStore, or Feather. No books are distributed here; the source only links to the app’s unsigned IPA. Z-Library’s API is undocumented and can change. Respect copyright and applicable laws. See the app’s [README](https://github.com/ashbruh/zlibrary-ios#readme) for features, limitations, security notes, and licence.

AGPL-3.0. See [LICENSE](LICENSE).
