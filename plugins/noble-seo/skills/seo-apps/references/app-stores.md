# Store and registry listing fields

Limits change. Numbers below were checked against the named docs in late 2026; before finalizing
copy, confirm in the doc named for each store (or in the console's own field counter). Character
counts are Unicode characters, spaces included, unless the store says otherwise.

## Apple App Store (iOS, iPadOS, Mac App Store, visionOS)

Repo files: Fastlane `fastlane/metadata/<locale>/` — `name.txt`, `subtitle.txt`, `keywords.txt`,
`description.txt`, `promotional_text.txt`, `release_notes.txt`, `marketing_url.txt`,
`support_url.txt`, `privacy_url.txt`. Confirm in *App Store Connect Help → Platform version information / App information*.

| Field | Limit | Search role |
|---|---|---|
| App name | 30 | Indexed; strongest field. |
| Subtitle | 30 | Indexed. |
| Keywords | 100 | Indexed, hidden. Comma-separated, no spaces needed after commas. |
| Promotional text | 170 | Not indexed; editable without a new version. |
| Description | 4,000 | Not used for App Store search ranking; conversion copy. |
| What's New (release notes) | 4,000 | Conversion copy. |

Keyword field rules (Apple's own guidance): don't repeat words already in the name or subtitle,
don't use other apps' names or trademarks, don't add the category name or "app", one of
singular/plural is enough. For non-Latin scripts, trust the App Store Connect field counter over a
local character count.

Other searchable/visible surfaces: in-app purchase display names, in-app events, developer name,
category. Screenshots: up to 10 per device size; app previews: up to 3 per device size. Required
sizes change with new devices — confirm in *App Store Connect Help → Screenshot specifications*.
Custom product pages and Product Page Optimization (A/B tests of icon/screenshots/previews) are in
App Store Connect; confirm the current page/treatment counts there.

Ratings prompt: `SKStoreReviewController.requestReview(in:)` / SwiftUI `requestReview`; the system
shows it at most three times in 365 days per user, and may show it less.

Web: Smart App Banner `<meta name="apple-itunes-app" content="app-id=123456789">` (Safari only) — see `seo-deeplinks`.

## Google Play

Repo files: Fastlane supply `fastlane/metadata/android/<locale>/` — `title.txt`,
`short_description.txt`, `full_description.txt`, `changelogs/<versionCode>.txt`, `images/`.
Confirm in *Play Console Help → Create and set up your app / store listing*.

| Field | Limit | Search role |
|---|---|---|
| App name (title) | 30 | Indexed. |
| Short description | 80 | Indexed; shown above the fold. |
| Full description | 4,000 | Indexed — use core terms naturally, no lists of keywords. |
| Release notes ("What's new") | 500 per language | Conversion copy; an over-long language rejects the whole release. |

Graphics: app icon 512×512, feature graphic 1024×500, 2–8 screenshots per device type, optional
YouTube preview video. Confirm in *Play Console Help → Add preview assets*.

Policy (*Google Play Metadata policy*): no ranking/performance claims ("#1", "best"), price or
promo wording ("free", "sale"), emoji, ALL CAPS (unless brand), or misleading symbols in the app
name, icon, or developer name; no unattributed testimonials or repetitive keywords in descriptions.
Violations get listings rejected — check every title and graphic against it.

Also: custom store listings (by country or for ad/pre-registration audiences), store listing
experiments (A/B tests), Android vitals (crash/ANR rates affect discoverability), In-App Review API
(quota is not published — call it at a natural moment, never behind a button).

## Microsoft Store (MSIX, MSI/EXE, PWA)

Partner Center store listing. Confirm in *Microsoft Learn → Create an app submission / Store listings*.

| Field | Limit |
|---|---|
| Search terms (keywords) | Up to 7 terms, 40 characters each, max 21 unique words across all terms; not shown to users |
| Description | 10,000 |
| What's new in this version | 1,500 |
| Product features | 20 features, 200 characters each |

`Package.appxmanifest` display name must match a name reserved in Partner Center. Localize the
listing per market the package supports.

## Direct-download desktop apps (Electron, Tauri, native installers)

The landing page *is* the listing:
- One indexable page per OS (`/download/windows`, `/download/mac`, `/download/linux`) with unique
  titles like "Download <App> for Windows", or one page with clear per-OS sections and anchors.
- `SoftwareApplication` JSON-LD (`name`, `operatingSystem`, `applicationCategory`,
  `softwareVersion`, `offers`, `downloadUrl`); `aggregateRating` only for real ratings shown on the page. Details → `seo-schema`.
- An HTML changelog page per release (not only GitHub releases or a JSON update feed).
- Installer file names and version strings match the page.
- Package managers are search surfaces too — validate with their own tools rather than guessing limits:
  - **winget** (`microsoft/winget-pkgs`): `ShortDescription`, `Description`, `Tags`, `Moniker`. Validate with `winget validate --manifest <dir>`.
  - **Homebrew cask/formula**: `desc`, `homepage`. Validate with `brew audit --strict --new <name>` (enforces description length and wording, e.g. no leading article or app name).
  - **Snapcraft**: `summary`, `description`, `title` in `snapcraft.yaml`; `snapcraft` lints on build.
  - **Flathub**: AppStream metainfo (`<summary>`, `<description>`, `<keywords>`, screenshots); validate with `flatpak run --command=flatpak-builder-lint org.flatpak.Builder appstream <file>` or `appstreamcli validate`.
  - **Chocolatey**: `.nuspec` `title`, `summary`, `description`, `tags`.

## Browser extensions

**Chrome Web Store** — `manifest.json` `name` (max 75 characters), `short_name` (12 recommended),
`description` (max 132 characters; used as the store summary). Localize with
`_locales/<locale>/messages.json` and `__MSG_key__`. Dashboard: detailed description, category,
screenshots 1280×800 or 640×400, small promo tile 440×280. Confirm in *Chrome for Developers →
Manifest: name / description* and *Chrome Web Store → Supplying images*.

**Edge Add-ons** and **Firefox AMO**: same manifest fields; AMO also takes a summary, tags, and
categories in the developer hub. Confirm field limits in each dashboard.

## VS Code Marketplace (and Open VSX)

`package.json`: `displayName`, `description`, `keywords`, `categories` (from the fixed list in the
extension manifest docs), `icon` (PNG, at least 128×128; SVG is rejected), `galleryBanner`,
`repository`, `homepage`, `bugs`, `qna`. The `README.md` is the listing — value statement and a
GIF/screenshot at the top; images must be HTTPS and SVG images are rejected except from trusted
badge providers. `CHANGELOG.md` appears as a tab.

Keywords: the VS Code *Publishing Extensions* docs state a 30-keyword maximum; in 2023 the
Marketplace announced (then paused) a 10-keyword limit. Keep to 10 or fewer.

## Packages and repositories

- **npm** (`package.json`): `description`, `keywords`, `homepage`, `repository`, `bugs`, `license`, `README.md`.
- **crates.io** (`Cargo.toml` `[package]`): `description`, `keywords` (max 5), `categories` (max 5,
  slugs from crates.io's category list), `readme`, `homepage`, `repository`, `documentation`.
  `cargo publish --dry-run` rejects invalid keywords/categories. Crate-level `//!` docs feed docs.rs.
- **PyPI** (`pyproject.toml` `[project]`): `description`, `keywords`, `classifiers` (from the
  official list), `readme`, `[project.urls]`. Check with `python -m build` then `twine check dist/*`.
- **GitHub repository**: description, website URL, topics (up to 20; lowercase, hyphens),
  social preview image (1280×640 recommended), README with a clear first paragraph, releases with
  notes. Set with `gh repo edit --description ... --homepage ... --add-topic ...` — only with the user's OK.
