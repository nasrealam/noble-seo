#!/usr/bin/env python3
"""nseo — the noble-seo command-line helper. Python 3.10+, standard library only.

Run `python nseo.py --help` or `python nseo.py <command> --help`.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nseo_lib import core  # noqa: E402
from nseo_lib.apps import cmd_deeplinks, cmd_store_lint  # noqa: E402
from nseo_lib.crawl import cmd_crawl, cmd_diff  # noqa: E402
from nseo_lib.detect import cmd_routes, detect  # noqa: E402
from nseo_lib.gsc import cmd_gsc  # noqa: E402
from nseo_lib.misc import cmd_abtest, cmd_indexnow  # noqa: E402
from nseo_lib.page import cmd_headers, cmd_page  # noqa: E402
from nseo_lib.preview import cmd_llms, cmd_preview  # noqa: E402
from nseo_lib.robots import cmd_robots  # noqa: E402
from nseo_lib.score import cmd_score  # noqa: E402
from nseo_lib.sitemap import cmd_sitemap  # noqa: E402
from nseo_lib.spam import cmd_spam_scan  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--format", choices=["json", "md"], default="json", help="output format (default json)")
    common.add_argument("--timeout", type=float, default=20.0, help="per-request timeout in seconds")
    common.add_argument("--insecure", action="store_true", help="skip TLS verification (local dev only)")
    common.add_argument("--out", help="also write the JSON result to this file (folders are created)")
    common.add_argument("--fail-on", choices=core.SEVERITIES, metavar="SEVERITY",
                        help="exit with code 2 if any finding is this severe or worse "
                             "(blocker, high, medium, low, info); for CI and pre-deploy checks")

    p = argparse.ArgumentParser(prog="nseo", description="noble-seo helper (v%s)" % core.VERSION)
    p.add_argument("--version", action="version", version=core.VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("detect", parents=[common], help="find websites/apps/packages in a repo")
    s.add_argument("dir", nargs="?", default=".")
    s.set_defaults(fn=lambda a: detect(a.dir))

    s = sub.add_parser("routes", parents=[common], help="list routes from source and check metadata")
    s.add_argument("dir", nargs="?", default=".")
    s.set_defaults(fn=cmd_routes)

    s = sub.add_parser("page", parents=[common], help="on-page checks for a URL or local HTML file")
    s.add_argument("target")
    s.add_argument("--ua", help="googlebot | googlebot-mobile | bingbot | browser | <custom UA>")
    s.add_argument("--base-url", help="URL to assume when TARGET is a local file")
    s.add_argument("--links", action="store_true", help="include every link in the output")
    s.set_defaults(fn=cmd_page)

    s = sub.add_parser("crawl", parents=[common], help="crawl a site (same host) and find site-wide issues")
    s.add_argument("url")
    s.add_argument("--max", type=int, default=200)
    s.add_argument("--workers", type=int, default=6)
    s.add_argument("--delay", type=float, default=0.0, help="minimum seconds between request starts (across all workers)")
    s.add_argument("--ua")
    s.add_argument("--no-sitemap", action="store_true", help="skip sitemap/orphan comparison")
    s.set_defaults(fn=cmd_crawl)

    s = sub.add_parser("sitemap", parents=[common], help="validate a sitemap or a site's sitemaps")
    s.add_argument("url")
    s.add_argument("--check", type=int, default=0, help="fetch N sampled URLs")
    s.add_argument("--rebase", metavar="ORIGIN",
                   help="fetch the sampled URLs from this origin instead (e.g. http://localhost:3000 or a staging "
                        "host); automatic when the sitemap itself is on a local host")
    s.set_defaults(fn=cmd_sitemap)

    s = sub.add_parser("robots", parents=[common], help="robots.txt rules per crawler, incl. AI bots")
    s.add_argument("url")
    s.add_argument("--test", nargs="*", help="paths to test, e.g. / /blog/ /app/")
    s.add_argument("--bot", action="append", metavar="NAME",
                   help="also report this crawler's product token (repeatable), e.g. --bot PetalBot")
    s.set_defaults(fn=cmd_robots)

    s = sub.add_parser("headers", parents=[common], help="HTTP status, redirects, caching, security headers")
    s.add_argument("url")
    s.add_argument("--ua")
    s.set_defaults(fn=cmd_headers)

    s = sub.add_parser("deeplinks", parents=[common], help="validate apple-app-site-association and assetlinks.json")
    s.add_argument("domain")
    s.add_argument("--app-id", help="TEAMID.bundle.id expected in AASA")
    s.add_argument("--package", help="Android package name expected in assetlinks.json")
    s.add_argument("--fingerprint", help="SHA-256 signing cert fingerprint expected")
    s.set_defaults(fn=cmd_deeplinks)

    s = sub.add_parser("store-lint", parents=[common], help="lint store/package listing metadata in a repo")
    s.add_argument("dir", nargs="?", default=".")
    s.set_defaults(fn=cmd_store_lint)

    s = sub.add_parser("preview", parents=[common], help="link preview tags and og:image checks")
    s.add_argument("url")
    s.set_defaults(fn=cmd_preview)

    s = sub.add_parser("llms", parents=[common], help="check /llms.txt")
    s.add_argument("url")
    s.add_argument("--check", type=int, default=0, help="fetch the first N links in llms.txt")
    s.set_defaults(fn=cmd_llms)

    s = sub.add_parser("spam-scan", parents=[common], help="hacked-spam / cloaking scan of a URL or source dir")
    s.add_argument("target")
    s.set_defaults(fn=cmd_spam_scan)

    s = sub.add_parser("indexnow", parents=[common], help="submit changed URLs via IndexNow (dry run by default)")
    s.add_argument("urls", nargs="*")
    s.add_argument("--host")
    s.add_argument("--key")
    s.add_argument("--key-location")
    s.add_argument("--keygen", action="store_true")
    s.add_argument("--send", action="store_true", help="actually submit (default is a dry run)")
    s.set_defaults(fn=cmd_indexnow)

    s = sub.add_parser("abtest", parents=[common], help="analyse an SEO split test from a CSV")
    s.add_argument("csv")
    s.add_argument("--change-date", required=True)
    s.add_argument("--metric", default="clicks")
    s.add_argument("--iterations", type=int, default=2000)
    s.set_defaults(fn=cmd_abtest)

    s = sub.add_parser("gsc", parents=[common], help="analyse a Search Console performance export (CSV)")
    s.add_argument("csv")
    s.add_argument("--compare", metavar="PREVIOUS_CSV", help="same export for the earlier period, to find declines")
    s.add_argument("--min-impressions", type=float, default=100, help="ignore queries below this (default 100)")
    s.add_argument("--min-clicks", type=float, default=10, help="ignore declines from fewer clicks than this (default 10)")
    s.add_argument("--brand", action="append", metavar="TERM", help="brand term to exclude from opportunities (repeatable)")
    s.add_argument("--top", type=int, default=25, help="rows per list (default 25)")
    s.set_defaults(fn=cmd_gsc)

    s = sub.add_parser("score", parents=[common], help="audit score from crawl/robots/sitemap/headers JSON outputs")
    s.add_argument("files", nargs="+", help="JSON files written with --out (the crawl output is required)")
    s.set_defaults(fn=cmd_score)

    s = sub.add_parser("diff", parents=[common], help="compare two crawl JSON outputs")
    s.add_argument("before")
    s.add_argument("after")
    s.set_defaults(fn=cmd_diff)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    core.SETTINGS["timeout"] = args.timeout
    core.SETTINGS["insecure"] = args.insecure
    try:
        result = args.fn(args)
    except KeyboardInterrupt:
        return 130
    except Exception as e:  # report, don't traceback-spam the agent
        result = {"command": args.cmd, "error": "%s: %s" % (type(e).__name__, e)}
    if args.out:
        import json
        try:
            folder = os.path.dirname(os.path.abspath(args.out))
            os.makedirs(folder, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(result, fh, indent=2, ensure_ascii=False, default=str)
        except OSError as e:  # never lose a finished run because the copy couldn't be saved
            result["out_error"] = "Could not write %s: %s" % (args.out, e)
    core.emit(result, args.format)
    if result.get("error") and not result.get("findings"):
        return 1
    if args.fail_on and core.worst_at_or_above(result, args.fail_on):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
