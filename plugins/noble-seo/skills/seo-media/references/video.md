# Video SEO reference

Sources (Search Central, read Nov 2026): "Video SEO best practices", "Video (VideoObject, Clip,
BroadcastEvent) structured data", "Video sitemaps". YouTube Help: "Video chapters".

## VideoObject — watch page

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "VideoObject",
  "name": "How to replace a bike chain in 5 minutes",
  "description": "Step-by-step chain replacement: measuring wear, breaking the chain, sizing and joining.",
  "thumbnailUrl": ["https://example.com/thumbs/chain-16x9.jpg", "https://example.com/thumbs/chain-1x1.jpg"],
  "uploadDate": "2026-10-02T08:00:00+00:00",
  "duration": "PT5M12S",
  "contentUrl": "https://cdn.example.com/video/chain.mp4",
  "embedUrl": "https://example.com/embed/chain",
  "creator": { "@type": "Person", "name": "Sam Rider", "url": "https://example.com/team/sam" },
  "interactionStatistic": {
    "@type": "InteractionCounter",
    "interactionType": { "@type": "WatchAction" },
    "userInteractionCount": 48213
  },
  "hasPart": [
    { "@type": "Clip", "name": "Check chain wear", "startOffset": 15, "endOffset": 70, "url": "https://example.com/videos/chain?t=15" },
    { "@type": "Clip", "name": "Break the old chain", "startOffset": 70, "endOffset": 150, "url": "https://example.com/videos/chain?t=70" },
    { "@type": "Clip", "name": "Size and join the new chain", "startOffset": 150, "url": "https://example.com/videos/chain?t=150" }
  ]
}
</script>
```

| Property | Status | Notes |
|---|---|---|
| `name` | Required | Unique per video |
| `thumbnailUrl` | Required | Crawlable, stable, same URL as poster/sitemap |
| `uploadDate` | Required | ISO 8601, include timezone |
| `description`, `duration`, `contentUrl`, `embedUrl`, `creator`, `expires`, `hasPart`, `interactionStatistic`, `regionsAllowed`/`ineligibleRegion`, `publication` | Recommended | `contentUrl` (the file) lets Google fetch the bytes for previews and key moments |

### Clip vs SeekToAction

| | Clip | SeekToAction |
|---|---|---|
| You provide | Each segment's name, start (and end) | Only the URL pattern for timestamps |
| Labels | Yours | Google identifies moments automatically |
| Needs | Deep-linkable `?t=` URLs; video ≥ 30 s; unique start times | Google must be able to fetch the video file |

```json
"potentialAction": {
  "@type": "SeekToAction",
  "target": "https://example.com/videos/chain?t={seek_to_second_number}",
  "startOffset-input": "required name=seek_to_second_number"
}
```

Opt out of key moments with `nosnippet`. Limit preview length with `max-video-preview`.

### Livestream

```json
"publication": [{
  "@type": "BroadcastEvent",
  "isLiveBroadcast": true,
  "startDate": "2026-12-05T18:00:00+00:00",
  "endDate": "2026-12-05T19:30:00+00:00"
}]
```

Add `endDate` once the stream finishes. Livestream pages may use the Indexing API (the API is
limited to job postings and livestream videos); notify on start, end, and markup changes.

### Removing a video

Return 404 for the watch page, add `noindex`, or set `expires` in the past. Don't set `expires` on
videos that stay available.

## Video sitemap

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">
  <url>
    <loc>https://example.com/videos/chain</loc>
    <video:video>
      <video:thumbnail_loc>https://example.com/thumbs/chain-16x9.jpg</video:thumbnail_loc>
      <video:title>How to replace a bike chain in 5 minutes</video:title>
      <video:description>Step-by-step chain replacement: measuring wear, breaking the chain, sizing and joining.</video:description>
      <video:content_loc>https://cdn.example.com/video/chain.mp4</video:content_loc>
      <video:player_loc>https://example.com/embed/chain</video:player_loc>
      <video:duration>312</video:duration>
      <video:publication_date>2026-10-02T08:00:00+00:00</video:publication_date>
    </video:video>
  </url>
</urlset>
```

- Required: `thumbnail_loc`, `title`, `description` (≤ 2048 chars), and `content_loc` or `player_loc`.
- Optional supported: `duration` (1–28800 s), `expiration_date`, `rating` (0.0–5.0), `view_count`,
  `publication_date`, `family_friendly`, `restriction` (one per entry), `platform`,
  `requires_subscription`, `uploader` (≤ 255 chars), `live`, `tag` (≤ 32).
- Removed from Google docs — don't add: `video:category`, `video:gallery_loc`, `video:price`,
  `video:tvshow`, `autoplay`/`allow_embed` attributes.
- `<loc>` is the watch page, not the video file.

## Thumbnails

Formats: BMP, GIF, JPEG, PNG, WebP, SVG, AVIF. Minimum 60×30 px, larger preferred. Mostly opaque
(Google: at least 80% of pixels with alpha > 250). Not blocked to Googlebot/Googlebot-Image.

## YouTube checklist

| Item | Check |
|---|---|
| Title | Query-led, specific, ≤ 100 characters (YouTube limit); no clickbait mismatch |
| Description | First 1–2 lines summarize; link to the website page; ≤ 5000 characters (YouTube limit) |
| Chapters | Timestamps in description; first is `00:00`; ≥ 3 timestamps ascending; each chapter ≥ 10 s |
| Captions | Upload corrected captions/transcript; set the video language |
| Thumbnail | Custom, legible at small size, consistent with title |
| Tags | Minor signal; mainly for misspellings |
| Playlists | Group by topic; playlist titles/descriptions are indexable |
| Cards/end screens | Point to related videos and the site |
| Website | Embed important videos on dedicated watch pages with VideoObject if site traffic matters |

Confirm current YouTube limits in YouTube Help before quoting them to the user.
