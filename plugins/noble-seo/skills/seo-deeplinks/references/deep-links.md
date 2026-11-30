# Deep links reference

Platform docs to confirm against: Apple *Supporting associated domains* and *Allowing apps and
websites to link to your content*; Android *Verify App Links* and *Add Android App Links*; Expo
*Linking / iOS Universal Links / Android App Links*; React Navigation *Deep linking*; Flutter
*Deep linking* (docs.flutter.dev/ui/navigation/deep-linking).

## iOS / iPadOS / macOS Universal Links

### Site file
`https://<domain>/.well-known/apple-app-site-association` — no file extension.

- HTTPS with a valid certificate, **no redirects** (including http→https or apex→www on that path).
- Serve as `application/json`. Must be valid JSON. Keep it small — Apple documents a size cap
  (128 KB uncompressed at time of writing; confirm in *Supporting associated domains*).
- Apple's CDN fetches the file (not the device directly), so updates take time to reach devices.
  Inspect what the CDN holds: `curl -s https://app-site-association.cdn-apple.com/a/v1/<domain>`.
- Must not sit behind auth, bot protection, geo-blocking, or a WAF challenge that blocks Apple's fetcher.

```json
{
  "applinks": {
    "details": [
      {
        "appIDs": ["TEAMID.com.example.app"],
        "components": [
          { "/": "/account/*", "exclude": true, "comment": "Not handled in app" },
          { "/": "/product/*", "comment": "Product pages" },
          { "/": "/search", "?": { "q": "*" } }
        ]
      }
    ]
  },
  "webcredentials": { "apps": ["TEAMID.com.example.app"] }
}
```
- `components` are matched in order; put `exclude` rules before the broader include.
- Older files use `"appID"` + `"paths"`; still read by older iOS, but prefer `appIDs` + `components`.

### App side
- Entitlement `com.apple.developer.associated-domains` contains `applinks:<domain>` for every host
  (apex and `www` are different hosts). Check `*.entitlements` and the provisioning profile capability.
- Debug builds can bypass the CDN with `applinks:<domain>?mode=developer` plus *Settings → Developer
  → Associated Domains Development* on the device. Remove before release.
- Handle the link: SwiftUI `.onOpenURL` / `NSUserActivityTypeBrowsingWeb` in
  `scene(_:continue:)` or `application(_:continue:restorationHandler:)`.

## Android App Links

### Site file
`https://<domain>/.well-known/assetlinks.json` — `application/json`, no redirects, public.

```json
[{
  "relation": ["delegate_permission/common.handle_all_urls"],
  "target": {
    "namespace": "android_app",
    "package_name": "com.example.app",
    "sha256_cert_fingerprints": ["AA:BB:...:FF"]
  }
}]
```
- Include the **Play App Signing** key fingerprint (Play Console → *Test and release → App
  integrity* / *App signing*), plus the upload/debug key fingerprints if you test those builds.
  Missing the app-signing key is the most common production failure.
- Google's Digital Asset Links API shows what Google sees:
  `curl -s "https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://<domain>&relation=delegate_permission/common.handle_all_urls"`.

### App side (`AndroidManifest.xml`)
```xml
<intent-filter android:autoVerify="true">
  <action android:name="android.intent.action.VIEW" />
  <category android:name="android.intent.category.DEFAULT" />
  <category android:name="android.intent.category.BROWSABLE" />
  <data android:scheme="https" android:host="example.com" android:pathPrefix="/product" />
</intent-filter>
```
- Every `host` in an `autoVerify` filter must serve a valid `assetlinks.json`. On Android 12+ each
  domain verifies independently; on Android 11 and lower one failing host can fail verification
  for all hosts in the app — confirm details in *Verify App Links*.
- Play Console has a *Deep links* page that reports verification problems per domain.

## Cross-platform frameworks

### Expo (managed / prebuild)
- `app.json` / `app.config.*`:
  - `ios.associatedDomains: ["applinks:example.com"]`
  - `android.intentFilters: [{ "action": "VIEW", "autoVerify": true, "data": [{ "scheme": "https", "host": "example.com", "pathPrefix": "/product" }], "category": ["BROWSABLE", "DEFAULT"] }]`
- These apply to native builds only (`npx expo prebuild`, EAS Build) — not Expo Go. Re-run prebuild
  after changes if the `ios/`/`android/` folders are committed.
