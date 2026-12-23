---
name: seo-content
description: Improves the content side of SEO - matches each page to the search intent and page type the results page rewards (SXO), reviews E-E-A-T and helpful-content signals, writes content briefs, decides refresh vs consolidate vs prune with a decision table, detects keyword cannibalization from a Search Console export or site search, plans internal links, rewrites titles and meta descriptions with SERP truncation in mind, explains Google's real policy on AI-generated content, and runs free keyword research (autocomplete, People Also Ask, Search Console queries) with optional paid tools. Use when the user asks for "content audit", "content brief", "keyword research", "search intent", "E-E-A-T", "helpful content", "cannibalization", "pages competing", "content pruning", "refresh old posts", "internal linking", "rewrite titles/meta descriptions", "is AI content OK for SEO", or "why does this page rank below competitors".
---

# seo-content

Decide what each page should be, whether it deserves to exist, and how to make it the best
answer — using the user's own data first (Search Console, analytics, the pages themselves).

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Evidence first: every recommendation names the URL and the data behind it (GSC query rows,
  `nseo page` output, the SERP you looked at and when).
- E-E-A-T comes from Google's Search Quality Rater Guidelines. Raters don't change rankings
  directly; Google uses their ratings to evaluate systems. Describe E-E-A-T as what Google's
  systems aim to reward, not as a score or a direct ranking factor.
- Never delete, noindex, redirect or merge pages without the user's OK. Show the redirect map
  and its diff first. Pruning changes are reversible only if you keep the content.
- Don't invent search volumes. Volumes come from a named tool or are omitted; Search Console
  impressions are the user's real demand data.
- AI-written content: Google's position (Search Central, "Google Search's guidance on using
  generative AI content on your website") is that how content is produced is not the issue;
  using automation, including AI, to mass-produce pages without value violates the *scaled
  content abuse* spam policy. Google asks publishers to fact-check AI output (including
  titles, descriptions, structured data and alt text) and suggests explaining how content was
  made where readers would expect it. Quote this, don't embellish it.

## Workflow

### 1. Gather data

- **Search Console** (ask for a Performance export: queries + pages, last 16 months if
  possible, or API access): the primary source for demand, cannibalization and decay.
- **Crawl**: `nseo crawl <url>` for titles, descriptions, status, indexability, word counts if
  available, and inlinks; `nseo page <url>` for single pages.
- **Analytics/conversions** if available — a page with no traffic but high conversions is not a
  prune candidate.
- No GSC: use `site:` searches, the crawl, and the free keyword path in
  [references/keyword-research.md](references/keyword-research.md); say that the analysis is
  lower-confidence.

### 2. Search intent and SXO

For each target query (or the page's main query from GSC):

1. Look at the current results (ask the user to paste the top 10, or use a browser tool or a
   SERP API if available). Record: dominant page type (guide, listicle, product page,
   category, tool, video, forum thread), content format, freshness, SERP features (AI
   Overview, PAA, video, local pack, shopping).
2. Classify intent: informational / commercial investigation / transactional / navigational /
   local.
3. Compare with the user's page. A type mismatch (blog post targeting a query where Google
   ranks category pages) is the most common reason "good content" doesn't rank — **high**.
4. Recommend: change the page type, target a different query, or create the right page type.

### 3. Quality review (E-E-A-T and helpfulness)

Review key pages with [references/quality-checklist.md](references/quality-checklist.md):
first-hand experience shown, author identity and credentials, sources cited, originality vs
what already ranks, page purpose clear, ads/interstitials not dominating, accuracy and dates.
YMYL topics (health, finance, safety, legal) get a stricter bar. Cite the sentence or element
on the page for each finding.

### 4. Inventory decisions: refresh, consolidate, prune, keep

1. Build a table of all indexable content URLs: clicks, impressions, trend (last 3 months vs
   the same period a year earlier, or vs previous 3 months for young sites), top query, inlinks,
   backlinks if known, conversions. `nseo gsc <pages.csv> --compare <previous.csv>` gives the
   click totals and the declining pages; `nseo crawl` gives the inlinks.
2. Apply the decision table in [references/decision-tables.md](references/decision-tables.md).
3. For consolidations, output a redirect map (`old → new`, 301) and list content to carry over.
   For prunes, prefer improve or merge over delete; noindex only for pages useful to users but
   not to searchers.

### 5. Cannibalization

From a GSC export (query + page): find queries where 2+ of the user's URLs each get a
meaningful share of impressions, especially where the ranking URL switches over time.
`nseo gsc <export.csv>` lists them (two or more pages with 20%+ of a query's impressions) when
the export has both columns; the Search Console UI export does not, so use the API, BigQuery
or Looker Studio. The same command lists striking-distance queries (positions 5-20) and
top-5 queries with unusually low CTR.
Method and thresholds: [references/decision-tables.md](references/decision-tables.md#cannibalization).
Without GSC: `site:<domain> "<keyword>"` and the crawl's duplicate/similar titles. Only call it
cannibalization when the pages target the same intent; two URLs for different intents on
one query is normal.

### 6. Internal linking plan

1. From `nseo crawl`: inlink counts per URL and orphan candidates.
2. Pick priority pages (money pages, pages ranking 5–20 for valuable queries in GSC).
3. Find relevant source pages (same topic, with traffic) and propose links with descriptive
   anchor text that matches the target's topic — varied, not exact-match spam.
4. Output a table `source URL | anchor text | target URL | reason`. Navigation/breadcrumbs
   and hub pages for clusters. Ensure links are plain `<a href>` in the raw HTML.

### 7. Titles and meta descriptions

1. Pull current values from `nseo crawl`; flag missing, duplicate, boilerplate-only.
2. Google truncates titles and snippets by pixel width of the device, and Google writes its
   own title links and snippets when it judges them better (Search Central: "Influencing your
   title links", "Control your snippets"). Google publishes no character limit. Practical rule:
   put the distinguishing words first so a cut-off still makes sense; check how the current
   SERP displays the page.
3. Rewrite: one per page, unique, describes the page's main content and intent, brand at the
   end if used, no keyword stuffing. Meta descriptions: a specific summary with the key fact
   or offer; they don't affect ranking but can affect clicks.
4. Deliver as a CSV `url,current_title,new_title,current_description,new_description,reason`.
   Code changes → `seo-code`; CMS edits are the user's.

### 8. Briefs

For new or rewritten pages, use [references/brief-template.md](references/brief-template.md):
target query cluster, intent, page type, what the current top results cover and what they
miss, the unique angle/first-hand input needed, outline, facts to verify with sources,
internal links in/out, title/description drafts, schema type (→ `seo-schema`).

## Output

A report (`seo/content-<YYYY-MM-DD>.md` in full audits) containing:

1. **Data used** — sources, date ranges, and gaps.
2. **Intent mismatches** — URL, query, SERP evidence, recommended change.
3. **Quality findings** — per key page, with the cited element.
4. **Inventory decisions** — table with action (keep / refresh / consolidate → target / prune
   (noindex or remove) / rewrite for intent), the rule that triggered it, and a redirect map.
5. **Cannibalization groups** — query, competing URLs with impression/click shares, fix.
6. **Internal linking plan** table.
7. **Title/description rewrites** CSV path.
8. **Briefs** for the top new/rewritten pages.
