---
name: seo-preview
description: Audits and fixes link previews (unfurls) when URLs are shared on X/Twitter, LinkedIn, Facebook, Slack, Discord, WhatsApp, iMessage and Telegram — required Open Graph and Twitter Card tags per platform, image sizes, aspect ratios and byte limits, server-rendered tags for crawlers that don't run JavaScript, and each platform's cache and how to force a refresh (Sharing Debugger, Post Inspector, Embed Debugger, @WebpageBot); generates per-page OG images (Next.js opengraph-image.tsx with ImageResponse, Satori in other frameworks, or static templates). Use when the user mentions "link preview", "OG image", "Open Graph", "og:image not showing", "Twitter card", "X card", "summary_large_image", "LinkedIn preview", "Facebook share preview", "Slack unfurl", "Discord embed", "WhatsApp preview", "iMessage preview", "Telegram preview", "social share image", or "generate OG images".
---

# seo-preview — social and messaging link previews

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

`nseo preview URL` returns the OG/Twitter tags, fetches `og:image`, and reports type, byte size,
pixel dimensions and findings (missing, too small, too large, relative URL). Use it on every sampled URL.

Hand off: Discover/Search preferred image → `seo-discover`; app deep links from shared URLs →
`seo-deeplinks`; framework metadata plumbing in general → `seo-code`.

## The baseline that works everywhere

