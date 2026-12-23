---
name: seo-discover
description: Audits and improves visibility in Google Discover, Google News, and Top Stories — large preview images (max-image-preview:large, images at least 1200px wide), Discover content policies and clickbait/sensationalism risks, News and Top Stories eligibility (automatic consideration, no application), Preferred Sources, Publisher Center's current role, news sitemaps (articles from the last two days, up to 1,000 news entries), Article/NewsArticle structured data, dates, bylines and author pages, and the fact that AMP is not required. Use when the user mentions "Google Discover", "Discover traffic dropped", "Google News", "Top Stories", "get into Google News", "news sitemap", "NewsArticle", "Publisher Center", "preferred sources", "max-image-preview", "bylines", or "article dates".
---

# seo-discover — Google Discover, Google News, Top Stories

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

Hand off: E-E-A-T and content quality → `seo-content`; social share images → `seo-preview`;
page speed → `seo-performance`; general sitemaps/robots → `seo-indexing`; schema validation → `seo-schema`.

## Current facts (verify before quoting — these change)

| Topic | Current state (Nov 2026) | Confirm in |
|---|---|---|
| Discover images | Large images ≥ 1200 px wide, > 300,000 total pixels, 16:9 works best; enable with `max-image-preview:large` (or AMP); avoid logos and text-heavy images | Search Central "Get on Discover" |
| Discover "Follow" (RSS-based) | **Removed** — Google dropped the guidance on 19 Nov 2025; feeds are no longer needed for Discover follow | Search Central documentation updates (re-checked 2026-12-23) |
| Discover reach | Discover performance report includes Chrome traffic; covers last 16 months | "Get on Discover" |
| Google News inclusion | Automatic; no application. Publisher Center no longer accepts new publications (since Apr 2024) and Google News uses automatically generated publication pages (since 2025) | Publisher Center Help announcements |
| Top Stories | Any page that meets Google News content policies can appear; **AMP not required** (since 2021) | Search Central "Google News" / page experience docs |
| Preferred Sources | Users star sources for Top Stories (all languages where Search is available); sites can add Google's "add as preferred source" button; also badges in AI Mode/AI Overviews. Since 1 Dec 2026 Google groups preferred sources and follows under **favorites**; buttons using the older `google-add-preferred-source-btn` attribute keep working | Search Central documentation updates, 30 Jan to 4 Dec 2026 (re-checked 2026-12-23); read the current favorites doc before adding a button |
| News sitemap | Only articles created in the last 2 days; up to 1,000 `news:news` entries per sitemap | Search Central "News sitemap" |
| Article markup | No required properties; recommended `headline`, `image`, `datePublished`, `dateModified`, `author` (name, url) | Search Central "Article structured data" |
| `Googlebot-News` | Controls crawling for Google News; Google corrected its docs in Apr 2025 — it does not govern the News tab in Search | Google crawlers list |

Don't recommend: applying to Google News, AMP "for Top Stories", RSS feeds "for Discover Follow",
the standout tag, `news_keywords`, or Google sitemap ping (retired).

## 1. Detect

1. `nseo detect .`, `nseo routes .` — find article templates, author pages, section pages, feed and sitemap routes.
2. Ask: is this a news publisher (timely reporting, named authors, dates), an evergreen publisher,
   or a brand/ecommerce site? Discover works for all three; Google News/Top Stories mainly for news.
3. Ask for Search Console exports: *Performance → Discover* and *Performance → Google News* (if
   present), *Manual actions* (Discover policy actions appear there). `nseo gsc <export.csv>`
   summarises a Pages export and, with `--compare <previous.csv>`, the articles that lost clicks.

## 2. Audit

For 10 recent articles (`nseo page URL` each), plus the robots meta of the home page:

**Discover readiness**
- `robots` meta / `X-Robots-Tag` includes `max-image-preview:large` (and no `max-image-preview:none`/`standard`
  overriding it, no site-wide `nosnippet`). Missing = Discover shows small thumbnails → far lower CTR.
- Lead image: ≥ 1200 px wide, > 300k pixels, landscape; referenced in `og:image` **and** Article
  `image`; not the site logo; crawlable (`nseo robots URL --test /path/to/image.jpg`).
  Use `nseo preview URL` to get actual `og:image` dimensions.
- Headline: describes the content accurately; flag withholding (curiosity gap), exaggeration,
  outrage bait, misleading images — Discover policies treat these as clickbait/sensationalism.
