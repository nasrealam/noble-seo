# Submission and change-log reference

## IndexNow

Spec: indexnow.org/documentation. Participating engines share submissions with each other;
Google does not participate.

- **Key:** 8–128 characters, `a-z`, `A-Z`, `0-9`, `-`. Generate with `nseo indexnow --keygen`.
- **Key file:** UTF-8 text file at `https://<host>/<key>.txt` whose content is the key. (Alternative:
  a key file elsewhere on the same host passed as `keyLocation`; it only covers URLs under its own directory.)
  Put it in the framework's static folder (`public/`, `static/`) and confirm after deploy:
  `curl -s https://<host>/<key>.txt`.
- **Request:** `POST https://api.indexnow.org/indexnow`, `Content-Type: application/json; charset=utf-8`,
  body `{"host": "<host>", "key": "<key>", "keyLocation": "https://<host>/<key>.txt", "urlList": [...]}`.
  Up to 10,000 URLs per POST; all URLs must belong to `host`.
- Build it with `nseo indexnow --host <host> --key <key> <url...>` (dry-run prints the payload);
  `--send` posts it — only after the user's OK.
- **Responses:** 200 OK; 202 accepted, key validation pending; 400 bad request; 403 key not valid
  (file missing or wrong content); 422 URLs not on the host or key/protocol mismatch; 429 too many requests.
- Submit only URLs that actually changed (added, updated, deleted). Don't resubmit the whole site on every deploy.
- Is the key secret? No — it's public by design (it's served at the site root). Commit it to the repo if the user agrees.

## Google Search Console

Free fallback (no API): the user does these in the Search Console UI.
- **Sitemaps report:** add `https://<host>/sitemap.xml` (or the index) → Submit. Resubmitting after
  a significant change is fine; Google also re-reads sitemaps listed in robots.txt on its own.
- **URL Inspection:** inspect a URL to see Google's indexed version, canonical chosen by Google,
  and crawl status; *Test live URL* for the current version; *Request indexing* for a few important
  URLs (there's a daily quota in the UI).
- **Removals:** temporary hiding only; always pair with a permanent fix (noindex, 404/410, auth).

With API access (only if the user has OAuth credentials or a service account added to the property):
- Submit sitemap: `PUT https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/sitemaps/{feedpath}`
  (both URL-encoded; `siteUrl` is `sc-domain:example.com` for domain properties).
- Inspect: `POST https://searchconsole.googleapis.com/v1/urlInspection/index:inspect` with
  `{"inspectionUrl": "...", "siteUrl": "..."}`. Read-only — the API can't request indexing.
  It has per-property daily and per-minute quotas; confirm current numbers in *Search Console API → Usage limits*.
- Don't use the Indexing API except for `JobPosting` / `BroadcastEvent` pages.

## Bing Webmaster Tools

IndexNow is the recommended route. Sitemap submission in the Bing UI is optional; Bing can import
sites from Search Console. The Bing URL Submission API exists but needs an API key — only if the user has one.

## Change log format (`seo/changes.md`)

`seo-experiments` parses this file. Newest entry first. One `##` heading per deploy:
`## <YYYY-MM-DD> · <short SHA> · <title>`, followed by lowercase `- key: value` bullets.

```markdown
# SEO change log

## 2026-11-30 · a1b2c3d · Add per-product meta descriptions
- date: 2026-11-30
- commit: a1b2c3d4e5f60718293a4b5c6d7e8f9012345678
- type: metadata
- group: none
- urls:
  - https://example.com/p/*
- url_count: 1240
- what: Product pages now build title and description from product name, brand, and price; previously all used the category description.
- expected: Higher CTR on /p/* in Search Console within 2–4 weeks; no change in impressions.
- submitted: IndexNow 2026-11-30 (HTTP 200, 1240 URLs); GSC sitemap resubmitted
```

Field rules:
- `date`: production deploy date (UTC), not commit date.
- `commit`: full SHA of the deployed commit (`git rev-parse HEAD` on the deployed branch, or from the hosting provider's deploy record).
- `type`: one of `metadata | indexing | content | redirects | schema | performance | deeplinks | other`.
- `group`: `test`, `control`, or `none`; when part of a split test also add `- experiment: <slug>`.
- `urls`: full URLs, or a glob pattern for template-wide changes (then add `url_count`).
- `what`: what changed and why, in one or two sentences.
- `expected`: which metric should move, where, and roughly when.
- `submitted`: what was sent where with the response, or `none`.
