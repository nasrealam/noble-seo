"""`sitemap` command: fetch and validate XML sitemaps / sitemap indexes."""
from __future__ import annotations

import concurrent.futures as cf
import re
import urllib.parse
import xml.etree.ElementTree as ET

from .core import (fetch, finding, sort_findings, count_findings, ensure_url, origin, is_html, is_local,
                   normalize_url, rebase)
from .page import analyze_html

LASTMOD_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")
MAX_URLS = 50_000
MAX_BYTES = 50 * 1024 * 1024


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_sitemap(body: bytes):
    """Return (kind, entries) where kind is 'urlset' or 'sitemapindex'."""
    root = ET.fromstring(body)
    kind = _local(root.tag)
    entries = []
    for child in root:
        name = _local(child.tag)
        if name not in ("url", "sitemap"):
            continue
        e = {}
        for f in child:
            ln = _local(f.tag)
            if ln in ("loc", "lastmod", "changefreq", "priority"):
                e[ln] = (f.text or "").strip()
            elif ln == "link" and f.get("hreflang"):
                e.setdefault("alternates", []).append({"hreflang": f.get("hreflang"), "href": f.get("href")})
            elif ln in ("image", "video", "news"):
                e[ln] = e.get(ln, 0) + 1
        entries.append(e)
    return kind, entries


def discover(url: str, with_flag: bool = False):
    """Sitemap URLs for a site: robots.txt Sitemap lines, else /sitemap.xml (a guess)."""
    from .robots import Robots
    base = origin(url)
    r = fetch(base + "/robots.txt")
    if r.ok:
        sms = Robots(r.text()).sitemaps
        if sms:
            return (sms, False) if with_flag else sms
    guess = [base + "/sitemap.xml"]
    return (guess, True) if with_flag else guess


def load_all(url: str, F: list, max_children: int = 50, guessed: bool = False) -> list:
    """Load a sitemap or index recursively; returns url entries with a 'sitemap' key.

    `guessed` means nobody declared this URL (we tried /sitemap.xml by default), so a 404
    means "no sitemap" rather than "declared sitemap is broken"."""
    r = fetch(url, max_bytes=MAX_BYTES + 1, extra_headers={"Accept": "application/xml,text/xml,*/*"})
    if r.error or r.status != 200:
        if guessed and r.status in (404, 410):
            F.append(finding("medium", "sitemap-missing", "No sitemap: robots.txt declares none and %s returns %d. "
                             "Small sites can be found without one, but a sitemap speeds discovery." % (url, r.status)))
        else:
            F.append(finding("high", "sitemap-unreachable", "Sitemap %s → %s" % (url, r.error or r.status)))
        return []
    if len(r.body) > MAX_BYTES:
        F.append(finding("high", "sitemap-too-big", "%s is over 50 MB uncompressed; split it." % url))
    try:
        kind, entries = parse_sitemap(r.body)
    except ET.ParseError as e:
        if is_html(r):
            F.append(finding("high", "sitemap-is-html", "%s returns HTML, not XML (often a SPA fallback route)." % url))
        else:
            F.append(finding("high", "sitemap-invalid-xml", "%s is not valid XML: %s" % (url, e)))
        return []
    if kind == "sitemapindex":
        out = []
        children = [e.get("loc") for e in entries if e.get("loc")]
        if len(children) > max_children:
            F.append(finding("info", "sitemap-index-truncated", "Index lists %d sitemaps; checked the first %d." % (len(children), max_children)))
        for c in children[:max_children]:
            out += load_all(c, F, max_children=0)
        return out
    if len(entries) > MAX_URLS:
        F.append(finding("high", "sitemap-too-many-urls", "%s has %d URLs (limit 50,000 per file)." % (url, len(entries))))
    for e in entries:
        e["sitemap"] = url
    return entries


