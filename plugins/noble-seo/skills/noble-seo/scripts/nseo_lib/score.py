"""`score` command: the seo-audit rubric (references/scoring-rubric.md, v1) as arithmetic.

Reads JSON written by `nseo crawl|robots|sitemap|headers --out` and returns the per-category
table, so two runs on the same data always give the same number."""
from __future__ import annotations

import json
import re

from .core import finding

RUBRIC_VERSION = "v1"
CATEGORIES = [
    (1, "Crawlability & indexability", 25),
    (2, "Status codes & redirects", 15),
    (3, "Canonicalisation & duplicates", 15),
    (4, "Internal linking", 10),
    (5, "On-page metadata", 10),
    (6, "Rendering & mobile", 10),
    (7, "HTTPS & security", 10),
    (8, "International (hreflang)", 5),
]
BASE = {"blocker": 60, "high": 25, "medium": 10, "low": 3}

# Finding code (exact, or prefix ending in "-") -> category. First match wins.
RULES = [
    ("hreflang-", 8),
    ("canonical-http", 3), ("canonical-", 3), ("canonicalised", 3), ("duplicate-", 3),
    ("broken-internal", 4), ("internal-redirects", 4), ("orphan-", 4), ("deep-pages", 4),
    ("weakly-linked", 4), ("links-no-text", 4),
    ("http-error", 2), ("redirect-chain", 2), ("redirect-chains", 2), ("meta-refresh", 2), ("soft-404", 2),
    ("redirected", 2), ("fetch-failed", 2),
    ("not-https", 7), ("http-not-redirected", 7), ("mixed-content", 7), ("no-hsts", 7), ("tls-", 7),
    ("security-headers-missing", 7),
    ("content-js-only", 6), ("viewport-missing", 6), ("thin-content", 6), ("img-dimensions-missing", 6),
    ("title-", 5), ("description-", 5), ("h1-", 5), ("img-alt-missing", 5), ("og-", 5),
    ("twitter-card-missing", 5), ("jsonld-invalid", 5), ("lang-missing", 5),
    ("noindex", 1), ("noindex-pages", 1), ("x-robots-noindex", 1), ("nofollow-page", 1), ("nosnippet", 1),
    ("robots-", 1), ("search-bot-blocked", 1), ("sitemap-", 1), ("no-sitemap-line", 1), ("lastmod-", 1),
    ("not-in-sitemap", 1),
]
# Per-page codes that a crawl-level finding already covers (avoid counting the same problem twice).
COVERED = {"noindex": "noindex-pages", "http-error": "broken-internal"}
SITE_WIDE = {"soft-404", "robots-5xx", "start-redirected"}
BANDS = [(90, "Healthy"), (75, "Good"), (50, "Needs work"), (0, "Critical")]


def category_of(code: str):
    for key, cat in RULES:
        if code == key or (key.endswith("-") and code.startswith(key)):
            return cat
    return None


def spread(share) -> float:
    """Rubric spread factor. `share` is the fraction of crawled HTML pages, or None for site-wide."""
    if share is None or share > 0.25:
        return 1.0
    return 0.7 if share >= 0.05 else 0.4


def _count(f: dict):
    """How many pages a crawl-level finding covers: the number its message starts with, else evidence size."""
    m = re.match(r"\s*(\d+)\b", f.get("message") or "")
    if m:
        return int(m.group(1))
    ev = f.get("evidence")
    return len(ev) if isinstance(ev, list) and ev else None


