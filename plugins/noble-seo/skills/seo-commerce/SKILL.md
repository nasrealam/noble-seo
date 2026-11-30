---
name: seo-commerce
description: Audits and fixes ecommerce search visibility — Google Merchant Center product feeds (required attributes, GTIN/MPN/brand, price and availability matching the landing page), free listings, Product/Offer/ProductGroup merchant listing structured data, return and shipping policies (offer-level, organization-level, Search Console settings), product variants, faceted navigation crawl traps, category pagination, and out-of-stock or discontinued products, with Shopify and WooCommerce specifics. Use when the user mentions "Merchant Center", "product feed", "Google Shopping", "free listings", "product schema", "merchant listing", "price mismatch", "GTIN", "variants", "faceted navigation", "filter URLs", "out of stock", "discontinued products", "Shopify SEO", or "WooCommerce SEO".
---

# seo-commerce — product feeds, product schema, and store crawlability

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

Hand off: general JSON-LD validation → `seo-schema`; sitemaps/robots strategy → `seo-indexing`;
site-wide crawl → `seo-audit`; product images and video → `seo-media`; page speed → `seo-performance`.

## The consistency rule

Google cross-checks **three sources** for every product: the feed (Merchant Center), the
structured data on the landing page, and the visible page. Price, currency, availability,
condition and identifiers must agree across all three for the country/locale being served.
Mismatches cause item disapprovals and lost rich results. Most fixes in this skill come back to this.

## 1. Detect

1. `nseo detect .` — platform (Shopify theme, WooCommerce/WordPress, Next.js commerce, Magento, custom).
2. Find product, category and search templates: `nseo routes .` or theme files
   (`templates/product.*.json`, `sections/main-product.liquid` on Shopify; `single-product.php`,
   `woocommerce/` overrides on WordPress).
3. Find the feed source: Merchant Center data source type (platform app/API, scheduled file,
   Google Sheet, or automatic feed from the website). Ask the user if not visible in the repo.
4. Collect 10–20 sample URLs: in-stock, out-of-stock, on-sale, variant products, a discontinued
   product, 3 category pages, 2 filtered category URLs, a paginated page 2.

## 2. Audit

### 2a. Landing pages and structured data

For each sample product URL:

```
python ".../nseo.py" page https://shop.example.com/products/widget --ua googlebot
python ".../nseo.py" page https://shop.example.com/products/widget --ua browser
```

Check:
- JSON-LD `Product` present in the **server HTML** (not only injected by JS after load). Compare
  googlebot vs browser output; JS-only markup is fetched later and is less reliable for fast-changing prices.
- Merchant listing required fields: `Product.name`, `Product.image`, `Product.offers`;
  `Offer.price` (or `priceSpecification.price`) and `Offer.priceCurrency`. Recommended: `availability`,
  `itemCondition`, `brand.name`, a `gtin*`, `mpn`, `sku`, `hasMerchantReturnPolicy`, `shippingDetails`,
  `aggregateRating`/`review` (genuine, visible on page). Full list and snippets: `references/product-schema.md`.
- `price` in structured data == visible price == feed price, same currency, no thousands separators
  in the JSON value (`"1299.00"`, not `"1,299.00"`).
- `availability` is a full schema.org URL (`https://schema.org/InStock`) and matches the buy button state.
- Product snippet vs merchant listing: pages where the product **can be bought** qualify for merchant
  listing experiences; review/editorial pages only for product snippets. Don't add `offers` to
  pages where nothing can be purchased.

### 2b. Feed

Ask for a feed export (TSV/XML/Sheet) or the Merchant Center diagnostics CSV. Check against
`references/feed-attributes.md`:
- Required on every item: `id`, `title`, `description`, `link`, `image_link`, `availability`, `price`.
- `brand` for new products (except movies, books, music recordings); `gtin` for any product that has
  one; `mpn` when no GTIN exists; `condition` for used/refurbished. `identifier_exists=no` only in the
  cases Google lists — never as a shortcut to avoid finding real GTINs.
- `link` points at the canonical, indexable landing page (`nseo headers URL` → 200, no redirect chain,
  no `noindex`), with the variant preselected if the item is a variant.
- `image_link` is the main product image, not a placeholder, no promotional overlays or watermarks.
- `availability` and `price` match the landing page (run the Step 2a check on 10 random feed items).

### 2c. Faceted navigation, pagination, internal search

```
python ".../nseo.py" crawl https://shop.example.com/collections/shoes --max 300
python ".../nseo.py" robots https://shop.example.com --test "/collections/shoes?color=red" "/search?q=x"
```

