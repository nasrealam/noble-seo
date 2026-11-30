# Framework patterns and static checks

Each section has **Patterns** (the native way to do it) and **Static checks** (known bugs, with
the search that finds them). APIs below are for current majors; confirm the installed version from
the lockfile first (see SKILL.md step 1) and check the framework's own docs when a version differs.

Severity hints: blocker = pages drop out of search or canonicals point at the wrong host;
high = wrong/duplicate metadata across many routes; medium = missing social tags; low = polish.

---

## Next.js

### Patterns — App Router (`app/`)

- Root `app/layout.tsx`:
  `export const metadata: Metadata = { metadataBase: new URL('https://example.com'), title: { default: 'Brand', template: '%s | Brand' }, description, openGraph: {...}, twitter: {...} }`.
- Per route: `export const metadata` (static) or `export async function generateMetadata({ params }, parent)`.
  In Next.js 15+ `params` and `searchParams` are Promises — `const { slug } = await params`.
- Canonical: `alternates: { canonical: '/path' }` in the **page**, resolved against `metadataBase`.
- `app/sitemap.ts` → `MetadataRoute.Sitemap`; `generateSitemaps()` to split large sitemaps.
- `app/robots.ts` → `MetadataRoute.Robots`.
- `opengraph-image.(png|jpg|tsx)` / `twitter-image.*` per segment; `.tsx` uses `ImageResponse` from `next/og`.
- JSON-LD in the page component:
  `<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, '\\u003c') }} />`.
- `notFound()` inside `generateMetadata`/page for missing items (returns 404).
- Redirects in `next.config.*` `redirects()`; `X-Robots-Tag` in `headers()` or middleware/proxy.

### Patterns — Pages Router (`pages/`)

- `next/head` per page, defaults in `pages/_app.tsx`; `_document.tsx` for `<html lang>`.
- Sitemap via `next-sitemap` or `pages/sitemap.xml.ts` with `getServerSideProps` writing XML.
- `getStaticProps`/`getServerSideProps` returning `{ notFound: true }` for missing items.

### Static checks

| Check | How to find it | Why it matters |
|---|---|---|
| No `metadataBase` in root layout | Grep `metadataBase` under `app/`; absent from `app/layout.*` | Relative OG/canonical URLs can't resolve (current docs: build error; older majors fell back to localhost or the deployment URL). |
| `metadataBase` built from a deployment env var | Grep `metadataBase` near `VERCEL_URL`, `NEXT_PUBLIC_VERCEL_URL`, `DEPLOY_URL`, `process.env.*URL` | Preview hostnames leak into production canonicals and OG URLs. Use the production origin constant. |
| Canonical in a layout | `alternates` with `canonical` inside any `layout.*` | Metadata merges shallowly, so every child without its own `alternates` inherits that canonical — whole sections canonicalize to one URL. Blocker. |
| Child `openGraph` drops parent fields | A page/layout sets `openGraph` without `images`, while a parent sets `openGraph.images` and there's no `opengraph-image.*` file in the segment chain | Nested objects are **replaced**, not merged: the child loses the image, description, siteName. Spread a shared object or `(await parent).openGraph?.images`. |
| Same for `twitter`, `robots` | Child sets `twitter` / `robots` partially | Same shallow-merge loss; a partial `robots` can drop `max-image-preview`. |
| `title.template` expected on same segment | Template in `app/layout` and title in `app/page` (root) | The template applies only to **child** segments, so the home page title is untemplated. Usually fine; flag only if unintended. |
| Client page with no metadata | `'use client'` at top of a `page.*` with no `metadata` in the page or its layouts | Metadata exports are Server-Component only. Split: server `page.tsx` exports metadata and renders a client component. |
| Metadata only via `<head>` tags in components / `document.title` | Grep `document.title`, `useEffect` touching `<meta>`, `react-helmet` in `app/` | Not in server HTML reliably. Move to the Metadata API. |
| Dynamic route without `generateMetadata` | `[param]` page files lacking `generateMetadata` | Every item shares the parent's title/description — duplicates at scale. |
| Missing-item route renders 200 | `generateMetadata`/page fetch with no `notFound()` on empty result | Soft 404s. |
| Streaming metadata (15.2+) | Next ≥ 15.2 and `generateMetadata` doing slow/dynamic work | Metadata may be appended to `<body>` for non-"HTML-limited" user agents. Verify with `--ua googlebot` *and* a social-bot UA. `htmlLimitedBots` in `next.config` controls the list; confirm the default list in the Next.js docs for the installed version. |
| Both `metadata` and `generateMetadata` in one file | Grep both in the same file | Not allowed; build fails. |
| Hard-coded `localhost` / staging origin | Grep `localhost:`, `staging.`, `vercel.app` in `app/**/*.ts*`, `sitemap.ts`, `robots.ts` | Wrong host in sitemap/canonical. |