def collect(results: list) -> tuple:
    """Flatten nseo outputs into issue rows. Returns (issues, meta, notes)."""
    issues, notes = [], []
    meta = {"html_pages": None, "hreflang_pages": None}
    for res in results:
        cmd = res.get("command")
        if cmd == "crawl":
            if "page_issues" not in res:
                notes.append("crawl output is from an older nseo (no page_issues); re-run `nseo crawl` for per-page issues.")
            pages = res.get("html_pages") or res.get("pages_crawled") or 0
            meta.update({"html_pages": pages, "hreflang_pages": res.get("hreflang_pages"),
                         "start": res.get("start"), "pages_crawled": res.get("pages_crawled"),
                         "hit_limit": res.get("hit_limit")})
            crawl_codes = {f.get("code") for f in res.get("findings") or []}
            for code, d in (res.get("page_issues") or {}).items():
                if COVERED.get(code) in crawl_codes:
                    continue
                share = d["pages"] / float(pages) if pages else None
                issues.append({"code": code, "severity": d["severity"], "source": "crawl (per page)",
                               "pages": d["pages"], "share": share})
            for f in res.get("findings") or []:
                n = None if f.get("code") in SITE_WIDE else _count(f)
                share = min(1.0, n / float(pages)) if n is not None and pages else None
                issues.append({"code": f.get("code"), "severity": f.get("severity"), "source": "crawl",
                               "pages": n, "share": share})
        elif cmd in ("robots", "sitemap", "headers"):
            for f in res.get("findings") or []:
                issues.append({"code": f.get("code"), "severity": f.get("severity"), "source": cmd,
                               "pages": None, "share": None})  # site-wide setting
        else:
            notes.append("ignored a %r output: only crawl, robots, sitemap and headers are scored." % cmd)
    return issues, meta, notes


def compute(results: list) -> dict:
    issues, meta, notes = collect(results)
    by_cat: dict = {c: {} for c, _, _ in CATEGORIES}
    unscored = set()
    blockers = []
    for i in issues:
        sev = i["severity"]
        if sev not in BASE:
            continue  # info carries no penalty
        cat = category_of(i["code"] or "")
        if cat is None:
            unscored.add(i["code"])
            continue
        factor = spread(i["share"])
        row = {"code": i["code"], "severity": sev, "source": i["source"], "pages": i["pages"],
               "share_pct": None if i["share"] is None else round(i["share"] * 100, 1),
               "spread": factor, "penalty": round(BASE[sev] * factor, 1)}
        old = by_cat[cat].get(i["code"])
        if old is None or row["penalty"] > old["penalty"]:  # same issue from two commands counts once
            by_cat[cat][i["code"]] = row
        if sev == "blocker":
            blockers.append(i["code"])
    has_hreflang = bool(by_cat[8]) or bool(meta.get("hreflang_pages"))
    active = [(c, n, w) for c, n, w in CATEGORIES if c != 8 or has_hreflang]
    if not has_hreflang:
        notes.append("Category 8 (hreflang) is N/A: no hreflang found. Weights rescaled.")
    wsum = float(sum(w for _, _, w in active))
    table, total = [], 0.0
    for c, name, w in active:
        rows = sorted(by_cat[c].values(), key=lambda r: -r["penalty"])
        score = max(0.0, 100.0 - sum(r["penalty"] for r in rows))
        weight = w * 100.0 / wsum
        total += score * weight / 100.0
        table.append({"category": "%d. %s" % (c, name), "weight": round(weight, 1), "score": round(score, 1),
                      "contribution": round(score * weight / 100.0, 1), "issues": rows})
    raw = int(round(total))
    capped = bool(blockers) and raw > 49
    final = min(raw, 49) if blockers else raw
    band = next(label for floor, label in BANDS if final >= floor)
    F = []
    if capped:
        F.append(finding("info", "blocker-cap", "Arithmetic total was %d; capped at 49 because a blocker is open." % raw,
                         sorted(set(blockers))))
    if unscored:
        F.append(finding("info", "unscored-findings", "Findings outside the rubric's categories (no penalty applied).",
                         sorted(x for x in unscored if x)))
    return {"command": "score", "rubric": RUBRIC_VERSION, "total": final, "arithmetic_total": raw,
            "blocker_cap_applied": capped, "band": band, "blockers": sorted(set(blockers)),
            "comparability": {k: meta.get(k) for k in ("start", "pages_crawled", "html_pages", "hit_limit")},
            "categories": table, "notes": notes, "findings": F}


def cmd_score(args) -> dict:
    results = []
    for path in args.files:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            return {"command": "score", "error": "%s is not an nseo JSON output." % path}
        results.append(data)
    if not any(r.get("command") == "crawl" for r in results):
        return {"command": "score", "error": "Give at least the crawl output (nseo crawl <url> --out crawl.json); "
                                             "robots, sitemap and headers outputs are optional extras."}
    return compute(results)
