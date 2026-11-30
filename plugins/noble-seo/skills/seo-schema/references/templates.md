# JSON-LD templates

Replace every `<...>` with real values from the page or CMS. Delete properties you can't fill
truthfully — an absent property is better than a false one. Use absolute URLs and ISO 8601
dates with timezone (`2026-11-30T09:00:00+00:00`). Link entities with stable `@id`s so
multiple blocks on one page form one graph.

## Site-wide: Organization + WebSite (home page)

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": "https://<domain>/#organization",
      "name": "<Brand name exactly as used everywhere>",
      "legalName": "<Registered legal name>",
      "url": "https://<domain>/",
      "logo": {
        "@type": "ImageObject",
        "url": "https://<domain>/<logo>.png"
      },
      "sameAs": [
        "https://www.linkedin.com/company/<id>",
        "https://www.wikidata.org/wiki/<Qid>",
        "https://github.com/<org>"
      ],
      "contactPoint": {
        "@type": "ContactPoint",
        "contactType": "customer support",
        "email": "<support@domain>",
        "url": "https://<domain>/contact"
      }
    },
    {
      "@type": "WebSite",
      "@id": "https://<domain>/#website",
      "url": "https://<domain>/",
      "name": "<Site name>",
      "publisher": { "@id": "https://<domain>/#organization" },
      "inLanguage": "<en>"
    }
  ]
}
```

Use a more specific subtype when it is true (`Corporation`, `NGO`, `EducationalOrganization`,
`OnlineStore`; local premises → `LocalBusiness` subtype via `seo-places`). `sameAs` only to
profiles the organisation controls or authoritative records about it.

## Article / BlogPosting

```json
{
  "@context": "https://schema.org",
  "@type": "BlogPosting",
  "@id": "https://<domain>/<path>#article",
  "mainEntityOfPage": "https://<domain>/<path>",
  "headline": "<Visible H1 or title>",
  "description": "<Summary matching the page>",
  "image": ["https://<domain>/<image-1200w>.jpg"],
  "datePublished": "<ISO 8601>",
  "dateModified": "<ISO 8601 of last substantive change>",
  "author": [{
    "@type": "Person",
    "@id": "https://<domain>/authors/<slug>#person",
    "name": "<Author name>",
    "url": "https://<domain>/authors/<slug>"
  }],
  "publisher": { "@id": "https://<domain>/#organization" },
  "inLanguage": "<en>"
}
```

Use `NewsArticle` for news (see `seo-discover`). Only bump `dateModified` for real changes.

## BreadcrumbList

```json
{
  "@context": "https://schema.org",
  "@type": "BreadcrumbList",
  "itemListElement": [
    { "@type": "ListItem", "position": 1, "name": "<Home>", "item": "https://<domain>/" },
    { "@type": "ListItem", "position": 2, "name": "<Section>", "item": "https://<domain>/<section>/" },
    { "@type": "ListItem", "position": 3, "name": "<Current page>" }
  ]
}
```

Must match the visible breadcrumb trail.

## Product + Offer

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "@id": "https://<domain>/<product-path>#product",
  "name": "<Product name>",
  "description": "<Visible description>",
  "image": ["https://<domain>/<img>.jpg"],
  "sku": "<SKU>",
  "gtin13": "<GTIN if it exists>",
  "brand": { "@type": "Brand", "name": "<Brand>" },
  "offers": {
    "@type": "Offer",
    "url": "https://<domain>/<product-path>",
    "price": "<49.99>",
    "priceCurrency": "<USD>",
    "availability": "https://schema.org/InStock",
    "itemCondition": "https://schema.org/NewCondition"
  }
}
```

Add `aggregateRating`/`review` only from real, visible customer reviews. Shipping, returns,
variants (`ProductGroup`), loyalty pricing → `seo-commerce`.

## ProfilePage (author / about person)