- Expo Router maps URL paths to files in `app/`; check each linked web path has a matching route
  (or a `+not-found` fallback that does something sensible). Without Expo Router, use the `linking` config of React Navigation.
- Host the site files on the website; Expo doesn't host them for you.

### React Native (bare)
- iOS: associated-domains entitlement; forward links in `AppDelegate` to `RCTLinkingManager`
  (`application:continueUserActivity:restorationHandler:` and `application:openURL:options:`).
- Android: intent filter as above on the main activity (usually `launchMode="singleTask"`).
- JS: React Navigation `linking = { prefixes: ['https://example.com', 'myapp://'], config: {...} }`; or `Linking.getInitialURL()` + `Linking.addEventListener('url', ...)`.

### Flutter
- iOS: `Runner.entitlements` with `applinks:<domain>`; Android: intent filter in `android/app/src/main/AndroidManifest.xml`.
- Flutter's built-in deep-link handling passes the path to the router (`go_router` recommended).
  If you use a third-party plugin (e.g. `app_links`, `uni_links`), disable Flutter's handler:
  `FlutterDeepLinkingEnabled` = `false` in `Info.plist` and
  `<meta-data android:name="flutter_deeplinking_enabled" android:value="false" />` in the activity.
  If you rely on Flutter's handler, make sure those flags are not set to false. The default has
  changed across Flutter versions — check the installed version's docs rather than assuming.

## Testing commands

### Android (any OS with `adb`)
```
adb shell pm verify-app-links --re-verify com.example.app     # Android 12+
adb shell pm get-app-links com.example.app                    # per-domain state: verified / none / 1024 (error)
adb shell am start -a android.intent.action.VIEW -c android.intent.category.BROWSABLE -d "https://example.com/product/42"
adb shell dumpsys package d                                   # domain verification dump (all packages)
```
Wait a few seconds after `--re-verify` before `get-app-links`. If the link opens a chooser or the
browser, verification failed for that host.

### iOS
- On a device: put the URL in Notes or Messages and tap it (Universal Links do **not** fire when
  typed into Safari's address bar). Long-press shows "Open in <App>" when the association works.
- Simulator (macOS only): `xcrun simctl openurl booted "https://example.com/product/42"`.
- macOS only: `swcutil` (e.g. `sudo swcutil dl -d example.com`) shows how the system parses the file.
- Cross-platform alternative: `curl` the Apple CDN URL above and diff it against the origin file.
- Device logs: Console app filtering on `swcd` (macOS) — optional.

## Common failure causes

| Symptom | Likely cause |
|---|---|
| iOS opens Safari, never the app | AASA redirected (apex→www, http→https), wrong content type, invalid JSON, wrong Team ID/bundle ID, entitlement missing the host, CDN still holding an old/404 copy |
| iOS worked, then stopped for one user | User tapped the domain breadcrumb at the top right after a link opened the app, which turns Universal Links off for that domain; long-press → "Open in <App>" restores |
| Link inside your own site opens Safari | Expected: tapping a Universal Link to the same domain within Safari stays in Safari |
| Android shows a chooser / opens browser | Missing Play App Signing fingerprint, `autoVerify` missing, a host in the filter lacks `assetlinks.json`, `assetlinks.json` behind a redirect or WAF, wrong `package_name` |
| Works in debug, fails in production | Debug vs release signing key, iOS `?mode=developer` only, staging domain in the entitlement |
| Link opens app but wrong screen | App router doesn't map the path; path in `components`/intent filter broader than the app handles |
| Links from in-app browsers (social apps) open the web page | Some in-app browsers don't hand off Universal/App Links; provide a clear "Open in app" button on the web page |
| `*.page.link` links dead | Firebase Dynamic Links was shut down in August 2025 — replace with Universal/App Links and a web fallback |

## App ↔ web parity

- Every URL the app shares must resolve on the web to an indexable page (or a landing page with
  store badges) — never a blank page for users without the app.
- Paths in AASA `components` / intent filters should cover the URL patterns the site and sitemap
  use for app-relevant content; exclude account, checkout, and auth paths the app doesn't handle.
- Smart App Banner on iOS Safari: `<meta name="apple-itunes-app" content="app-id=<numericId>, app-argument=<url>">`.
- Android: a visible "Get it on Google Play" link; Chrome's install prompts for related native
  apps depend on web-manifest `related_applications` and browser criteria — confirm in Chrome docs before promising behaviour.
- Custom schemes (`myapp://`) are fallback only — not indexable, blocked in many web contexts.