Flag:
- Filter/sort parameters producing unbounded URL combinations that are crawlable and not blocked
  (crawl output: many near-duplicate titles under one category, parameter permutations).
- Empty filter combinations returning 200 with "no products" instead of 404.
- Internal search result pages crawlable/indexable (`/search?q=`).
- Pagination: page 2+ canonicalized to page 1 (wrong — hides deeper products), or "load more"
  without crawlable `<a href="?page=2">` links. Google does not use `rel=next/prev`; each page
  should be self-canonical and linked with plain anchors.

Decision table: `references/faceted-navigation.md`.

### 2d. Stock lifecycle

| Situation | Correct handling | Flag if |
|---|---|---|
| Temporarily out of stock | Keep 200, keep indexable, `availability: OutOfStock` (or `BackOrder`/`PreOrder` with date), show restock info/alternatives | Page 404s, redirects, or still says `InStock` |
| Seasonal/recurring product | Keep the URL year-round, update availability | URL deleted and recreated each season |
| Permanently discontinued, close replacement exists | 301 to the replacement product | Redirect to home page or category (often treated as soft 404) |
| Permanently discontinued, no replacement | 404 or 410; or keep a 200 info page if it still earns links/traffic, with `Discontinued` availability and alternatives | Thin 200 "not found" page (soft 404) |
| Product moved category | Canonical product URL shouldn't change; if it does, 301 | Category-path URLs creating duplicates |

## 3. Fix

Write fixes in the platform's native layer — see `references/platforms.md` for Shopify and
WooCommerce specifics. Priorities:

1. Make price/availability in structured data come from the **same variable** that renders the
   visible price (no hard-coded or cached JSON-LD).
2. Add missing identifiers (`gtin`, `mpn`, `brand`) from the product database, not invented.
3. Add an organization-level return policy and shipping policy (`hasMerchantReturnPolicy`,
   `hasShippingService` on `Organization`/`OnlineStore`) when the store has one standard policy, or
   configure them in Search Console *Settings → Shopping → Shipping and returns* / Merchant Center.
   Offer-level markup overrides it when products differ. Precedence (strongest first): Merchant Center
   feed attributes → Content/Merchant API settings → Merchant Center or Search Console settings →
   product-level markup → organization-level markup.
4. Variants: `ProductGroup` + `hasVariant` (or `isVariantOf`), `productGroupID`, `variesBy`; each
   variant preselectable by a distinct URL (e.g. `?variant=123`). Snippets: `references/product-schema.md`.
5. Faceted navigation: apply the decision table; show the robots.txt/canonical diff to the user
   before writing it.

Never change robots.txt, canonicals, redirects or `noindex` without showing the diff and getting OK.
Never edit the live Merchant Center account or submit feeds without the user's OK.

## 4. Verify

- Re-run `nseo page` on the sample URLs; confirm the JSON-LD values equal the visible values.
- Validate with Google's Rich Results Test (merchant listing / product snippet) and the Schema
  Markup Validator; record the URL tested and result.
- In Search Console: *Shopping* reports (Merchant listings, Product snippets) and, when linked,
  Merchant Center *Products → Diagnostics* — compare item issues before vs after; disapprovals clear
  only after Google recrawls the page and the feed is reprocessed.
- `nseo crawl` again: filter URL count dropped, no new 404s on real products, no redirect chains.

## Severity

- **blocker** — product pages `noindex`/blocked/canonicalized away; feed account suspended (e.g.
  misrepresentation); whole catalog disapproved for price/availability mismatch.
- **high** — structured data price/availability differs from page or feed; missing GTIN/brand on
  products that have them; variants not addressable by URL; infinite faceted URLs crawled.
- **medium** — no return/shipping policy anywhere; out-of-stock pages redirected; page 2+
  canonicalized to page 1; internal search pages indexable.
- **low** — missing recommended properties (`sku`, `color`, `size`), titles not front-loading
  brand/type/attributes, image quality.

## Output

1. Platform, feed source, and the sample URL set.
2. Consistency matrix: for each sampled product — page price/availability vs JSON-LD vs feed, with evidence.
3. Feed findings by attribute (counts and example IDs), from the export or Diagnostics CSV.
4. Structured data findings per template with `nseo page` evidence and Rich Results Test outcome.
5. Faceted navigation/pagination findings with crawl evidence and the chosen strategy.
6. Stock lifecycle handling per case.
7. Diffs applied or proposed, plus what remains for the user to do in Merchant Center / Search Console.
