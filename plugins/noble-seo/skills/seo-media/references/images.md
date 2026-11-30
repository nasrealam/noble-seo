# Image SEO reference

Sources: Search Central "Google image SEO best practices", "Image sitemaps", "Image license
metadata". Confirm there before quoting edge cases.

## Checklist

| Check | Good | Bad |
|---|---|---|
| Element | `<img src>` / `<picture><source srcset>` | CSS `background-image` for content images (not indexed) |
| Alt | Describes the image in context: `alt="Red trail running shoe, side view"` | Missing; `alt="shoe shoes running shoes buy"`; alt on decorative images |
| Filename | `red-trail-shoe-side.webp` | `IMG_0042.jpg`, hashes only (fine for caching only if alt/context are strong) |
| Context | Near relevant text/caption; on a page about the subject | Orphan gallery pages with no text |
| Size attrs | `width`/`height` set (prevents CLS) | Missing |
| Responsive | `srcset`/`sizes`; modern formats (WebP/AVIF) | One huge JPEG for all viewports |
| Lazy-loading | `loading="lazy"` below the fold; LCP image eager | Lazy-loaded hero; JS lazy-loaders that never put the URL in `src`/`srcset` |
| URL stability | Same URL for the same image across pages | New URL per deploy/session (Google recrawls each) |
| Crawlability | Image host allowed in robots.txt | CDN robots.txt disallows `/` |
| Preferred image | schema.org `image` or `og:image` set to a representative image | Logo as the page image |

## Image sitemap

```xml
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
  <url>
    <loc>https://example.com/products/trail-runner-2</loc>
    <image:image><image:loc>https://cdn.example.com/img/tr2-side.webp</image:loc></image:image>
    <image:image><image:loc>https://cdn.example.com/img/tr2-top.webp</image:loc></image:image>
  </url>
</urlset>
```

- Only `image:image` and `image:loc` are used; up to 1,000 `image:image` per `<url>`.
- `image:caption`, `image:title`, `image:geo_location`, `image:license` were dropped by Google — remove them.
- Images on another domain (CDN) are fine; verify both in Search Console.

## Licensing metadata

Structured data (wins over IPTC on conflict):

```json
{
  "@context": "https://schema.org",
  "@type": "ImageObject",
  "contentUrl": "https://cdn.example.com/photos/alps-sunrise.jpg",
  "license": "https://example.com/licensing/standard",
  "acquireLicensePage": "https://example.com/photos/alps-sunrise#buy",
  "creditText": "Example Photo Agency",
  "creator": { "@type": "Person", "name": "Ana Example" },
  "copyrightNotice": "© 2026 Ana Example"
}
```

- Required: `contentUrl` + at least one of `creator`, `creditText`, `copyrightNotice`, `license`.
- Licensable badge: needs `license` (structured data) or *Web Statement of Rights* (IPTC).
- IPTC fields Google reads: Copyright Notice, Creator, Credit Line, Digital Source Type, Licensor URL
  (as a property of a Licensor), Web Statement of Rights. Image CDNs that strip metadata remove IPTC —
  check with `exiftool` or Python Pillow on the served file.

## AI-generated images

IPTC *Digital Source Type* (e.g. `trainedAlgorithmicMedia`) labels AI-generated images; Google reads
this field. Keep it when the image is AI-generated rather than stripping metadata.

## Quick audit script (stdlib) — alt coverage on one page

```python
import sys, urllib.request
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(); s.imgs=[]
    def handle_starttag(s, t, a):
        if t == "img": s.imgs.append(dict(a))
html = urllib.request.urlopen(urllib.request.Request(sys.argv[1], headers={"User-Agent": "Mozilla/5.0"})).read().decode("utf-8", "replace")
p = P(); p.feed(html)
missing = [i.get("src") or i.get("data-src") for i in p.imgs if "alt" not in i]
print(f"{len(p.imgs)} img, {len(missing)} without alt attribute")
for m in missing[:50]: print(" -", m)
```

`nseo page URL` already reports images missing alt/size; use the script only for bulk checks.
