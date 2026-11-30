---
name: seo-performance
description: Diagnoses and fixes Core Web Vitals and delivery problems that affect search — LCP, INP and CLS (FID is retired), field data (CrUX, PageSpeed Insights) versus lab data (Lighthouse), cookie/consent banners that hurt CLS/LCP or hide content from crawlers, consent mode effects on analytics numbers, third-party scripts, image and font optimization, cache-control/CDN headers, compression, and redirects at the edge (Vercel, Netlify, Cloudflare), with framework-specific fixes. Use when the user mentions "Core Web Vitals", "CWV", "LCP", "INP", "CLS", "page speed", "PageSpeed Insights", "Lighthouse score", "CrUX", "slow site", "cookie banner layout shift", "consent mode", "third-party scripts", "caching headers", "CDN", "compression", "brotli", or "redirect chains at the edge".
---

# seo-performance — Core Web Vitals and delivery

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

**Keep it in proportion.** Core Web Vitals are part of Google's page experience signals; good
scores don't outrank more relevant content. Fix CWV because users bounce and because "poor" pages
lose ties — not as a ranking silver bullet. Don't chase a Lighthouse 100.

## Thresholds (75th percentile of real page loads, mobile and desktop separately)

| Metric | Good | Needs improvement | Poor | Measures |
|---|---|---|---|---|
| LCP | ≤ 2.5 s | 2.5–4.0 s | > 4.0 s | Loading of the largest content element |
| INP | ≤ 200 ms | 200–500 ms | > 500 ms | Responsiveness to all interactions (replaced FID in March 2024) |
| CLS | ≤ 0.1 | 0.1–0.25 | > 0.25 | Unexpected layout shifts |

Confirm on web.dev "Web Vitals". Never report FID or "TTI" as a Core Web Vital.

## 1. Detect

1. `nseo detect .` — framework, hosting (Vercel/Netlify/Cloudflare/other), build scripts.
2. Group URLs by template (`nseo routes .`): home, category/list, detail, article, landing. CWV
   problems are almost always per-template.
3. Inventory third parties from the HTML: tag manager, analytics, consent platform (CMP), chat,
   A/B testing, ads, video embeds, fonts.

## 2. Audit — field data first

| Source | Cost | What you get | Use for |
|---|---|---|---|
| Search Console → *Core Web Vitals* report | Free | URL groups failing per metric, mobile/desktop, 28-day field data | Which templates fail |
| PageSpeed Insights (pagespeed.web.dev or API) | Free; API key recommended for repeated calls | CrUX field data for URL and origin + a Lighthouse lab run | Per-URL diagnosis |
| CrUX API / CrUX History API | Free with a Google Cloud API key | p75 per metric, form factor, weekly history | Trends, before/after |
| CrUX BigQuery dataset | Free tier / paid | Monthly origin-level data | Competitor comparison |
| RUM via `web-vitals` JS library (attribution build) | Free | Every user's LCP element, INP interaction target, CLS sources | Root cause on real devices |
| Lighthouse / Chrome DevTools Performance panel | Free | Lab trace on your machine | Reproduce and test fixes |

PSI API (no key works for occasional use; add `&key=` for more — confirm quotas in the PSI API docs):

```
curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=https%3A%2F%2Fexample.com%2F&strategy=mobile&category=performance" -o psi.json
```

Read `loadingExperience.metrics` (URL field data), `originLoadingExperience` (origin), and
`lighthouseResult.audits` (`largest-contentful-paint-element`, `layout-shifts`,
`render-blocking-insight`/`render-blocking-resources`, `third-party-summary`, `bootup-time`) — audit IDs
vary by Lighthouse version; list what's present.

Rules:
- Field data decides pass/fail. Lab data explains *why*. If no field data exists (low traffic),
  say so and use lab data plus RUM.
- Lighthouse can't measure INP in a default navigation run — use Total Blocking Time as a lab proxy
  and confirm with RUM or a DevTools/Lighthouse timespan recording of real interactions.
- Test mobile with throttling; most failing CWV is mobile.

Headers for every template's HTML and main assets:

```
python ".../nseo.py" headers https://example.com/
python ".../nseo.py" headers https://example.com/_next/static/chunks/main.js
```

Check: redirect chain length (aim for one hop max), `content-encoding` (br/gzip/zstd) on HTML/JS/CSS,
`cache-control` on hashed static assets (long + `immutable`) vs HTML (short/revalidate), CDN cache
status headers (`x-vercel-cache`, `cf-cache-status`, `x-nf-request-id`/`cache-status`), TTFB.
Details and correct values: `references/delivery-and-edge.md`.

## 3. Diagnose by metric

Use `references/cwv-fixes.md` for the full cause → fix table. The usual suspects:

**LCP** — split into TTFB, resource load delay, resource load time, render delay:
- Slow TTFB (uncached SSR, no CDN for HTML, redirect chains).
- LCP image discovered late (CSS background, JS-inserted, lazy-loaded, client-rendered carousel).
- LCP image too heavy (no responsive sizes, no modern format).
- Render-blocking CSS/JS, web fonts hiding text, client-side rendering of the main content.
- **Consent banner as LCP element** — a big text banner can *become* the LCP; or a blocking CMP
  script delays all rendering.

