# ASO playbook: research, creative, localization, reviews, release notes

## 1. Keyword research without paid tools

Goal: a ranked list of 20–60 candidate terms per locale, each with evidence of demand and a
judgement of competition. Store keyword volumes are not published by Apple or Google; never
present a guessed number as search volume.

**a. Seed list** (no tools)
- Features and jobs-to-be-done from the app's README, onboarding copy, and screens.
- Words users actually use: the app's own reviews, support tickets, community posts, and the
  site's Search Console queries (if connected) that mention "app".
- Category nouns and verbs ("budget", "track expenses", "split bills").

**b. Store autocomplete** (demand signal)
- Type each seed, letter by letter, into the store search: App Store on an iPhone/iPad or Mac
  (set to the target country), and Google Play at `play.google.com` in a browser or on a device.
- Record each suggestion and its position. A term that appears after two or three letters is a
  stronger demand signal than one that needs the full phrase. Record the date and country.
- If a browser tool is available, do this through it; otherwise give the user the seed list and
  ask them to paste suggestions back.

**c. Competitor listings** (relevance and competition)
- Apple: the iTunes Search API is free and official:
  `curl -s "https://itunes.apple.com/search?term=<term>&entity=software&country=us&limit=25"`
  and `.../lookup?id=<appId>&country=us`. Read `trackName`, `description`, `genres`,
  `userRatingCount`, `averageUserRating`. Subtitles and keyword fields are not in the API — read
  subtitles on the product page.
- Google Play: no official public search API. Read the top results' listing pages
  (`https://play.google.com/store/apps/details?id=<package>&hl=en&gl=us`) for title, short
  description, and the phrases repeated in full descriptions. Keep it to a handful of pages; don't
  run bulk scrapers.
- For each term, note: how many top-10 results put it in the title, and their rating counts.
  Many titles with the exact term and large rating counts = hard; few = opportunity.

**d. Review language**
- Competitor reviews show how users describe the problem ("receipt scanner", not "OCR").
- Own app: export reviews from App Store Connect or Play Console (the Play Console can export
  monthly review reports; the Play Developer API `reviews.list` only returns recent reviews —
  confirm the window in the API docs). Apple's public customer-reviews RSS feed
  (`https://itunes.apple.com/<cc>/rss/customerreviews/id=<appId>/sortBy=mostRecent/json`) is a
  legacy endpoint that may stop working; treat it as optional.
- Pull nouns/verb phrases that recur. They're candidates for subtitle, short description, and screenshots.

**e. Optional paid/account-based signals** — only if the user has them: Apple Ads (search
popularity in the keyword tools), Play Console store analysis/acquisition reports, App Store
Connect analytics source breakdown, third-party ASO tools.

**f. Score and place**
Score each term: relevance (0–3, does the app really do this?), demand (autocomplete evidence),
competition (from c). Place the best relevant terms by field weight:
- Apple: name > subtitle > keyword field. Don't repeat a word across these three — Apple combines
  them. Fill the 100-char keyword field with single words separated by commas, no spaces.
- Play: title > short description > full description (natural sentences; mention core terms a
  few times, never as a list).
- Microsoft Store: the 7 search terms. Packages: keywords/topics + the first README paragraph.

## 2. Screenshots and creative

- The first two or three screenshots appear in search results on many layouts — they must carry
  the main value proposition on their own. Big caption, one idea per screenshot, real UI.
- Order by user value, not by app navigation order. Put the feature that matches the top search
  term first.
- Captions use the same words as the keyword research (users scan for their own words).
- Localize captions, not just text in the UI; mirror layouts for RTL languages.
- Show real content and real devices' aspect ratios. No ranking claims or price promos in Play
  graphics (Metadata policy).
- Icon: test legibility at small sizes; avoid text in the icon.
- Preview video: show the app in the first seconds; it autoplays muted on the App Store.
- Test changes with Product Page Optimization (Apple) or Store listing experiments (Play) rather
  than shipping guesses; change one variable per test.

## 3. Localization priority

1. Markets where the app already gets impressions or downloads (App Store Connect analytics by
   territory; Play Console statistics by country) but the listing is in the wrong language.
2. Languages the app's UI already supports — never localize a listing into a language the app
   doesn't support.
3. Large markets for the category where competitors' listings are untranslated or weak.
4. Do keyword research per locale; translated English keywords are often not what people search.
- Apple: some storefronts index more than one localization. Confirm the storefront-to-language
  mapping in *App Store Connect Help → App Store localizations* before using a secondary
  localization for extra keywords.
- Play: machine translation in Play Console is a starting point; have a fluent reviewer check
  title and short description at minimum.

## 4. Ratings and review responses

- Ask for ratings at a success moment (task completed), never at launch or after an error.
- Don't gate the prompt behind a "Do you like the app?" question that routes only happy users to
  the store. Google's *In-App Review API* guidelines forbid asking opinion questions before the
  review card; Apple requires its own API for in-app rating prompts (confirm wording in the
  *App Review Guidelines*). No incentives for ratings on either store.
- Reply to negative reviews that report bugs: acknowledge, give the fix version or a workaround,
  no copy-paste. Users can update their rating after a fix.
- Track recurring complaints → `seo-tickets`.
- Replying is a public action: draft replies, show them, post only with the user's OK.

## 5. Release-note SEO

- Store release notes are conversion copy, not a documented ranking field. Write them for users:
  what's new, in their words, the headline feature first.
- Where release notes *are* search surfaces: the web changelog (one indexable HTML page per
  release or a well-structured changelog page), GitHub Releases, VS Code `CHANGELOG.md`, package
  registries. Use the feature's searchable name there.
- A big feature can also become: an Apple in-app event, a refreshed promotional text, an updated
  first screenshot, and a blog/landing page on the site.
- Keep Play notes under the per-language limit for every locale (an over-long locale rejects the release).
