# Link preview specs by platform

Read Nov 2026. "Official" = from the platform's own docs; "practical" = widely observed behavior
without an official spec. Re-check official pages before quoting limits to a user.

| Platform | Crawler UA (contains) | Tags read | Image guidance | Limits | Source |
|---|---|---|---|---|---|
| Facebook (also Messenger, many Meta surfaces) | `facebookexternalhit`, `Facebot` | `og:*` | ≥ 1200×630 recommended; ≥ 600×315 for large preview; min 200×200; ~1.91:1 | ≤ 8 MB; crawler accepts gzip/deflate only | Official: Meta "Images in link shares" |
| LinkedIn | `LinkedInBot` | `og:title`, `og:description`, `og:image`, `og:url` (oEmbed also) | Help page lists min 1200×627, ratio 1.91:1 | ≤ 5 MB; URLs with spaces fail | Official: LinkedIn Help "Make your website shareable on LinkedIn" |
| X / Twitter | `Twitterbot` | `twitter:card` (required), falls back to `og:title`/`og:description`/`og:image` | `summary_large_image`: 2:1, min 300×157, max 4096×4096; `summary`: 1:1, min 144×144 | < 5 MB; JPG/PNG/WEBP/GIF (first frame) | Official: X Cards docs (developer.x.com — confirm; often behind login) |
| Slack | `Slackbot-LinkExpanding` | oEmbed, Twitter Card, Open Graph | 1200×630 works | Cache ~30 min; ignores robots.txt (acts for a user) | Official: Slack "robots" page |
| Discord | `Discordbot` | `og:*`, `twitter:*`, `theme-color`, oEmbed, JSON-LD VideoObject | Declare width/height so large layout is chosen without fetching; png/gif/jpg/webp/avif | Title 70 bytes, description 350 bytes, ≤ 4 images, URLs ≤ 2048 chars, 5 redirects max, 10 s fetch budget; cache ~30 min | Official: Discord "Link Previews" docs |
| WhatsApp | `WhatsApp` | `og:*` | 1200×630 JPEG | Practical: keep < ~300 KB or the image may be dropped (no official limit published) | Practical |
| Telegram | `TelegramBot` | `og:*`, `twitter:*` | 1200×630 | Refresh with @WebpageBot | Practical / Telegram bot |
| iMessage (Apple Messages) | Fetched by sender's device | `og:title`, `og:image`, `og:video`; falls back to `<title>`, icons | 1200×630 works; keep small for speed | Apple developer tech note on rich link previews for Messages | Official: Apple developer documentation |
| Mastodon / Bluesky / Threads | Varies | `og:*` | 1200×630 | Each instance/app fetches independently | Practical |

Notes:
- Most of these fetchers don't execute JavaScript. Tags must be in the initial HTML response.
- `og:image:secure_url` is optional when `og:image` is already HTTPS.
- Video previews (`og:video`, `twitter:player`) need a player URL whitelisted by X (player cards
  require approval) — out of scope unless the user asks.
- Bot verification: when a WAF challenges bots, allow these UAs only for the HTML and OG image paths;
  user-agent strings can be spoofed, so don't grant them anything sensitive.

## Safe-area layout for a 1200×630 image

- Keep text and logos inside roughly the central 1000×500 area; some surfaces crop to near-square
  or 2:1, and X's 2:1 crop of a 1.91:1 image trims ~15 px top and bottom.
- Text ≥ ~48 px at 1200 width so it's legible on mobile thumbnails.
- High contrast; avoid relying on small text — many surfaces show the image at ~500 px wide.
