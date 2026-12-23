---
name: noble-seo
description: Entry point for the noble-seo suite. Works out what the user wants (a repo, a live URL, or both), routes to the right noble-seo skill, and in full-audit mode runs the relevant skills in parallel and merges them into one deduplicated, severity-ranked report with a 30/60/90-day plan. Use for broad or unspecific SEO requests - "improve my SEO", "do an SEO audit", "full SEO review", "why am I not ranking", "why is my traffic dropping", "where do I start with SEO", "check my site for SEO problems", "/noble-seo" - and whenever it is unclear which specific SEO skill applies.
---

# noble-seo

Router and orchestrator. Pick the target, pick the skills, run them, merge the results.
Specific requests ("fix my hreflang", "add Product schema") go straight to the owning skill.

## Running the helper

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

`nseo` needs only Python 3.10+ (standard library; no `pip install`). Output is JSON on stdout;
add `--format md` for a markdown table. Findings carry `severity` (`blocker | high | medium |
low | info`), `code`, `message`, `evidence`. Run `nseo --help` or `nseo <command> --help` for
options.

Two options work on every command: `--out <file>` also saves the JSON (folders are created), and
`--fail-on <severity>` exits with code 2 when any finding is that severe or worse - use it for
CI or pre-deploy gates, e.g. `nseo page <url> --fail-on blocker`.

## Safety rules (apply to every skill)

- Never commit, push, open PRs or issues, submit URLs to search engines (IndexNow, Search
  Console, Bing), upload to app stores, or change live settings without the user's explicit OK.
- Show a diff before any change touching robots.txt, `noindex`, canonicals, or redirects.
- Read-only by default on live sites; crawl politely (default cap 200 pages) and only hosts
  the user named.
- Every finding cites evidence (file:line, URL + header/tag value, command output). No
  invented numbers; time-sensitive facts are checked in official docs or marked "confirm in
  <doc>".
- Paid APIs are optional; use them only if the user already has keys, and ask before calls
  that cost money.

## The skills

| Skill | Use when |
|---|---|
| `seo-audit` | Live-site technical audit: crawl, status codes, redirects, canonicals, duplicates, broken links, orphans, hreflang reciprocity, rendering, HTTPS; 0–100 score; drift between runs |
| `seo-code` | Fixing SEO in the repository: framework detection, routes and metadata in source, framework-native fixes verified in build output |
| `seo-indexing` | What should be indexed: robots/noindex strategy, signed-in app routes, sitemaps, IndexNow, Search Console resubmits, deploy change log |
| `seo-content` | Intent/SXO, E-E-A-T, briefs, refresh/consolidate/prune, cannibalization, internal links, titles/descriptions, keyword research |
| `seo-schema` | Structured data: detect, validate, generate JSON-LD; rich-result eligibility and Google's current support status |
| `seo-geo` | AI search (AI Overviews, AI Mode, ChatGPT, Perplexity, Gemini, Claude, Copilot): AI crawler policy, llms.txt, citability, entities, citation tracking |
| `seo-international` | hreflang, locale URL structure, geo-redirects, translated metadata, Baidu/Yandex/Naver/Seznam/Bing |
| `seo-performance` | Core Web Vitals (LCP, INP, CLS), consent banners, CDN/cache headers, compression, edge redirects |
| `seo-security` | Hacked-site spam, cloaking, negative SEO, manual actions and reconsideration |
| `seo-commerce` | Merchant Center feeds, free listings, Product/Offer, faceted navigation, out-of-stock |
| `seo-places` | Google Business Profile, Apple Business (formerly Apple Business Connect), Bing Places, NAP, LocalBusiness |
| `seo-media` | Video (VideoObject, key moments, YouTube), podcasts, image search |
| `seo-discover` | Google Discover, Google News, Top Stories, news sitemaps |
| `seo-preview` | Social/link previews (OG, X/Twitter, LinkedIn, Slack, iMessage, WhatsApp, Discord), OG images |
| `seo-apps` | App and package store listings (App Store, Google Play, Microsoft Store, Chrome Web Store, VS Code, npm, PyPI, crates.io, GitHub, winget, Homebrew) |
| `seo-deeplinks` | Universal Links, App Links, Smart App Banner, app↔web parity |
| `seo-experiments` | SEO split tests, diff-in-diff, deploy→traffic attribution |
| `seo-tickets` | Turn findings into GitHub / Linear / Jira issues (draft → confirm → create) |

## Step 1: decide the target

1. Look at the working directory. If it contains a project, run `nseo detect .` — it reports
   surfaces (website framework, mobile app, desktop app, extension, package), build scripts
   and a likely production URL.
