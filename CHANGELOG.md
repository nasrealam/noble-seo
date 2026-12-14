# Changelog

## Unreleased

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
