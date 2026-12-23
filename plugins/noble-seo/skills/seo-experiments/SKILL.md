---
name: seo-experiments
description: Designs, runs and analyzes SEO split tests (test vs control page groups on the same template) and attributes traffic changes to specific deploys. Builds statistically similar page groups with stratified randomization, checks pre-period parallel trends with placebo tests, analyzes results with a difference-in-differences estimate and bootstrap confidence interval, and separates real effects from seasonality, Google algorithm updates and unrelated deploys. Works from free Search Console exports. Use when the user asks "did this SEO change work", "SEO A/B test", "split test title tags", "SEO experiment", "measure the impact of a deploy", "why did traffic change after the release", "causal impact", or "test vs control pages".
---

# seo-experiments — SEO split tests and deploy attribution

SEO tests are not user A/B tests: Google sees one version of each URL, so you split **pages**, not
visitors. Half of a set of similar pages gets the change (test), half stays as-is (control), and you
compare how each group's organic clicks move relative to its own baseline.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

The analysis command is `nseo abtest CSV --change-date YYYY-MM-DD`. The CSV needs columns
`date,page,group,clicks` with `group` = `test` or `control`. It returns a difference-in-differences
estimate with a bootstrap 95% CI.

## Decide which mode you are in

| User situation | Mode | Go to |
|---|---|---|
| Wants to test a change before rolling it out site-wide | **Planned split test** | Steps 1–6 |
| A change already shipped to *some* pages of a template | **Retroactive test** (treat changed pages as test, unchanged siblings as control) | Steps 2, 4–6 |
| A change shipped to *all* pages, or "traffic moved, what caused it?" | **Deploy attribution** (weaker evidence) | Step 7 |
| Fewer than ~2 dozen comparable pages, or near-zero clicks per page | **Not testable as a split test** — say so; use before/after with annotations (Step 7) and label it as correlational | — |

## 1. Detect — find a testable template

1. Run `nseo detect .` and `nseo routes .` to find templates (e.g. `/p/[slug]`, `/blog/[slug]`,
   `/locations/[city]`). A testable template has many URLs rendered by the same code.
2. Get per-page traffic for the last 3–6 months (see **Data** below). Keep pages that:
   - share one template and one intent (don't mix product pages with category pages);
   - are indexable (`nseo page URL` shows no `noindex`, self-canonical);
   - have non-trivial clicks — pages with zero clicks every day add noise, not signal.
3. Exclude pages with known upcoming events (launches, seasonal campaigns, migrations, planned redirects).
4. Write the hypothesis before touching code, e.g. *"Adding price to `<title>` on `/p/*` raises
   organic clicks because CTR improves on commercial queries."* Name the primary metric (clicks;
   impressions or CTR only if the hypothesis is about them).

## 2. Data — getting `date,page,clicks` for free

Search Console keeps 16 months of performance data. Pick the first option that works:

| Option | Cost | How | Notes |
|---|---|---|---|
| Search Console API (`searchanalytics.query`, dimensions `date,page`) | Free, needs OAuth | Paginate with `startRow`; type `web` | Best: per-page per-day rows |
| Looker Studio + Search Console connector | Free | Table with *Date* and *Landing Page*, metric *Url Clicks*, export CSV | Use the URL-impression table, not site-impression |
| Search Console UI export with a regex page filter | Free | Filter *Page → Custom (regex)* matching the test URLs, export *Dates*; repeat for control | Gives one series per group, not per page — see caveat below |
| BigQuery bulk data export | Paid GCP storage | `searchdata_url_impression` table | Only if already set up |

Rules for the data:
- Use only `date` and `page` dimensions. Adding `query` drops anonymized queries and undercounts.
- Drop the most recent ~3 days; Search Console data is still being finalized.
- Normalize URLs (strip tracking params, trailing-slash variants) so one page = one row per day.
- Convert to the `nseo abtest` shape: `date,page,group,clicks`. To analyze another metric, keep
  its own column (e.g. `impressions`) and pass `--metric impressions`; name the metric in the report.
- **UI-export caveat:** `nseo abtest` sums each group per day, so a UI export with one aggregate
  series per group runs, but you can't check per-page outliers or balance. Get per-page data for the verdict.

See `references/gsc-data-and-scripts.md` for the GSC API request body, a stdlib assignment script,
a zero-filling converter, and how to read the `abtest` output.

## 3. Build test and control groups (planned tests)

Randomize — never hand-pick "pages that would benefit". Use **stratified (matched-pair) assignment**:

1. Compute each page's mean daily clicks over the pre-period (at least 4 full weeks, ideally 8+,
   so weekly cycles average out).
2. Sort pages by that number, walk the list in pairs, and randomly send one of each pair to test
   and the other to control (seeded RNG so the split is reproducible). If sub-sections differ
   (e.g. category, country folder), pair within each sub-section.
3. Save the assignment to `seo/experiments/<slug>/assignment.csv` (`page,group,pre_mean_clicks`)
   and commit it with the test plan — only after the user OKs the commit.
4. Check balance: total pre-period clicks per group within a few percent of each other, and
   similar page counts. If not, re-seed once and record that you did.
5. **Placebo check (required):** run `nseo abtest pre_period.csv --change-date <a date in the middle
   of the pre-period>`. The CI must include 0. If it doesn't, the groups don't trend together —
   re-stratify or pick a different template before shipping anything.

