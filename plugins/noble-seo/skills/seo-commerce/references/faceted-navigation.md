# Faceted navigation, sorting, pagination — decision table

Source: Search Central, "Managing crawling of faceted navigation URLs" and "Pagination, incremental
page loading, and their impact on Google Search". Confirm wording there before quoting.

## Pick a strategy per facet

| Facet / URL type | Search demand for the combination? | Strategy |
|---|---|---|
| Single high-demand facet (e.g. `/shoes/running/`, brand, main color) | Yes | Make it a real landing page: static path or clean param, self-canonical, unique title/H1/intro, linked from navigation, in sitemap |
| Multi-select combinations (`color=red&size=42&material=x`) | Rarely | Block crawling in robots.txt; keep one allowed unfiltered listing |
| Sort order (`sort=price_asc`), view (`view=grid`), page size (`limit=96`) | No | Block in robots.txt or keep out of `<a href>` (button/JS state); canonical to the unsorted page as a backup |
| Session IDs, tracking params | No | Never in internal links; strip server-side |
| Internal search results (`/search?q=`) | No | Disallow in robots.txt (or `noindex` if they must stay crawlable — not both) |
| Filters encoded after `#` | n/a | Google generally ignores fragments; fine for UX-only filters |

Notes from Google's guidance:
- robots.txt is the most effective way to stop crawling of facet URLs; `rel=canonical` and
  `rel=nofollow` reduce crawl over time but are less effective. `nofollow` only works if *every*
  link to the URL carries it.
- If facet URLs *are* meant to be crawled: use `&` as the separator, keep filter order consistent,
  never allow duplicate filters, and return **404** when a combination has no results.
- Don't combine `Disallow` with `noindex` for the same URL — a blocked URL's `noindex` is never seen.

### Example robots.txt (show the diff to the user before writing)

```
User-agent: *
Disallow: /*?*sort=
Disallow: /*?*limit=
# block combinations of two or more filters, keep single-filter URLs crawlable
Disallow: /*?*filter*&*filter
Disallow: /search
```

Adapt parameter names to the platform. Google's robots.txt supports `*` and `$` wildcards only;
rules match from the start of the path.

Test each rule with `nseo robots https://shop.example.com --test "/collections/shoes?sort=price" "/collections/shoes"`
— the unfiltered category must stay allowed.

## Pagination

- Each page in a series gets its own URL (`?page=2`), self-referencing canonical, unique-ish title
  ("Running shoes — page 2").
- Link pages with plain `<a href>` (next, previous, page numbers). Infinite scroll / "load more" must
  also update the URL and have crawlable paginated equivalents.
- Don't canonicalize page 2+ to page 1, and don't `noindex` paginated pages if they are the only
  path to deeper products.
- `rel="next"`/`rel="prev"` are not used by Google for indexing (harmless; other engines may read them).
- A "view all" page is fine if it loads fast; then paginated pages may canonicalize to it.
