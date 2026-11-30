# Non-Google search engines

Rules here change and the official docs are often only in the local language. Each item
says where to confirm. Treat third-party claims about these engines (including the ones
summarised here as "reported") as unverified until checked in the official tool.

## Bing (global; also grounds Microsoft Copilot)

- Tool: Bing Webmaster Tools (bing.com/webmasters) — import from Google Search Console is
  supported, submit sitemaps, URL inspection, AI Performance report (Copilot citations).
- Language signals: Bing has said the `content-language` meta tag / `Content-Language` HTTP
  header and `<html lang>` are stronger signals for it than hreflang. Use them *in addition* to
  hreflang. Confirm in Bing Webmaster Guidelines.
- IndexNow supported (→ `seo-indexing`).
- Crawler: `Bingbot`. Controls for AI answers: see `seo-geo`.

## Baidu (mainland China)

- Tool: Baidu Search Resource Platform (ziyuan.baidu.com, Chinese-language; account
  registration is reported to require a mainland phone number — confirm at signup).
- Content: Simplified Chinese for mainland users. Traditional Chinese targets Taiwan/Hong
  Kong (where Google is used) — don't mix them on one URL.
- hreflang: Baidu is widely reported not to support it; it relies on page language and
  `content-language`. Keep hreflang (Google needs it) but don't rely on it for Baidu.
- ICP: hosting a site on a server in mainland China requires an ICP filing/licence from MIIT.
  Whether a licence is needed to *rank* on Baidu is disputed in the industry; most agree local
  hosting (which needs ICP) helps speed and reliability from inside China. Treat "ICP needed to
  rank" as unconfirmed.
- Hosting/speed: resources blocked or slow in China (Google Fonts, reCAPTCHA, Google-hosted
  scripts, some CDNs) can break pages there — test from inside China (user's team or a
  testing service).
- Mobile: Baidu has documented `<meta name="applicable-device" content="pc,mobile">` and
  mobile URL adaptation in its platform; confirm current requirements there.
- Crawler: `Baiduspider` (several variants). Check robots.txt groups manually.

## Yandex (Russia and some CIS markets)

- Tool: Yandex Webmaster (webmaster.yandex.com). Verify the site, submit sitemaps, set the
  site's region where offered, check indexing and "excluded pages".
- hreflang: supported in HTML `<link>` markup, with ISO codes and `x-default` (Yandex
  Webmaster help, "Indexing localized pages"). That page says Yandex **no longer supports
  hreflang in sitemaps** — if Yandex matters, emit hreflang in HTML (or keep both), not
  sitemap-only.
- `Clean-param` robots.txt directive (Yandex-specific) to drop tracking parameters.
- IndexNow supported.
- Crawler: `YandexBot` (and other Yandex agents). Before advising on market entry, mention the
  user should check any sanctions/legal constraints applicable to their business — don't
  give legal advice.

## Naver (South Korea)

- Tool: Naver Search Advisor (searchadvisor.naver.com). Verify via HTML file or
  `naver-site-verification` meta tag; submit sitemap and RSS; request crawling; use its
  robots.txt tester.
- Crawler: `Yeti`. Reported behaviour: a 5xx on robots.txt can suspend crawling — serve it
  as 200 `text/plain`. Confirm in Search Advisor's robots.txt guide.
- Naver search blends its own properties (Blog, Cafe, Knowledge iN); for many queries, a
  presence on Naver Blog matters as much as the website. Korean-language content required.
- IndexNow: Naver is an IndexNow participant — confirm the endpoint in Search Advisor.
- hreflang support: not clearly documented in English — confirm in Search Advisor docs.

## Seznam (Czech Republic)

- Tool: Seznam Webmaster (search.seznam.cz/webmaster or via o-seznam.cz help — confirm the
  current URL). Shows crawl and index counts; sitemap submission.
- Crawler: `SeznamBot` (follows the robots exclusion standard per Seznam's help); news/RSS via
  a separate fast crawler. Verify by reverse DNS (`seznam.cz`).
- Declare sitemaps in robots.txt with absolute URLs.
- IndexNow supported.

## Others to mention when relevant

- **DuckDuckGo, Ecosia, Yahoo** — results come largely from Bing (plus their own sources);
  Bing Webmaster Tools covers them. Confirm each vendor's current sourcing.
- **Apple (Spotlight/Siri/Safari suggestions)** — `Applebot`; no webmaster console.
- **Yahoo! Japan** — uses Google's search results; Google setup covers it.

## Per-market checklist template

| Market | Engine(s) | Account verified | Sitemap submitted | robots.txt allows crawler | Language/script correct | Local hosting/speed checked | IndexNow | Notes |
|---|---|---|---|---|---|---|---|---|
