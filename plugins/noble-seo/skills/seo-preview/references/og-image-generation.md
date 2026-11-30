# Generating OG images

Pick by stack. Generated images must be served at a stable, public, absolute URL with an image
content-type, and should be cached (build-time or CDN).

| Stack | Approach |
|---|---|
| Next.js (app router) | `opengraph-image.tsx` file convention with `ImageResponse` from `next/og` |
| Next.js (pages router), Remix, SvelteKit, Nuxt, Astro, Express | Satori (JSX/HTML → SVG) + `@resvg/resvg-js` (SVG → PNG) in a route or build script; or `@vercel/og` on Vercel |
| Static site generators (Hugo, Jekyll, 11ty) | Build-time script (Satori + resvg in Node) writing `public/og/<slug>.png`; or a headless-browser screenshot of an HTML template |
| WordPress | SEO plugin's social image settings + per-post featured image; generator plugins exist — check maintenance status |
| Anything, low effort | One static branded 1200×630 image + per-page featured images where they exist |

## Next.js — `app/blog/[slug]/opengraph-image.tsx`

From the Next.js docs (`opengraph-image` file convention; `params` is a Promise since v16):

```tsx
import { ImageResponse } from 'next/og'
import { getPost } from '@/lib/posts'

export const alt = 'Example Blog'
export const size = { width: 1200, height: 630 }
export const contentType = 'image/png'

export default async function Image({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  const post = await getPost(slug)
  return new ImageResponse(
    (
      <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column',
                    justifyContent: 'space-between', padding: 80, background: '#0B6E4F', color: 'white' }}>
        <div style={{ fontSize: 64, fontWeight: 700, lineHeight: 1.1 }}>{post.title}</div>
        <div style={{ fontSize: 32, opacity: 0.85 }}>example.com · {post.author}</div>
      </div>
    ),
    { ...size }
  )
}
```

- Next.js adds `og:image`, `og:image:type`, `og:image:width`, `og:image:height` (and `og:image:alt`
  from `alt`) automatically. Use `twitter-image.tsx` (or rely on OG fallback) for X.
- A page's explicit `openGraph.images` in `metadata`/`generateMetadata` overrides the file convention —
  remove it if the generated image isn't being used (setting `images: []` also overrides).
- Static image files: `opengraph-image.(jpg|jpeg|png|gif)` + optional `opengraph-image.alt.txt`.
  Build fails if `opengraph-image` > 8 MB or `twitter-image` > 5 MB.
- Generated images are statically optimized (built and cached) unless they use request-time APIs
  or uncached data.
- Custom fonts: load a `.ttf`/`.otf`/`.woff` file and pass `fonts: [{ name, data, weight, style }]`
  (WOFF2 isn't supported by Satori — confirm in the Satori README).
- Layout engine is Satori: flexbox only (every multi-child `div` needs `display: 'flex'`), a subset
  of CSS, no `grid`. See the `ImageResponse` API reference for supported CSS.

## Satori + resvg (framework-agnostic Node)

```js
// scripts/og.mjs — node scripts/og.mjs "Post title" out.png
import fs from 'node:fs/promises'
import satori from 'satori'
import { Resvg } from '@resvg/resvg-js'

const [title, out] = process.argv.slice(2)
const font = await fs.readFile('assets/Inter-Bold.ttf')
const svg = await satori(
  { type: 'div', props: { style: { width: 1200, height: 630, display: 'flex', alignItems: 'center',
      padding: 80, background: '#0B6E4F', color: 'white', fontSize: 64, fontFamily: 'Inter' }, children: title } },
  { width: 1200, height: 630, fonts: [{ name: 'Inter', data: font, weight: 700, style: 'normal' }] }
)
const png = new Resvg(svg, { fitTo: { mode: 'width', value: 1200 } }).render().asPng()
await fs.writeFile(out, png)
```

Use it in a build step over all content files, or in a server route (`/og/[slug].png`) with
`Cache-Control: public, max-age=86400, s-maxage=31536000, immutable` if the URL includes a version/hash.

Astro: an endpoint `src/pages/og/[slug].png.ts` exporting `getStaticPaths` + `GET` that returns
`new Response(png, { headers: { 'Content-Type': 'image/png' } })` builds one PNG per post at build time.

Nuxt: the `nuxt-og-image` module (Satori-based) is the common choice; check its current docs.

## Static template approach

- Design one 1200×630 template (brand color, logo, title area). Export PNG/JPEG < 300 KB.
- For per-page variants without code, a headless-browser screenshot of an HTML template at 1200×630
  works (Playwright `page.setViewportSize({ width: 1200, height: 630 })` + `page.screenshot`).

## After generating

Run `nseo preview URL` on a few pages: confirm absolute URL, 1200×630, PNG/JPEG, byte size, and that
`og:image:width`/`height` match the real file.
