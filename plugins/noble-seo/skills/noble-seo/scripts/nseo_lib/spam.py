"""`spam-scan` command: hacked-site spam and cloaking signals for a URL or a source tree."""
from __future__ import annotations

import os
import re
import urllib.parse

from .core import fetch, fetch_failed, finding, sort_findings, count_findings, ensure_url, parse_html

SPAM_TERMS = re.compile(
    r"\b(viagra|cialis|levitra|tramadol|xanax|phentermine|kamagra|online\s+casino|slot\s+gacor|"
    r"situs\s+judi|judi\s+online|togel|sbobet|bandar\s+bola|replica\s+(?:watch|watches|rolex|bags?)|"
    r"payday\s+loans?|cheap\s+(?:jerseys|nfl\s+jerseys)|essay\s+writing\s+service|porn\s+(?:videos?|tube)|xxx\s+(?:videos?|movies?)|escort\s+service|"
    r"crypto\s+giveaway|double\s+your\s+bitcoin)\b", re.I)
JP_CHARS = re.compile(r"[぀-ヿ]")
SUSPICIOUS_JS = [
    (re.compile(r"eval\s*\(\s*atob\s*\("), "eval(atob(...)) — decodes and runs hidden code"),
    (re.compile(r"eval\s*\(\s*(?:unescape|decodeURIComponent)\s*\("), "eval(unescape(...))"),
    (re.compile(r"document\.write\s*\(\s*unescape\s*\("), "document.write(unescape(...))"),
    (re.compile(r"String\.fromCharCode\((?:\s*\d+\s*,){40,}"), "long String.fromCharCode payload"),
    (re.compile(r"document\.referrer[^;]{0,120}(?:google|bing|yahoo)[^;]{0,200}(?:location|window\.open)", re.I),
     "redirect that only fires for search-engine visitors"),
    (re.compile(r"navigator\.userAgent[^;]{0,120}(?:googlebot|bingbot)", re.I), "content switched on bot user-agent"),
]
SUSPICIOUS_SRC = [
    (re.compile(r"eval\s*\(\s*(?:base64_decode|gzinflate|gzuncompress|str_rot13)\s*\(", re.I), "PHP eval of encoded payload", "high"),
    (re.compile(r"(?:assert|eval|system|shell_exec|passthru)\s*\(\s*\$_(?:POST|GET|REQUEST|COOKIE)", re.I), "PHP executes request input (web shell)", "blocker"),
    (re.compile(r"preg_replace\s*\(\s*['\"][^'\"]*/e['\"]", re.I), "preg_replace /e code execution", "high"),
    (re.compile(r"RewriteCond\s+%\{HTTP_USER_AGENT\}.*(?:google|bing)", re.I), ".htaccess rule keyed on search-bot user-agent (cloaking)", "high"),
    (re.compile(r"RewriteCond\s+%\{HTTP_REFERER\}.*(?:google|bing|yahoo)", re.I), ".htaccess redirect for search visitors", "high"),
    (re.compile(r"\$_SERVER\[['\"]HTTP_USER_AGENT['\"]\][^;]{0,200}(?:googlebot|bingbot)", re.I), "server code switching on bot user-agent", "high"),
]
SRC_EXT = (".php", ".phtml", ".js", ".mjs", ".html", ".htm", ".htaccess", ".ts", ".tsx", ".jsx", ".py", ".rb", ".twig", ".liquid")
SKIP = {"node_modules", ".git", "vendor", "dist", "build", ".next", "target", "out", ".venv", "venv", "__pycache__"}


def _words(text: str) -> set:
    return set(re.findall(r"[a-zÀ-ɏ぀-ヿ一-鿿]{3,}", text.lower()))


