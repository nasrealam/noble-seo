---
name: seo-apps
description: Optimizes app, extension, and package listings (ASO) from the repository — Apple App Store, Mac App Store, Google Play, Microsoft Store, Chrome Web Store / Edge / Firefox add-ons, VS Code Marketplace, npm, crates.io, PyPI, GitHub repos, winget, and Homebrew. Lints listing metadata files for length and policy problems, runs free keyword research (store autocomplete, competitor listings, review language), rewrites titles/subtitles/keywords/descriptions, and plans screenshots, localization, review responses, and release notes. Use when the user says "ASO", "app store optimization", "store listing", "Play Store listing", "App Store keywords", "improve my extension listing", "npm/crates/PyPI discoverability", "GitHub topics", or asks why an app or package is hard to find in a store.
---

# seo-apps

Store search works differently from web search: a few short fields carry most of the ranking
weight, keyword volumes aren't published, and every store has its own limits and policy. This
skill works from listing files in the repo and produces edited files plus a plan for what lives
only in the store consoles.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Character limits and policies change. Use `references/app-stores.md` as the starting point and
  tell the user to confirm in the doc named there (or the console's field counter) before submitting.
- Never upload to a store, publish a package, change repo settings (`gh repo edit`), or post a
  review reply without the user's explicit OK. Edit files; the user ships.
- No invented search volumes. Demand evidence = autocomplete position, competitor usage, review language, or the user's own analytics.
- No competitor names or trademarks in keyword fields; no keyword stuffing.
- Deep links and Smart App Banners → `seo-deeplinks`. The app's landing page on the web → `seo-code`.

## Workflow

### 1. Find every listing surface

1. Run `nseo detect .` — it reports mobile, desktop, extension, and package surfaces.
2. Locate listing sources:
   - Fastlane: `fastlane/metadata/<locale>/` (iOS) and `fastlane/metadata/android/<locale>/` (Play).
   - Expo/EAS: `app.json`/`app.config.*` (`name`, `ios.bundleIdentifier`, `android.package`), `store.config.json` (EAS Metadata).
   - Flutter: `pubspec.yaml` `description`; native `ios/` and `android/` projects.
   - Windows: `Package.appxmanifest`, MSIX/WiX config; `winget` manifests; Homebrew cask.
   - Extensions: `manifest.json` (+ `_locales/`); VS Code `package.json` with `engines.vscode`.
   - Packages: `package.json`, `Cargo.toml`, `pyproject.toml`; GitHub repo metadata via `gh repo view --json description,homepageUrl,repositoryTopics` (read-only).
3. If a store's listing isn't in the repo, ask the user to paste the current listing text, or
   offer to create the Fastlane/EAS metadata layout so it's versioned (say that you're doing it).
4. Get the app IDs (App Store numeric ID, Play package name) for competitor lookups and deep links.

### 2. Lint what exists

Run `nseo store-lint .` (add `--format md` for a table). It checks Fastlane iOS/Android char
limits, `package.json`, `Cargo.toml`, VS Code extension fields, browser `manifest.json`,
`pyproject.toml`, `pubspec.yaml` (pub.dev), winget locale manifests, Homebrew formulae/casks and
Expo `app.json`. Microsoft Store listing text (Partner Center) and Mac App Store are not linted
beyond the MSIX display name. Then check by hand what it doesn't cover:

- Apple: words repeated across name, subtitle, and keywords; spaces after commas in `keywords.txt`; competitor names; "app" or the category name in keywords.
- Play: title/icon/developer name against the *Google Play Metadata policy* (no "#1", "best", "free", emoji, ALL CAPS); keyword lists in the full description.
- Every locale present for every field (a missing `subtitle.txt` in one locale is easy to miss).
- Listing name ≈ landing-page title ≈ in-app name, so brand searches connect.

Severity: blocker = will be rejected by the store/registry or breaks publishing (over limit,
policy violation, invalid categories); high = top fields wasted (generic subtitle, empty keyword
field, duplicated words); medium = weak description/screenshots plan; low = polish.

### 3. Keyword research (free)

Follow `references/aso-playbook.md` §1: seed list → store autocomplete → competitor listings
(iTunes Search API for Apple; listing pages for Play) → review language → score and place.
Keep a table per locale: **term · relevance · demand evidence · competition · target field**.

### 4. Rewrite the fields

Draft new values and show them next to the current ones with character counts:
- Apple: name (brand + core term), subtitle (second core term + benefit), keywords (remaining
  single words, comma-separated, no repeats), promotional text, description opening lines.
- Play: title, short description (core terms + benefit), full description (natural copy using core
  terms, scannable sections, no keyword lists), release notes per locale.
- Microsoft Store: up to 7 search terms (see limits), description, features.
- Extensions/VS Code/packages: name/displayName, one-sentence description with the main search
  phrase, keywords/topics/categories, README first paragraph and hero image.
Write the approved values into the repo files; re-run `nseo store-lint .` until clean.

### 5. Creative, localization, reviews, release notes

Use `references/aso-playbook.md` §2–5 to produce:
- A screenshot plan: order, one caption per screenshot using research terms, required device sizes (confirm current sizes in the store docs).
- A localization priority list with evidence (current traffic by country, UI languages supported).
- A review plan: when the app prompts for ratings (check the code — `requestReview`, In-App Review
  API call sites), draft replies for recent negative reviews (post only with OK).
- Release-note guidance and a check that Play notes fit per locale.

### 6. Web side

- App landing page: unique title, `SoftwareApplication`/`MobileApplication` JSON-LD (→ `seo-schema`), store badges with the correct IDs.
- Smart App Banner and app↔web links → `seo-deeplinks`.
- Desktop apps: per-OS download pages and an HTML changelog (see `references/app-stores.md`).

### 7. Hand off

Console-only items (screenshots upload, custom product pages, experiments, review replies) become a
checklist for the user or tickets via `seo-tickets`.

## Output

1. Surfaces found and where each listing lives (file paths or "console only").
2. Lint findings table: severity · file:line or field · problem · evidence · fix (from `nseo store-lint` plus manual checks).
3. Keyword table per locale with evidence, and the placement chosen.
4. Before/after for every rewritten field with character counts; files changed.
5. Screenshot plan, localization priority, review/rating plan, release-note notes.
6. Limits that the user must confirm in the named store docs before submitting, and console steps only the user can do.
