---
name: seo-media
description: Audits and fixes discoverability of video, podcasts and images — video watch pages, VideoObject structured data, key moments (Clip, SeekToAction, YouTube chapters), video sitemaps, livestream markup, YouTube titles/descriptions/transcripts; podcast RSS feeds for Apple Podcasts, Spotify and YouTube, episode pages with transcripts, PodcastSeries/PodcastEpisode markup; and image search (filenames, alt text, responsive images, image sitemaps, IPTC/ImageObject licensing metadata, the Licensable badge). Use when the user mentions "video SEO", "VideoObject", "key moments", "video sitemap", "video not indexed", "YouTube SEO", "chapters", "podcast SEO", "podcast RSS", "Apple Podcasts", "Spotify podcast", "YouTube podcast", "transcripts", "image SEO", "Google Images", "alt text", "image sitemap", or "image license".
---

# seo-media — video, podcasts, images

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

Hand off: OG/social preview images → `seo-preview`; image byte size / LCP → `seo-performance`;
Discover image requirements → `seo-discover`; general JSON-LD → `seo-schema`.

## 1. Detect

1. `nseo detect .` and `nseo routes .` — find video pages, podcast/episode routes, media CDN, image
   component (`next/image`, `@nuxt/image`, Astro `<Image>`, WordPress media).
2. Inventory media types and hosting:

| Asset | Hosting patterns | What matters |
|---|---|---|
| Video on own site | Self-hosted `<video>`, Mux/Cloudflare Stream/Vimeo/Wistia embed, YouTube embed | Watch pages, VideoObject, crawlable thumbnail and file/player |
| Video on YouTube only | Channel | Title, description, chapters, captions, playlists; website watch pages if traffic to the site matters |
| Podcast | Host (RSS) → Apple Podcasts, Spotify, YouTube, others | Valid RSS; episode pages on own site with transcripts |
| Images | `<img>`, CSS backgrounds, CDN | Indexable `<img>` with alt, sitemaps, licensing |

3. Pick 5–10 representative URLs per type and run `nseo page URL` on each (JSON-LD `@types`, images
   missing alt/size, robots).

## 2. Audit — video

Google indexes a video when it's on a **watch page** (a page whose main purpose is that one
video), the page is indexed, and Google can fetch a thumbnail and the video (file or player).
Pages where a video only supports the text (a blog post, a product page) can still show the
video, but don't expect video-mode treatment.

Check for each video page (evidence from `nseo page`, `nseo headers`, `nseo robots`):
- **Watch page**: one primary video, visible without interaction above the fold-ish, not hidden
  behind tabs/modals/lazy facades that render nothing until click (a facade is OK if the server HTML
  has a `<video>`/`<iframe>` or VideoObject with `embedUrl`/`contentUrl`).
- **VideoObject**: required `name`, `thumbnailUrl`, `uploadDate` (ISO 8601 with timezone);
  recommended `description`, `duration`, `contentUrl` and/or `embedUrl`, `expires` (only if it really
  expires), `hasPart` (Clips), `interactionStatistic`, `regionsAllowed`, `creator`.
  Snippets: `references/video.md`.
- **Thumbnail**: crawlable (not blocked by robots.txt, no auth), stable URL used everywhere (poster,
  sitemap, schema), supported format, min 60×30 px (larger preferred).
- **Video file/player** not blocked by robots.txt or `noindex` (`nseo robots URL --test /path/to/file.mp4`).
- **Key moments**: `Clip` (name, startOffset, url; video ≥ 30 s; unique start times) or `SeekToAction`
  (Google must fetch the video file). YouTube embeds can use YouTube chapters instead.
- **Video sitemap** (or VideoObject alone): required `video:thumbnail_loc`, `video:title`,
  `video:description` (max 2048 chars), and `video:content_loc` or `video:player_loc`.
- **Livestreams**: `BroadcastEvent` under `publication` with `isLiveBroadcast`, `startDate`,
  `endDate` once finished. The Indexing API is allowed for livestream videos (and job postings) only.
- Search Console → *Video pages* report: "Video isn't on a watch page", "No thumbnail provided",
  "Video outside the viewport", "Video too small" — map each issue named in the report to a fix
  (issue names change; use the report's own wording and its linked help).

**YouTube** (channel owner provides access or exports): title (front-load the query, ≤ 100 chars —
the platform limit), description (first lines carry the summary; links; ≤ 5000 chars),
chapters (timestamps in the description: first `00:00`, at least 3, each ≥ 10 s), accurate
captions (upload a corrected file rather than relying only on auto-captions), custom thumbnail,
playlists, end screens to the website. Full list: `references/video.md`.

## 3. Audit — podcasts

Google Podcasts shut down in 2024; there is no Google rich result for podcast markup. Podcast
discovery today = directories (Apple Podcasts, Spotify, YouTube/YouTube Music, Amazon, others)
plus **episode pages on your site** that rank in normal web search.

Check (details and tag lists: `references/podcast.md`):
- Fetch the RSS feed (`curl -sL FEED_URL -o feed.xml`, then parse with Python `xml.etree`): valid RSS 2.0,
  `itunes` namespace, channel title/description/language/artwork/category/explicit; each item has a
  unique never-changing `guid`, `enclosure` (url, length, type), RFC 2822 `pubDate`.
- Artwork square, within Apple's accepted size range (confirm current limits in Apple Podcasts for
  Creators "Artwork requirements"); server supports HEAD and byte-range requests for media.