2. Look at the request for a URL.
3. Decide:
   - **Repo only** → source-side skills (`seo-code`, `seo-indexing`, plus `seo-apps` /
     `seo-deeplinks` if `detect` found apps or packages). Offer the live audit if `detect`
     found a production URL.
   - **URL only** → live skills (`seo-audit` first).
   - **Both** (repo + its production URL) → run both sides and link live findings to source
     causes.
   - Ask only when genuinely ambiguous (e.g. the repo's URL differs from the URL given, or
     several sites live in a monorepo). One short question, with the options you found.
4. Single, specific request → hand off to the owning skill and stop here.

## Step 2: triage (quick mode, default for "why am I not ranking" / "traffic dropped")

Run the fast checks first, because one blocker explains more than fifty low findings:

1. `nseo headers <url>`, `nseo robots <origin>`, `nseo page <url> --ua googlebot`,
   `nseo sitemap <origin>/sitemap.xml --check 20`.
2. Look for blockers: noindex/X-Robots-Tag on key pages, robots.txt disallow, 5xx, wrong
   canonical, redirect loops, spam injections (`nseo spam-scan <url>` if anything looks odd).
3. Ask whether they have Search Console (Page indexing, Manual actions, Security issues,
   Performance with date comparison) — traffic-drop questions need it. Check dates against
   known Google updates (Search Status Dashboard: status.search.google.com) and the user's
   deploy history (`seo-indexing` change log, `seo-experiments` attribution). With a Performance
   export, `nseo gsc <export.csv> --compare <previous.csv>` lists the pages or queries that lost
   the most clicks.
4. Report the likely cause(s) with evidence, then offer the full audit.

## Step 3: full-audit mode

When the user asks for a full/complete audit:

1. **Plan** — list the skills that apply to this target (skip ones with nothing to check, e.g.
   `seo-international` on a single-language site, `seo-commerce` without products,
   `seo-apps` without apps). Tell the user the plan in a few lines.
2. **Collect shared data once** — run
   `nseo crawl <url> --max 200 --out seo/audits/<YYYY-MM-DD>/crawl.json` so every skill
   reuses it instead of re-crawling.
3. **Run in parallel** — launch one subagent per independent area with the Agent tool,
   in a single message so they run concurrently. Typical split:
   - A: `seo-audit` (technical + score)
   - B: `seo-content` + `seo-schema`
   - C: `seo-geo` + `seo-preview`
   - D: `seo-performance` + `seo-security`
   - E: `seo-code` + `seo-indexing` (if a repo is present)
   - F: market-specific (`seo-international`, `seo-commerce`, `seo-places`, `seo-media`,
     `seo-discover`, `seo-apps`, `seo-deeplinks`) as applicable
   Each subagent prompt names: the target URL/repo, the skill(s) to follow, the shared crawl
   file path, the read-only rule (no edits, no submissions), and the return format below.
   Run sequentially instead if subagents aren't available.
4. **Return format for each subagent** — a list of findings, each with `skill`, `severity`,
   `code`, `title`, `affected` (count + URLs/files), `evidence`, `fix`, `effort` (S/M/L),
   plus any score the skill produces.
5. **Merge**
   - Deduplicate: same root cause reported by several skills (e.g. canonical errors from
     `seo-audit` and `seo-code`) becomes one finding listing all evidence; keep the highest
     severity.
   - Link live symptoms to source causes when a repo is present (`file:line`).
   - Rank: blockers first, then by severity, then impact × effort (P1–P4, as defined in
     `seo-audit/references/scoring-rubric.md`).
6. **Write the report** to `seo/report-<YYYY-MM-DD>.md` (create `seo/`; ask first if
   writing into the user's repo would be unwelcome). Show the executive summary in chat.
7. **Offer next steps** — fix in code (`seo-code`), file tickets (`seo-tickets`), or set up
   a test (`seo-experiments`). Do nothing further without OK.

## Output

`seo/report-<YYYY-MM-DD>.md` containing:

1. **Executive summary** — target, date, scope, overall technical score (from `seo-audit`),
   the 3–5 issues that matter most, and what was not checked (and why).
2. **Blockers** — each with evidence and the exact fix.
3. **Findings by severity** (high → low), deduplicated, each with skill(s), affected count,
   evidence, fix, effort, priority.
4. **30/60/90-day plan**
   - *Days 1–30*: blockers and P1 items; quick wins (titles, broken links, redirects,
     robots/noindex fixes, Search Console/Bing verification, baseline citation check).
   - *Days 31–60*: P2 items — template-level fixes, schema rollout, internal linking,
     consolidations and refreshes, performance work.
   - *Days 61–90*: P3 items and growth — new content from briefs, international/market work,
     digital PR for entity/brand presence, experiments; re-run `seo-audit` and `nseo diff`
     to measure drift.
   Each item: owner (dev / content / marketing), effort, and how success is checked.
5. **Appendix** — per-skill raw reports, saved JSON paths, and commands to reproduce.
