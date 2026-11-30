---
name: seo-deeplinks
description: Sets up and verifies the connection between a website and its mobile apps — iOS Universal Links (apple-app-site-association), Android App Links (assetlinks.json), the Smart App Banner, and app↔web URL parity — for native iOS/Android, Expo, React Native, and Flutter projects. Validates the live association files, checks entitlements and intent filters in the repo, gives device test commands, and diagnoses why links open the browser instead of the app. Use when the user mentions "deep links", "universal links", "app links", "apple-app-site-association", "AASA", "assetlinks.json", "links open in browser not app", "smart app banner", or is replacing Firebase Dynamic Links.
---

# seo-deeplinks

Deep links let search results, shared links, emails, and ads open the app on the matching screen.
When the association breaks, links silently fall back to the browser — nobody notices until
conversions drop. This skill checks both sides (site files and app config) and proves it on a device.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Read `references/deep-links.md` for file formats, framework specifics, test commands, and failure causes.
- Don't deploy site files or ship app builds without the user's OK. Edit files in the repo and show diffs.
- Never put signing keys or keystore passwords in files or chat. Only public SHA-256 fingerprints belong in `assetlinks.json`.
- Every finding cites evidence: `nseo deeplinks` output, a `curl` header, or `file:line`.
- Severity: blocker = links don't open the app for production users (bad/missing association file,
  wrong IDs, missing app-signing fingerprint, entitlement/intent filter missing the host);
  high = some hosts/paths broken, web fallback missing; medium = Smart App Banner missing, scheme-only links; low = polish.

## Workflow

### 1. Inventory

1. `nseo detect .` → mobile frameworks present (native iOS, native Android, Expo, React Native, Flutter) and the website.
2. Collect the app identifiers from source:
   - iOS Team ID + bundle ID: `*.xcodeproj/project.pbxproj` (`DEVELOPMENT_TEAM`, `PRODUCT_BUNDLE_IDENTIFIER`), Expo `ios.bundleIdentifier`. Team ID may need to come from the user.
   - Android package: `applicationId` in `android/app/build.gradle(.kts)`, Expo `android.package`.
   - Android SHA-256 fingerprints: ask the user for the **Play App Signing** fingerprint from Play
     Console; the upload/debug fingerprint can come from `keytool -list -v -keystore <file>` (the user runs it; don't handle passwords).
3. Collect every domain links use: entitlements (`applinks:`), intent filters (`android:host`),
   Expo `associatedDomains`/`intentFilters`, marketing emails/ads the user mentions. Apex and `www` count separately.
4. Find where the site files are served from in the repo (`public/.well-known/`, `static/.well-known/`,
   a route handler, or CDN config) and any framework rule that could redirect or rewrite `/.well-known/*`.

### 2. Check the live site files

For each domain run:
```
nseo deeplinks <domain> --app-id <TEAMID.bundle.id> --package <com.example.app> --fingerprint <AA:BB:...>
```
It fetches `/.well-known/apple-app-site-association` and `/.well-known/assetlinks.json` and checks
status, content type, redirects, JSON validity, and IDs. Then:
- Compare against Apple's CDN copy: `curl -s https://app-site-association.cdn-apple.com/a/v1/<domain>`
  (`curl.exe` in PowerShell). A mismatch means Apple hasn't picked up the change yet or the CDN got an error.
- Check Google's view with the Digital Asset Links API URL in the reference.
- Confirm the files aren't blocked by auth, bot protection, or a WAF challenge (fetch with a plain `curl` and no cookies).

### 3. Check the app side in source

- iOS: entitlement lists `applinks:<host>` for every domain; no `?mode=developer` in release config; link handler present.
- Android: `intent-filter android:autoVerify="true"` with `VIEW`, `DEFAULT`, `BROWSABLE`, `https`
  scheme, each host; every host serves `assetlinks.json`.
- Expo / React Native / Flutter specifics (prebuild, `RCTLinkingManager`, `FlutterDeepLinkingEnabled`,
  router path mapping): `references/deep-links.md` → Cross-platform frameworks.
- Path coverage: list the URL patterns the site and sitemap use for app-relevant content; check each
  is matched by AASA `components` and an intent-filter `path*`, and handled by the app's router.
  Exclude paths the app can't handle (account, checkout, auth callbacks).

### 4. Fix

- Generate or correct the association files in the repo's static folder (exact formats in the
  reference). If the framework serves `/.well-known` through a route, make sure it returns
  `application/json` with status 200 and no redirect; add a header rule if needed
  (`next.config` `headers()`, `vercel.json`, `netlify.toml` or `_headers`, nginx `location`).
- Fix entitlements, intent filters, or Expo config; show diffs.
- Replace Firebase Dynamic Links (`*.page.link`) with Universal/App Links plus web fallback pages.
- Add the Smart App Banner meta and store badges on the web pages that mirror app screens (with `seo-code` patterns for the framework).

### 5. Verify

1. After the site files deploy, re-run `nseo deeplinks` for each domain until clean.
2. Android: run the `adb` commands in the reference (`pm verify-app-links --re-verify`,
   `pm get-app-links`, `am start -a android.intent.action.VIEW ... -d <url>`) on a release-signed build; expect `verified` per host.
3. iOS: tap a link from Notes/Messages on a device with the release build; on macOS the simulator
   `xcrun simctl openurl booted <url>` also works. Check the Apple CDN copy matches.
4. Test one URL per path pattern, plus one excluded path that must stay in the browser.
If you can't run device tests, give the user the exact commands and the expected output.

### 6. Diagnose failures

Use the *Common failure causes* table in the reference; cite which evidence matched (redirect in
headers, missing fingerprint, CDN mismatch, `get-app-links` state).

## Output

1. Domains, app IDs, and frameworks found (with file:line evidence).
2. Findings table: severity · domain or file:line · problem · evidence · fix.
3. Files changed (site association files, header rules, entitlements, manifests, app config) with diffs.
4. Verification results per domain/platform (`nseo deeplinks`, CDN check, `adb`/device results), or the exact commands the user must run and what to expect.
5. Path coverage table: URL pattern · iOS · Android · web fallback.
