---
name: seo-places
description: Audits and improves local and maps visibility — Google Business Profile, Apple Business (formerly Apple Business Connect; Apple Maps, Siri, Spotlight), Bing Places, NAP (name, address, phone) consistency across the website, profiles and citations, review strategy that stays within each platform's policies, LocalBusiness structured data, location pages for multi-location businesses, and service-area businesses. Use when the user mentions "Google Business Profile", "GBP", "Google Maps listing", "local pack", "Apple Maps", "Apple Business Connect", "Bing Places", "NAP consistency", "citations", "local SEO", "reviews", "store locator", "location pages", "multi-location", or "service area business".
---

# seo-places — maps profiles, NAP, reviews, location pages

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

Hand off: generic JSON-LD validation → `seo-schema`; location-page copy quality → `seo-content`;
multi-country locations → `seo-international`; crawl of the store locator → `seo-audit`.

Profiles live in accounts you can't see. Ask the user for exports/screenshots or have them read
values to you. Never log into, edit, or post on any profile, reply to reviews, or contact
directories yourself — draft the change and let the user apply it.

## 1. Detect — what kind of local business is this?

| Type | Signals | Profile model |
|---|---|---|
| **Storefront** | Customers visit an address during staffed hours | One profile per location, address shown |
| **Service-area business (SAB)** | Staff travel to customers (plumber, cleaner, mobile vet) | One profile per base, **address hidden**, service area set |
| **Hybrid** | Storefront *and* travels (auto shop + roadside) | Address shown *and* service area |
| **Multi-location brand** | 2+ storefronts | One profile + one location page per location, consistent naming |
| **Online-only** | No in-person contact | Not eligible for a Google Business Profile — use Organization schema, not LocalBusiness |
| **Virtual office / mailbox / P.O. box** | No staffed premises | Not eligible — flag as policy risk if a profile exists |

Then in the repo: `nseo detect .` and `nseo routes .` to find location pages / store locator
(`/locations/[slug]`, `/stores/`, a JSON store list). Note where NAP is rendered (footer,
contact page, schema) — ideally from one data source.

## 2. Audit

### 2a. Build the NAP source of truth

Create a table (one row per location): legal-but-public name exactly as on signage, street
address in the postal format of the country, primary phone (local number, not a call-tracking
number unless it's the one shown everywhere), website URL (location page, not home page for
multi-location), hours, primary category. Get it from the user, not from scraping profiles.

### 2b. Website

For each location page and the contact page:

```
python ".../nseo.py" page https://example.com/locations/springfield
```

Check:
- NAP on the page matches the source of truth character-for-character in meaning (suite
  numbers, abbreviations used consistently, same phone).
- `LocalBusiness` (most specific subtype) JSON-LD with `name`, `address` (required), plus
  `telephone`, `url`, `geo`, `openingHoursSpecification`, `image`, `priceRange` where relevant.
  Snippets and rules: `references/localbusiness-schema.md`.
- No `aggregateRating`/`review` markup about the business itself (Google only supports these on
  LocalBusiness when the site reviews *other* businesses).
- Each location page is indexable, self-canonical, linked from a crawlable locator (plain `<a href>`
  list, not only a JS map), and listed in the sitemap.
- Location pages are genuinely distinct (staff, directions, parking, local services, photos,
  hours) — not a city-name swap of one template. City-swap pages for places with no presence are
  doorway pages (spam policy risk).
- Embedded map and click-to-call `tel:` link present; hours on page match profiles.

### 2c. Profiles

Walk the user through each platform's checklist in `references/platform-checklists.md`
(Google Business Profile, Apple Business, Bing Places). Key policy checks for Google (from
"Guidelines for representing your business on Google"):
- Business name = real-world name; no keywords, locations, taglines, phone numbers stuffed in.
- Most specific primary category; as few additional categories as accurately describe the business.
- SABs hide their address; service area roughly within ~2 hours' driving of the base.
- One profile per real location; departments/practitioners only per the guideline's rules.
- Website link → the matching location page; UTM parameters are fine for tracking.

