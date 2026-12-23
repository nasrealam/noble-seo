# noble-seo

**SEO skills for Claude Code that fix your code, not just audit your URL.**

Most SEO skills crawl a live site and hand you a report. `noble-seo` starts from your repository:
it detects the framework, finds the problem in source, writes the fix the way your framework
expects, proves it in the built HTML, then tells search engines. It also covers what web-only
SEO tools skip — **app stores, package registries, deep links, split tests, Merchant Center,
hacked-site cleanup** — and keeps the classic audit, schema, content and AI-search work.

- 19 skills + 2 subagents, one entry point: just ask Claude to "improve my SEO"
- `nseo`: a tested, zero-dependency CLI (Python 3.10+ standard library only) — 17 commands
- Works on Windows, macOS and Linux; no paid API required
- Never commits, pushes, submits or uploads without asking you first

## Install

This repository is **private**. You need read access to `nasrealam/noble-seo` (ask the owner to
add you as a collaborator) and git credentials on your machine that can clone it: `gh auth login`,
an SSH key, or a credential helper. Claude Code uses your existing git setup to fetch private
marketplaces; for background auto-updates it may also need a `GITHUB_TOKEN` environment variable
(confirm in the [Claude Code plugin docs](https://code.claude.com/docs/en/plugin-marketplaces)).

In Claude Code:

```
/plugin marketplace add nasrealam/noble-seo
/plugin install noble-seo@noble-seo
```

Or from a terminal:

```
claude plugin marketplace add nasrealam/noble-seo
claude plugin install noble-seo@noble-seo
```

If the shorthand fails with an authentication error, use the full URL for the protocol you have
set up, for example `git@github.com:nasrealam/noble-seo.git` (SSH) or
`https://github.com/nasrealam/noble-seo.git` (HTTPS).

Then open a project and say **"improve my SEO"**, **"audit https://example.com"**, or run a skill
directly, e.g. `/noble-seo:seo-code`.

<details>
<summary>Manual install (no plugin system)</summary>

Copy the folders in `plugins/noble-seo/skills/` to `~/.claude/skills/` (all projects) or
`.claude/skills/` (one project), and `plugins/noble-seo/agents/` to `~/.claude/agents/`.
Skills find the `nseo` helper in `~/.claude/skills/noble-seo/scripts/` automatically.
</details>

## What's inside

| Skill | What it does |
|---|---|
| `noble-seo` | Entry point. Works out what you need, runs the right skills (in parallel for a full audit), and writes one ranked report with a 30/60/90-day plan. |
| **Your codebase** | |
| `seo-code` | Detects the framework, audits every route in source, writes framework-native fixes (Next.js, Nuxt, Astro, SvelteKit, Remix/React Router, Angular, Gatsby, Vite SPA, static generators, WordPress), verifies them in the build. |
| `seo-indexing` | noindex vs robots vs auth vs 410 decisions, signed-in app routes, sitemaps, IndexNow, Search Console, a deploy change log. |
| `seo-tickets` | Turns what wasn't auto-fixed into deduplicated GitHub / Linear / Jira issues — after you approve them. |
| **Apps & listings** | |
| `seo-apps` | App Store, Google Play, Microsoft Store, Mac App Store, Chrome Web Store, VS Code Marketplace, crates.io, npm, PyPI, GitHub, winget, Homebrew — listing optimization without paid ASO tools. |
| `seo-deeplinks` | Universal Links, App Links, Smart App Banners, app↔web parity, with live validation. |
| **Live site** | |
| `seo-audit` | Technical crawl: status codes, redirects, canonicals, duplicates, broken links, orphans, hreflang, depth — scored with a published rubric, plus drift comparison. |
| `seo-performance` | Core Web Vitals (LCP, INP, CLS), consent banners, third-party scripts, caching and CDN/edge config. |
| `seo-security` | Hacked-site spam, cloaking, injected code, manual actions and reconsideration. |
| `seo-preview` | Link previews on X, LinkedIn, Facebook, Slack, Discord, WhatsApp, iMessage, Telegram; OG image generation. |
| **Search surfaces** | |
| `seo-geo` | AI search: AI crawler policy, citability, entity clarity, checking citations in ChatGPT, Perplexity, Gemini, Claude and AI Overviews. |
| `seo-schema` | Detect, validate and generate JSON-LD against Google's *current* rich-result support. |
| `seo-content` | E-E-A-T, search intent, briefs, refresh/consolidate/prune, cannibalization, internal links, free keyword research. |
| `seo-international` | hreflang, locale URLs, and Baidu, Yandex, Naver, Seznam, Bing specifics. |
| `seo-commerce` | Merchant Center feeds, free listings, product schema, faceted navigation, out-of-stock handling. |
| `seo-places` | Google Business Profile, Apple Business (formerly Apple Business Connect), Bing Places, NAP, location pages. |
| `seo-media` | Video, podcast and image search. |
| `seo-discover` | Google Discover, Google News, Top Stories, news sitemaps. |
| **Measurement** | |
| `seo-experiments` | SEO split tests (test vs control page groups) and deploy→traffic attribution. |

Subagents: `seo-route-auditor` (fans out source audits on large apps) and `seo-build-verifier`
(builds the project and checks the real HTML).

## The `nseo` helper

Skills call it for repeatable, evidence-backed checks. You can run it yourself too:

```
python plugins/noble-seo/skills/noble-seo/scripts/nseo.py <command> [--format md]
```

| Command | Checks |
|---|---|
| `detect [dir]` | Websites, apps, extensions and packages in a repo; framework versions; likely production URL |
| `routes [dir]` | Routes from source and whether each defines metadata |
| `page <url\|file>` | Title, description, canonical, robots, OG, JSON-LD, hreflang, headings, images |
| `crawl <url>` | Same-host crawl: broken links, redirects, duplicates, depth, orphans, hreflang return links |
| `sitemap <url>` | Sitemap / index validation, sampled URL checks (`--rebase` to check a local or staging build) |
| `robots <url>` | Rules per crawler, for 22 search and AI crawlers (Google, Bing, Baidu, Yandex, Naver, Seznam, AI bots); `--bot` for any other |
| `headers <url>` | Redirects, compression, caching, X-Robots-Tag, HTTPS, security headers, soft-404 probe |
| `deeplinks <domain>` | apple-app-site-association and assetlinks.json |
| `store-lint [dir]` | App Store / Play (Fastlane), VS Code, browser extension, crates.io, npm, PyPI, pub.dev, winget, Homebrew, Expo metadata |
| `preview <url>` | Link-preview tags and og:image type, size and dimensions |
| `llms <url>` | llms.txt presence and structure |
| `spam-scan <url\|dir>` | Cloaking (Googlebot vs browser), redirects for search visitors only, spam injections, hidden links, malicious code |
| `indexnow` | Key generation and URL submission (dry run unless `--send`) |
| `abtest <csv>` | Split-test analysis: difference-in-differences with bootstrap CI |
| `gsc <csv>` | Search Console export: striking-distance queries, low CTR, cannibalization, declining pages |
| `score <crawl.json> [...]` | The audit's 0-100 score from saved outputs, with the per-category arithmetic |
| `diff <a.json> <b.json>` | What changed between two crawls |

Every finding has a severity (`blocker`, `high`, `medium`, `low`, `info`), a code, and evidence.

Use it as a CI or pre-deploy gate with `--fail-on`: the command exits with code 2 when any finding
is that severe or worse.

```
python plugins/noble-seo/skills/noble-seo/scripts/nseo.py page https://example.com --fail-on blocker
```

## How it compares

Based on the public READMEs of other Claude SEO skill repos as of November 2026. They're good
projects; `noble-seo` was built to cover what we found missing.

| | noble-seo | Typical SEO skill repos |
|---|---|---|
| Fixes code in your repo, per framework, and verifies in the build | ✅ | Mostly reports; one repo edits Next.js-style projects |
| App Store / Play / Microsoft Store / extension / package listings | ✅ | ❌ |
| Deep links (Universal Links, App Links) | ✅ | ❌ |
| SEO split testing & deploy attribution | ✅ | ❌ |
| Merchant Center feeds, Apple Business, podcasts, Discover/News | ✅ | Rare or absent |
| Hacked-site spam & cloaking scan | ✅ | Penalty recovery only, in one repo |
| Technical audit, schema, AI search, content, international | ✅ | ✅ |
| Paid API required | No | Often, for core features |
| Windows support | ✅ (CI on Windows) | Some need Git Bash or macOS Keychain |

## Accuracy policy

SEO advice goes stale fast. Skills cite the official doc for anything that changes (limits,
policies, rich-result support), say "confirm in <doc>" where we couldn't verify, and avoid
retired advice (FID, sitemap ping, Firebase Dynamic Links, Indexing API for ordinary pages,
FAQ rich results). Found something out of date? Open an issue on the repository (collaborators only while it is private).

## Development

```
python -m unittest discover -s tests -v
python scripts/check_skills.py
```

CI runs both on Windows, macOS and Linux with Python 3.10 and 3.13. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). The repository is currently private; the license applies to anyone who has been
given a copy.
