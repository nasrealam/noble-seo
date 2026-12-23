# AI crawlers and controls

Operators change their bots. Before giving final advice, confirm each row in the operator's
own page (listed). Checked against those pages in late 2026.

## By operator

| Operator | Token / user agent | Class | robots.txt | Effect of blocking | Source |
|---|---|---|---|---|---|
| OpenAI | `GPTBot` | training | honoured | content not used to train OpenAI foundation models | OpenAI "Overview of OpenAI Crawlers" (developers.openai.com/api/docs/bots) |
| OpenAI | `OAI-SearchBot` | search index | honoured | site not shown in ChatGPT search answers (may still appear as a navigational link) | same |
| OpenAI | `ChatGPT-User` | user-triggered fetch | OpenAI says robots.txt rules "may not apply" to user-initiated actions | limited / not guaranteed | same |
| OpenAI | `OAI-AdsBot` | ad landing-page checks | see source | only visits pages submitted as ChatGPT ads | same |
| Anthropic | `ClaudeBot` | training | honoured (also supports `Crawl-delay`) | content not collected for training | Anthropic Help Center article on its bots (support.anthropic.com) |
| Anthropic | `Claude-SearchBot` | search index | honoured | reduces visibility in Claude's search results | same |
| Anthropic | `Claude-User` | user-triggered fetch | Anthropic states its bots honour robots.txt | Claude can't fetch pages for users' questions | same |
| Anthropic | `anthropic-ai`, `Claude-Web` | legacy tokens | — | no longer listed by Anthropic; keeping them is harmless | same |
| Perplexity | `PerplexityBot` | search index | honoured | site not surfaced in Perplexity search results; Perplexity says it is not used for foundation-model training | docs.perplexity.ai/guides/bots |
| Perplexity | `Perplexity-User` | user-triggered fetch | Perplexity says it "generally ignores robots.txt" for user requests | not controllable via robots.txt | same |
| Google | `Googlebot` | search index (also feeds AI Overviews / AI Mode) | honoured | removes from Google Search entirely — never block to opt out of AI features | Google crawler docs |
| Google | `Google-Extended` (token only, no separate crawler) | training + grounding for Gemini apps and Vertex AI | honoured | does **not** affect Google Search, AI Overviews or AI Mode | "Google's common crawlers", "Control how your content is used for generative AI at Google" |
| Google | `GoogleOther` | non-Search uses (research, one-off crawls) | honoured | no Search effect | same |
| Apple | `Applebot` | search (Siri, Spotlight, Safari suggestions) | honoured | removes from Apple search features | Apple "About Applebot" (support.apple.com) |
| Apple | `Applebot-Extended` (token) | training of Apple foundation models | honoured | Applebot still crawls for search | same |
| Microsoft | `Bingbot` | search index, also grounds Copilot | honoured | removes from Bing and Bing-grounded products | Bing Webmaster Guidelines |
| Meta | `meta-externalagent` | training / AI products | see source | confirm current scope in Meta's crawler docs (developers.facebook.com) | Meta web crawlers doc |
| Common Crawl | `CCBot` | open dataset used by many model trainers | honoured | removes from future Common Crawl snapshots (not from datasets already published) | commoncrawl.org/ccbot |
| ByteDance | `Bytespider` | training / search for ByteDance products | compliance has been publicly questioned; verify in your own logs | may require WAF rules | server logs |

`nseo robots` reports allow/deny for the 22 crawlers it knows (the `bots` list in its output) and
prints every group's rules. For any other bot, add `--bot <product-token>` (repeatable).

## Non-robots controls

| Control | Scope | Notes |
|---|---|---|
| Search Console → Settings → *Search generative AI* | Google AI Overviews, AI Mode, generative AI features in Discover | Exclude = no display and no grounding in those features, no traffic from them; does not affect training (Google-Extended) or normal Search. Takes days to apply. Confirm in Search Console Help. Scope re-checked 2026-12-23 against Google's "Control how your content is used for generative AI at Google" (developers.google.com/search/docs/fundamentals/gen-ai-controls). |
| `nosnippet`, `max-snippet`, `data-nosnippet` | Google snippets and use as direct input to AI Overviews/AI Mode | Also shrinks normal snippets — a real cost. |
| `noindex` | Removes from Google Search including AI features | Only if the page shouldn't be in Search at all. |
| Bing `noarchive` / `nocache` robots values | Bing chat answers (2023 announcement) | `nocache` = may appear with title/URL/snippet only; `noarchive` = not in chat answers. Confirm current Copilot behaviour in Bing's docs. |
| Server/WAF rules by verified IP | Any bot | Operators publish IP lists (e.g. OpenAI `gptbot.json`, `searchbot.json`, `chatgpt-user.json`; Naver/others similar). Prefer verified-IP rules over UA strings, which are spoofable. |

## Common policy patterns (present as options, user decides)

1. **Maximum AI visibility** — allow all search-index and user-triggered bots; allow or block
   training bots per licensing preference.
2. **Visible but not trained on** — allow `OAI-SearchBot`, `Claude-SearchBot`,
   `Claude-User`, `PerplexityBot`, `Googlebot`, `Bingbot`, `Applebot`; disallow `GPTBot`,
   `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`, `meta-externalagent`.
   Note: this reduces future training exposure; it does not remove content from models
   already trained.
3. **Opt out of AI answers** — additionally block search bots, set the Google Search Console
   control to exclude, consider Bing `noarchive`. Warn about lost referral traffic.

Example robots.txt for pattern 2 (show as a diff against the current file, never overwrite):

```
User-agent: GPTBot
Disallow: /

User-agent: ClaudeBot
Disallow: /

User-agent: Google-Extended
Disallow: /

User-agent: Applebot-Extended
Disallow: /

User-agent: CCBot
Disallow: /

User-agent: meta-externalagent
Disallow: /
```

A bot obeys only the most specific group that matches it, so a bot with its own group ignores
the `User-agent: *` group. Re-run `nseo robots <origin> --test /` after the change.