Implementation must change **only** test pages: gate the change on the assignment file or a
build-time list, never on randomness at request time (Googlebot must always see the same version).

## 4. Ship and log

1. Show the user the diff that limits the change to test pages; deploy only with their OK.
2. Add an entry to `seo/changes.md` (format owned by `seo-indexing`; newest first):

```markdown
## 2026-11-30 · a1b2c3d · Price in title on /p/* (test group)
- date: 2026-11-30
- commit: a1b2c3d4e5f6...
- type: metadata
- group: test
- experiment: price-in-title
- urls:
  - https://example.com/p/*
- url_count: 412
- what: Added "from $X" to <title> on the 412 test-group product pages listed in seo/experiments/price-in-title/assignment.csv.
- expected: Organic clicks on test pages rise vs control (GSC, page dimension).
- submitted: none
```

3. Optionally speed up recrawl of test pages (sitemap `lastmod`, IndexNow via `seo-indexing`).
   Don't submit anything to a search engine without the user's OK. Never resubmit only test pages
   in a way that changes how control pages are crawled — ping both groups or neither.
4. Effective start = when most test pages were recrawled, not the deploy date. Spot-check with
   Search Console URL Inspection ("Last crawl") on a sample of test pages and use that date as
   `--change-date`; report both dates.

## 5. Duration and stopping rules

No universal minimum exists — it depends on traffic and noise. Use the data you have:

- Run at least **2 full weeks after the effective start** so both groups see every weekday twice
  (practitioner rule of thumb, not a Google rule), and longer for low-traffic templates.
- Estimate the detectable effect *before* launch: the half-width of the placebo-test CI is roughly
  the smallest effect you can detect. If the expected uplift is smaller, the test can't answer the
  question — say so instead of running it.
- Pre-register the maximum duration (e.g. 6 weeks). Don't stop the first day the CI excludes 0;
  repeated peeking inflates false positives. Check weekly, decide at the planned end.
- Stop early only for harm: clear, sustained drop in test vs control plus a plausible mechanism
  (e.g. titles truncated, pages deindexed).

## 6. Analyze

```
python ".../nseo.py" abtest seo/experiments/price-in-title/data.csv --change-date 2026-12-02 --format md
```

Read the estimate and CI together:

| Result | Verdict |
|---|---|
| CI entirely above 0 | **Positive** — recommend rollout to control + rest of template |
| CI entirely below 0 | **Negative** — revert test pages |
| CI includes 0, narrow around 0 | **No meaningful effect** — decide on non-SEO grounds |
| CI includes 0, wide | **Inconclusive** — not enough data; don't claim a win |

Then rule out confounders before you call it:

| Confounder | Check | If present |
|---|---|---|
| Google core/spam update in the window | Google Search Status Dashboard (status.search.google.com) incidents vs your dates | Affects both groups in principle; if the update hit the template's *type* of content unevenly, extend the test or rerun |
| Other deploys touching only one group | `seo/changes.md` and `git log --since` for the template's files | Test is contaminated; restart |
| Seasonality / news spikes | Year-over-year plot; per-page outliers in the CSV | Remove outlier pages from **both** analyses (re-run without them, report both) |
| Indexing differences | `nseo crawl` or URL Inspection on a sample — same indexability in both groups? | Fix and restart |
| Internal linking shift | Did nav/related-links change which group gets links? | Restart |
| SERP feature change (new AI Overview, ads) | Manually check representative queries | Note as limitation |

## 7. Deploy → traffic attribution (no split test)

When everything changed at once, you can only build circumstantial evidence:

1. Parse `seo/changes.md` entries in the window (keys: `date`, `type`, `urls`, `group`). Map each
   entry's URLs/globs to affected pages.
2. For each entry, build a **synthetic control**: pages on other templates or sections not listed
   in any entry within ±2 weeks, matched by pre-period clicks. Run `nseo abtest` with the changed
   pages as `test` and those as `control`. This is weaker than randomization — label it
   "quasi-experimental".
3. Overlay: Google Search Status Dashboard incidents, deploy dates, Search Console annotations
   (if used), seasonal events. If a Google update and a deploy fall within days of each other,
   you cannot separate them — say so.
4. Analytics (GA4 etc.) organic sessions can move for non-SEO reasons (consent mode changes,
   tagging bugs); prefer Search Console clicks as the source of truth for organic search.

## Severity

- **blocker** — the test design would show different content to Googlebot than users (cloaking),
  or the change ships `noindex`/canonical/redirect changes to test pages without review.
- **high** — no control group, hand-picked groups, failed placebo test, or a deploy contaminated one group.
- **medium** — duration shorter than two weekly cycles, change date not adjusted for recrawl, peeking.
- **low** — missing `seo/changes.md` entry, assignment not saved.

## Output

A report containing:
1. Hypothesis, template, metric, and mode (planned / retroactive / attribution).
2. Group sizes, pre-period balance, and placebo-test result (estimate + CI).
3. Effective change date and how it was determined (deploy date vs recrawl evidence).
4. The `nseo abtest` table (estimate, 95% CI, verdict from the table in Step 6).
5. Confounder checklist with evidence for each line (dashboard dates, commits, outlier pages).
6. Recommendation: roll out / revert / extend / not testable — and the `seo/changes.md` entry to add.
