# Headers, compression, caching, edge redirects

Use `nseo headers URL` for evidence. Confirm platform syntax in each host's current docs.

## Cache-Control by resource type

| Resource | Recommended | Why |
|---|---|---|
| Hashed static assets (`/_next/static/`, `/assets/app.3f9c1.js`) | `public, max-age=31536000, immutable` | Filename changes on every build |
| Unhashed static (`/logo.png`, `/robots.txt`) | `public, max-age=3600` (or a few hours/days) | Can change without URL change |
| HTML (static/ISR) | `public, max-age=0, s-maxage=<N>, stale-while-revalidate=<M>` or the platform's default | Browser revalidates, CDN serves fast |
| HTML (personalized) | `private, no-cache` | Never cache per-user HTML at the CDN |
| `sitemap.xml`, feeds | Short (`max-age` minutes–hours) | Freshness for crawlers |
| API/JSON used for rendering | Depends; avoid `no-store` unless required | `no-store` on HTML also blocks bfcache |

Flags: `no-store` on public HTML; `Vary: User-Agent` on HTML (fragments CDN cache — use
`Vary: Accept-Encoding` and specific headers only); `Set-Cookie` on cacheable HTML (many CDNs then
bypass cache); `Cache-Control: max-age` on HTML plus CDN ignoring `s-maxage`.

## Compression

- HTML, CSS, JS, JSON, SVG, XML should have `content-encoding: br` (Brotli) or `gzip`; `zstd` is
  supported by recent Chromium browsers and some CDNs — fine as long as br/gzip fallbacks exist
  for clients that don't advertise it.
- Don't compress already-compressed formats (JPEG, PNG, WebP, AVIF, WOFF2, MP4).
- Facebook's crawler accepts only gzip/deflate — make sure the server negotiates by
  `Accept-Encoding` instead of forcing Brotli (relevant to `seo-preview`).

Test: `curl -sI -H "Accept-Encoding: br, gzip" https://example.com/ ` (`curl.exe` in PowerShell) and
read `content-encoding`.

## Redirects at the edge

Goals: one hop from any variant (http, non-www, trailing slash, old path) to the final canonical
URL; permanent (301/308) for permanent moves; preserve the path and query.

**Vercel** — `vercel.json` (`permanent: true` → 308):

```json
{
  "redirects": [
    { "source": "/old-blog/:slug", "destination": "/blog/:slug", "permanent": true }
  ]
}
```
Host-level (apex ↔ www) redirects are set per domain in the Vercel dashboard (user does it).
Next.js `redirects()` in `next.config` is equivalent and also returns 308 for `permanent: true`.

**Netlify** — `_redirects` file in the publish directory (or `[[redirects]]` in `netlify.toml`):

```
/old-blog/*   /blog/:splat   301
http://example.com/*   https://www.example.com/:splat   301!
```
`!` forces the redirect even if a file exists at the path.

**Cloudflare** — dashboard *Rules → Redirect Rules* (single redirects with expressions) or *Bulk
Redirects* (large lists); Workers/Pages `_redirects` for Pages projects. Give the user the exact rule:
`(http.host eq "example.com")` → dynamic target `concat("https://www.example.com", http.request.uri.path)`,
status 301, preserve query string.

**Apache / nginx** — collapse `http→https` and `non-www→www` into one rule so it's one hop:

```nginx
server { listen 80; server_name example.com www.example.com; return 301 https://www.example.com$request_uri; }
server { listen 443 ssl; server_name example.com; return 301 https://www.example.com$request_uri; }
```

Google treats 301 and 308 as permanent and 302/307 as temporary. Avoid JavaScript and meta-refresh
redirects for permanent moves. Update internal links to the final URLs — redirects are a fallback.

## Other delivery checks

- HTTP/2 or HTTP/3 enabled at the CDN.
- `103 Early Hints` (where the CDN supports it) for critical CSS/fonts/LCP image preconnects.
- `preconnect` only to 2–4 truly critical third-party origins.
- HSTS present on HTTPS sites (security, also removes an http hop for returning visitors).
