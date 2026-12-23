# Google rich result status

Checked against Google's Search Gallery (developers.google.com/search/docs/appearance/structured-data/search-gallery)
and "Latest Google Search documentation updates" (developers.google.com/search/updates) in
late 2026. Google changes this list several times a year: before telling a user a feature is
active, open the gallery and the updates page and confirm. Record the date you checked.

## Retired or limited — don't promise a Google rich result

| Feature / type | Status | Source (Search Central updates log unless noted) |
|---|---|---|
| FAQ (`FAQPage`) | Rich result no longer shown in Google Search from 7 May 2026; docs removed 15 June 2026. (Previously limited to well-known government and health sites since 2023.) `FAQPage` remains a valid schema.org type. | updates log entries of 8 May and 15 June 2026 (re-checked 2026-12-23) |
| HowTo (`HowTo`) | Rich result removed (mobile and desktop) in 2023. | Search Central blog, 2023 |
| Practice problems | Removed from Search; docs removed Jan 2026. | updates log |
| Course info, Estimated salary, Learning video, Special announcement, Vehicle listing | Deprecated June 2025, docs removed Sept 2025. | updates log |
| Fact check (`ClaimReview`) | Being phased out of Google Search; still used by Fact Check Explorer. | Fact check doc banner |
| Sitelinks search box (`WebSite` + `SearchAction`) | Search feature removed in late 2024; markup is harmless. | Search Central blog, Oct 2024 |
| Dataset | Used only by Dataset Search, not shown as a Search rich result; Search Console reporting removed. | updates log, Nov 2025 |
| Breadcrumb | Still supported but documented as desktop-only since Jan 2025. | updates log |
| Speakable | Beta, limited (US English, news publishers with Google Assistant). | Speakable doc |

Google ignores unsupported markup without penalty, so existing retired markup is not an error.

## Active in the Search Gallery (late 2026)

Required/recommended properties below are the commonly needed ones; each feature's doc has
the authoritative and complete list — check it before declaring a page eligible.

| Feature | Main type(s) | Required (Google) | Key recommended |
|---|---|---|---|
| Article | `Article`, `NewsArticle`, `BlogPosting` | none strictly required | `headline`, `image`, `datePublished`, `dateModified`, `author` (`Person`/`Organization` with `name`, `url`) |
| Breadcrumb | `BreadcrumbList` | `itemListElement` of `ListItem` with `position`, `name`, `item` (item optional on the last crumb) | — |
| Carousel | `ItemList` | only combined with Recipe, Course list, Restaurant or Movie | — |
| Course list | `ItemList` + `Course` | `name`, `description` for each course | `provider` |
| Discussion forum | `DiscussionForumPosting` | `author`, `datePublished`, `text` or `image` or `video` | `url`, `comment`, `interactionStatistic` |
| Education Q&A | `Quiz` / flashcards | see doc | — |
| Employer aggregate rating | `EmployerAggregateRating` | `itemReviewed`, `ratingValue`, `ratingCount` | `bestRating`, `worstRating` |
| Event | `Event` | `name`, `startDate`, `location` (`Place` with `address`) | `endDate`, `eventStatus`, `image`, `offers`, `organizer`, `performer`, `description` |
| Image metadata | `ImageObject` | `contentUrl` + one of `creator`, `creditText`, `copyrightNotice`, `license` | `acquireLicensePage` |
| Job posting | `JobPosting` | `title`, `description`, `datePosted`, `hiringOrganization`, `jobLocation` (or remote: `jobLocationType` + `applicantLocationRequirements`) | `validThrough`, `employmentType`, `baseSalary`, `identifier`, `directApply` |
| Local business | `LocalBusiness` subtype | `name`, `address` | `geo`, `telephone`, `url`, `openingHoursSpecification`, `priceRange` (→ `seo-places`) |
| Math solver | `MathSolver` | see doc | — |
| Movie (carousel) | `Movie` in `ItemList` | `name`, `image` | `dateCreated`, `director`, `review`, `aggregateRating` |
| Organization | `Organization` / subtype | none strictly required | `name`, `url`, `logo`, `sameAs`, `address`, `contactPoint`, `legalName`, identifiers like `vatID`/`iso6523Code`; merchant return/shipping policies (→ `seo-commerce`) |
| Product snippets | `Product` | `name` + one of `review`, `aggregateRating`, `offers` | `offers.price`, `priceCurrency`, `availability`, `brand`, `sku`/`gtin` |
| Merchant listings | `Product` + `Offer` | `name`, `image`, `offers` with `price` and `priceCurrency` | `availability`, `shippingDetails`, `hasMerchantReturnPolicy`, `gtin`, `brand` (→ `seo-commerce`) |
| Profile page | `ProfilePage` | `mainEntity` (`Person`/`Organization`) with `name` | `sameAs`, `image`, `dateCreated`, `dateModified` |
| Q&A | `QAPage` + `Question` | `name`, `answerCount`, `acceptedAnswer` or `suggestedAnswer` (each `Answer` with `text`) | `author`, `datePublished`, `upvoteCount` — only for pages where users submit answers |
| Recipe | `Recipe` | `name`, `image` | `author`, `datePublished`, `recipeIngredient`, `recipeInstructions`, `totalTime`, `recipeYield`, `nutrition.calories`, `aggregateRating`, `video` |
| Review snippet | `Review` / `AggregateRating` | Review: `author`, `itemReviewed`, `reviewRating.ratingValue`; AggregateRating: `itemReviewed`, `ratingValue`, `ratingCount` or `reviewCount` | `bestRating`; self-serving reviews of your own `LocalBusiness`/`Organization` are not eligible |
| Software app | `SoftwareApplication` (`MobileApplication`, `WebApplication`) | `name`, `offers.price` (0 if free), and `aggregateRating` or `review` | `applicationCategory`, `operatingSystem` |
| Subscription / paywalled | `isAccessibleForFree` + `hasPart` with `cssSelector` | as documented | — (prevents paywall being seen as cloaking) |
| Vacation rental | `VacationRental` | see doc (detailed) | — |
| Video | `VideoObject` | `name`, `thumbnailUrl`, `uploadDate` | `contentUrl`/`embedUrl`, `description`, `duration`, `hasPart` (`Clip`) / `SeekToAction`, `interactionStatistic`, `creator` (→ `seo-media`) |

Book actions has its own documentation without a deprecation banner as of the Nov 2025
update; it requires a feed partnership, not page markup alone.

## Non-Google consumers

Bing, Yandex, Pinterest (rich pins), Apple and AI systems also read schema.org. Bing
supports JSON-LD, Microdata and RDFa (Bing Webmaster Guidelines / Bing Markup Validator in Bing
Webmaster Tools). A type retired by Google can still be meaningful elsewhere, which is why
accurate legacy markup need not be removed.
