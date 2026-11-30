# Keyword research

## Free path (default)

1. **Search Console** (best source — real demand for this site)
   - Performance → Queries, 16 months, with Pages. Filter: positions ~5–20 (quick wins),
     high impressions / low CTR (snippet problems), queries with no dedicated page (gaps).
   - Regex filter for questions: `^(who|what|when|where|why|how|which|can|does|is|are)\b`.
2. **Autocomplete**
   - Type seed terms into Google, Bing, YouTube and Amazon search (for products) and record
     suggestions; add letters (`<seed> a`, `<seed> b`…) and question words.
   - Google's suggest endpoints are undocumented and may rate-limit or change; if you script
     them, keep volume very low and treat failures as normal. Never scrape Google result pages.
3. **People Also Ask / related searches** — from the SERP for each seed (user pastes, browser
   tool, or a SERP API if available). Each PAA question is a candidate H2 or a separate page if
   its intent differs.
4. **Bing Webmaster Tools → Keyword Research** (free with a verified site) and **Google Ads
   Keyword Planner** (free with a Google Ads account; volumes are shown as ranges without
   active spend) — the two free sources of volume estimates.
5. **Google Trends** — relative interest and seasonality, comparisons between terms.
6. **Communities and support data** — Reddit, forums, Stack Exchange, the user's support
   tickets and sales calls: the wording real users use.
7. **Competitor pages** — `nseo crawl` a competitor's sitemap/section hubs (politely, low cap)
   to list topics they cover that the user doesn't.

## Optional paid tools (only if the user has them)

Ahrefs, Semrush, SE Ranking (including its MCP server), Moz, DataForSEO, SerpAPI. Use them
for volume, difficulty and competitor keyword gaps. Always label numbers with the tool and
date — tools disagree, and volumes are modelled estimates, not counts.

## Organise

1. Normalise and deduplicate; group into clusters by shared SERP results (if two keywords'
   top results mostly overlap, one page can target both) — not just by shared words.
2. For each cluster: intent, page type, existing URL (if any), priority.
3. Priority = business value × realistic chance (current positions, competitor strength
   observed in the SERP) — explain the reasoning, don't fake a numeric difficulty.

Output `seo/content/keywords-<YYYY-MM-DD>.csv`:
`cluster, keyword, source, volume (tool+date or blank), intent, page_type, existing_url, priority, notes`.
