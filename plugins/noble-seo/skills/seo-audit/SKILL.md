---
name: seo-audit
description: Runs a technical SEO audit of a live website by crawling it - HTTP status codes, redirect chains and loops, canonical conflicts, indexability (noindex, X-Robots-Tag, robots.txt blocks), duplicate titles and meta descriptions, broken internal links, orphan pages versus the XML sitemap, hreflang reciprocity, raw-versus-rendered HTML for JavaScript sites, mobile viewport, HTTPS and security headers. Produces a 0-100 score from a documented rubric, a list of findings ranked by impact and effort, and a saved crawl that can be re-run later and diffed to catch regressions. Use when the user gives a URL and asks for a "technical SEO audit", "site audit", "crawl my site", "check for broken links", "redirect chains", "canonical issues", "why are my pages not indexed", "SEO health score", or "what changed since the last audit".
---

# seo-audit

Crawl a live site, turn what the crawler sees into evidence-backed findings, score it with the
rubric in [references/scoring-rubric.md](references/scoring-rubric.md), and rank the fixes.
This skill audits what is deployed. To fix the cause in source code hand off to `seo-code`;
for indexing policy (what *should* be noindexed, sitemaps strategy, IndexNow) use `seo-indexing`.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Read-only. Never submit URLs to search engines, change server settings, or edit robots.txt.
  If the user wants fixes applied, show a diff first; anything touching robots, noindex,
  canonicals or redirects needs explicit OK.
- Every finding cites evidence: the URL, the header or tag value, and the `nseo` command that
  produced it. No evidence, no finding.
- Be polite to the server. Default crawl cap is 200 pages (`--max 200`); raise it only when the
  user asks, and never crawl a host the user did not name.
- Crawl results are a sample. Say how many URLs were crawled and that pages not linked from
  the start URL or the sitemap were not seen.
- Severity follows the shared scale: **blocker** (removes pages from search or exposes the site
  to a manual action), **high**, **medium**, **low**. See the per-check defaults in
  [references/checks.md](references/checks.md).

## Workflow

### 1. Set up the run

1. Confirm the canonical start URL (scheme + host). If the user gave a bare domain, run
   `nseo headers https://<domain>/` and follow its redirect chain to find the preferred host.
2. Create `seo/audits/<YYYY-MM-DD>/` in the working directory (ask first if the directory is a
   repo the user may not want files in). All raw outputs go here so the run can be diffed later.

### 2. Collect

Run these and save each JSON output with `--out <file>` (add `--format md` only for display):

| Step | Command | Save as |
|---|---|---|
| Robots | `nseo robots <origin>` | `robots.json` |
| Sitemap | `nseo sitemap <origin>/sitemap.xml --check 50` (use the `Sitemap:` lines from robots.txt if they differ) | `sitemap.json` |
| Headers | `nseo headers <start-url>` plus `http://` and `www`/non-`www` variants | `headers.json` |
| Crawl | `nseo crawl <start-url> --max 200` | `crawl.json` |
| Templates | `nseo page <url>` for one URL of each template (home, category, article, product, search, paginated) | `page-<slug>.json` |
| As Googlebot | `nseo page <url> --ua googlebot` for the same template URLs | `page-<slug>-gbot.json` |

If the crawl hits the cap, say so in the report, and sample deeper sections by starting extra
crawls from section hubs rather than raising the cap blindly.

### 3. Check JavaScript rendering

Raw HTML is what `nseo` sees. Google renders JavaScript, but rendering can be delayed or fail,
and many non-Google crawlers (including most AI crawlers) are believed not to execute JS, so
content and links that exist only after rendering are a risk.

1. If a headless browser is available (Chrome DevTools / Playwright MCP, or
   `chrome --headless --dump-dom <url>`), capture the rendered DOM for each template URL.
2. Compare raw (`nseo page`) vs rendered for: `<title>`, meta description, canonical, robots
   meta, H1, main text length, internal link count, JSON-LD blocks.
