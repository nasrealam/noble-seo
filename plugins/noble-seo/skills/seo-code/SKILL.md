---
name: seo-code
description: Fixes SEO inside a website's source code. Detects the framework and its installed version from the lockfile, handles monorepos, enumerates routes from source, runs framework-specific static checks for known metadata bugs (Next.js missing metadataBase or child segments dropping openGraph images, Remix child meta replacing parent, SPA metadata set only in the browser), writes framework-native fixes for titles, descriptions, canonicals, Open Graph, sitemaps and robots, and proves each fix in the built HTML. Use when the user asks to fix or audit SEO "in the code", "in my repo", "in this Next.js/Nuxt/Astro/SvelteKit/Remix/Angular/Gatsby/Vite app", says "metadata is wrong", "titles are duplicated", "canonical is wrong", "add a sitemap", or wants SEO changes shipped as a diff rather than a live-site report.
---

# seo-code

Find SEO problems in the repository, fix them the way the framework expects, and prove the
fix in the built HTML. A live-site crawl is `seo-audit`'s job; this skill works from source.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## Ground rules

- Read before writing. Never guess a framework's metadata API; check the installed version first.
- Show a diff with a one-line risk note before applying anything that touches `robots`,
  `noindex`, canonical, redirects, or `robots.txt`. Indexing policy itself belongs to `seo-indexing`.
- One reviewable change set. Do not commit, push, or open a PR without the user's OK.
- Every finding cites evidence: `file:line`, command output, or fetched HTML.
- Out of scope here, hand off instead: OG image quality → `seo-preview`; JSON-LD design and
  rich-result eligibility → `seo-schema`; hreflang strategy → `seo-international`;
  Core Web Vitals → `seo-performance`.

## Workflow

### 1. Detect the project and its versions

1. Run `nseo detect .` and record: framework, version, build/start scripts, production URL.
2. Confirm the **installed** version from the lockfile, not the `package.json` range. Grep the
   lockfile that exists:
   - `package-lock.json`: the `"node_modules/next"` entry's `"version"`.
   - `pnpm-lock.yaml`: the `next@<version>` key under `packages:` (or `importers` → `version`).
   - `yarn.lock`: the `"next@^x"` block's `version`.
   - `bun.lock`: the `"next"` entry in `packages` (older `bun.lockb` is binary — run
     `bun pm ls` or fall back to `node_modules/next/package.json`).
   - Non-JS: `Gemfile.lock`, `poetry.lock`/`uv.lock`, `composer.lock`, `go.sum`.
   If no lockfile exists, read `node_modules/<pkg>/package.json`; if that is missing too, say the
   version is unknown and use the oldest API the `package.json` range allows.
3. Look up version-specific notes in `references/frameworks.md` before writing code (e.g. Next.js
   15+ passes `params` as a Promise; 15.2+ may stream metadata into `<body>`).
4. Find the production origin: `nseo detect` output, framework config (`metadataBase`, `site`,
   `siteUrl`, `baseURL`, `url`), `.env.example`, hosting config, README. If none, ask.

### 2. Monorepos

Signs: `pnpm-workspace.yaml`, `workspaces` in root `package.json`, `turbo.json`, `nx.json`,
`lerna.json`, `rush.json`, or several `package.json` files with framework deps.

1. List every app package (`apps/*`, `packages/*`, `sites/*`) and run `nseo detect <dir>` on each.
2. Decide which apps are public websites. Docs sites, marketing sites, and the product app are
   usually separate surfaces with separate domains — record the domain for each.
3. Check shared packages for SEO code (`packages/seo`, `packages/ui/Head*`, shared `metadata.ts`):
   a bug there affects every app. Fix shared code once and list every consumer it touches.
4. Run builds and the version check per app — two apps in one repo can pin different majors.
5. Report findings grouped by app.

### 3. Enumerate routes

1. Run `nseo routes <app-dir>` (supports Next.js app & pages, Nuxt, Astro, SvelteKit,
   Remix/React Router, Gatsby, plain HTML). It flags dynamic routes and whether metadata is defined.
2. For frameworks `nseo routes` does not cover (Angular, Hugo, Jekyll, Eleventy, WordPress, Rails,
   Django, Laravel, Express), enumerate from the router config or content folders by hand.
3. Classify each route: public-indexable, signed-in/app, utility (API, auth callbacks), or
   deliberately excluded. Pass the signed-in list to `seo-indexing`.

### 4. Audit in source