---

## Nuxt (3 and 4)

### Patterns
- `useSeoMeta({ title, description, ogTitle, ogDescription, ogImage, twitterCard })` in pages;
  `useHead` for `link`, `script`, `htmlAttrs`.
- Defaults in `app.vue` or `nuxt.config` `app.head`; `titleTemplate` in `useHead`.
- `@nuxtjs/seo` (or individual `@nuxtjs/sitemap`, `@nuxtjs/robots`, `nuxt-og-image`), with
  `site: { url: 'https://example.com' }` in `nuxt.config`.
- `routeRules: { '/dashboard/**': { robots: false } }` (robots module) or
  `headers: { 'X-Robots-Tag': 'noindex' }`.
- `throw createError({ statusCode: 404, fatal: true })` for missing items.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| No site URL | `@nuxtjs/*` SEO module installed but no `site.url` (or `NUXT_PUBLIC_SITE_URL`) | Sitemap/canonicals use the wrong or no host. |
| `ssr: false` globally | `ssr: false` in `nuxt.config` | Public pages render client-only; metadata invisible to non-JS crawlers and previews. |
| Meta set after await in `onMounted` | `useSeoMeta`/`useHead` inside `onMounted` or after client-only fetch | Not in server HTML. Use `useAsyncData`/`useFetch` then `useSeoMeta`. |
| Missing item renders 200 | Dynamic `[slug].vue` with no `createError({ statusCode: 404 })` | Soft 404. |

---

## Astro

### Patterns
- `site` in `astro.config.*` (required for `Astro.site`, canonicals, and `@astrojs/sitemap`).
- Shared `<BaseHead>` in the layout taking `title`, `description`, `image`;
  canonical `new URL(Astro.url.pathname, Astro.site)`.
- `@astrojs/sitemap` integration; `public/robots.txt` or `src/pages/robots.txt.ts`.
- `getStaticPaths` for dynamic routes; `return new Response(null, { status: 404 })` or redirect to 404 in SSR mode.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| No `site` | `astro.config.*` lacks `site:` | `Astro.site` undefined → relative/no canonical; sitemap integration can't build URLs. |
| Pages bypassing the layout | `.astro` pages under `src/pages` not importing the layout/BaseHead | No title/description. |
| `trailingSlash` mismatch | `trailingSlash` setting vs canonical construction vs host redirects | Canonical points at a URL that redirects. |

---

## SvelteKit

### Patterns
- `<svelte:head>` in `+page.svelte` / `+layout.svelte`, data from `load`.
- `export const prerender = true` for static public pages.
- `src/routes/sitemap.xml/+server.ts` returning XML with `Content-Type: application/xml`.
- `X-Robots-Tag` via `setHeaders` in `load` or a `handle` hook; `error(404, ...)` for missing items.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| `ssr = false` on public routes | `export const ssr = false` in `+layout.ts`/`+page.ts` | Client-only rendering. |
| Head in layout only | Titles only in `+layout.svelte` | Every child shares one title. |
| Missing-item 200 | `load` returning empty data without `error(404)` | Soft 404. |

---

## Remix v2 / React Router 7 (framework mode)

### Patterns
- `export const meta: MetaFunction = ({ data, matches }) => [{ title }, { name: 'description', content }, { tagName: 'link', rel: 'canonical', href }]`
  (React Router 7: `export function meta({ data }: Route.MetaArgs)`).
- `<Meta />` and `<Links />` in `root.tsx`.
- Sitemap/robots as resource routes (`sitemap[.]xml.tsx` with a `loader` returning a `Response`).
- `throw new Response(null, { status: 404 })` (or `data(null, { status: 404 })` in RR7) in loaders.
- React Router 7 can prerender static paths with `prerender` in `react-router.config.ts`.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| Child `meta` replaces parent | Route modules exporting `meta` that don't spread `matches` | The deepest `meta` wins entirely; parent OG/Twitter/description vanish. Merge explicitly: `const parent = matches.flatMap(m => m.meta ?? []).filter(m => !('title' in m))`. |
| Canonical in root `meta` only | `rel: 'canonical'` only in `root.tsx` | Every page canonicalizes to the same URL, or child replaces it and loses it. |
| `meta` reading data that can be undefined | `data.title` without a guard | Crashes or empty titles on error boundaries. |
| SPA mode | `ssr: false` in `react-router.config.ts` / Vite plugin | Client-only; recommend `prerender` for public routes. |

