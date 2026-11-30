# LocalBusiness structured data

Source: Search Central, "Local business (LocalBusiness) structured data". Required: `name`,
`address`. Recommended: `telephone`, `url`, `geo`, `openingHoursSpecification`, `priceRange`,
`department`, `menu`/`servesCuisine` (food), `aggregateRating`/`review` (only for sites that review
*other* businesses).

## One location page

Use the most specific subtype (`Dentist`, `AutoRepair`, `Restaurant`, `HardwareStore`, ...).

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "AutoRepair",
  "@id": "https://example.com/locations/springfield#business",
  "name": "Example Auto Care Springfield",
  "url": "https://example.com/locations/springfield",
  "telephone": "+1-217-555-0142",
  "image": ["https://example.com/img/springfield-front.jpg"],
  "priceRange": "$$",
  "address": {
    "@type": "PostalAddress",
    "streetAddress": "120 Main St, Suite 4",
    "addressLocality": "Springfield",
    "addressRegion": "IL",
    "postalCode": "62701",
    "addressCountry": "US"
  },
  "geo": { "@type": "GeoCoordinates", "latitude": 39.7990, "longitude": -89.6440 },
  "openingHoursSpecification": [
    { "@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday","Tuesday","Wednesday","Thursday","Friday"], "opens": "08:00", "closes": "18:00" },
    { "@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "09:00", "closes": "13:00" }
  ],
  "areaServed": [{ "@type": "City", "name": "Springfield" }, { "@type": "City", "name": "Chatham" }],
  "parentOrganization": { "@id": "https://example.com/#org" },
  "sameAs": ["https://www.facebook.com/examplespringfield"]
}
</script>
```

Hours rules from Google's doc: omit `validFrom`/`validThrough` for year-round hours; 24 hours =
`opens 00:00`, `closes 23:59`; closed all day = `opens` and `closes` both `00:00`; seasonal hours
use `validFrom`/`validThrough` (YYYY-MM-DD); past-midnight hours go in a single
`OpeningHoursSpecification`.

## Service-area business (address hidden on GBP)

The website may still show a business address if it's public; if the address is private (home
base), omit `streetAddress` but keep locality/region/country, and describe `areaServed`. Never
publish a home address the owner hid on purpose.

## Departments

```json
"department": [{
  "@type": "Pharmacy",
  "name": "Example Market Springfield Pharmacy",
  "telephone": "+1-217-555-0150",
  "openingHoursSpecification": [ ... ]
}]
```

Name departments as `{store name} {department name}` unless explicitly branded; define only the
properties that differ from the main store.

## Multi-location brand

- Home page: `Organization` (`@id` `/#org`) with logo, `sameAs`, contact points — not a LocalBusiness
  with one arbitrary address.
- Each location page: its own LocalBusiness with `parentOrganization` → `/#org`.
- Store locator page: an `ItemList` of location URLs is optional; the crawlable list of links is what matters.

## Generating from data (Next.js example)

```tsx
// app/locations/[slug]/page.tsx (server component)
import { getLocation } from '@/lib/locations' // same source as footer/contact page

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  const loc = await getLocation(slug)
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': loc.schemaType,
    '@id': `${loc.url}#business`,
    name: loc.name,
    url: loc.url,
    telephone: loc.phoneE164,
    address: { '@type': 'PostalAddress', ...loc.address },
    geo: { '@type': 'GeoCoordinates', latitude: loc.lat, longitude: loc.lng },
    openingHoursSpecification: loc.hours,
  }
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, '\\u003c') }} />
      {/* visible NAP rendered from the same `loc` object */}
    </>
  )
}
```
