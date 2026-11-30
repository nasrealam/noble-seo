# Hack signatures and where to look

Treat matches as leads, not proof — many legitimate libraries use `base64_decode` or minified
`eval`. Confirm by comparing against a clean copy of the same version (official download or git).

## Server-side code (PHP/WordPress, Node, others)

| Look for | Command (cross-platform: run with Python or ripgrep `rg`) | Notes |
|---|---|---|
| Obfuscation | `rg -n --no-ignore "eval\s*\(\s*(base64_decode|gzinflate|gzuncompress|str_rot13)" .` | Classic PHP droppers |
| Dynamic execution | `rg -n "assert\s*\(\s*\$_(POST|GET|REQUEST|COOKIE)" .` / `rg -n "create_function|preg_replace\s*\(.*/e" .` | Webshell patterns |
| Long encoded blobs | `rg -n "[A-Za-z0-9+/]{400,}={0,2}" --type php .` | Payloads |
| Hex/char-code JS | `rg -n "String\.fromCharCode\((\d+,\s*){20,}" .` / `rg -n "(\\\\x[0-9a-f]{2}){30,}" .` | Injected JS |
| PHP in uploads | `rg --files wp-content/uploads -g "*.php"` | Should be empty in WordPress |
| Recently changed files | Python: walk tree, list files modified after the suspected date | Attackers may fake mtimes — still useful |
| UA/referrer cloaking | `rg -n -i "googlebot|bingbot|HTTP_REFERER|HTTP_USER_AGENT" --type php .` then read each hit | Spam only shown to bots or only to search visitors |
| Remote includes | `rg -n "(file_get_contents|curl_exec|wp_remote_get)\s*\(\s*['\"]https?://" .` | Fetching spam content from attacker servers |
| Fake verification files | `rg --files -g "google*.html" .` plus rewrite rules matching `google[0-9a-f]+\.html` | Rogue Search Console ownership |

Node/JS frameworks: check `package.json` for unexpected dependencies/postinstall scripts, built
output (`.next`, `dist`) for scripts not in source, edge/middleware files, and serverless env vars.

## Server/CDN configuration

- `.htaccess` (every directory, not just root): `RewriteCond %{HTTP_REFERER} (google|bing|yahoo)`,
  `RewriteCond %{HTTP_USER_AGENT} (android|iphone)` followed by external `RewriteRule` redirects;
  `auto_prepend_file`/`auto_append_file` in `.htaccess`/`.user.ini`/`php.ini`.
- `web.config` rewrite rules (IIS), nginx `include`d files, CDN page rules/workers/edge functions,
  DNS records (unexpected subdomains with spam — subdomain takeover of dangling CNAMEs).

## Database (WordPress)

```sql
SELECT option_name, LENGTH(option_value) FROM wp_options
  WHERE option_value LIKE '%<script%' OR option_value LIKE '%eval(%' OR option_value LIKE '%base64%';
SELECT ID, post_title, post_status, post_date FROM wp_posts
  WHERE post_content LIKE '%<script%src=%' OR post_content LIKE '%display:none%' OR post_content REGEXP 'viagra|cialis|casino|slot|loan';
SELECT user_login, user_registered FROM wp_users ORDER BY user_registered DESC LIMIT 20;
SELECT * FROM wp_usermeta WHERE meta_key LIKE '%capabilities%' AND meta_value LIKE '%administrator%';
```

Also check `active_plugins` and `cron` options, `mu-plugins/` folder, and `wp-config.php` for added code.
Adjust table prefix if not `wp_`. Have the user run SQL or give read-only access — don't modify the DB yourself.

## Page-level signs (what `nseo spam-scan` URL mode looks for, plus manual)

- Text visible only to Googlebot (diff between UA fetches).
- Hidden links: `display:none`, `visibility:hidden`, `position:absolute; left:-9999px`,
  `font-size:0`, same-color text, links inside `<noscript>` to unrelated domains.
- `<script src>` from unfamiliar domains, especially recently registered ones; inline scripts that
  build `<script>` tags dynamically; checkout-page scripts reading form fields (skimmers).
- `<meta http-equiv="refresh">` or `window.location` to external domains.
- Japanese/Chinese/Cyrillic text blocks on a site in another language.
- Unexpected `<link rel="canonical">` or `hreflang` pointing to other domains.

## Spam term seed list (extend per language/market)

viagra, cialis, levitra, pharmacy, casino, slot, slot gacor, togel, poker, betting, bet, loan, payday,
replica, cheap jordan, louis vuitton, essay writing, porn, xxx, 激安, 通販, スーパーコピー, 送料無料,
カジノ, ブランド — tune to what `site:` queries reveal.
