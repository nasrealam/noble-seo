# Core Web Vitals — cause → fix

Sources: web.dev "Optimize LCP", "Optimize INP", "Optimize CLS"; framework docs. APIs and prop names
change between framework versions — check the project's installed version before writing code.

## LCP

| Sub-part / cause | Evidence | Fix |
|---|---|---|
| TTFB high (> ~0.8 s is web.dev's rough guide) | PSI "server response time", `nseo headers` timing, CDN cache MISS | Cache HTML at the edge (SSG/ISR/`s-maxage`), reduce SSR data waterfalls, remove redirects, use a CDN close to users |
| LCP resource discovered late | DevTools: image request starts after JS/CSS | Put `<img>` in server HTML; `<link rel="preload" as="image" imagesrcset=... fetchpriority="high">` if it must be CSS/JS-driven |
| LCP image lazy-loaded | `loading="lazy"` or JS lazy-loader on hero | Remove lazy on above-the-fold images |
| Low priority | Image queued behind other resources | `fetchpriority="high"` on the LCP image only |
| Heavy image | Large transfer size | Responsive `srcset`/`sizes`, AVIF/WebP, proper quality, image CDN |
| Render-blocking CSS/JS | PSI render-blocking audit | Inline critical CSS, `defer` scripts, remove unused CSS |
| Web font hides text | Text LCP waiting on font | `font-display: swap`/`optional`, preload critical font |
| Client-side rendering | Empty HTML shell | SSR/SSG main content |
| Consent banner is LCP / blocking CMP | LCP element = banner text; CMP script sync in head | Smaller/later-painting banner, async CMP, don't let banner be the largest text block |

## INP

| Cause | Evidence | Fix |
|---|---|---|
| Long tasks during load (hydration, tags) | Performance panel long tasks; RUM INP attribution `loadState` = loading | Reduce JS, code-split, server components/islands, delay non-critical tags until idle/interaction |
| Heavy event handler | RUM attribution points to a handler; long "processing duration" | Do minimal work before next paint; yield (`await scheduler.yield()` where supported, else `setTimeout(0)`); move work off main thread (Web Worker) |
| Large rendering update | Long "presentation delay" | Smaller DOM updates, `content-visibility: auto` for off-screen sections, virtualize lists |
| Huge DOM | Lighthouse DOM size audit | Paginate, virtualize, simplify markup |
| Third-party handlers on click | Tag manager click triggers | Fire tags asynchronously; audit GTM triggers on "All Clicks" |
| Consent "Accept" triggers all tags at once | Trace on click | Stagger tag initialization, load after next paint |

## CLS

| Cause | Fix |
|---|---|
| Images/videos without dimensions | `width`/`height` attributes or CSS `aspect-ratio` |
| Ads/embeds/iframes | Reserve min-height for the slot; avoid collapsing empty slots above content |
| Cookie/promo banners inserted in flow at top | `position: fixed` overlay (bottom), or reserve space in the initial HTML |
| Late content above existing content | Insert below viewport, or use placeholders/skeletons of the final size |
| Web fonts swapping with different metrics | Fallback font metric overrides (`size-adjust`, `ascent-override`, `descent-override`), framework font tooling |
| Animations of layout properties | Animate `transform`/`opacity` only |
| bfcache ineligible (back/forward reloads) | Avoid `unload` handlers, `Cache-Control: no-store` on HTML unless needed — check DevTools "Back/forward cache" panel |

## Framework table

| Framework | LCP image | Fonts | Scripts | Caching/rendering |
|---|---|---|---|---|
| Next.js (app router) | `next/image` with the priority/preload flag your version supports (`priority` in older versions; check docs for the current prop), `sizes` | `next/font` (self-hosts, metric fallbacks) | `next/script` `strategy="afterInteractive"`/`"lazyOnload"`; `@next/third-parties` for GTM/YouTube/Maps | Static/ISR by default where possible; avoid making whole layouts dynamic by reading cookies/headers |
| Nuxt | `@nuxt/image` `<NuxtImg preload fetchpriority="high">` | `@nuxt/fonts` | `useScript` (Nuxt Scripts) with triggers | `routeRules` (`swr`, `isr`, `prerender`) |
| Astro | `<Image>`/`<Picture>` from `astro:assets` with `loading="eager"` + `fetchpriority="high"` on hero | Astro fonts API / self-host | Islands (`client:idle`, `client:visible`); Partytown integration for third parties | Static by default; SSR adapters with CDN caching |
| SvelteKit | `@sveltejs/enhanced-img` | Self-host + preload | Load third parties in `onMount` after idle | `prerender`, `setHeaders` for cache-control |
| Remix / React Router | Plain `<img>` with srcset + `fetchpriority` | Self-host + `links` preload | Defer non-critical | `headers` export with `Cache-Control` |
| WordPress | Remove lazy-load from first content image (core skips the first image in many themes — verify), `fetchpriority` (core adds it in recent versions) | Self-host Google Fonts, preload | Delay JS plugins; fewer plugins | Full-page cache plugin or host cache + CDN |
| Shopify | `image_tag` with `loading: 'eager'`, `fetchpriority: 'high'`, `widths` on hero | Theme font settings; avoid extra font apps | Audit app embeds (each app script) | Shopify CDN handles static assets |

Verify each prop/API in the installed version's docs before using it.
