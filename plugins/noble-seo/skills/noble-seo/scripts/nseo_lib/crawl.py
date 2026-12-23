"""`crawl` and `diff` commands."""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import threading
import time
import urllib.parse

from .core import fetch, fetch_failed, finding, sort_findings, count_findings, ensure_url, is_html, normalize_url
from .page import analyze_html, soft_404_probe
from .robots import Robots, path_of
from .sitemap import discover, load_all

SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".ico", ".pdf", ".zip",
            ".mp4", ".mp3", ".webm", ".woff", ".woff2", ".ttf", ".css", ".js", ".json", ".xml",
            ".txt", ".exe", ".dmg", ".msi", ".gz")


def cmd_crawl(args) -> dict:
    start = normalize_url(ensure_url(args.url))
    max_pages = int(args.max or 200)
    F: list = []
    # Follow a host-level redirect (apex -> www, http -> https) first; otherwise every link on the
    # final host would be treated as external and the crawl would stop after one page.
    first = fetch(start, ua=args.ua)
    if first.error:
        # Nothing to crawl: say so plainly instead of reporting one "broken internal URL".
        return {"command": "crawl", "start": start, "error": first.error, "pages_crawled": 0,
                "findings": [fetch_failed(first.error)]}
    if first.final_url:
        moved = normalize_url(first.final_url)
        if moved and urllib.parse.urlsplit(moved)[:2] != urllib.parse.urlsplit(start)[:2]:
            F.append(finding("info", "start-redirected", "Start URL redirects to another host/scheme; crawling that instead.",
                             {"from": start, "to": moved}))
            start = moved
    host = urllib.parse.urlsplit(start).netloc

    rr = fetch(urllib.parse.urljoin(start, "/robots.txt"))
    robots = Robots(rr.text() if rr.ok else "")
    if rr.status >= 500 or rr.status == 429:
        F.append(finding("blocker", "robots-5xx", "robots.txt returns %d; Google may stop crawling the whole site. "
                         "This crawl ignored robots rules." % rr.status))

    pages: dict = {}
    inlinks = collections.defaultdict(set)
    queue = collections.deque([start])
    seen = {start}
    depth = {start: 0}
    blocked = []

    throttle = threading.Lock()
    next_slot = [0.0]
    min_gap = float(args.delay or 0)

    def wait_turn():
        """Space request starts at least --delay seconds apart across all workers."""
        if not min_gap:
            return
        with throttle:
            now = time.monotonic()
            start_at = max(now, next_slot[0])
            next_slot[0] = start_at + min_gap
        if start_at > now:
            time.sleep(start_at - now)

    def work(u):
        wait_turn()
        r = fetch(u, ua=args.ua)
        row = {"url": u, "status": r.status, "final_url": r.final_url, "redirects": len(r.chain),
               "error": r.error}
        out_links = []
        if r.ok and is_html(r):
            res = analyze_html(r.text(), url=r.final_url, headers=r.headers, status=r.status)
            row.update({k: res[k] for k in ("title", "description", "canonical", "indexable", "word_count",
                                             "jsonld_types", "lang")})
            row["h1"] = res["h1"][0] if res["h1"] else None
            row["hreflang"] = res["hreflang"]
            row["findings"] = [f["code"] for f in res["findings"] if f["severity"] in ("blocker", "high", "medium")]
            row["_issues"] = [(f["code"], f["severity"]) for f in res["findings"] if f["severity"] != "info"]
            out_links = [l["url"] for l in res["links"] if not l["nofollow"]]
        return u, row, out_links, r.chain

    with cf.ThreadPoolExecutor(max_workers=int(args.workers or 6)) as ex:
        while queue and len(pages) < max_pages:
            batch = []
            while queue and len(batch) + len(pages) < max_pages:
                batch.append(queue.popleft())
            for u, row, out_links, chain in ex.map(work, batch):
                pages[u] = row
                row["depth"] = depth.get(u)
                if chain:
                    row["chain"] = chain
                for l in out_links:
                    if urllib.parse.urlsplit(l).netloc != host:
                        continue
                    if urllib.parse.urlsplit(l).path.lower().endswith(SKIP_EXT):
                        continue
                    inlinks[l].add(u)
                    if l not in seen:
                        seen.add(l)
                        depth[l] = depth.get(u, 0) + 1
                        ok, _, _ = robots.allowed("Googlebot", path_of(l))
                        if not ok:
                            blocked.append(l)
                            continue
                        queue.append(l)

    # --- site-level analysis
    rows = list(pages.values())
    page_issues: dict = {}  # code -> {severity, pages}; every severity, for `nseo score`
    for r in rows:
        r["inlinks"] = len(inlinks.get(r["url"], ()))
        for code, sev in r.pop("_issues", []):
            page_issues.setdefault(code, {"severity": sev, "pages": 0})["pages"] += 1
    soft = soft_404_probe(start, args.ua)
    if soft:
        F.append(soft)
    limited = [r["url"] for r in rows if r["status"] == 429]
    if limited:
        F.append(finding("info", "rate-limited", "%d pages were rate-limited (429); re-run with --workers 2 --delay 1." % len(limited), limited[:10]))
    broken = [(r["url"], r["status"] or r["error"], sorted(inlinks.get(r["url"], []))[:3])
              for r in rows if r["error"] or (r["status"] and r["status"] >= 400 and r["status"] != 429)]
    if broken:
        F.append(finding("high", "broken-internal", "%d internal URLs return errors." % len(broken), broken[:25]))
    chains = [(r["url"], r["redirects"]) for r in rows if r["redirects"] > 1]
    if chains:
        F.append(finding("medium", "redirect-chains", "%d internal links go through 2+ redirects." % len(chains), chains[:25]))
    redirected = [r["url"] for r in rows if r["redirects"] == 1]
    if redirected:
        F.append(finding("low", "internal-redirects", "%d internal links point at redirecting URLs; link to the final URL." % len(redirected), redirected[:25]))

    ok_rows = [r for r in rows if r.get("indexable")]
    for field, code, sev in (("title", "duplicate-titles", "medium"), ("description", "duplicate-descriptions", "low")):
        groups = collections.defaultdict(list)
        for r in ok_rows:
            if r.get(field):
                groups[r[field]].append(r["url"])
        dup = {k: v for k, v in groups.items() if len(v) > 1}
        if dup:
            F.append(finding(sev, code, "%d %s values are shared by several indexable pages." % (len(dup), field),
                             [{"value": k, "urls": v[:5]} for k, v in list(dup.items())[:15]]))
    noidx = [r["url"] for r in rows if r.get("indexable") is False and not r.get("error") and r.get("status") == 200]
    if noidx:
        F.append(finding("high", "noindex-pages", "%d crawled pages are noindex — confirm each is intended." % len(noidx), noidx[:25]))
    canon_other = [(r["url"], r["canonical"]) for r in rows if r.get("canonical") and r["canonical"] not in (r["url"], r["final_url"])]
    if canon_other:
        F.append(finding("info", "canonicalised", "%d pages canonicalise to another URL." % len(canon_other), canon_other[:25]))
        # Check where canonicals point: a canonical target must be a live, indexable 200 page.
        bad_targets = []
        targets = sorted({c for _, c in canon_other})[:50]
        for t in targets:
            if t in pages:
                tr = pages[t]
                status, idx, redirects = tr.get("status"), tr.get("indexable"), tr.get("redirects", 0)
            else:
                resp = fetch(t, ua=args.ua)
                status, redirects = resp.status or resp.error, len(resp.chain)
                idx = None
                if resp.ok and is_html(resp):
                    idx = analyze_html(resp.text(), url=resp.final_url, headers=resp.headers, status=resp.status)["indexable"]
            if status != 200 or redirects or idx is False:
                bad_targets.append({"canonical": t, "status": status, "redirects": redirects, "indexable": idx})
        if bad_targets:
            F.append(finding("high", "canonical-target-bad", "Canonicals point at URLs that redirect, error or are noindex.", bad_targets[:25]))
    if blocked:
        F.append(finding("info", "robots-blocked-links", "%d linked URLs are disallowed for Googlebot (not crawled)." % len(blocked), blocked[:25]))

    # hreflang reciprocity among crawled pages
    missing_return = []
    for r in rows:
        for alt in r.get("hreflang") or []:
            target = normalize_url(alt.get("href") or "", r["url"])
            if not target or target == r["url"] or target not in pages:
                continue
            back = {normalize_url(a.get("href") or "", target) for a in pages[target].get("hreflang") or []}
            if r["url"] not in back and r.get("canonical") not in back:
                missing_return.append({"from": r["url"], "to": target, "hreflang": alt.get("hreflang")})
    if missing_return:
        F.append(finding("high", "hreflang-no-return", "hreflang links without a return link (Google ignores them).", missing_return[:25]))

    # orphan candidates: in sitemap but never linked from crawled pages
    sitemap_urls = []
    if not args.no_sitemap:
        sf: list = []
        for sm in discover(start):
            sitemap_urls += [e.get("loc") for e in load_all(sm, sf) if e.get("loc")]
        linked = set(inlinks) | {start}
        orphans = [u for u in sitemap_urls if normalize_url(u) not in linked]
        if orphans and len(pages) < max_pages:
            F.append(finding("medium", "orphan-candidates", "%d sitemap URLs were not linked from any crawled page." % len(orphans), orphans[:25]))
        elif orphans:
            F.append(finding("info", "orphan-candidates-partial", "Crawl hit --max before finishing; %d sitemap URLs not yet seen (raise --max to confirm orphans)." % len(orphans)))
        not_in_sm = [r["url"] for r in ok_rows if r["url"] not in {normalize_url(u) for u in sitemap_urls}]
        if sitemap_urls and not_in_sm:
            F.append(finding("low", "not-in-sitemap", "%d indexable pages are missing from the sitemap." % len(not_in_sm), not_in_sm[:25]))

    too_deep = [(r["url"], r["depth"]) for r in ok_rows if (r.get("depth") or 0) > 3]
    if too_deep:
        F.append(finding("low", "deep-pages", "%d indexable pages are more than 3 clicks from the start URL." % len(too_deep), too_deep[:25]))
    deep = [r["url"] for r in rows if r.get("inlinks", 0) == 1]
    if len(deep) > 10:
        F.append(finding("info", "weakly-linked", "%d pages have only one internal link pointing at them." % len(deep), deep[:15]))

    hreflang_pages = sum(1 for r in rows if r.get("hreflang"))
    for r in rows:
        r.pop("hreflang", None)
    return {"command": "crawl", "start": start, "pages_crawled": len(rows), "hit_limit": len(rows) >= max_pages,
            "html_pages": sum(1 for r in rows if "word_count" in r), "hreflang_pages": hreflang_pages,
            "sitemap_urls": len(sitemap_urls), "page_issues": page_issues, "pages": rows,
            "findings": sort_findings(F), "summary": count_findings(F)}


