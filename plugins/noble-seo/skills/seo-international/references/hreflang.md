# hreflang reference

Authoritative source: Google Search Central, "Tell Google about localized versions of your
page" (developers.google.com/search/docs/specialty/international/localized-versions), and
"Managing multi-regional and multilingual sites".

## Rules

- Each version lists **itself and all other versions** (same set on every page).
- Annotations must be **reciprocal**; a pair without a return link is ignored.
- URLs are **fully qualified** (`https://...`). Alternates may be on different domains.
- Values: language code from **ISO 639-1**, optional region from **ISO 3166-1 alpha-2**,
  optional script from **ISO 15924** (`zh-Hans`, `zh-Hant`, `sr-Latn`). Case-insensitive.
- Language first; region alone is invalid. `en-UK` is wrong (`GB`); `es-419` and other UN M.49
  regions are not supported by Google; reserved codes like `EU`, `UN` are ignored.
- `x-default` = fallback for users whose language/region matches nothing (often the selector
  or the global English page). It needs no language code.
- Point hreflang only at **indexable, self-canonical, 200** URLs.
- Each localized page's canonical points to **itself**, not to another language.
- Google treats HTML, HTTP header and sitemap methods as equivalent; pick one to keep
  maintenance simple.

## Method 1: HTML `<head>`

```html
<link rel="alternate" hreflang="en-us" href="https://example.com/en-us/page" />
<link rel="alternate" hreflang="en-gb" href="https://example.com/en-gb/page" />
<link rel="alternate" hreflang="de"    href="https://example.com/de/seite" />
<link rel="alternate" hreflang="x-default" href="https://example.com/page" />
```

Must be in the raw HTML `<head>`; an invalid element earlier in `<head>` (e.g. a `<div>`
injected by a script) can end the head for parsers.

## Method 2: HTTP `Link` header (for PDFs and other non-HTML files)

```
Link: <https://example.com/en/file.pdf>; rel="alternate"; hreflang="en",
      <https://example.com/de/file.pdf>; rel="alternate"; hreflang="de"
```

Check with `nseo headers <url>`.

## Method 3: XML sitemap

```xml
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>https://example.com/en/page</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.com/en/page"/>
    <xhtml:link rel="alternate" hreflang="de" href="https://example.com/de/seite"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.com/page"/>
  </url>
  <url>
    <loc>https://example.com/de/seite</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.com/en/page"/>
    <xhtml:link rel="alternate" hreflang="de" href="https://example.com/de/seite"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.com/page"/>
  </url>
</urlset>
```

Every version gets its own `<url>` entry listing all versions. Best for large sites where
templates can't easily know all alternates. Caveat: Yandex's help says it no longer reads
hreflang from sitemaps — if Yandex is a target engine, use HTML tags (see engines.md).

## Generating sets

Generate from one source of truth (CMS translation links or a locale→URL map), never by
hand-editing pages. Verify after deploy: `nseo crawl` reciprocity report is empty, and spot
`nseo page` on each locale.

## URL structure

| Option | Example | Pros | Cons |
|---|---|---|---|
| ccTLD | `example.de` | Strongest country signal; local trust | Cost, separate domains to build authority and maintain; some ccTLDs have registration requirements |
| Subdomain | `de.example.com` | Easy to host separately | Weaker geo signal than ccTLD; still split maintenance |
| Subfolder | `example.com/de/` | One domain, simplest to maintain, shared authority | Single-server location (CDN solves speed); weaker local signal than ccTLD |
| URL parameter | `example.com?lang=de` | — | Not recommended by Google |

Google removed Search Console's International Targeting (country targeting) report in 2022;
for generic TLDs, signals come from hreflang, content, local addresses/currency and links.
Confirm in Search Central's "Managing multi-regional and multilingual sites".

## Language vs region targeting

- Same language, different countries (`en-US`, `en-GB`, `en-AU`): only worth separate pages
  if content truly differs (pricing, spelling, legal, shipping). Otherwise one `en` version.
- Language-only (`de`) covers German speakers everywhere; add `de-AT`/`de-CH` only with
  distinct pages.

## Debugging checklist

- [ ] Reciprocity: every A→B has B→A
- [ ] Self-reference present
- [ ] Codes valid (`en-GB`, not `en-UK`)
- [ ] Targets 200, indexable, self-canonical
- [ ] Same set on every version
- [ ] One method, or methods agree
- [ ] `x-default` set where a fallback exists
- [ ] Absolute `https` URLs, correctly percent-encoded
- [ ] Locale URLs reachable without IP/Accept-Language redirects
