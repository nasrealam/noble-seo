# Changelog

## 0.2.0 — 2026-12-23

The plugin version is bumped so installed copies pick up everything below.

New commands:

- `nseo gsc <csv>`: analyses a Search Console performance export - striking-distance queries, top-5
  queries with low CTR, cannibalization (query + page exports), and declining pages or queries
  (`--compare previous.csv`, or the two halves of a dated export).
- `nseo score <crawl.json> [robots.json sitemap.json headers.json]`: computes the seo-audit rubric
  (v1) with the per-category arithmetic, N/A rescaling and the blocker cap.

Local and staging builds:

- `sitemap --check` on a local host fetches the sampled production URLs from that host instead of
  production; `--rebase <origin>` does the same for staging.
- On a local host, a production canonical is `canonical-production-host` (info; medium when the path
  differs) instead of `canonical-cross-host`, hreflang self-reference is compared by path, `headers`
  skips the HTTPS checks, and `preview` checks the build's own og:image.

More checks:

- `robots` also reports Baiduspider, YandexBot (with its `Yandex` fallback), Yeti and SeznamBot, takes
  `--bot <token>` for any other crawler, and prints each group's rules.
- `headers` and `crawl` probe a made-up path and report `soft-404`.
- `spam-scan` fetches with a Google referrer and reports redirects or spam shown only to search visitors.
- `preview` reports several `og:image` tags and missing or wrong `og:image:width`/`height`.
- `store-lint` covers winget locale manifests, Homebrew formulae and casks, Expo `app.json` and pub.dev
  `pubspec.yaml`.
- `crawl` output adds `page_issues`, `html_pages` and `hreflang_pages` (used by `score`).
- A certificate that is expired, for the wrong host or self-signed is a `tls-invalid` blocker;
  `tls-untrusted` (info) is kept for failures that may be this machine's trust store.

Skills: the build verifier, `seo-indexing`, `seo-international`, `seo-experiments` (`--metric`),
`seo-audit`, `seo-content`, `seo-security`, `seo-preview`, `seo-apps` and `seo-code` now describe what
the CLI really does. Dated Google claims (FAQ rich results, Discover Follow, preferred sources /
favorites, the Search generative AI control and report) were re-checked on 2026-12-23 and carry that date.

Earlier in this release:

- `--fail-on <severity>` on every command: exit code 2 when a finding is that severe or worse (CI gates).
- `--out` creates missing folders and no longer loses a finished run if the file can't be written.
- `X-Robots-Tag` directives scoped to another crawler (`bingbot: noindex`) no longer count as noindex
  for Google; repeated response headers are joined instead of dropped.
- A canonical sent only in the HTTP `Link` header is recognised; a header/HTML disagreement is reported.
- `content-js-only` only fires for first-party app bundles, not for any page that loads a script.
- `abtest` reports days where a group has no rows, and errors when a group is missing entirely.
- `crawl` stops with a clear error when the start URL can't be fetched.
- TLS-trust failures are reported as `tls-untrusted` in `robots`, `preview`, `spam-scan` and `crawl` too.
- Compressed responses are decompressed up to the size limit only.
- Markdown output lists the summary and findings first.
- robots.txt groups match by exact user-agent token, paths are percent-decoded, `crawl --delay`
  spaces requests across workers, and responses are closed (from the previous fix round).

## 0.1.0 — 2026-11-30

First public release.

- 19 skills: `noble-seo` (hub), `seo-code`, `seo-indexing`, `seo-tickets`, `seo-apps`, `seo-deeplinks`,
  `seo-audit`, `seo-performance`, `seo-security`, `seo-preview`, `seo-geo`, `seo-schema`, `seo-content`,
  `seo-international`, `seo-commerce`, `seo-places`, `seo-media`, `seo-discover`, `seo-experiments`.
- 2 subagents: `seo-route-auditor`, `seo-build-verifier`.
- `nseo` CLI with 15 commands and a cross-platform test suite.