def cmd_diff(args) -> dict:
    with open(args.before, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(args.after, encoding="utf-8") as fh:
        b = json.load(fh)
    pa = {p["url"]: p for p in a.get("pages", [])}
    pb = {p["url"]: p for p in b.get("pages", [])}
    changes = []
    for u in sorted(set(pa) | set(pb)):
        x, y = pa.get(u), pb.get(u)
        if x is None:
            changes.append({"url": u, "change": "new page", "after": y.get("status")})
            continue
        if y is None:
            changes.append({"url": u, "change": "not found in new crawl", "before": x.get("status")})
            continue
        for k in ("status", "indexable", "canonical", "title", "description", "h1"):
            if x.get(k) != y.get(k):
                changes.append({"url": u, "change": k, "before": x.get(k), "after": y.get(k)})
        new_codes = sorted(set(y.get("findings") or []) - set(x.get("findings") or []))
        fixed = sorted(set(x.get("findings") or []) - set(y.get("findings") or []))
        if new_codes:
            changes.append({"url": u, "change": "new issues", "after": new_codes})
        if fixed:
            changes.append({"url": u, "change": "fixed issues", "before": fixed})
    F = []
    regress = [c for c in changes if (c["change"] == "indexable" and c.get("after") is False)
               or (c["change"] == "status" and isinstance(c.get("after"), int) and c["after"] >= 400)]
    if regress:
        F.append(finding("blocker", "regression", "%d pages became non-indexable or broken." % len(regress), regress[:25]))
    sa, sb = a.get("summary", {}), b.get("summary", {})
    return {"command": "diff", "before": args.before, "after": args.after,
            "summary_before": sa, "summary_after": sb, "changes": changes,
            "findings": F}
