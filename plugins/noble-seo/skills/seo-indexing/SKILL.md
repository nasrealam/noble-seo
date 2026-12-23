---
name: seo-indexing
description: Decides and implements what search engines may crawl and index — choosing between noindex, robots.txt Disallow, authentication, 404/410, redirects, and canonicals; keeping signed-in app routes out of the index; generating correct sitemaps; and, after deploy, notifying search engines via IndexNow and Google Search Console (sitemap submission, URL Inspection) and recording the deploy in seo/changes.md. Use when the user asks about "noindex", "robots.txt", "deindex", "remove pages from Google", "dashboard showing in Google", "staging got indexed", "sitemap", "IndexNow", "submit to Search Console", "request indexing", or "log this SEO deploy".
---

# seo-indexing

Indexing mistakes are the most expensive SEO bugs: one wrong line removes a site from search or
publishes private pages. This skill picks the right control for each URL group, implements it,
proves it, and then tells search engines — only with the user's OK.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Show a diff and a one-line risk note for every change to `robots.txt`, robots meta,
  `X-Robots-Tag`, canonicals, redirects, or status codes, and wait for OK before applying.
- Never submit to IndexNow, Search Console, or Bing Webmaster Tools without the user's explicit OK.
- Retired, don't use: Google's sitemap ping endpoint; the Google Indexing API for anything other
  than `JobPosting` or `BroadcastEvent` (livestream) pages; `noindex` inside robots.txt (Google never supported it officially and stopped honoring it in 2019).
- AI-crawler policy (GPTBot, ClaudeBot, Google-Extended…) is `seo-geo`'s decision; keep its rules intact when editing robots.txt.
- Severity: blocker = indexable pages blocked/noindexed by mistake, private pages indexable, sitemap
  listing a whole site of broken URLs; high = wrong control for a URL group, signed-in routes
  indexable, sitemap with non-canonical URLs at scale; medium = stale `lastmod`, missing `Sitemap:` line; low = polish.

## 1. Inventory current controls

1. Grep source and config for `noindex`, `nofollow`, `index: false`, `robots:`, `X-Robots-Tag`,
   `Disallow`, `rel="canonical"`, `alternates`, `redirect`, `410`. Include host config
   (`vercel.json`, `netlify.toml`, `_headers`, `_redirects`, nginx/Apache, CDN rules) and middleware.
2. Live checks if a URL exists: `nseo robots <origin> --test /path ...`, `nseo headers <url>`
   (X-Robots-Tag, redirects), `nseo page <url> --ua googlebot` (robots meta, canonical),
   `nseo sitemap <origin>/sitemap.xml --check 50`.
3. Get the route list from `seo-code` (or `nseo routes .`) and classify URL groups: public content,
   signed-in app, account/checkout, internal search/filters, utility (API, auth callbacks, previews),
   staging/preview hosts, removed content, duplicates.

## 2. Pick the right control