```json
{
  "@context": "https://schema.org",
  "@type": "ProfilePage",
  "mainEntity": {
    "@type": "Person",
    "@id": "https://<domain>/authors/<slug>#person",
    "name": "<Name>",
    "jobTitle": "<Role>",
    "image": "https://<domain>/<photo>.jpg",
    "worksFor": { "@id": "https://<domain>/#organization" },
    "sameAs": ["https://www.linkedin.com/in/<id>", "https://<personal-site>"]
  }
}
```

## Event

```json
{
  "@context": "https://schema.org",
  "@type": "Event",
  "name": "<Event name>",
  "startDate": "<ISO 8601>",
  "endDate": "<ISO 8601>",
  "eventStatus": "https://schema.org/EventScheduled",
  "location": {
    "@type": "Place",
    "name": "<Venue>",
    "address": {
      "@type": "PostalAddress",
      "streetAddress": "<street>", "addressLocality": "<city>",
      "postalCode": "<zip>", "addressCountry": "<ISO 3166-1 alpha-2>"
    }
  },
  "image": ["https://<domain>/<img>.jpg"],
  "description": "<Description>",
  "offers": {
    "@type": "Offer", "url": "https://<tickets>", "price": "<30>",
    "priceCurrency": "<USD>", "availability": "https://schema.org/InStock",
    "validFrom": "<ISO 8601>"
  },
  "organizer": { "@type": "Organization", "name": "<Organizer>", "url": "https://<organizer>" }
}
```

Google removed its online-event properties from the Event docs in June 2025; check the Event
doc before marking up virtual events.

## SoftwareApplication

```json
{
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "name": "<App name>",
  "operatingSystem": "<Windows, macOS, Android>",
  "applicationCategory": "<DeveloperApplication>",
  "offers": { "@type": "Offer", "price": "0", "priceCurrency": "USD" },
  "aggregateRating": { "@type": "AggregateRating", "ratingValue": "<4.6>", "ratingCount": "<120>" }
}
```

Rating must come from real, visible ratings. Store listings themselves → `seo-apps`.

## JobPosting

```json
{
  "@context": "https://schema.org",
  "@type": "JobPosting",
  "title": "<Job title>",
  "description": "<HTML description as shown>",
  "datePosted": "<YYYY-MM-DD>",
  "validThrough": "<ISO 8601>",
  "employmentType": "FULL_TIME",
  "hiringOrganization": { "@type": "Organization", "name": "<Company>", "sameAs": "https://<domain>/", "logo": "https://<domain>/<logo>.png" },
  "jobLocation": { "@type": "Place", "address": { "@type": "PostalAddress", "addressLocality": "<city>", "addressRegion": "<region>", "addressCountry": "<CC>" } },
  "baseSalary": { "@type": "MonetaryAmount", "currency": "<USD>", "value": { "@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitText": "YEAR" } }
}
```

Remove expired postings or set `validThrough` in the past. Job posting pages are one of the
two cases where Google's Indexing API is allowed (→ `seo-indexing`).

## DiscussionForumPosting

```json
{
  "@context": "https://schema.org",
  "@type": "DiscussionForumPosting",
  "headline": "<Thread title>",
  "text": "<First post text>",
  "url": "https://<domain>/<thread>",
  "datePublished": "<ISO 8601>",
  "author": { "@type": "Person", "name": "<username>", "url": "https://<domain>/u/<username>" },
  "comment": [{
    "@type": "Comment",
    "text": "<Reply text>",
    "datePublished": "<ISO 8601>",
    "author": { "@type": "Person", "name": "<username>" }
  }]
}
```

## FAQPage (no Google rich result)

Google stopped showing FAQ rich results in May 2026. Keep or add `FAQPage` only if the page
really is a list of questions and answers and you want other consumers to parse it; tell the
user it will not produce a Google rich result.

## Recipe, VideoObject, LocalBusiness, Course list, Vacation rental

Use the examples in each feature's Google doc; owner skills: VideoObject → `seo-media`,
LocalBusiness → `seo-places`.
