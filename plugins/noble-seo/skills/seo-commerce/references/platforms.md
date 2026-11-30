# Platform specifics — Shopify and WooCommerce

Verify against the store's actual theme/plugins; behavior depends on theme and app versions.

## Shopify

| Topic | What to check / do |
|---|---|
| Duplicate product paths | Products are reachable at `/products/{handle}` and collection-scoped `/collections/{c}/products/{handle}`. Shopify canonicalizes the scoped path to `/products/{handle}`; many themes still *link* the scoped path. Edit the product-card snippet so links use `{{ product.url }}` (not `{{ product.url | within: collection }}`) |
| Variants | Variant URLs are `/products/{handle}?variant={id}`. Feed `link` for a variant must use this form; structured data should describe the selected variant or use `ProductGroup` |
| Structured data | Many themes output Product JSON-LD in `main-product.liquid` or via `{{ product | structured_data }}`; apps may add a second copy. Look for duplicate/conflicting `Product` blocks and remove one source. JSON `price` must be a plain number string from the selected variant — e.g. `{{ variant.price | money_without_currency | remove: ',' }}` — check the store's money format so no thousands separators or symbols leak in |
| robots.txt | Editable via `templates/robots.txt.liquid`. Default rules block cart/checkout/search and some filter params; extend rather than replace, using Liquid's `robots.default_groups` |
| Sitemaps | Auto-generated at `/sitemap.xml` (index with products/collections/pages/blogs). Not directly editable; control inclusion via publishing status / `seo.hidden` metafield (hides from sitemap and adds noindex) |
| Faceted filters | Storefront filtering uses `filter.v.*`/`filter.p.*` params; consider robots rules for multi-filter combinations |
| Feed | Google & YouTube sales channel app syncs products to Merchant Center; check its product status page for sync errors. GTIN = variant *barcode* field; brand = *vendor* — fill these in the admin |
| Markets / multi-currency | Each market's price/currency on the page must match what the feed submits for that country |
| Out of stock | Theme setting decides whether sold-out products show; keep URLs live with `OutOfStock` rather than unpublishing temporarily |

## WooCommerce

| Topic | What to check / do |
|---|---|
| Structured data | WooCommerce core outputs Product JSON-LD; SEO plugins (Yoast WooCommerce SEO, Rank Math) may replace or duplicate it. Ensure one coherent graph. Missing `brand`/`gtin` are common — Woo has a GTIN/UPC/EAN/ISBN field in recent versions; brands via Woo Brands or the SEO plugin |
| Feed | "Google for WooCommerce" (formerly Google Listings & Ads; plugin slug `google-listings-and-ads`) syncs products to Merchant Center; recent versions use Google's Merchant API. Other feed plugins export XML/TSV |
| Variable products | Each variation has its own price/stock; variation URLs use attribute params (e.g. `?attribute_pa_color=red`). Feed `link` must preselect the variation |
| Faceted navigation | Layered-nav widgets create `?filter_color=red&query_type_color=or`; block multi-filter combos in robots.txt or the plugin's settings |
| Pagination | `/shop/page/2/` style; ensure self-canonical (some SEO plugin settings canonicalize to page 1 — check) |
| Attribute archives | `/pa_color/red/` taxonomy archives are often thin — `noindex` or disable archives unless they're curated landing pages |
| Caching | Page caches can serve stale price/stock in JSON-LD; exclude product JSON-LD fragments or purge cache on stock change |

## Headless / custom (Next.js commerce, Hydrogen, etc.)

- Render JSON-LD on the server from the same data object as the visible price.
- Per-request pricing (geo/currency) must still be consistent for the URL Googlebot fetches;
  don't vary price by user agent.
- Use `revalidate`/ISR intervals short enough that stock changes reach the HTML before the feed's next fetch.
