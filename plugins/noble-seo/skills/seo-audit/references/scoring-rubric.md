# seo-audit scoring rubric

This is noble-seo's own rubric. It is not a Google metric and no search engine computes it.
Its only job is to make audits comparable over time and to make the arithmetic visible, so
anyone can check how a number was reached. Always show the per-category table in the report.

## Categories and weights

| # | Category | Weight | What it covers |
|---|---|---|---|
| 1 | Crawlability & indexability | 25 | robots.txt, noindex (meta + X-Robots-Tag), blocked resources, sitemap hygiene |
| 2 | Status codes & redirects | 15 | 4xx/5xx, soft 404s, chains, loops, temporary-for-permanent redirects |
| 3 | Canonicalisation & duplicates | 15 | canonical errors/conflicts, duplicate titles/descriptions, URL variants |
| 4 | Internal linking | 10 | broken internal links, orphans, click depth, links to redirects |
| 5 | On-page metadata | 10 | missing/empty titles, descriptions, H1s, image alt on content images |
| 6 | Rendering & mobile | 10 | raw vs rendered parity, viewport, mobile content parity |
| 7 | HTTPS & security | 10 | HTTPS everywhere, certificate, mixed content, HSTS, security headers |
| 8 | International (hreflang) | 5 | reciprocity, self-reference, codes, targets |
|   | **Total** | **100** | |

**N/A categories.** If a category does not apply (category 8 on a single-language site;
category 6's rendering part when no headless browser was available is *not* N/A — score the
parts you checked and note the gap), drop it and scale the remaining weights proportionally
so they sum to 100. Show the rescaled weights.

## Scoring a category

Each category starts at 100 and loses points per **issue type** (not per URL):

```
penalty(issue) = base[severity] × spread
category_score = max(0, 100 − Σ penalty)
```

| Severity | base |
|---|---|
| blocker | 60 |
| high | 25 |
| medium | 10 |
| low | 3 |

| Spread (share of crawled HTML pages affected) | factor |
|---|---|
| Site-wide setting (robots.txt, host redirect, HSTS) or > 25 % of pages | 1.0 |
| 5–25 % | 0.7 |
| 1 page up to < 5 % | 0.4 |

Info-level observations carry no penalty.

## Total

```
total = Σ (category_score × weight) / 100      (rounded to an integer)
```

**Blocker cap:** if any blocker is open, the total is capped at 49, whatever the arithmetic
says. A site with a blocker is not "mostly healthy", and the cap stops a good average from
hiding it. State in the report when the cap applied.

## Bands

| Total | Label |
|---|---|
| 90–100 | Healthy — maintain and monitor drift |
| 75–89 | Good — fix the P1/P2 items |
| 50–74 | Needs work — structural issues present |
| 0–49 | Critical — blockers or widespread high-severity issues |

## Prioritisation (impact × effort)

Impact: **H** = blocker or high affecting important templates/money pages; **M** = high on minor
pages or medium site-wide; **L** = everything else.
Effort: **S** = config or single template change; **M** = several templates or a CMS
bulk edit; **L** = re-architecture, migration, or content work across many pages.

| | Effort S | Effort M | Effort L |
|---|---|---|---|
| **Impact H** | P1 | P1 | P2 |
| **Impact M** | P2 | P2 | P3 |
| **Impact L** | P3 | P4 | P4 |

Blockers are always P1.

## Worked example

Crawl of 180 pages. Category 3 (canonicalisation & duplicates) has: canonical points to a
redirecting URL on 12 pages (high, 6.7 % → 0.7) and duplicate titles on 40 pages (medium,
22 % → 0.7).

```
penalties = 25×0.7 + 10×0.7 = 17.5 + 7 = 24.5
category 3 score = 75.5  → contributes 75.5 × 15 / 100 = 11.3
```

## Comparability

Two scores are comparable only if they share the start URL, crawl cap, user agent, and
rubric version. This is rubric **v1**; record the version in each report.
