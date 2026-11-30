# Injecting JSON-LD per framework

Goal: JSON-LD present in the server-rendered HTML, serialized safely, one graph per entity.
Check the installed framework version first (`nseo detect`), and read its docs for that
version — APIs below are the common patterns, not a substitute for the version's docs.

**Safe serialization (all JS frameworks):** `JSON.stringify(data).replace(/</g, '\\u003c')`
so that a `</script>` inside a string can't break out of the tag.

## Next.js (App Router)

```tsx
export default function Page({ product }) {
  const jsonLd = { "@context": "https://schema.org", "@type": "Product", name: product.name /* ... */ };
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
      />
      {/* page */}
    </>
  );
}
```

Render it in a Server Component so it lands in the initial HTML. Pages Router: same `<script>`
inside `next/head` or the page body. Types: the `schema-dts` package gives TypeScript types.

## Nuxt 3

```ts
useHead({
  script: [{ type: 'application/ld+json', innerHTML: JSON.stringify(jsonLd) }]
})
```

Or the `nuxt-schema-org` module. Verify it renders server-side (`nuxi generate` output or SSR).
Confirm the property name (`innerHTML` vs `children`/`textContent`) for the installed
`@unhead` version.

## Astro

```astro
<script type="application/ld+json" set:html={JSON.stringify(jsonLd)} />
```

## SvelteKit

```svelte
<svelte:head>
  {@html `<script type="application/ld+json">${JSON.stringify(jsonLd).replace(/</g, '\\u003c')}</script>`}
</svelte:head>
```

## Remix / React Router (framework mode)

Render the `<script type="application/ld+json">` in the route component (same pattern as
Next.js), or return it from the route's `meta` export using the `"script:ld+json"` descriptor
where supported by the installed version.

## Gatsby

Use the Head API (`export const Head = () => <script type="application/ld+json">{JSON.stringify(jsonLd)}</script>`).

## Angular (SSR)

Inject a `<script type="application/ld+json">` via `Renderer2` / `DOCUMENT` in a service run
during server render; verify in the prerendered HTML.

## WordPress

Yoast SEO, Rank Math and AIOSEO already output an `@graph` (Organization/WebSite/WebPage/
Article/Breadcrumb). Configure the plugin and extend its graph via its filters rather than
adding a second block; disable theme-level schema if it duplicates the plugin. Verify with
`nseo page` that only one Organization exists.

## Shopify

Most themes output `Product` and `Organization`. Edit the theme's existing snippet rather than
adding an app that emits a second `Product` block. Check the `structured_data` Liquid filter
output and any review apps that inject `AggregateRating`.

## Static HTML / other SSGs (Hugo, Jekyll, Eleventy)

Put the `<script type="application/ld+json">` in the layout/partial, filling values from front
matter. Hugo: use `jsonify` / `safeJS`; Jekyll: `jsonify`; Eleventy: a JSON filter — so strings
are escaped correctly.

## Verify

`nseo page <built-file.html>` or the deployed URL: JSON-LD parsed, expected `@type`s present,
no duplicate entities.