| Situation | Use | Don't |
|---|---|---|
| Private or per-user pages (dashboard, settings, inbox) | Auth: signed-out request → 302 to login or 401/403. Add `noindex` (meta or `X-Robots-Tag`) as a second layer for any shell HTML served without auth. | `Disallow` alone — a blocked URL can still be indexed from links, and its `noindex` is never seen. |
| Public but low-value pages that users need (internal search results, thin tag pages) | `noindex` (meta or header), keep crawlable | `Disallow` *and* `noindex` together. |
| Infinite/crawl-trap URL spaces (calendars, sort/filter parameter combinations) not yet indexed | robots.txt `Disallow` on the pattern | Disallow URLs that are already indexed and that you want gone — `noindex` them first, Disallow after they drop out. |
| Staging, preview, or dev hosts | HTTP auth (basic auth / platform protection) or IP allowlist | robots.txt `Disallow: /` or `noindex` only — they leak to production when config is copied. |
| Content removed permanently, no replacement | 410 (or 404) | 200 with "not found" text (soft 404); redirecting everything to the home page. |
| Content moved or merged | 301/308 to the closest equivalent, single hop | Chains, or canonical instead of a redirect when the old URL shouldn't exist. |
| Same content at several URLs that must all stay (tracking params, print view, variants) | `rel="canonical"` to the preferred URL; link internally only to that URL | Canonical to a non-200, noindexed, or redirected URL; canonical + `noindex` on the same page. |
| Files (PDF, images) to keep out of search | `X-Robots-Tag: noindex` header | robots meta (files can't carry it). |
| Urgent removal of something already indexed (leaked data) | Search Console *Removals* tool (temporary, roughly six months) **plus** a permanent fix above | Relying on the Removals tool alone. |

Write the plan as a table: **URL group · pattern · current control (evidence) · chosen control · change**.

## 3. Signed-in app routes

- Middleware/proxy for the app prefix (`/app/**`, `/dashboard/**`) adds `X-Robots-Tag: noindex`
  to every response, including the client-side shell, or the framework's metadata sets `robots: { index: false }`
  in the app segment's layout (patterns per framework: `seo-code` → `references/frameworks.md`).
- Signed-out requests redirect to the login page; the login and sign-up pages stay indexable (they rank for "<brand> login").
- App routes are excluded from the sitemap and not linked from public pages except via sign-in.
- Don't `Disallow` the app prefix in robots.txt for the reason in the table above.
- Check public share links (`/share/<id>`, `/p/<id>`) separately: decide per product whether they should be indexable.

## 4. robots.txt

- One file at the root of each host. Include a `Sitemap: https://<host>/sitemap.xml` line (absolute URL).
- Never block CSS/JS needed to render pages.
- `Disallow: /` on a production host is a blocker unless the user confirms it's intended.
- Test changes with `nseo robots <origin> --test <paths>` against the staged file (or a local server) before deploy.

## 5. Sitemaps

Rules (sitemaps.org protocol and Google's *Build and submit a sitemap* doc):
- Only canonical, indexable, 200-status, absolute URLs on the same host (cross-host only if both are verified in Search Console). No redirects, no noindexed or signed-in URLs.
- Split at **50,000 URLs or 50 MB uncompressed** per file, whichever comes first; tie files together with a sitemap index (an index may list up to 50,000 sitemaps). Gzip is fine; the 50 MB limit applies to the uncompressed size.
- `lastmod`: W3C datetime, set only when the page's main content changes meaningfully (not build time, not "now" on every request). Google uses `lastmod` only when it's consistently accurate.
- Google ignores `changefreq` and `priority` — omit them or leave them, but don't spend effort on them.
- UTF-8, entity-escape `&`, `<`, `>`, `'`, `"` in URLs.
- Generate from code (framework sitemap route or plugin) so new pages appear automatically; patterns in `seo-code`.
- Image/video/news extensions → `seo-media` and `seo-discover`; hreflang in sitemaps → `seo-international`.

Verify after building: `nseo sitemap http://localhost:<port>/sitemap.xml --check 50` (or the
`seo-build-verifier` agent) — every sampled URL must be 200 and indexable. When the sitemap is on a
local host, the sampled production URLs are fetched from that local server (same paths), so the
check tests this build and never contacts production. For a staging host, add `--rebase <staging-origin>`.

## 6. After deploy: notify search engines (only with OK)

Details and API calls in `references/submission.md`.
1. **IndexNow** (Bing, Yandex, Seznam, Naver, and other participants; not Google): generate a key
   with `nseo indexnow --keygen`, host it as `https://<host>/<key>.txt`, deploy, then dry-run
   `nseo indexnow --host <host> --key <key> <urls...>` and show the payload. Add `--send` only after OK.
2. **Google Search Console**: submit or resubmit the sitemap (UI or Search Console API
   `sitemaps.submit` if the user has credentials). For a handful of key URLs, the user runs URL
   Inspection → *Request indexing* in the UI (the URL Inspection API can inspect but cannot request indexing).
3. **Bing Webmaster Tools**: IndexNow covers Bing; also submit the sitemap there if the user has an account.

## 7. Record the deploy in `seo/changes.md`

Append one entry per production deploy that changed SEO-relevant behaviour (create the file if
missing). `seo-experiments` parses this file to attribute traffic changes, so keep the exact format
in `references/submission.md` → *Change log format*: date, full commit SHA (`git rev-parse HEAD` of
the deployed commit), type, affected URLs or patterns, what changed, expected effect, test/control
group if any, and what was submitted. Write the entry; commit only with the user's OK.

## Output

1. URL-group plan table (group · pattern · current control with evidence · chosen control · change).
2. Findings table: severity · file:line or URL · problem · evidence · fix.
3. Diffs applied (robots.txt, headers, meta, redirects, sitemap code) with risk notes and verification results.
4. Sitemap status: files, URL counts, sample check results.
5. Submissions done or pending approval (IndexNow payload/response, Search Console steps), and the `seo/changes.md` entry.
