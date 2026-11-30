# seo-audit check list

Default severities. Raise one level when the issue hits money pages or a whole template;
lower one level when it only affects pages that are intentionally not meant to rank.
"Source" says where the evidence comes from.

## 1. Crawlability & indexability

| Check | Default severity | Source |
|---|---|---|
| robots.txt `Disallow: /` for Googlebot or `*` on a site meant to rank | blocker | `nseo robots` |
| robots.txt returns 5xx (Google may treat the whole site as disallowed while it persists — see Google's robots.txt spec) | blocker | `nseo headers <origin>/robots.txt` |
| `noindex` (meta or `X-Robots-Tag`) on pages that are in the sitemap or linked from navigation | blocker if on key templates, else high | `nseo crawl`, `nseo page` |
| Raw HTML has `noindex` that JavaScript removes | blocker | raw vs rendered |
| Page blocked in robots.txt *and* carrying `noindex` (noindex can't be seen; URL may still be indexed from links) | medium | `nseo robots --test`, `nseo page` |
| CSS/JS needed for rendering blocked in robots.txt | high | `nseo robots --test /path.js` |
| Sitemap missing, non-200, or not referenced in robots.txt | medium | `nseo sitemap`, `nseo robots` |
| Sitemap lists non-200, redirecting, noindexed or non-canonical URLs | medium (high if > 25 %) | `nseo sitemap --check N` |
| Every `<lastmod>` identical or in the future | low | `nseo sitemap` |
| Staging/preview host indexable (no auth, no noindex) | high | `nseo headers`, `nseo page` on the staging URL if the user names it |

## 2. Status codes & redirects

| Check | Default severity | Source |
|---|---|---|
| Home page or key template returns 4xx/5xx | blocker | `nseo headers` |
| Internal links to 404/410 | medium (high if in navigation) | `nseo crawl` |
| 5xx on crawled pages | high | `nseo crawl` |
| Soft 404: missing-content page returns 200 (request `/<random-string>`) | medium | `nseo headers` |
| Redirect loop | blocker if it hits indexable pages | `nseo crawl`, `nseo headers` |
| Redirect chain of 2+ hops | low (medium if on internal links at scale) | `nseo crawl` |
| 302/307 used for a permanent move | low — Google treats long-lived temporary redirects as permanent over time, but other engines may not; prefer 301/308 | `nseo headers` |
| `http://` doesn't redirect to `https://`, or `www`/apex both serve 200 | high | `nseo headers` on each variant |
| Meta refresh or JS redirects used instead of HTTP redirects | low | `nseo page` |

## 3. Canonicalisation & duplicates

| Check | Default severity | Source |
|---|---|---|
| Canonical points to a 4xx/5xx, a redirect, or a noindexed URL | high | `nseo crawl` |
| Canonical relative or on a different host/scheme by mistake | medium | `nseo page` |
| HTML canonical and `Link: rel=canonical` header disagree | high | `nseo page` + `nseo headers` |
| Canonical only in rendered DOM, or differs raw vs rendered | high | raw vs rendered |
| Multiple canonical tags | medium | `nseo page` |
| Paginated series all canonical to page 1 (hides deeper items) | medium | `nseo page` on page 2 |
| Duplicate `<title>` across indexable pages | medium | `nseo crawl` |
| Duplicate meta description | low | `nseo crawl` |
| Same content on parameter/case/trailing-slash variants without canonical or redirect | medium | `nseo crawl`, manual URL variants |

Canonical is a hint, not a directive; Google may pick a different canonical. When Search
Console is available, compare "Google-selected canonical" in URL Inspection.

## 4. Internal linking

| Check | Default severity | Source |
|---|---|---|
| Orphan candidates: in sitemap, not linked from crawled pages | medium | `nseo crawl` (orphan list) |
| Important pages more than ~4 clicks from home (heuristic, not a Google rule) | low | `nseo crawl` (per-page `depth` from the start URL and `inlinks`; its `deep-pages` finding uses > 3 clicks) |
| Internal links pointing at redirects | low | `nseo crawl` |
| `rel="nofollow"` on internal links | low | `nseo page` |
| Navigation links only exist after JS rendering, or are not `<a href>` (e.g. `onclick` handlers) | high | raw vs rendered |

## 5. On-page metadata

| Check | Default severity | Source |
|---|---|---|
| Missing or empty `<title>` | high | `nseo crawl` |
| Missing meta description | low (Google often writes its own snippet anyway) | `nseo crawl` |
| Missing H1, or H1 identical across a template | low | `nseo page` |
| Content images missing `alt` | low | `nseo page` |
| `<html lang>` missing | low | `nseo page` |

Title/description wording and length → `seo-content`.

## 6. Rendering & mobile

| Check | Default severity | Source |
|---|---|---|
| Main content only present after JS rendering | high | raw vs rendered |
| Raw HTML is an empty app shell with no fallback | high | `nseo page` |
| Missing `<meta name="viewport" content="width=device-width, initial-scale=1">` | medium | `nseo page` |
| Mobile-served HTML lacks content, links, structured data or metadata present on desktop (Google uses mobile-first indexing) | high | `nseo page --ua <mobile UA string>` vs desktop |
| Interstitial or overlay covering main content on load | medium; detail in `seo-performance` | rendered screenshot |

## 7. HTTPS & security

| Check | Default severity | Source |
|---|---|---|
| Site or key pages served over plain HTTP | high | `nseo headers` |
| Invalid/expired certificate | blocker | `nseo headers` (fetch error) |
| Mixed content (`http://` subresources on HTTPS pages) | medium | `nseo page`, rendered console |
| No `Strict-Transport-Security` | low | `nseo headers` |
| Missing `X-Content-Type-Options`, `Content-Security-Policy` / `frame-ancestors`, `Referrer-Policy` | low (hygiene, not ranking) | `nseo headers` |

## 8. International (hreflang)

| Check | Default severity | Source |
|---|---|---|
| Missing return link (A→B without B→A) — Google ignores the pair | high | `nseo crawl` |
| No self-referencing hreflang | medium | `nseo page` |
| Invalid language/region code (e.g. `en-UK`, region-only) | high | `nseo page` |
| hreflang target is non-200, redirecting, noindexed or non-canonical | high | `nseo crawl` |
| Canonical on a localized page points to another language version | high | `nseo page` |
| No `x-default` where a language selector/global page exists | low | `nseo page` |

Details and fixes: `seo-international`.