- Content type: Discover may filter job applications, petitions, forms, code repos, context-free satire.
- Page experience: no intrusive interstitials, no ad overload above the fold, decent CWV (hand to `seo-performance`).

**News / Top Stories**
- Clear **dates**: visible publish date (and updated date if meaningfully updated) matching
  `datePublished`/`dateModified` in JSON-LD and `article:published_time` if used; timezone included.
  Flag fake freshness (bumping dates without real changes).
- **Bylines**: visible author name linking to an author page with bio, expertise, contact/social;
  `author` in JSON-LD as Person (or Organization) with `name` and `url`; one `author` entry per author.
- Transparency: about page, editorial/corrections policy, contact info, ownership — Google News
  content policies expect clear sourcing and accountability.
- Section/topic hub pages crawlable and linking recent articles.
- **News sitemap**: present if publishing frequently; only last-2-days articles; `news:publication`
  `news:name` exactly matches the publication's name as shown in Google News; `news:language` ISO 639;
  `news:publication_date` = original publish time (W3C); `news:title` = article title.
  Fetch with `nseo sitemap https://example.com/news-sitemap.xml --check 20`.
- `robots.txt`: `Googlebot-News` not accidentally disallowed (`nseo robots URL --test /news/`) if Google News matters.
- Paywalls: use `isAccessibleForFree` + `hasPart` `cssSelector` paywall markup so it's not seen as cloaking.

**Performance data**
- Discover traffic is volatile by nature; compare 28-day windows and look at per-article
  distributions, not daily totals. Overlay Discover/core update dates from the Google Search Status
  Dashboard and `seo/changes.md` deploys (method in `seo-experiments` Step 7).

## 3. Fix

Snippets in `references/news-and-article-markup.md`.

1. Add `max-image-preview:large` site-wide (meta robots in the root layout or `X-Robots-Tag` header):
   `<meta name="robots" content="max-image-preview:large">` — merge with existing directives, don't
   replace a `noindex` that should stay. Show the diff.
2. Ensure every article has a ≥ 1200 px wide, non-logo lead image wired to `og:image` and Article `image`
   (multiple aspect ratios 16:9, 4:3, 1:1 recommended for Article).
3. Article/NewsArticle JSON-LD from the CMS fields; dates with timezone; author objects with URLs.
4. Author pages (Person JSON-LD, bio, `sameAs`), linked from bylines.
5. News sitemap generated dynamically (last 48 hours only), listed in robots.txt and submitted in
   Search Console by the user (via `seo-indexing`).
6. Optional: add Google's Preferred Sources button (the doc gives a script + element snippet) — it's
   not required to be chosen as a preferred source.
7. Headline guidance for editors: a short style note on clickbait patterns to avoid, from the
   flagged examples.

## 4. Verify

- `nseo page URL` on 5 articles: robots includes `max-image-preview:large`; JSON-LD has
  `headline`, `image`, `datePublished` (with TZ), `author.name`/`author.url`.
- `nseo preview URL`: `og:image` ≥ 1200 px wide.
- `nseo sitemap NEWS_SITEMAP --check 20`: only last-2-days URLs, ≤ 1,000 entries, all 200 + indexable.
- Rich Results Test (Article) on one URL per template.
- Over 2–4 weeks: Discover performance report impressions and CTR per article (user exports).

## Severity

- **blocker** — Discover manual action; `max-image-preview:none` or `nosnippet` site-wide (removes large
  previews); article pages `noindex`/blocked; `Googlebot-News` blocked when News traffic matters.
- **high** — `max-image-preview:large` missing; lead images < 1200 px or logos; no visible dates or
  dates contradicting markup; anonymous bylines on news content; clickbait headline patterns.
- **medium** — no news sitemap on a frequent publisher; news sitemap with old URLs or wrong `news:name`;
  no author pages; missing `dateModified` on updated stories.
- **low** — missing extra image ratios; no Preferred Sources button; deprecated tags (`news_keywords`, standout) still present.

## Output

1. Site type and which surfaces apply (Discover / News / Top Stories).
2. Discover readiness table per sampled article (robots directive, image size, og:image, headline risk).
3. News signals table (dates, bylines, author pages, transparency pages, paywall markup).
4. News sitemap validation results.
5. Discover/News performance summary with update/deploy overlays (if exports provided).
6. Diffs applied/proposed and editorial guidance; items the user must do in Search Console.