**More than 30 routes:** fan out. Split routes into batches of about 15–25 grouped by directory
(so shared layouts land in the same batch), and launch one `seo-route-auditor` agent per batch in
parallel. Give each agent: the app directory, framework + installed version, production origin,
the batch's route list with source files, and the root layout/config paths. Merge the returned
tables, dedupe findings that come from the same shared file, and re-check any blocker yourself.

**30 or fewer:** audit directly. For each public route check:

- Title and description exist, are route-specific, and aren't duplicated across routes.
- Canonical is absolute, on the production origin, and self-referencing unless intentionally pointing elsewhere.
- Open Graph and Twitter tags resolve to absolute URLs and include an image.
- Dynamic routes (`[slug]`, `:id`, `[...path]`) build metadata from the item, not a generic fallback;
  missing items return a real 404 (`notFound()`, `error(404)`, `throw new Response(null,{status:404})`).
- Metadata and main content are in the server HTML (not only set in a client effect).
- One `<h1>` per page template; `<html lang>` set; template images have `alt` and dimensions.
- The route is in the sitemap source, or intentionally excluded.

Then run the **framework static checks** in `references/frameworks.md` (Next.js missing
`metadataBase`, child `openGraph` dropping parent images, `'use client'` pages exporting metadata,
Remix child `meta` replacing parent, Nuxt missing `site.url`, Astro missing `site`, SPA
client-only metadata, WordPress "Discourage search engines", and the rest). Each check lists
the grep that finds it.

Project-wide:

- `nseo page` on a built HTML file or local server output to catch tags the source hides.
- Grep for `noindex`, `index: false`, `X-Robots-Tag`, `Disallow: /`; hand every hit to `seo-indexing`
  for an intended/unintended verdict — a staging `noindex` in a root layout is a blocker.
- The 404 page returns status 404, not 200.
- Redirects live in one place (framework config, `vercel.json`, `netlify.toml`, `_redirects`,
  CDN rules) with no chains or loops.

Write findings as a table: **severity · file:line · problem · evidence · fix**. Severity:
blocker = removes pages from search (noindex leak, canonical to wrong host, content missing from
server HTML on a public page); high = wrong or duplicate titles/canonicals at scale, dynamic routes
with generic metadata; medium = missing OG/Twitter, missing descriptions; low = polish.

### 5. Fix in the framework's own way

Use the patterns in `references/frameworks.md`:

- Shared defaults once in the root layout/config; per-route overrides only where they differ.
  Never paste the same `<meta>` into every page.
- Generate sitemap and robots from code where the framework supports it, so new routes appear
  automatically. Sitemap rules (size splits, `lastmod`) are in `seo-indexing`.
- JSON-LD as a typed object serialized once with `<` escaped; content and type choice via `seo-schema`.
- For a client-only SPA with public pages, propose prerendering or SSR; don't pretend a client-side
  head library fixes crawlers or social previews.
- Keep each change small. After fixing, list changed files and the routes each one affects.

### 6. Verify in the built output

Source edits are not proof. Launch the `seo-build-verifier` agent with: the app directory, the
build and start/preview commands, the port, the list of changed routes, and for each route the
expected title, description, canonical, robots, and OG image URL. It builds, serves, runs
`nseo page http://localhost:<port><route> --ua googlebot` (and `--ua browser` where the framework
streams metadata), checks `/sitemap.xml` and `/robots.txt`, and returns pass/fail per route.
To keep a fix from regressing, offer a CI step that serves the build and runs
`nseo page http://localhost:<port><route> --fail-on high` for the key routes (exit code 2 fails the job).

If the agent can't build (missing env vars, DB), it reports what blocked it; ask the user for a
safe dummy `.env` or a preview URL, then verify with `nseo page <preview-url>`. A fix is not done
until its route passes. Re-fix and re-verify failures.

### 7. Hand off

- Indexing decisions, sitemap submission, IndexNow, and the `seo/changes.md` entry → `seo-indexing`.
- Findings that need copy, design, or product decisions → `seo-tickets`.

## Output

1. Surfaces found: each app, framework + installed version (with lockfile evidence), production origin.
2. Findings table (severity · file:line · problem · evidence · fix), grouped by app.
3. Fixes applied: changed files and the routes they affect, with the diff for any indexing-related change.
4. Verification: per-route pass/fail from `seo-build-verifier`, including anything not verified and why.
5. Remaining items and where they go (`seo-indexing`, `seo-tickets`, other skills), and next
   steps that need the user (review, commit, deploy).