Put these in the **server-rendered HTML `<head>`** of every shareable page (most unfurlers don't run JS):

```html
<title>Trail Runner 2 — Example Run</title>
<meta name="description" content="Lightweight trail shoe with a 6 mm drop.">
<meta property="og:type" content="website">            <!-- "article" for articles -->
<meta property="og:site_name" content="Example Run">
<meta property="og:title" content="Trail Runner 2 — lightweight trail shoe">
<meta property="og:description" content="6 mm drop, 240 g, grippy outsole. Free returns.">
<meta property="og:url" content="https://example.com/products/trail-runner-2">   <!-- = canonical -->
<meta property="og:image" content="https://example.com/og/trail-runner-2.png">   <!-- absolute https -->
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Trail Runner 2 shoe on a rocky trail">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@example">          <!-- optional -->
<meta name="theme-color" content="#0B6E4F">            <!-- Discord accent -->
```

Image: **1200×630 PNG or JPEG**, under ~300 KB if you care about WhatsApp, key content inside a
centered safe area (platforms crop differently), absolute HTTPS URL returning 200 with a correct
`image/*` content-type and no redirect chain. X falls back to `og:*` for title, description and image,
so separate `twitter:*` tags are only needed when the content should differ (`twitter:card` is still needed).

Per-platform specifics and refresh tools: `references/platform-specs.md`.

## 1. Detect

1. `nseo detect .` and `nseo routes .` — framework and how metadata is produced (Next.js `metadata`/
   `generateMetadata` and `opengraph-image` files, Nuxt `useSeoMeta`, Astro layout props, SvelteKit
   `<svelte:head>`, WordPress SEO plugin, static HTML).
2. List page types that get shared: home, articles, products, docs, profiles, landing pages, events.
3. Check whether OG images are static (one site-wide), per-template, or generated per page.

## 2. Audit

For 2–3 URLs per page type:

```
python ".../nseo.py" preview https://example.com/blog/my-post
python ".../nseo.py" page https://example.com/blog/my-post --ua "facebookexternalhit/1.1"
python ".../nseo.py" headers https://example.com/og/my-post.png
```

Flag:
- Tags missing from server HTML (present only after JS) — compare `nseo page` with a crawler UA vs `--ua browser`.
- Relative or `http://` `og:image` URLs; image 404/403 to bots (hotlink protection, WAF/bot-fight
  rules blocking `facebookexternalhit`, `Twitterbot`, `LinkedInBot`, `Slackbot-LinkExpanding`,
  `Discordbot`, `WhatsApp`, `TelegramBot`); signed/expiring image URLs.
- Image too small (< 1200 px wide → small-card layouts on several platforms), wrong ratio, too heavy
  (> ~300 KB risks WhatsApp; > 5 MB fails X/LinkedIn; > 8 MB fails Facebook), unsupported format
  (WebP/AVIF/SVG aren't safe everywhere — use PNG/JPEG for OG).
- Missing or wrong `og:image:width`/`height` (Facebook/Discord/WhatsApp render faster/larger with
  them; `nseo preview` reports `og-image-no-dimensions` and `og-image-dimensions-wrong`).
- `og:url` ≠ canonical; titles identical site-wide; description missing.
- Multiple conflicting `og:image` tags (platforms pick differently — Discord shows up to 4, WhatsApp
  reportedly uses the last); duplicate tags from theme + plugin (`og-image-multiple` in `nseo preview`).
- Robots/auth: preview bots hitting a login wall, geo/cookie interstitial, or bot challenge page.
- Server encoding: Facebook's crawler accepts only gzip/deflate — Brotli-only responses break it.

## 3. Fix

1. Centralize metadata generation (one helper per framework) so every route gets the baseline tags;
   derive `og:url` from the canonical.
2. Generate per-page OG images for content pages; keep a branded static fallback for everything else.
   Implementation per framework: `references/og-image-generation.md`.
3. Serve OG images from a public, cacheable path (`Cache-Control: public, max-age=...`), allow preview
   bots in WAF/bot rules, no auth.
4. When an image changes, **change its URL** (e.g. `?v=2` or a content hash) — every platform caches
   by URL, and Facebook explicitly recommends a new URL for a new image.

Show diffs; don't change WAF/CDN dashboard rules yourself — give exact steps.

## 4. Verify and refresh caches

| Platform | Inspect / refresh | Cache behavior |
|---|---|---|
| Facebook / Messenger / Instagram DMs | Sharing Debugger (developers.facebook.com/tools/debug) → *Scrape Again* | Cached at first share; existing posts don't update |
| LinkedIn | Post Inspector (linkedin.com/post-inspector) — re-inspect refreshes | Cached; inspector refreshes |
| X | No preview validator anymore; paste URL into the post composer (don't post) | Up to ~7 days per X's developer forum; change URL to force |
| Slack | Paste in a DM to yourself; Slack docs say unfurls are cached ~30 min | ~30 min global cache |
| Discord | Embed Debugger (discord.com/developers/embeds) | ~30 min; share with a new query string to see changes immediately |
| Telegram | Send the URL to @WebpageBot to update the preview | Cached server-side; old messages keep old previews |
| WhatsApp | No official tool; new URL (query string) or wait | Cached; no public debugger |
| iMessage | Generated by the sender's device when sharing | Re-share; device may cache recently fetched links |

Running Facebook's or LinkedIn's tools is safe (read-only scrape), but they're the user's accounts —
offer the URL list and let the user click. Then rerun `nseo preview` to confirm final tags/dimensions.

## Severity

- **blocker** — none of the shareable pages have OG tags in server HTML (all previews blank), or
  preview bots blocked site-wide (WAF/login wall). (Previews don't affect rankings; "blocker" here means
  sharing is broken.)
- **high** — `og:image` missing/404/relative/blocked on key templates; image > platform byte limits; tags only via JS.
- **medium** — images < 1200 px wide or wrong ratio; same title/image on every page; no `twitter:card`;
  missing dimensions; `og:url` ≠ canonical.
- **low** — missing `og:image:alt`, `og:site_name`, `theme-color`; WebP OG images.

## Output

1. Page types and how metadata is generated (file:line).
2. Per-URL table: tags present, image URL, dimensions, bytes, type, findings (from `nseo preview`).
3. Bot-access findings (WAF/auth/encoding) with header evidence.
4. Fixes applied/proposed (diffs), including OG image generation code.
5. Refresh checklist: URLs to run through each platform's tool.
