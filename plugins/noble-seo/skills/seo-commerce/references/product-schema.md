# Product structured data — snippets

Sources (Search Central, read Nov 2026): "Merchant listing structured data", "Product snippet
structured data", "Product variant structured data", "Merchant return policy", "Merchant shipping
policy". Re-check the required/recommended lists there before relying on edge cases.

## Required vs recommended (merchant listing)

| Type | Required | Recommended (main ones) |
|---|---|---|
| `Product` | `name`, `image`, `offers` | `brand.name`, `description`, `gtin`/`gtin8`/`gtin12`/`gtin13`/`gtin14` or `isbn`, `mpn`, `sku`, `color`, `size`, `material`, `pattern`, `audience`, `aggregateRating`, `review`, `inProductGroupWithID`, `isVariantOf`, `hasCertification`, `hasAdultConsideration`, `category` |
| `Offer` | `price` (or `priceSpecification.price`), `priceCurrency` (or `priceSpecification.priceCurrency`) | `availability`, `itemCondition`, `hasMerchantReturnPolicy`, `shippingDetails`, `priceValidUntil`, `url`, `validFrom`, `validThrough` |
| `OfferShippingDetails` | `deliveryTime`, `shippingDestination`, `shippingRate` (`currency` + `value` or `maxValue`) | — |
| `MerchantReturnPolicy` | `applicableCountry`, `returnPolicyCategory` (org-level may use `merchantReturnLink` instead) | `merchantReturnDays` (required for a finite window), `returnFees`, `returnMethod`, `returnShippingFeesAmount` (required when fees = `ReturnShippingFees`), `returnPolicyCountry` |

Product snippets (review pages, no purchase) require `name` plus one of `review`,
`aggregateRating`, or `offers`.

## Single product page

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "Trail Runner 2 — Men's Running Shoe",
  "image": ["https://shop.example.com/img/tr2-1x1.jpg", "https://shop.example.com/img/tr2-4x3.jpg", "https://shop.example.com/img/tr2-16x9.jpg"],
  "description": "Lightweight trail running shoe with a 6 mm drop.",
  "sku": "TR2-BLK-42",
  "gtin13": "0123456789012",
  "brand": { "@type": "Brand", "name": "Example Run" },
  "offers": {
    "@type": "Offer",
    "url": "https://shop.example.com/products/trail-runner-2?variant=4201",
    "price": "129.00",
    "priceCurrency": "EUR",
    "availability": "https://schema.org/InStock",
    "itemCondition": "https://schema.org/NewCondition",
    "shippingDetails": { "@id": "https://shop.example.com/shipping#policy" },
    "hasMerchantReturnPolicy": { "@id": "https://shop.example.com/returns#policy" }
  },
  "aggregateRating": { "@type": "AggregateRating", "ratingValue": "4.6", "reviewCount": "89" }
}
</script>
```

Only include `aggregateRating`/`review` when the reviews are genuine, collected for this product,
and visible on the page. Google's docs show referencing a global shipping policy from an Offer with
`"shippingDetails": {"@type": "OfferShippingDetails", "hasShippingService": {"@id": "..."}}` —
use that exact shape if you point to an organization-level `ShippingService`; confirm in the
merchant listing doc.

## Organization-level policies (one place, usually the About/Policies page)

```json
{
  "@context": "https://schema.org",
  "@type": "OnlineStore",
  "@id": "https://shop.example.com/#org",
  "name": "Example Run",
  "url": "https://shop.example.com/",
  "hasMerchantReturnPolicy": {
    "@type": "MerchantReturnPolicy",
    "@id": "https://shop.example.com/returns#policy",
    "applicableCountry": ["DE", "AT"],
    "returnPolicyCountry": "DE",
    "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
    "merchantReturnDays": 30,
    "returnMethod": "https://schema.org/ReturnByMail",
    "returnFees": "https://schema.org/FreeReturn"
  },
  "hasShippingService": {
    "@type": "ShippingService",
    "@id": "https://shop.example.com/shipping#policy",
    "shippingConditions": {
      "@type": "ShippingConditions",
      "shippingDestination": { "@type": "DefinedRegion", "addressCountry": "DE" },
      "shippingRate": { "@type": "MonetaryAmount", "value": 4.95, "currency": "EUR" },
      "transitTime": {
        "@type": "ServicePeriod",
        "duration": { "@type": "QuantitativeValue", "minValue": 1, "maxValue": 3, "unitCode": "DAY" }
      }
    },
    "handlingTime": {
      "@type": "ServicePeriod",
      "duration": { "@type": "QuantitativeValue", "minValue": 0, "maxValue": 1, "unitCode": "DAY" }
    }
  }
}
```

`ShippingService` / `hasShippingService` was added to Google's docs in November 2025; validate the
exact nesting (`shippingConditions`, `handlingTime`, `transitTime`) against the current
"Merchant shipping policy" doc and the Rich Results Test before shipping.

## Variants (ProductGroup)

```json
{
  "@context": "https://schema.org",
  "@type": "ProductGroup",
  "name": "Trail Runner 2",
  "productGroupID": "TR2",
  "brand": { "@type": "Brand", "name": "Example Run" },
  "url": "https://shop.example.com/products/trail-runner-2",
  "variesBy": ["https://schema.org/color", "https://schema.org/size"],
  "hasVariant": [
    {
      "@type": "Product",
      "sku": "TR2-BLK-42",
      "gtin13": "0123456789012",
      "name": "Trail Runner 2 — Black, EU 42",
      "color": "Black",
      "size": "42",
      "image": "https://shop.example.com/img/tr2-black.jpg",
      "offers": {
        "@type": "Offer",
        "url": "https://shop.example.com/products/trail-runner-2?variant=4201",
        "price": "129.00",
        "priceCurrency": "EUR",
        "availability": "https://schema.org/InStock"
      }
    }
  ]
}
```

- `variesBy` values Google lists: `color`, `size`, `suggestedAge`, `suggestedGender`, `material`,
  `pattern` (as full `https://schema.org/...` URLs).
- **Single-page variants** (selector on one URL): one canonical URL for the group; `ProductGroup.url`
  is that URL without variant selectors.
- **Multi-page variants** (each variant its own URL): no `ProductGroup.url`; each page carries
  complete markup for what it shows, using `isVariantOf` / `inProductGroupWithID`.
- Every variant must be preselectable by a distinct URL showing the right image, price, availability.

## Availability values

`https://schema.org/` + `InStock`, `OutOfStock`, `BackOrder`, `PreOrder`, `PreSale`,
`Discontinued`, `LimitedAvailability`, `InStoreOnly`, `OnlineOnly`, `SoldOut`, `MadeToOrder`.
Feed values are a smaller set (`in_stock`, `out_of_stock`, `preorder`, `backorder`); map consistently.