### 2d. Citations

Check the top data sources and directories for the country (data aggregators, major review
sites, industry directories, chamber/association listings). For each, record listed name,
address, phone, URL. Flag: old addresses after a move, old phone numbers, duplicates,
wrong categories. Prioritize by how prominent the source is for the query, not by count —
a handful of accurate high-quality citations beats hundreds of junk ones.

### 2e. Reviews

Audit the review *process*, not just the rating:

| Practice | Google Maps policy | Verdict |
|---|---|---|
| Asking every customer for an honest review (email, receipt, QR code) | Allowed | Do it |
| Incentives (discounts, entries, gifts) for reviews or for changing/removing a negative one | Prohibited | Stop |
| Review gating (ask only happy customers; route unhappy ones to private feedback) | Prohibited ("selectively solicit positive reviews") | Stop |
| Staff review quotas, pressuring customers on-site | Prohibited | Stop |
| Employees, owners, family, agencies reviewing the business | Conflict of interest — prohibited | Remove |
| Buying reviews, review swaps, multiple accounts | Fake engagement — prohibited | Remove; risk of profile restrictions |
| Responding to reviews, including negative ones, factually and politely | Allowed and recommended | Do it |

In the US, the FTC's 2024 rule on fake reviews and testimonials also applies; other countries have
similar consumer-protection rules. Other platforms (Yelp, Tripadvisor, Trustpilot) have their own,
sometimes stricter, rules — Yelp, for example, discourages asking for reviews at all; confirm in
each platform's current guidelines before recommending a solicitation campaign.

## 3. Fix

1. **Single source of truth for NAP** in code: one locations data file/CMS collection rendering
   footer, contact page, location pages and JSON-LD. Show the diff.
2. **LocalBusiness JSON-LD** per location page (from that same data).
3. **Location pages** for every real location (not for every city served): unique content,
   embedded map, directions, hours, local phone, photos, reviews *widget* without self-serving
   markup.
4. **Service-area content**: SABs can have service pages per area they genuinely serve, but with
   real local substance (projects, regulations, response times) — never mass-generated.
5. **Profile changes**: produce a per-platform change list (field → current → proposed) for the user
   to apply. Name changes and address moves can trigger re-verification — warn first.
6. **Citation cleanup list**: source, URL, wrong value, correct value, how to update (claim
   listing vs contact support).
7. **Review program**: draft a compliant request message/QR flow; draft response templates.

## 4. Verify

- Re-run `nseo page` on location pages: JSON-LD parses, NAP matches the table.
- Rich Results Test / Schema Markup Validator on one location page per template.
- `nseo crawl https://example.com/locations/ --max 200`: all location pages 200, indexable, linked.
- After the user updates profiles: ask for screenshots of the public listing on Google Maps,
  Apple Maps and Bing Maps; check name/hours/phone/website shown. Changes can take days to appear.

## Severity

- **blocker** — profile suspended or at risk (virtual office, keyword-stuffed name, fake reviews,
  duplicate profiles for one location); location pages `noindex`/blocked; doorway city pages at scale.
- **high** — NAP mismatch between website and Google profile; wrong primary category; SAB showing a
  home address; review gating or incentives; moved business with old address still on major sources.
- **medium** — missing LocalBusiness schema; location pages thin or not linked from a crawlable
  locator; Apple/Bing profiles unclaimed; website link points to home page for every location.
- **low** — missing photos, attributes, secondary categories, holiday hours; inconsistent abbreviations.

## Output

1. Business type and profile model (from the Step 1 table).
2. NAP source-of-truth table.
3. Website findings per location page with `nseo page` evidence.
4. Per-platform profile checklist results (GBP / Apple Business / Bing Places) with proposed changes.
5. Citation discrepancy table (source, wrong value, correct value, fix method).
6. Review-process findings vs policy, and the drafted compliant request + response templates.
7. Diffs applied/proposed; list of changes the user must make in each dashboard.
