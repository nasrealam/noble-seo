# Content decision tables

Thresholds below are starting points, not industry standards. Tune them to the site's size
and say in the report which values you used.

## Refresh / consolidate / prune / keep

Inputs per URL: clicks and impressions (GSC, 12 months), trend, primary query and intent,
overlap with other URLs, inlinks, backlinks (if known), conversions, accuracy/age of content.

| # | Situation | Action | Notes |
|---|---|---|---|
| 1 | Traffic stable or growing, content accurate | **Keep** | Light updates only if facts changed. |
| 2 | Traffic declining vs last year, still relevant intent, content outdated or thinner than current top results | **Refresh** | Update facts, add first-hand detail, fix intent gaps; change `dateModified` only for substantive edits. |
| 3 | Impressions high, clicks low, average position roughly 1–10 | **Rewrite title/description**, check SERP features absorbing clicks | Often an AI Overview, featured snippet or intent mismatch. |
| 4 | Position roughly 5–20 for valuable queries | **Refresh + internal links** | Highest-leverage group in most sites. |
| 5 | Two or more URLs on the same intent, splitting impressions (see cannibalization) | **Consolidate** into the strongest URL; 301 the others | Strongest = most clicks/backlinks/conversions, best URL. Merge unique content first. |
| 6 | Low or zero traffic for 12 months, but useful to users (support docs, legal, tools) | **Keep**; consider noindex only if it clutters search | Not every page needs search traffic. |
| 7 | Low or zero traffic for 12 months, no backlinks, no conversions, topic still relevant | **Improve or merge** into a related page | Prefer merge over delete. |
| 8 | Low or zero traffic, topic obsolete (discontinued product, expired event), no backlinks | **Remove** (404/410) or 301 to the closest relevant page if one exists | Don't 301 everything to the home page; Google may treat that as a soft 404. |
| 9 | Obsolete but has backlinks | **301** to the closest relevant page | Preserve the link value. |
| 10 | Thin, auto-generated, or near-duplicate at scale (e.g. location/tag pages with no unique content) | **Noindex or remove; stop generating** | Scaled low-value pages are a spam-policy risk (scaled content abuse). |
| 11 | Ranks, but for an intent it doesn't serve (users bounce, wrong page type) | **Rewrite for intent** or create the right page type and link to it | See SXO step. |

Always: list affected URLs, decision, rule number, and a redirect map. Nothing is applied
without the user's OK.

## Cannibalization

From a Search Console export with `query, page, clicks, impressions, position` (by date if
possible):

1. Drop branded queries and queries with very few impressions (pick a floor relative to the
   site — e.g. the bottom quartile — and state it).
2. For each query, compute each URL's share of impressions.
3. Candidate when 2+ URLs each hold a meaningful share (a starting point: 20 % or more each),
   or when the top-ranking URL for the query changes repeatedly across weeks.
4. Confirm by reading the pages: same intent and same main topic? If the intents differ
   (guide vs product page), it is not cannibalization — make the linking between them clear.
5. Fix options, most to least invasive:
   - consolidate + 301 (table row 5);
   - differentiate: retarget one page to a different query/intent, rewrite titles/H1s;
   - canonical from the weaker to the stronger page (only if both must stay live and are
     near-duplicates);
   - internal links: point topical anchors to the chosen primary page.

Script hint (stdlib Python, csv module): group by query, compute shares, output
`seo/content/cannibalization.csv` with `query, url, impressions, share, clicks, avg_position`.

## Internal link priority

| Target page | Priority |
|---|---|
| Money/conversion page with few inlinks | 1 |
| Page at positions ~5–20 for valuable queries | 1 |
| New page that should rank | 2 |
| Orphan candidate that should be indexed | 2 |
| Page already strong with many inlinks | 3 |
