---
name: seo-geo
description: Audits and improves a site's visibility in AI search and answer engines (GEO / AEO) - Google AI Overviews and AI Mode, ChatGPT search, Perplexity, Gemini, Claude, Microsoft Copilot. Checks AI crawler access per bot type (training vs search-index vs user-triggered fetchers) in robots.txt, Google's Search Console generative AI control and snippet controls, llms.txt (with an honest note on its unconfirmed adoption), citability of passages, entity clarity (Organization/Person schema, sameAs, consistent naming), brand presence on sources AI engines cite, and sets up a repeatable manual or API-based test of whether each engine cites the site. Use when the user asks about "AI search", "GEO", "AEO", "generative engine optimization", "AI Overviews", "AI Mode", "show up in ChatGPT/Perplexity/Claude/Gemini", "block GPTBot/AI crawlers", "llms.txt", "LLM visibility", or "is my site cited by AI".
---

# seo-geo

Make the site reachable, quotable and unambiguous for AI search systems, and measure whether
they actually cite it. Separate what is documented by the engine operators from what is
speculation, and label it that way in the report.

Run the helper with `python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`.
If `CLAUDE_PLUGIN_ROOT` is not set (skills copied by hand), find `nseo.py` with Glob under
`~/.claude/skills/noble-seo/scripts/` or the project's `.claude/skills/noble-seo/scripts/`.
Use `python3` if `python` is not found.

## What is actually known (state this up front)

- **Google**: AI Overviews and AI Mode are built on the normal Search index and ranking
  systems. A page must be indexed and eligible to show a snippet, and the site must not be
  excluded via the Search Console *Search generative AI* control. Google says there are no
  special files, markup, or "chunking" needed, that Google Search ignores llms.txt, and that
  structured data is not required for its generative AI features (still useful for rich
  results). Sources: "Optimizing your website for generative AI features on Google Search"
  and "Control how your content is used for generative AI at Google" (developers.google.com).
- **Other engines** (ChatGPT search, Perplexity, Claude, Copilot) retrieve from their own
  indexes and/or a partner search index, then cite pages. Their ranking factors are not
  published. Treat any "GEO ranking factor" list, including from third-party studies, as a
  hypothesis to test, not a fact.
- So the order of work is: (1) be crawlable and indexed by each engine's search bot,
  (2) be the best, clearest, most citable source on the topic, (3) be a recognisable entity,
  (4) measure citations and iterate.

## Ground rules

- Blocking or allowing AI bots is a business decision (licensing, traffic, load). Present the
  trade-offs per bot class; never change robots.txt or Search Console settings without OK, and
  show the robots.txt diff first.
- Never recommend fabricating mentions, reviews, Wikipedia entries, or "AI-bait" pages; Google
  lists inauthentic mentions and scaled pages as things to avoid and they can violate spam
  policies.
- Citation tests are samples from non-deterministic systems. Report them with date, engine,
  location/account state, and the exact prompt; never as a ranking.

## Workflow

### 1. Access: can each AI system reach the content?

1. `nseo robots <origin>` — read the per-bot allow/deny table. Classify each bot with
   [references/ai-crawlers.md](references/ai-crawlers.md) as **training**, **search index**, or
   **user-triggered fetch**.
2. Flag the common mistake: blocking a search bot (OAI-SearchBot, Claude-SearchBot,
   PerplexityBot) while intending to block only training (GPTBot, ClaudeBot, Google-Extended,
   Applebot-Extended, CCBot). Blocking a search bot removes the site from that engine's
   answers — **high** if unintended.
3. Check for blanket rules (`User-agent: *` + `Disallow: /`) that catch AI bots implicitly, and
   CDN/WAF bot-blocking (e.g. "block AI bots" toggles) — robots.txt can say allow while the edge
   returns 403. Test with `nseo page <url> --ua "<bot UA string>"` and compare status to the
   browser UA; a 403/challenge for a bot the user wants is **high**. Note that some CDNs verify
   bots by IP, so a spoofed UA test can give false positives — say so.
4. Google controls: `nseo page <url>` for `nosnippet`, `max-snippet`, `data-nosnippet` usage
   (these limit use in AI Overviews/AI Mode as well as snippets). Ask the user whether the
   Search Console *Settings → Search generative AI* control is set to exclude.