**INP**:
- Long tasks from hydration, tag manager tags, chat widgets, A/B test scripts.
- Heavy event handlers (sync filtering of large lists, layout thrash), huge DOM.
- Consent banner "Accept" click triggering dozens of tags synchronously.

**CLS**:
- Images/iframes/ads without reserved space; late-injected banners pushing content down
  (**cookie banners inserted at top of flow** are a classic); web font swaps with metric
  mismatch; content inserted above existing content after fetch.

## 4. Cookie / consent banners — SEO-specific checks

| Check | How | Problem if |
|---|---|---|
| Banner layout | Load page in DevTools with CLS overlay / Performance panel | Banner pushes content (in-flow) instead of overlaying (`position: fixed` at bottom) |
| Banner as LCP | PSI `largest-contentful-paint-element` | LCP element is banner text — reserve, shrink, or render banner after main content paints |
| Script blocking | Waterfall | CMP loaded synchronously in `<head>` before CSS; load it async but early, self-host if CMP allows |
| Crawler view | `nseo page URL --ua googlebot` and URL Inspection screenshot | Main content not in HTML until consent, or a full-page wall with no content behind it in the DOM |
| Interstitials | Visual check on mobile | Non-legally-required interstitials covering content (Google's intrusive interstitials guidance excludes interstitials required by law, like cookie consent — but content must still be in the page) |
| Geo behavior | Test from/as EU vs non-EU if CMP geo-targets | Different HTML for Googlebot (US IPs) vs users is fine *if* content is the same |

**Consent mode and analytics:** Google consent mode v2 (`ad_storage`, `analytics_storage`,
`ad_user_data`, `ad_personalization`) changes what GA4/Ads *record*, not what Google Search ranks.
A drop in GA4 organic sessions after a CMP/consent mode change is usually a measurement change —
check Search Console clicks before calling it an SEO loss. Basic mode = no Google tags before
consent; advanced mode = cookieless pings and modeled data (GA4 behavioral modeling has volume
thresholds — confirm in GA4 Help).

## 5. Fix

Implement per framework (see `references/cwv-fixes.md` → framework table). Typical high-impact set:

1. LCP image: real `<img>` in server HTML, `fetchpriority="high"`, not lazy, responsive `srcset`,
   AVIF/WebP, preconnect to its origin if cross-origin; framework image component with its priority/preload flag.
2. HTML caching at the CDN (static/ISR/`s-maxage` + `stale-while-revalidate`) to cut TTFB.
3. Fonts: self-host, subset, `preload` the 1–2 critical files, `font-display: swap` (or `optional`),
   fallback metric overrides (`size-adjust`, `ascent-override`) or framework font tooling.
4. Reserve space: `width`/`height` or `aspect-ratio` on media, ad slots, embeds; fixed-position banners.
5. Third parties: load after interaction or idle (`defer`, facades for chat/video embeds), remove
   unused tags, move to server-side tagging where it makes sense.
6. INP: break up long tasks (yield to the main thread — `scheduler.yield()` where supported, else
   `setTimeout`), debounce input handlers, virtualize long lists, reduce hydration cost (server
   components, islands, partial hydration).
7. Edge: single-hop redirects, compression on, immutable caching for hashed assets — configs in
   `references/delivery-and-edge.md`.

Show diffs for redirect and header changes; they can break canonicalization or caching site-wide.
Don't change CDN/hosting dashboard settings yourself — give the user exact steps.

## 6. Verify

- Lab: rerun PSI/Lighthouse (3+ runs, compare medians) for each template; DevTools trace confirms
  the LCP element and no layout shifts from the banner.
- `nseo headers` confirms compression, cache headers, one-hop redirects.
- Field: CrUX/Search Console reflect a 28-day rolling window — expect the change to show gradually
  over ~4 weeks. Search Console *Core Web Vitals → Validate fix* after deploy (user clicks it).
- Log the deploy in `seo/changes.md` (type `performance`) so `seo-experiments` can attribute changes.

## Severity

- **blocker** — consent wall or rendering failure leaves Googlebot with no main content; redirect
  loops; HTML served without content until JS for crawlers that fail to render.
- **high** — template-wide "Poor" field CWV on mobile; LCP image lazy-loaded or CSS background;
  multi-hop redirect chains on internal links; no compression on HTML/JS.
- **medium** — "Needs improvement" field data; third-party tags dominating main thread; banner CLS;
  hashed assets without long cache; fonts causing FOIT/CLS.
- **low** — lab-only regressions with good field data; minor unused CSS/JS.

## Output

1. Field status per template (LCP/INP/CLS p75, mobile/desktop, source + date range).
2. Root cause per failing metric with lab evidence (LCP element, long tasks, shift sources).
3. Consent banner findings (layout, LCP, crawler view, consent mode notes).
4. Header/redirect/compression findings from `nseo headers`.
5. Prioritized fix list with expected impact and diffs; dashboard steps for the user.
6. Verification plan and the `seo/changes.md` entry.
