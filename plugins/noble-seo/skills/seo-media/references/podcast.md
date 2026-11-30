# Podcast SEO reference

Directory specs change; confirm in: Apple Podcasts for Creators ("Podcast requirements", "Artwork
requirements", RSS tag reference in Podcasts Connect help), Spotify for Creators help (podcast
delivery specification), YouTube Help (delivering podcasts via RSS).

## RSS feed — minimum that works everywhere

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
     xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
     xmlns:podcast="https://podcastindex.org/namespace/1.0"
     xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Example Bike Talk</title>
    <link>https://example.com/podcast</link>
    <description>Weekly interviews about bike maintenance and touring.</description>
    <language>en-us</language>
    <copyright>&#xA9; 2026 Example Media</copyright>
    <itunes:author>Example Media</itunes:author>
    <itunes:owner><itunes:name>Example Media</itunes:name><itunes:email>podcast@example.com</itunes:email></itunes:owner>
    <itunes:image href="https://example.com/podcast/cover-3000.jpg"/>
    <itunes:category text="Sports"><itunes:category text="Wilderness"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <item>
      <title>Ep. 42: Touring on a budget</title>
      <guid isPermaLink="false">example-bike-talk-ep42</guid>
      <pubDate>Mon, 30 Nov 2026 07:00:00 +0000</pubDate>
      <link>https://example.com/podcast/42-touring-on-a-budget</link>
      <description>How to plan a two-week tour for under $500.</description>
      <enclosure url="https://media.example.com/ep42.mp3" length="48211234" type="audio/mpeg"/>
      <itunes:duration>2895</itunes:duration>
      <itunes:episode>42</itunes:episode>
      <itunes:explicit>false</itunes:explicit>
      <podcast:transcript url="https://example.com/podcast/42.vtt" type="text/vtt"/>
    </item>
  </channel>
</rss>
```

| Check | Rule |
|---|---|
| RSS 2.0 + namespaces | `xmlns:itunes` declared; feed public (no password) |
| Channel | title, description, language, `itunes:image`, `itunes:category` (case-sensitive values from Apple's list), `itunes:explicit` |
| Owner email | `itunes:owner/itunes:email` — YouTube RSS ingestion and some directories use it to verify ownership |
| Artwork | Square JPEG/PNG, RGB; Apple's long-standing range is 1400–3000 px — confirm in Apple's "Artwork requirements"; 3000×3000 is the safe choice |
| Item `guid` | Unique, **never changes** (changing guids makes apps re-download/duplicate episodes) |
| `enclosure` | Unique URL, correct `length` (bytes) and `type`; host supports HTTP HEAD and byte-range requests |
| `pubDate` | RFC 2822 with timezone |
| Episode `link` | Points to the episode page on your site |
| Moving hosts | 301 old feed → new feed and set `<itunes:new-feed-url>`; keep guids and enclosure stability |
| Transcripts | `podcast:transcript` (VTT/SRT/JSON/HTML) where supported; check each directory's support |

Validate: parse with Python (`xml.etree.ElementTree`) to catch XML errors; check duplicate guids
and enclosure URLs; `curl -sI ENCLOSURE_URL` for 200 + `Accept-Ranges: bytes`.

## Directories

| Directory | How content gets there | Notes |
|---|---|---|
| Apple Podcasts | Submit feed in Podcasts Connect | Reads RSS; also auto-generates transcripts for many shows |
| Spotify | Submit feed via Spotify for Creators (or host there) | Reads RSS; video podcasts supported via Spotify's own hosting |
| YouTube / YouTube Music | RSS ingestion in YouTube Studio (not available in every country) or upload video | Ingestion creates static-image videos from audio; channel needed; feed changes may need a manual refresh in Studio |
| Others (Amazon Music, Pocket Casts, Overcast, Podcast Index) | Feed submission or automatic via Podcast Index | Podcast Index feeds many indie apps |

Don't recommend Google Podcasts (shut down 2024) or "Google Podcasts Manager".

## Episode page (the part that ranks in web search)

- URL: `/podcast/{number}-{slug}`; title tag = episode title + show name.
- Above the fold: summary, embedded player (HTML5 `<audio>` or host embed), subscribe links.
- **Full transcript as HTML text** (collapsible is fine if it's in the server HTML), with speaker
  labels and timestamps; headings for sections.
- Show notes: links mentioned, guest bio with links, related episodes.
- Structured data (schema.org, no Google rich result — use for entity clarity only):

```json
{
  "@context": "https://schema.org",
  "@type": "PodcastEpisode",
  "url": "https://example.com/podcast/42-touring-on-a-budget",
  "name": "Ep. 42: Touring on a budget",
  "datePublished": "2026-11-30",
  "timeRequired": "PT48M15S",
  "description": "How to plan a two-week tour for under $500.",
  "associatedMedia": { "@type": "MediaObject", "contentUrl": "https://media.example.com/ep42.mp3" },
  "partOfSeries": { "@type": "PodcastSeries", "name": "Example Bike Talk", "url": "https://example.com/podcast" }
}
```

If the episode is also a video on the page, a `VideoObject` (see video.md) is what Google uses.