3. Flag: canonical or robots meta that differ between raw and rendered (high); a raw-HTML
   `noindex` that JS later removes (blocker: Google may not render a page whose raw HTML says
   noindex — see Google's "JavaScript SEO basics"); body content or internal links present only
   after rendering (medium; high if it is the main content); soft-404 shells returning 200.
4. No headless browser available: say the rendering check was skipped, and list templates whose
   raw HTML has an empty app root or very little text as "needs a rendered check".

### 4. Analyse

Work through [references/checks.md](references/checks.md). The main groups:

- **Status codes** — 4xx/5xx on internal links, 5xx on robots.txt (Google may treat the site as
  disallowed), soft 404s, 200 responses on obviously missing URLs (`nseo headers` and `nseo crawl` probe a
  made-up path and report `soft-404`).
- **Redirects** — chains (2+ hops), loops, 302/307 used for permanent moves, redirects to
  non-200, internal links pointing at redirects, `http`→`https` and host normalisation.
- **Canonicals** — missing, relative, pointing to non-200/redirect/noindexed URLs, canonical
  chains, conflicts between HTML `<link>` and `Link:` header, canonical in rendered DOM only,
  paginated pages all canonicalised to page 1.
- **Indexability** — `noindex` (meta and `X-Robots-Tag`) on pages in the sitemap or with
  inbound links; robots.txt blocking pages that carry `noindex` (Google can't see the noindex);
  robots.txt blocking CSS/JS needed to render.
- **Duplicates** — duplicate titles and descriptions from `crawl` output; near-duplicate URLs
  from parameters, trailing slashes, case, `index.html`.
- **Links** — broken internal links, orphan candidates (in sitemap, not linked; only
  conclusive if the crawl finished under the cap), pages with very few inlinks, nofollow on
  internal links.
- **Sitemap** — non-200, redirected, noindexed or non-canonical URLs listed; sitemap not in
  robots.txt; stale `lastmod` (all identical, or in the future).
- **hreflang** — missing return links, self-reference missing, invalid codes, hreflang to
  non-canonical URLs. For strategy hand off to `seo-international`.
- **Mobile** — missing/invalid `<meta name="viewport">`, content or links missing from the
  mobile-served HTML (Google indexes the mobile version).
- **HTTPS & headers** — mixed content, HSTS, invalid certificates, security headers. HTTPS is a
  Google ranking signal; other security headers are hygiene and trust, not ranking factors —
  say so in the report.
- **On-page basics** — missing/empty title or H1, multiple conflicting robots metas, images
  without `alt` on content images (from `nseo page`).

Performance (Core Web Vitals) belongs to `seo-performance`; structured data validation to
`seo-schema`; hacked-content signs to `seo-security`. If you see symptoms, note them as a
cross-reference rather than auditing them here.

### 5. Score and prioritise

1. Compute the score with `nseo score crawl.json robots.json sitemap.json headers.json --out score.json`
   (from the audit folder). It applies [references/scoring-rubric.md](references/scoring-rubric.md)
   exactly, so the same data always gives the same number. Findings you add by hand (rendering
   checks, `nseo page` template checks) are not in it: apply their penalties with the rubric and
   show the adjustment. Show the per-category
   arithmetic, not just the total. Mark categories that don't apply (e.g. hreflang on a
   single-language site) as N/A — their weight is redistributed as the rubric describes.
2. Group findings by **issue type**, not by URL ("37 pages have duplicate titles", with the
   URL list in an appendix).
3. Rank by impact × effort using the matrix in the rubric (P1 = high impact, low effort).
   Blockers are always P1 regardless of effort.

### 6. Re-runs and drift

When a previous run exists in `seo/audits/`:

1. Run `nseo diff seo/audits/<old>/crawl.json seo/audits/<new>/crawl.json`.
2. Report new/removed pages, status, indexability and title changes, and new findings first —
   regressions are the headline. Mark findings that were fixed since last time.
3. Compare scores per category and explain every change of 5+ points with the findings that
   caused it. Only compare runs with the same start URL and crawl cap; otherwise say the
   scores are not comparable.

## Output

Save `seo/audits/<YYYY-MM-DD>/report.md` (and show a summary in chat) containing:

1. **Scope** — start URL, date, pages crawled vs cap, user agents used, whether JS rendering
   was checked, what was out of scope.
2. **Score** — total 0–100 and the per-category table with weights and deductions.
3. **Top issues** — P1/P2 findings: severity, issue, affected count, evidence (URL + value +
   command), why it matters, the fix, and who/what fixes it (`seo-code`, server config, CMS).
4. **Full findings** grouped by category, with URL lists in an appendix.
5. **Drift** (re-runs only) — `nseo diff` summary and score deltas.
6. **Raw data** — paths of the saved JSON files so the run can be reproduced and compared.
