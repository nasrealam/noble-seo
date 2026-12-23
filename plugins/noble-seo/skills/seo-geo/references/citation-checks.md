# Checking whether AI engines cite the site

AI answers vary by wording, time, location, signed-in state, personalization and model
version. A single check proves little; a fixed prompt set re-run on a schedule shows trends.

## 1. Build the prompt set (20–50 prompts)

Sources, all free:

- Search Console → Performance → Queries: top non-brand queries, especially question-style
  ones (who/what/how/best/vs/cost).
- People Also Ask and autocomplete for the main topics (see `seo-content` keyword research).
- Sales/support questions the user hears from customers.
- Brand prompts: "What is <brand>?", "<brand> vs <competitor>", "Is <brand> good for <use>?",
  "Best <category> for <audience>".

Store as `seo/geo/prompts.csv` with columns `id,prompt,intent,topic,target_url`.

## 2. Manual protocol (free)

For each engine: ChatGPT (with search), Perplexity, Gemini, Claude (with web search on),
Microsoft Copilot, Google Search (AI Overview shown or not) and Google AI Mode.

1. Use a logged-out or fresh session where possible, note the country, and turn off memory /
   personalization if the product allows.
2. Paste the prompt exactly. Do not add the brand name unless the prompt has it.
3. Record per row: `date, engine, model/mode if shown, prompt_id, ai_answer_shown (y/n),
   site_cited (y/n), cited_url, position_in_citations, brand_mentioned_in_text (y/n),
   competitor_domains_cited, accuracy_issue (text)`.
4. Save screenshots for anything inaccurate about the brand; those are worth fixing at the
   source page and, for Google, via the feedback link under the AI response.

Append to `seo/geo/citations-<YYYY-MM-DD>.csv`.

## 3. First-party reports (free, most reliable)

- **Google Search Console → Generative AI performance report** (in the Search Central updates log on 1 Dec 2026; re-checked 2026-12-23) — impressions/clicks for AI
  Overviews and AI Mode by page, country and device. Available only for sites with enough
  impressions that are not excluded via the Search generative AI control. Confirm current
  metrics in Search Console Help.
- **Bing Webmaster Tools → AI Performance** — citation counts and grounding queries for
  Microsoft Copilot and Bing AI answers (launched as a public preview in 2026; Microsoft
  describes the data as sampled). Not available for other vendors' engines.
- **Server logs / analytics** — hits from `OAI-SearchBot`, `ChatGPT-User`, `Claude-User`,
  `Perplexity-User`, etc., and referrals from chatgpt.com, perplexity.ai, gemini.google.com,
  claude.ai, copilot.microsoft.com. User-triggered fetches show which pages engines open for
  real questions. Verify bot IPs against published lists before trusting UA strings.

## 4. API-based checks (only if the user already has keys)

API answers come from developer models with a search tool, not from the consumer apps, so
results correlate with but do not equal what users see. Say this in the report.

| Engine | How (confirm parameter names in current docs) | Where citations appear |
|---|---|---|
| OpenAI | Responses API with the web search tool enabled | URL citation annotations on the output text |
| Perplexity | Sonar API (chat completions) | citations / search results list in the response |
| Google Gemini | Gemini API with Grounding with Google Search | grounding metadata (grounding chunks with source URIs) |
| Anthropic Claude | Messages API with the web search server tool | search result blocks and citations on text blocks |
| Google AI Overviews / AI Mode | No official API. Paid SERP APIs (e.g. SerpAPI, DataForSEO) expose AI Overview content | vendor-specific |

Implementation rules:

- Write a small stdlib-Python or Node script in `seo/geo/` that reads `prompts.csv`, calls
  each configured engine, extracts cited URLs, and writes the same CSV schema as the manual
  protocol. Read keys from environment variables; never print or commit them.
- Ask before running: API calls cost money. State the estimated number of calls
  (prompts × engines × repeats).
- Run each prompt 3 times per engine and report the citation rate (cited runs / runs), not a
  single yes/no.

## 5. Metrics to report

- **Citation rate** per engine = prompts where the site is cited / prompts run.
- **Share of citations** vs named competitors on the same prompt set.
- **Answer presence** for Google = prompts where an AI Overview appeared at all.
- **Accuracy issues** about the brand, with the source page that likely caused each.

Compare against the previous CSV; call out changes only when they persist across repeats.