def scan_url(url: str) -> dict:
    F = []
    g = fetch(url, ua="googlebot")
    b = fetch(url, ua="browser")
    if g.error or b.error:
        return {"findings": [fetch_failed(g.error or b.error, "high", "Fetch failed: ")]}
    pg, pb = parse_html(g.text()), parse_html(b.text())
    tg, tb = pg.visible_text(), pb.visible_text()
    wg, wb = _words(tg), _words(tb)
    sim = len(wg & wb) / float(len(wg | wb) or 1)
    comparison = {"googlebot": {"status": g.status, "final_url": g.final_url, "title": pg.title, "words": len(tg.split())},
                  "browser": {"status": b.status, "final_url": b.final_url, "title": pb.title, "words": len(tb.split())},
                  "text_similarity": round(sim, 2)}
    if g.final_url != b.final_url and urllib.parse.urlsplit(g.final_url).netloc != urllib.parse.urlsplit(b.final_url).netloc:
        F.append(finding("blocker", "cloaked-redirect", "Googlebot and browsers are sent to different hosts.",
                         [g.final_url, b.final_url]))
    if (pg.title or "") != (pb.title or "") and sim < 0.5:
        F.append(finding("blocker", "cloaking-suspected", "Googlebot gets a different title and mostly different text than browsers. "
                         "Rule out bot-protection pages (Cloudflare, etc.) before concluding it's a hack.",
                         {"googlebot_title": pg.title, "browser_title": pb.title}))
    elif sim < 0.5 and max(len(wg), len(wb)) > 50:
        F.append(finding("high", "content-differs", "Googlebot and browser text overlap only %.0f%%." % (sim * 100)))
    spam_g = sorted({m.group(0).lower() for m in SPAM_TERMS.finditer(tg)})
    spam_b = sorted({m.group(0).lower() for m in SPAM_TERMS.finditer(tb)})
    only_bot = sorted(set(spam_g) - set(spam_b))
    if only_bot:
        F.append(finding("blocker", "spam-for-bots", "Spam terms shown only to Googlebot.", only_bot))
    elif spam_g:
        F.append(finding("high", "spam-terms", "Spam-associated terms on the page (check they're legitimate).", spam_g))
    lang = (pb.lang or "").lower()
    jp = len(JP_CHARS.findall(tg))
    if jp > 50 and not lang.startswith("ja"):
        F.append(finding("blocker" if len(JP_CHARS.findall(tb)) < 10 else "high", "japanese-keyword-hack",
                         "%d Japanese characters on a non-Japanese page (classic Japanese keyword hack signature)." % jp))
    # Hacked sites often redirect only visitors who arrive from a search result.
    s = fetch(url, ua="browser", extra_headers={"Referer": "https://www.google.com/"})
    if not s.error:
        ts = parse_html(s.text()).visible_text()
        comparison["search_referrer"] = {"status": s.status, "final_url": s.final_url, "words": len(ts.split())}
        if urllib.parse.urlsplit(s.final_url).netloc != urllib.parse.urlsplit(b.final_url).netloc:
            F.append(finding("blocker", "search-referrer-redirect", "Visitors arriving from Google are redirected to "
                             "another host; direct visitors are not (a common hacked-site pattern).",
                             [b.final_url, s.final_url]))
        else:
            only_ref = sorted({m.group(0).lower() for m in SPAM_TERMS.finditer(ts)} - set(spam_b))
            if only_ref:
                F.append(finding("blocker", "spam-for-search-visitors", "Spam terms shown only to visitors arriving "
                                 "from Google.", only_ref))
    for label, p in (("googlebot", pg), ("browser", pb)):
        host = urllib.parse.urlsplit(url).netloc
        hidden_ext = [a["href"] for a in p.anchors if a["hidden"] and (a.get("href") or "").startswith("http")
                      and urllib.parse.urlsplit(a["href"]).netloc != host]
        if hidden_ext:
            F.append(finding("high", "hidden-links", "Hidden links to other sites (%s view)." % label, hidden_ext[:15]))
            break
    for s in pg.scripts + pb.scripts:
        for rx, why in SUSPICIOUS_JS:
            if s["content"] and rx.search(s["content"]):
                F.append(finding("high", "suspicious-script", why, s["content"][:160]))
                break
    return {"comparison": comparison, "findings": F}


def scan_dir(root: str) -> dict:
    F = []
    scanned = 0
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for f in files:
            if not (f.endswith(SRC_EXT) or f == ".htaccess"):
                continue
            path = os.path.join(dirpath, f)
            try:
                if os.path.getsize(path) > 3_000_000:
                    continue
                with open(path, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            scanned += 1
            rel = os.path.relpath(path, root)
            minified = ".min." in f or (text.count("\n") < 3 and len(text) > 5000)
            for rx, why, sev in SUSPICIOUS_SRC:
                m = rx.search(text)
                if m:
                    line = text.count("\n", 0, m.start()) + 1
                    F.append(finding(sev, "suspicious-code", why, "%s:%d" % (rel, line)))
            if f.endswith((".js", ".mjs", ".html", ".htm", ".php")):
                for rx, why in SUSPICIOUS_JS:
                    m = rx.search(text)
                    if m:
                        line = text.count("\n", 0, m.start()) + 1
                        F.append(finding("low" if minified else "medium", "suspicious-js", why, "%s:%d" % (rel, line)))
            if f.endswith((".html", ".htm", ".php", ".twig", ".liquid")):
                terms = sorted({m.group(0).lower() for m in SPAM_TERMS.finditer(text)})
                if terms:
                    F.append(finding("medium", "spam-terms-in-source", "Spam-associated terms in a template.", {"file": rel, "terms": terms[:10]}))
    return {"files_scanned": scanned, "findings": F}


def cmd_spam_scan(args) -> dict:
    t = args.target
    if os.path.isdir(t):
        res = scan_dir(os.path.abspath(t))
        res["target"] = os.path.abspath(t)
    else:
        u = ensure_url(t)
        res = scan_url(u)
        res["target"] = u
    res["command"] = "spam-scan"
    res["findings"] = sort_findings(res["findings"])
    res["summary"] = count_findings(res["findings"])
    res["next_steps"] = ("Also check Search Console > Security & Manual actions, and search "
                         "`site:<domain>` for pages you didn't create.")
    return res
