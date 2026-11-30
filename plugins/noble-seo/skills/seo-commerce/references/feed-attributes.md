# Merchant Center feed attributes — checklist

Source: Google Merchant Center Help, "Product data specification" (support.google.com/merchants/answer/7052112).
Limits below were read from that page in Nov 2026 — confirm there before quoting them to a user,
because Google updates the spec regularly.

## Required / conditional

| Attribute | When required | Format / limit | Common errors |
|---|---|---|---|
| `id` | Always | Max 50 chars; stable forever | IDs change on re-import → history and approvals lost |
| `title` (or `structured_title`) | Always | Max 150 chars | Promotional text ("FREE SHIPPING!"), ALL CAPS, missing variant attributes (color/size) |
| `description` (or `structured_description`) | Always | Max 5000 chars | Copy of title; HTML/boilerplate; links to other stores |
| `link` | Always | Landing page URL on a verified/claimed domain | Redirects, `noindex`, wrong variant, tracking params that 404 |
| `image_link` | Always | Main image URL | Placeholder images, watermarks, promo overlays, too small |
| `availability` | Always | `in_stock`, `out_of_stock`, `preorder`, `backorder` | Differs from landing page |
| `availability_date` | When `preorder` (and recommended for `backorder`) | ISO 8601 | Missing |
| `price` | Always | Number + ISO 4217 currency, e.g. `15.00 USD` | Differs from landing page; tax handling wrong for the country |
| `brand` | New products, except movies, books, musical recordings | Max 70 chars | Store name used as brand for third-party goods |
| `gtin` | Whenever the manufacturer assigned one (strongly recommended) | Max 14 digits per value | Invented/placeholder GTINs, wrong check digit |
| `mpn` | Only when no GTIN exists | Max 70 chars | Internal SKU used for a product that has a GTIN |
| `condition` | Used or refurbished items (optional for new) | `new`, `refurbished`, `used` | Missing for used goods |
| `identifier_exists` | Set `no` only in Google's listed cases (custom/handmade, some media, products with no brand/GTIN) | `yes`/`no` | Set `no` globally to suppress warnings |

## Commonly needed

| Attribute | Use |
|---|---|
| `sale_price`, `sale_price_effective_date` | Sales; landing page must show the sale price in that window |
| `item_group_id` | Groups variants; each variant has its own `id` and variant attributes |
| `color`, `size`, `gender`, `age_group`, `material`, `pattern` | Required for some apparel categories in some countries — confirm in the spec for the target country |
| `shipping`, `shipping_weight` | Per-item shipping when account-level settings don't cover it |
| `google_product_category` | Optional generally; mandated for some categories |
| `product_type` | Your own taxonomy; useful for campaign/report grouping |
| `additional_image_link` | Extra angles, lifestyle shots |
| `unit_pricing_measure` / `unit_pricing_base_measure` | Required in some countries for some goods (e.g. EU unit pricing) — confirm per country |

## Free listings

- Free listings (Shopping tab and other Google surfaces) need a Merchant Center account with
  products eligible for the free listings destination. Confirm current eligibility in Merchant
  Center Help, "About free listings".
- Separately, merchant listing structured data on the website makes product pages eligible for
  merchant listing experiences in Search even without a feed. Do both when possible.
- Since late 2025 sites recognized as online merchants can also set shipping and return policies
  in Search Console (*Settings → Shopping → Shipping and returns*) without a Merchant Center
  account. If a Merchant Center account exists it must be associated with the Search Console property,
  and policies created in Merchant Center are managed only there.

## Automatic item updates

Merchant Center can update price/availability from the landing page's structured data when they
disagree with the feed ("automatic item updates"). It is a safety net, not a fix — the feed should
still be correct. Requires valid, server-rendered structured data.

## Diagnostics export

Merchant Center → Products → (needs attention / diagnostics) → download. Group issues by
`issue type`, count affected items, and list 3 example IDs per issue in the report.