---

## Angular

### Patterns
- `Title` and `Meta` services from `@angular/platform-browser`; route `title` property or a
  custom `TitleStrategy`; set meta in resolvers or components.
- SSR or prerendering with `@angular/ssr` (Angular 17+; older majors used Angular Universal).
- Canonical: inject `DOCUMENT` and add/update `<link rel="canonical">`.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| No SSR/prerender | No `@angular/ssr` (or `@nguniversal/*`) in dependencies; no `server.ts` | Public pages render client-only. |
| Meta set in `ngAfterViewInit`/after HTTP without SSR transfer | Meta updates in subscriptions on the browser only | Missing in server HTML. |
| `Meta.addTag` repeatedly | `addTag` without `updateTag` on navigation | Duplicate description tags. |

---

## Gatsby

### Patterns
- Gatsby Head API: `export const Head = ({ location, data }) => (<><title>…</title>…</>)` per page
  (replaces `react-helmet`).
- `gatsby-plugin-sitemap`; `siteMetadata.siteUrl` in `gatsby-config`.

### Static checks
| Check | How to find it | Why |
|---|---|---|
| Mixed Helmet + Head | Both `react-helmet` and `export const Head` | Duplicate or conflicting tags. |
| No `siteUrl` | `siteMetadata` lacks `siteUrl` | Sitemap plugin and canonicals lack host. |

---

## Client-only SPA (Vite + React/Vue/Svelte, Create React App)

Signs: `index.html` with `<div id="root|app">`, no SSR entry, `react-helmet(-async)`,
`@unhead/vue`, `vue-meta`, routes via `react-router-dom`/`vue-router`.

- **Static check:** `curl -s http://localhost:<port>/some/route` (or `nseo page dist/index.html`)
  shows the same `<title>` for every route and an empty body → metadata is client-only. High for
  public marketing/content routes; low for an app behind sign-in.
- Options, in order: prerender public routes at build time (Vike, `vite-ssg` for Vue, React
  Router 7 `prerender`, `vite-plugin-prerender`-style tools); move marketing pages to a static/SSR
  site and keep the SPA under `/app`; migrate to an SSR framework.
- If staying client-only: real defaults in `index.html`, per-route head updates, static
  `public/sitemap.xml` and `public/robots.txt`, and tell the user that social previews will show the
  `index.html` defaults (most preview bots don't run JS).
- Hash routing (`/#/page`) is not indexable as separate URLs — flag it as high on public routes.

---

## Static site generators

- **Hugo:** `baseURL` in config; partial `head/seo.html`; built-in sitemap; `enableRobotsTXT = true`.
  Check: `baseURL` not `/` or `localhost`; `draft: true` content not leaking via `--buildDrafts` in the production build script.
- **Jekyll:** `url` in `_config.yml`; `jekyll-seo-tag` (`{% seo %}`) and `jekyll-sitemap`.
  Check: `{% seo %}` present in the layout and no hand-written duplicate `<title>`.
- **Eleventy:** layout `<head>` partial from front matter; sitemap template with `permalink: /sitemap.xml`.
  Check: every content collection's layout includes the head partial.

## WordPress

- If Yoast SEO, Rank Math, or another SEO plugin is active, fix it in that plugin's settings, not
  in theme code; never output a second set of meta tags.
- Otherwise `add_theme_support('title-tag')`, `wp_head` hooks, and core sitemaps (`/wp-sitemap.xml`, WP 5.5+).
- Check: *Settings → Reading → "Discourage search engines from indexing this site"* (`blog_public = 0`)
  is off in production — when on, WordPress outputs a noindex robots meta. Blocker if on in production.
- Check: theme `header.php` hard-coding `<title>` alongside `title-tag` support (duplicate titles).

## Server-rendered back ends (Rails, Django, Laravel, Express/Fastify templates, Phoenix)

- One base layout with blocks/sections for `title`, `description`, `canonical`, OG; each view fills them.
- Sitemap from a route that queries the DB and is cached (`django.contrib.sitemaps`,
  `sitemap_generator` for Rails, `spatie/laravel-sitemap` for Laravel, or a hand-written route).
- Checks: views that don't override the base title block (grep templates for the block name);
  canonical built from the request `Host` header (host-header injection and preview hosts leak
  into canonicals — build from a configured origin); missing records rendering 200.