def cmd_sitemap(args) -> dict:
    F: list = []
    target = ensure_url(args.url)
    guessed = False
    if urllib.parse.urlsplit(target).path in ("", "/"):
        sitemaps, guessed = discover(target, with_flag=True)
    else:
        sitemaps = [target]
    entries = []
    for sm in sitemaps:
        entries += load_all(sm, F, guessed=guessed)
    host = urllib.parse.urlsplit(sitemaps[0]).netloc if sitemaps else ""
    locs = [e.get("loc", "") for e in entries]
    bad = [l for l in locs if not re.match(r"^https?://", l)]
    if bad:
        F.append(finding("high", "sitemap-relative-loc", "%d <loc> values are not absolute URLs." % len(bad), bad[:5]))
    # A local or staging build lists production URLs. Check them on the build under test instead of
    # fetching production, where pages that aren't deployed yet would look broken.
    base = getattr(args, "rebase", None)
    if base:
        base = ensure_url(base) if "://" in base or not is_local("http://" + base) else "http://" + base
    elif sitemaps and is_local(sitemaps[0]):
        base = origin(sitemaps[0])
    other = [l for l in locs if l.startswith("http") and urllib.parse.urlsplit(l).netloc != host]
    if other and base:
        hosts = sorted({urllib.parse.urlsplit(l).netloc for l in other})
        F.append(finding("info" if len(hosts) == 1 else "medium", "sitemap-rebased",
                         "Sitemap URLs are on %s; --check fetches them from %s instead (same paths)." % (
                             ", ".join(hosts[:3]), base)))
    elif other:
        F.append(finding("medium", "sitemap-other-host", "%d URLs are on a different host than the sitemap." % len(other), other[:5]))
    dupes = len(locs) - len(set(locs))
    if dupes:
        F.append(finding("low", "sitemap-duplicates", "%d duplicate <loc> entries." % dupes))
    lastmods = [e.get("lastmod") for e in entries if e.get("lastmod")]
    badlm = [x for x in lastmods if not LASTMOD_RE.match(x)]
    if badlm:
        F.append(finding("low", "lastmod-format", "lastmod must be W3C Datetime.", badlm[:5]))
    if len(lastmods) > 20 and len(set(lastmods)) == 1:
        F.append(finding("low", "lastmod-identical", "Every lastmod is identical; Google ignores lastmod that isn't accurate.", lastmods[0]))
    if any("changefreq" in e or "priority" in e for e in entries):
        F.append(finding("info", "changefreq-priority", "Google ignores <changefreq> and <priority>."))

    checked = []
    n = max(0, int(args.check or 0))
    if n and locs:
        step = max(1, len(locs) // n)
        sample = locs[::step][:n]

        def check(u):
            target_url = rebase(u, base) if base else u
            r = fetch(target_url)
            row = {"url": u, "status": r.status or r.error, "final_url": r.final_url, "redirects": len(r.chain)}
            if base:
                row["fetched"] = target_url
            if r.ok and is_html(r):
                res = analyze_html(r.text(), url=r.final_url, headers=r.headers, status=r.status)
                row["indexable"] = res["indexable"]
                row["canonical"] = res["canonical"]
            return row

        with cf.ThreadPoolExecutor(max_workers=6) as ex:
            checked = list(ex.map(check, sample))
        limited = [c["url"] for c in checked if c["status"] == 429]
        if limited:
            F.append(finding("info", "rate-limited", "%d sampled URLs were rate-limited (429); re-check them later." % len(limited), limited[:10]))
        non200 = [c for c in checked if c["status"] not in (200, 429) or c.get("redirects")]
        if non200:
            F.append(finding("high", "sitemap-non-200", "Sampled sitemap URLs that don't return 200 (redirects included).",
                             [(c["url"], c["status"], c["final_url"]) if c.get("redirects") else (c["url"], c["status"])
                              for c in non200[:10]]))
        noidx = [c["url"] for c in checked if c.get("indexable") is False]
        if noidx:
            F.append(finding("high", "sitemap-noindex", "Sitemap lists noindex pages.", noidx[:10]))
        noncanon = [c["url"] for c in checked if c.get("canonical") and c["canonical"] not in (c["url"], normalize_url(c["url"]))
                    and not c.get("redirects")]
        if noncanon:
            F.append(finding("medium", "sitemap-non-canonical", "Sitemap lists URLs whose canonical points elsewhere.", noncanon[:10]))
    return {"command": "sitemap", "sitemaps": sitemaps, "url_count": len(locs),
            "with_lastmod": len(lastmods), "with_hreflang": sum(1 for e in entries if e.get("alternates")),
            "checked": checked, "sample_urls": locs[:20],
            "findings": sort_findings(F), "summary": count_findings(F)}