5. Bing/Copilot: Copilot is grounded on Bing; check Bingbot access and robots `noarchive` /
   `nocache` values, which Bing documented in 2023 as controls for chat answers — confirm the
   current behaviour in Bing Webmaster Guidelines before advising.
6. JavaScript: many AI fetchers are not documented to render JS. If key content only exists
   after rendering (see `seo-audit` step 3), flag it **high** for AI visibility.

### 2. llms.txt

1. Run `nseo llms <origin>`.
2. Be explicit: llms.txt is a community proposal (llmstxt.org). Google Search states it does
   not use it. No other major AI search engine has publicly confirmed using it for ranking or
   citation as of this writing — say "unconfirmed; check each vendor's docs".
3. Recommend it only as low-cost, optional: useful for developer-docs sites whose users paste
   docs into coding agents. If present, check structure (H1 title, summary blockquote, link
   lists with descriptions, links resolve). Missing llms.txt is **info**, never a finding.

### 3. Citability: is each key page easy to quote correctly?

Pick the 5–20 pages that should be cited (ask the user, or take top pages from Search Console).
For each, check with `nseo page` + reading the content, and record evidence:

- A direct answer to the page's main question near the top, in plain text, that still makes
  sense when lifted out of the page (no "as mentioned above").
- Specific, checkable facts — numbers with units, dates, names, prices, steps — with their
  source linked or the method stated. Original data, research or first-hand testing.
- Visible authorship and expertise (author, credentials, "about" info) and visible
  published/updated dates that reflect real changes (Google advises not changing dates
  without substantive updates).
- Clear headings and structure; tables for comparisons; key text not inside images, tabs that
  need JS, or PDFs only.
- Accuracy: outdated prices/specs on the page are a liability because AI answers repeat them.

Content gaps and rewrites go to `seo-content`.

### 4. Entity clarity

1. `nseo page <home>` and the about/author pages: check for `Organization` (or a specific
   subtype) with `name`, `url`, `logo`, `sameAs`; `Person` for authors with `sameAs` to
   real profiles; `WebSite` with the site name. Validation and templates → `seo-schema`.
2. Naming consistency: the brand name, legal name, product names and founder names should be
   identical across the site, social profiles, Google Business Profile, Wikipedia/Wikidata
   (if they exist), app stores, and directories. List mismatches with URLs.
3. Ask an engine "What is <brand>?" (step 6) — a wrong or empty description is evidence of
   weak entity signals.

### 5. Brand presence on sources AI engines cite

1. Run the test prompts in step 6 and list the **third-party domains** cited for the user's
   topics (reviews sites, forums, Reddit, YouTube, industry publications, comparison pages).
2. For each, record whether the brand appears and how it is described.
3. Recommend legitimate actions: earn coverage (PR, original data), maintain accurate
   profiles, participate genuinely in communities, get listed where buyers compare products.
   Do not recommend astroturfing.

### 6. Measure citations

Build a prompt set and run it per engine following
[references/citation-checks.md](references/citation-checks.md): manual protocol (free) and
API-based checks (only if the user has keys). Also read first-party reports where they exist:
Google Search Console's generative AI performance report and Bing Webmaster Tools' AI
Performance report. Save results to `seo/geo/citations-<YYYY-MM-DD>.csv` so later runs compare.

## Output

`seo/geo/report-<YYYY-MM-DD>.md` containing:

1. **Access matrix** — each AI bot: class, robots.txt rule, edge response status, intended
   policy, mismatch findings (with `nseo robots` / `nseo page --ua` evidence).
2. **Google AI features eligibility** — indexing/snippet controls found, Search Console
   control status (as reported by the user), and Generative AI report numbers if provided.
3. **llms.txt** — present/absent, structure notes, adoption caveat.
4. **Citability review** per key page — what passes, what to fix, owner skill.
5. **Entity clarity** — schema found, sameAs gaps, naming inconsistencies with URLs.
6. **Citation baseline** — prompt set, per-engine cited/not cited, competitor domains cited,
   date and method, plus the CSV path.
7. **Prioritised actions**, each marked *documented by the engine* or *hypothesis to test*.
