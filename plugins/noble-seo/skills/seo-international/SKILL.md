---
name: seo-international
description: Plans and audits multilingual and multi-regional SEO - hreflang via HTML link tags, HTTP Link headers or XML sitemaps (return links, self-references, x-default, ISO 639-1 language and ISO 3166-1 region codes, script subtags), the ccTLD vs subdomain vs subfolder decision, locale-detection pitfalls such as IP or Accept-Language redirects that hide versions from crawlers, translated titles, descriptions and URL slugs, canonical and hreflang conflicts, and requirements of non-Google engines - Baidu (ICP, Simplified Chinese, hosting), Yandex Webmaster, Naver Search Advisor, Seznam, and Bing's language signals. Use when the user mentions "hreflang", "international SEO", "multilingual site", "multi-regional", "translate my site", "x-default", "wrong country version ranking", "ccTLD or subfolder", "geo-redirect", "Baidu", "Yandex", "Naver", "Seznam", or "rank in China/Korea/Russia/Czechia".
---

# seo-international

Make each language/region version discoverable, correctly paired, and shown to the right
users — on Google and on the engines that matter in the target markets.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- hreflang is a hint for choosing which version to show; it does not make a page rank, and
  Google says it doesn't use hreflang or `<html lang>` to detect a page's language — the
  visible content does that.
- Changes to redirects, canonicals and hreflang can drop whole locales from search. Show the
  diff and get OK before applying; never touch live redirect rules yourself.
- Non-Google engine rules change and are poorly documented in English. Every engine-specific
  statement in the report names the official tool/doc to confirm in
  ([references/engines.md](references/engines.md)).

## Workflow

### 1. Inventory the versions

1. Ask (or detect): target languages and countries, and which markets matter commercially.
2. Repository: `nseo detect .`, then find i18n config (Next.js `i18n`/middleware, Nuxt i18n,
   Astro i18n routing, `hreflang` in templates, sitemap generators). Record `file:line`.
3. Live site: `nseo crawl <url>` (it checks hreflang reciprocity) and `nseo page <url>` on one
   URL per locale per template. `nseo sitemap <url>` if hreflang lives in the sitemap.
4. Build a matrix: page group × locale → URL, status, canonical, hreflang set, `lang`,
   translated title/description/slug (y/n).

### 2. URL structure

If the structure is not yet decided (or a migration is being considered), compare with the
table in [references/hreflang.md](references/hreflang.md#url-structure): ccTLD, subdomain,
subfolder, URL parameters (not recommended by Google). Recommend based on market commitment,
maintenance capacity, and local requirements (e.g. China hosting). Don't recommend migrating
an established structure without a strong reason — migrations carry risk.

### 3. hreflang audit

Check every rule in [references/hreflang.md](references/hreflang.md); the most common
failures, in order:

1. **Missing return links** — Google ignores a pair unless both pages reference each other
   (**high**, from `nseo crawl` reciprocity findings).
2. **Missing self-reference** (**medium**).
3. **Invalid codes** — `en-UK` (use `en-GB`), region-only codes, `es-419` (not supported by
   Google), language and region swapped (**high**).
4. **Targets that are not indexable canonicals** — redirects, 4xx, noindex, or URLs whose
   canonical points elsewhere (**high**).
5. **Canonical across languages** — a localized page canonicalised to another language version
   (**high**: the localized page can drop out). Each version canonicalises to itself.
6. **Mixed methods disagreeing** — HTML tags say one thing, sitemap another (**medium**). Pick
   one method; Google treats the three as equivalent. If Yandex is a target, prefer HTML tags
   (Yandex says it no longer reads sitemap hreflang).
7. **x-default** missing where there's a selector or global fallback page (**low**).
8. **Relative URLs** or wrong protocol in hreflang (**high** — they must be fully qualified).

### 4. Locale detection and redirects

1. Test each locale URL with `nseo headers <url>` and with `nseo page <url> --ua googlebot`.
2. Ask the user to test from another country/VPN or with a different `Accept-Language`
   (`curl -H "Accept-Language: de" -I <url>`).
3. Flag **blocker** if locale versions are only reachable via automatic IP/Accept-Language
   redirects (Googlebot mostly crawls from US IP addresses without `Accept-Language`, so other
   versions may never be crawled). Flag **high** for forced redirects away from a URL the user
   explicitly requested.
4. Recommend: every version at its own crawlable URL; detection suggests (banner/selector)
   instead of redirecting; remember the user's choice; `x-default` for the selector or
   fallback. Same rule for cookie-based or session-based locale switching with one URL.

### 5. Localised metadata and content

- Title, meta description, H1, `og:` tags, image `alt`, structured data text, and
  `inLanguage` are translated on each version (**medium** if left in the source language).
- `<html lang>` matches the content language (Bing and others use it; **low**).
- Slugs: translated slugs help users and click-through; keep them consistent and percent-
  encode non-ASCII characters correctly in sitemaps and hreflang. Changing existing slugs
  means redirects — plan them.
- Machine translation: allowed if reviewed; unreviewed auto-translated pages at scale can fall
  under the scaled content abuse policy. Untranslated main content with translated chrome
  only = duplicates (Google: localized versions are only duplicates if the main content is
  untranslated).
- Currency, units, date formats, phone numbers, addresses, shipping/legal info localised.

### 6. Non-Google engines

For each target market, follow [references/engines.md](references/engines.md): Baidu, Yandex,
Naver, Seznam, Bing. Typical actions: register and verify in the engine's webmaster tool,
submit sitemaps, check robots.txt rules for its crawler (`nseo robots <origin> --test /`
reports Baiduspider, YandexBot, Yeti and SeznamBot next to Googlebot/Bingbot, and prints every
group's rules; add `--bot <token>` for any other crawler),
and IndexNow for engines that support it (→ `seo-indexing`).

## Output

`seo/international-<YYYY-MM-DD>.md` (or a section of the full audit) with:

1. **Locale matrix** — page groups × locales with URL, status, canonical, hreflang, lang,
   translated metadata.
2. **hreflang findings** — severity, URL pair, evidence (`nseo crawl`/`nseo page` output),
   fix; plus the generated corrected hreflang set (HTML, header or sitemap form).
3. **Redirect/detection findings** with test commands and results.
4. **Structure recommendation** (if asked) with trade-offs.
5. **Per-engine checklist** for the target markets, each item linked to the official doc.
