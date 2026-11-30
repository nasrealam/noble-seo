# Cleanup and review playbook

Google's own guides: "Fix the Japanese keyword hack", "Fix the gibberish hack", "Fix the cloaked
keywords hack" (web.dev, formerly Search Central), Search Console Help "Security Issues report" and
"Manual Actions report". Confirm current steps there.

## Order of operations

| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Contain: maintenance page or clean static fallback if users are being redirected/infected | Developer/host | Visitors no longer exposed |
| 2 | Snapshot infected state (files + DB dump) to offline storage | Developer/host | Snapshot verified |
| 3 | Identify entry point (logs, plugin CVEs, credential leak, upload form) | Developer | Hypothesis documented |
| 4 | Restore clean code: from git / known-clean backup; reinstall core/plugins/themes from official sources (same versions, then update) | Developer | Diff vs clean source shows no unknown files |
| 5 | Clean DB: injected options/posts/users/cron | Developer | Queries in hack-signatures.md return nothing suspicious |
| 6 | Remove persistence: cron, mu-plugins, `.user.ini` prepends, CDN/edge rules, DNS, rogue SSH keys | Developer/host | Reviewed list signed off |
| 7 | Rotate secrets: hosting, SSH/SFTP, DB, CMS users, API keys, salts, CDN/DNS/registrar | Owner | All rotated; MFA on |
| 8 | Search Console: remove unknown owners **and** their verification tokens; remove spam sitemaps | Owner | Users list = known people only |
| 9 | Spam URLs → 404/410 (rule by pattern if thousands); keep them crawlable | Developer | `nseo headers` on samples shows 404/410 |
| 10 | Patch entry point; harden (see SKILL.md §6) | Developer | Vulnerability closed |
| 11 | Verify: `nseo spam-scan` (URL + DIR), URL Inspection live test, referrer/UA curl tests | You + owner | Clean |
| 12 | Request review (Security issues) and/or reconsideration (Manual actions) | Owner | Submitted once, not repeated while pending |
| 13 | Monitor: `site:` counts weekly, Pages report, logs for re-attempts | Owner | Spam URLs dropping out |

Serving 410 for a URL pattern (examples; show the diff before applying):

```apache
# Apache (.htaccess) — spam lived under /?a1b2= style params and /jp/ folder
RewriteEngine On
RewriteRule ^jp/ - [G,L]
RewriteCond %{QUERY_STRING} ^[a-z0-9]{4,8}=[0-9]+$ [NC]
RewriteRule ^$ - [G,L]
```

```nginx
location ^~ /jp/ { return 410; }
```

```ts
// Next.js middleware.ts — 410 for spam paths. Newer Next.js versions renamed this file
// convention to proxy.ts (export `proxy` instead of `middleware`); check the project's version docs.
import { NextResponse, type NextRequest } from 'next/server'
export function middleware(req: NextRequest) {
  if (req.nextUrl.pathname.startsWith('/jp/')) return new NextResponse(null, { status: 410 })
  return NextResponse.next()
}
export const config = { matcher: ['/jp/:path*'] }
```

Make sure the pattern can't match real pages — test against the sitemap URL list first.

## Review request template (Security issues)

> **What happened:** On {date} we found {type, e.g. a Japanese keyword hack} that created ~{N}
> spam URLs under {patterns} and added an unauthorized Search Console owner.
> **Root cause:** {e.g. outdated plugin X v1.2 with a known file-upload vulnerability}.
> **What we did:** Restored code from version control; reinstalled CMS and plugins from official
> sources and updated them; removed injected database entries and {N} unauthorized admin accounts;
> removed the unknown Search Console owner and its verification file; rotated all credentials and
> enabled MFA; spam URLs now return 410; removed attacker-submitted sitemaps and resubmitted ours.
> **Prevention:** {WAF, auto-updates, no PHP in uploads, monitoring}.
> **Verification:** Tested with URL Inspection on {URLs}; all spam URLs return 410.

Keep it factual and specific. For a **manual action** (e.g. user-generated spam, unnatural links),
explain the policy problem, what was removed (with counts and examples), and the process change
that prevents recurrence (moderation, `rel="ugc"`, removed paid links, disavow if justified).

## After review

- Security issues: if Google confirms the fix, warnings in search results and Chrome go away;
  hacked URLs drop out as they're recrawled.
- Manual action revoked ≠ rankings restored to pre-hack levels immediately; recrawl and re-evaluation take time.
- If rejected: read the response, find what was missed (often a second persistence point or
  cloaking by IP), fix, and request again.