- Feed moves: old feed 301-redirects to new and/or includes `<itunes:new-feed-url>`; never break `guid`s.
- Transcripts: `<podcast:transcript>` (Podcasting 2.0 namespace) where the host supports it; Apple
  Podcasts also auto-generates transcripts — confirm current transcript ingestion support in Apple's docs.
- YouTube: submitted via RSS ingestion in YouTube Studio (where available) or uploaded as video.
- Website: one indexable page per episode with title, summary, embedded player, **full transcript in
  HTML**, guest names/links, timestamps; series page linking all episodes.

## 4. Audit — images

Check (details: `references/images.md`):
- Important images are `<img>` (or `<picture>`) elements with `src`/`srcset` — Google doesn't index
  CSS `background-image`.
- Descriptive `alt` on content images (empty `alt=""` for decorative); no keyword lists.
- Descriptive filenames (`red-trail-shoe-side.jpg`, not `IMG_0042.jpg`); stable URLs.
- `width`/`height` set; modern formats (WebP/AVIF) with fallbacks if needed.
- Image URLs not blocked by robots.txt; image CDN host verified/allowed.
- Image sitemap entries (`image:image` → `image:loc`, up to 1,000 per `<url>`) for images that are
  loaded by JS or otherwise hard to discover. Old tags (`image:caption`, `image:title`,
  `image:geo_location`, `image:license`) are no longer used by Google — remove, don't add.
- Licensing: `ImageObject` with `contentUrl` + one of `creator`/`creditText`/`copyrightNotice`/`license`
  (and `license` + `acquireLicensePage` for the Licensable badge), or IPTC metadata (Web Statement of
  Rights required for the badge). Structured data wins if they conflict.
- Preferred image for the page (used for thumbnails in Search/Discover): set via schema.org `image`
  or `og:image`; not a logo.

## 5. Fix

Write fixes in the framework's native way (Next.js `metadata`/JSON-LD in server components,
Nuxt `useHead`, Astro components, WordPress theme/SEO plugin). Typical changes:
1. Create/repair watch pages (one per important video) with VideoObject from the CMS fields.
2. Add Clip markup from chapter data, or SeekToAction if the player supports `?t=` deep links.
3. Generate a video sitemap and an image sitemap from the same data (hand off submission to `seo-indexing`).
4. Episode page template with transcript, generated from the feed or the host's API.
5. Alt text: draft from context for images missing it; ask the user to confirm product/people names.
6. Licensing markup for photography/stock sites.

Never change robots.txt or remove/redirect media URLs without showing the diff and getting OK.
Never upload to YouTube or a podcast host, or change channel settings, yourself.

## 6. Verify

- `nseo page URL` again: VideoObject/ImageObject parse, required props present.
- Rich Results Test on one URL per template (Video, Image metadata).
- URL Inspection → *View crawled page* to confirm the video/player is in the rendered HTML.
- Podcast feed: re-fetch and re-parse; validate in the host's validator or Apple Podcasts Connect (user runs it).
- After recrawl: Search Console *Video pages* report counts change.

## Severity

- **blocker** — video/image/feed URLs blocked by robots.txt or `noindex` site-wide; podcast feed
  broken or redirect loop (episodes stop updating in directories); feed `guid`s regenerated (duplicate episodes).
- **high** — no watch pages (all videos embedded as secondary content); missing required VideoObject
  props; thumbnails not crawlable; important images only as CSS backgrounds; no episode pages.
- **medium** — no key moments; no video sitemap for JS-loaded players; missing transcripts; missing alt
  on content images; YouTube descriptions without chapters.
- **low** — filenames, deprecated sitemap tags, missing licensing metadata, missing `duration`.

## Output

1. Media inventory (types, hosting, sample URLs).
2. Video findings per watch page (props, thumbnail, file/player crawlability, key moments, sitemap) with evidence.
3. YouTube checklist results (if channel provided).
4. Podcast feed validation table and episode-page findings.
5. Image findings (alt coverage %, CSS-background images, sitemap, licensing).
6. Diffs applied/proposed and items the user must do in YouTube Studio / podcast host / Search Console.
