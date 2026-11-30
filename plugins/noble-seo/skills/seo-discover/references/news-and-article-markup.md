# News sitemap, Article markup, author pages — snippets

Sources: Search Central "News sitemap", "Article structured data", "Paywalled content",
"Get on Discover", "Robots meta tag". Confirm before quoting.

## NewsArticle JSON-LD

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "NewsArticle",
  "headline": "City council approves new bike lanes on Main Street",
  "image": [
    "https://example.com/img/2026/11/bike-lanes-16x9.jpg",
    "https://example.com/img/2026/11/bike-lanes-4x3.jpg",
    "https://example.com/img/2026/11/bike-lanes-1x1.jpg"
  ],
  "datePublished": "2026-11-30T09:15:00-06:00",
  "dateModified": "2026-11-30T13:40:00-06:00",
  "author": [
    { "@type": "Person", "name": "Jordan Lee", "url": "https://example.com/authors/jordan-lee" },
    { "@type": "Person", "name": "Priya Shah", "url": "https://example.com/authors/priya-shah" }
  ],
  "publisher": { "@type": "NewsMediaOrganization", "name": "Example Daily", "url": "https://example.com/", "logo": { "@type": "ImageObject", "url": "https://example.com/logo-600x60.png" } }
}
</script>
```

- No property is required; the ones above are Google's recommended set (publisher is optional but harmless).
- Images: crawlable, representative, high-resolution (Google: at least 50K pixels for Article;
  Discover wants ≥ 1200 px wide), ratios 16:9, 4:3, 1:1.
- `author.name` = only the name (no "By", no job title). Each author separately.
- Dates in ISO 8601 with timezone; they must match the visible dates.

## Robots meta for Discover

```html
<meta name="robots" content="index, follow, max-image-preview:large">
```

Or header: `X-Robots-Tag: max-image-preview:large`. If another directive like
`max-snippet:-1, max-video-preview:-1` exists, combine in one comma-separated list.

Next.js (app router) root layout:

```ts
export const metadata = {
  robots: { index: true, follow: true, googleBot: { 'max-image-preview': 'large', 'max-snippet': -1, 'max-video-preview': -1 } },
}
```

## News sitemap

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
  <url>
    <loc>https://example.com/2026/11/30/bike-lanes-main-street</loc>
    <news:news>
      <news:publication>
        <news:name>Example Daily</news:name>
        <news:language>en</news:language>
      </news:publication>
      <news:publication_date>2026-11-30T09:15:00-06:00</news:publication_date>
      <news:title>City council approves new bike lanes on Main Street</news:title>
    </news:news>
  </url>
</urlset>
```

Rules: articles created in the last two days only (remove older entries or their `news:news`
block); ≤ 1,000 `news:news` entries per sitemap (split if more); `news:name` exactly as the
publication appears on news.google.com (drop parenthetical text); `news:language` ISO 639 (`zh-cn`/`zh-tw`
for Chinese); `news:title` without author/publication/date.

Dynamic generation sketch (Next.js route handler `app/news-sitemap.xml/route.ts`):

```ts
import { getArticlesSince } from '@/lib/articles'
export const revalidate = 300
export async function GET() {
  const since = new Date(Date.now() - 2 * 24 * 60 * 60 * 1000)
  const items = (await getArticlesSince(since)).slice(0, 1000)
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  const body = items.map(a => `<url><loc>${esc(a.url)}</loc><news:news><news:publication><news:name>Example Daily</news:name><news:language>en</news:language></news:publication><news:publication_date>${a.publishedAt}</news:publication_date><news:title>${esc(a.title)}</news:title></news:news></url>`).join('')
  return new Response(`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">${body}</urlset>`,
    { headers: { 'Content-Type': 'application/xml; charset=utf-8' } })
}
```

Reference it in robots.txt: `Sitemap: https://example.com/news-sitemap.xml`.

## Paywalled articles

```json
{
  "@context": "https://schema.org",
  "@type": "NewsArticle",
  "headline": "...",
  "isAccessibleForFree": false,
  "hasPart": { "@type": "WebPageElement", "isAccessibleForFree": false, "cssSelector": ".paywall" }
}
```

The `.paywall` class must wrap the gated section in the HTML. Googlebot should receive the full
text (verify Googlebot by reverse DNS, not UA alone) — this markup tells Google it isn't cloaking.

## Author page

```json
{
  "@context": "https://schema.org",
  "@type": "ProfilePage",
  "mainEntity": {
    "@type": "Person",
    "name": "Jordan Lee",
    "url": "https://example.com/authors/jordan-lee",
    "jobTitle": "City Hall reporter",
    "image": "https://example.com/img/authors/jordan-lee.jpg",
    "sameAs": ["https://www.linkedin.com/in/example", "https://bsky.app/profile/example"]
  }
}
```

Visible content: bio with beat/expertise, contact, list of recent articles.
