---
name: seo-schema
description: Detects, validates and generates structured data (JSON-LD, plus Microdata/RDFa detection) and judges Google rich-result eligibility against Google's current support status - including features Google has retired or limited such as FAQ, HowTo, ClaimReview, Practice problems, Course info, Estimated salary, Vehicle listing and Sitelinks search box. Checks JSON syntax, @context/@type, required and recommended properties per rich result type, consistency with visible page content, duplicate or conflicting graphs from plugins, and generates framework-correct JSON-LD (Next.js, Nuxt, Astro, SvelteKit, Remix, Gatsby, WordPress, Shopify, plain HTML) from templates. Use when the user asks about "schema", "structured data", "JSON-LD", "schema.org markup", "rich results", "rich snippets", "Rich Results Test errors", "add Article/Product/Organization/Breadcrumb schema", or "why don't my stars/FAQs show in Google".
---

# seo-schema

Find the structured data a page really ships, check it against Google's documented
requirements and current feature status, and generate correct markup where it is missing.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Facts to keep straight

- Structured data makes a page *eligible* for rich results; Google does not guarantee display.
- Google recommends JSON-LD; Microdata and RDFa are also supported.
- Markup must describe content visible on the page and must be truthful. Violations can lead
  to a structured-data manual action, which removes rich-result eligibility (it does not
  affect web ranking, per Google's structured data policies). Fake/self-serving review markup
  is the classic cause — treat it as **blocker** (manual-action risk).
- Google has retired many rich result types (FAQ rich results stopped showing in Google
  Search in May 2026; HowTo earlier). Retired types are not errors — Google ignores
  unsupported markup — but do not promise rich results for them. Current status:
  [references/rich-result-status.md](references/rich-result-status.md). Re-check the Search
  Central "Latest documentation updates" page before stating a status as current.
- Structured data is not required for Google's AI Overviews/AI Mode (Google, AI optimization
  guide). It does help machines identify entities — see `seo-geo` for entity work.
- Specialised types have owner skills: Product/Offer/merchant policies → `seo-commerce`;
  LocalBusiness → `seo-places`; VideoObject/podcasts → `seo-media`; NewsArticle for Top
  Stories → `seo-discover`. This skill still validates them, then hands off strategy.

## Workflow

### 1. Detect

1. Live URL: `nseo page <url>` — read the parsed JSON-LD blocks and their `@type`s. Do this
   for one URL per template (home, article, product, category, about, author, contact).
2. Also run `nseo page <url> --ua googlebot`; markup that only appears for one UA, or only after
   JS rendering, is fragile. Google can read JSON-LD injected by JavaScript, but Merchant
   Center and many other consumers read raw HTML — prefer server-rendered JSON-LD.
3. Repository: grep source for `application/ld+json`, `itemscope`, `itemtype`, `typeof=`, and
   SEO plugin settings (Yoast, Rank Math, AIOSEO, Shopify theme `structured_data` filters,
   `next-seo`, `schema-dts`). Record `file:line`.
4. List every entity per page and its source (theme, plugin, app code). Multiple plugins
   emitting separate `Organization` or `Product` graphs is the most common defect.

### 2. Validate

For each block, check in this order and cite the property path as evidence:

1. **Syntax** — valid JSON (no trailing commas, unescaped quotes, HTML entities inside
   strings), one object or array or `@graph` per script, `@context` is `https://schema.org`.
2. **Types and properties exist in schema.org** — misspelled types (`Organisation`) or
   properties are silently ignored. Check at schema.org/<Type>.
3. **Google requirements** — required and recommended properties for the target rich result
   ([references/rich-result-status.md](references/rich-result-status.md)). Missing required
   = **high** (ineligible) for active rich-result types; missing recommended = **low**.
4. **Value formats** — ISO 8601 dates with timezone, absolute URLs, `priceCurrency` as ISO 4217,
   numbers without currency symbols, `availability` as schema.org URL enum, image URLs that
   return 200 and are crawlable.
5. **Consistency with the page** — name, price, rating, author, dates match the visible text
   (`nseo page` output vs JSON-LD). Mismatch = **high**; marked-up content that is not visible
   at all = **high**; fake or self-serving reviews = **blocker**.
6. **Graph integrity** — duplicate entities without shared `@id`, conflicting values between
   blocks, `@id` references that resolve to nothing.
7. **Official check** — ask the user to run the Google Rich Results Test
   (search.google.com/test/rich-results) and the Schema Markup Validator (validator.schema.org)
   on the key URLs, or run them via a browser tool if available; and to read Search Console's
   enhancement reports. Use those results as the final word on Google eligibility.

### 3. Decide what each template should carry

Use [references/templates.md](references/templates.md). Baseline:

| Page | Markup |
|---|---|
| Home | `Organization` (or subtype) + `WebSite`, linked by `@id` |
| Article / blog | `Article`/`BlogPosting`/`NewsArticle` + `BreadcrumbList`; `Person` author with `url` |
| Product | `Product` + `Offer` (+ `AggregateRating`/`Review` only if real, visible reviews) |
| Category | `BreadcrumbList`; `ItemList` only where a supported carousel applies |
| Author / about | `ProfilePage` with `mainEntity` `Person`/`Organization`, `sameAs` |
| Local / store page | `LocalBusiness` subtype (→ `seo-places`) |
| Video page | `VideoObject` (→ `seo-media`) |
| Event, recipe, job, course list, forum thread, software | their type, if the content truly is that |

Don't add types for content that isn't there, and don't add retired types expecting a rich
result. Retired-type markup already present can stay if accurate (other consumers may read
it) — removing it is optional cleanup (**low**).

### 4. Generate

1. Fill templates with real values from the page or CMS fields, never placeholders in
   production. Use stable `@id`s (`https://example.com/#organization`).
2. Inject the framework's way — see [references/framework-injection.md](references/framework-injection.md).
   Escape `<` in serialized JSON to prevent `</script>` injection.
3. Prefer generating from data (CMS fields, product data) over hand-written strings so markup
   can't drift from the visible page.
4. Show the diff; do not commit without OK.

### 5. Verify

1. Build/deploy preview, then `nseo page <url>` again: blocks present in raw HTML, parsed, the
   expected `@type`s listed.
2. Re-run the step 2 checks; ask the user to run the Rich Results Test on the preview URL.

## Output

A report (in chat, or `seo/schema-<YYYY-MM-DD>.md` when part of a full audit) with:

1. **Inventory** — per template URL: types found, source (`file:line` or plugin), raw vs
   rendered.
2. **Findings** — severity, URL, property path, problem, evidence, fix.
3. **Eligibility table** — per type: Google status (active / limited / retired, with the
   doc it came from and the date checked), required properties present?, eligible?
4. **Generated markup** — JSON-LD per template and the injection diff, plus verification
   output.
