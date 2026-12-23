"""`robots` command: RFC 9309 robots.txt parsing with Google-style matching."""
from __future__ import annotations

import re
import urllib.parse

from .core import fetch, fetch_failed, finding, sort_findings, count_findings, ensure_url, origin

# Crawlers worth reporting on. Purpose notes help the GEO skill explain policy choices.
BOTS = [
    ("Googlebot", "Google Search"),
    ("Bingbot", "Bing Search (also feeds Copilot and other engines)"),
    ("Google-Extended", "Gemini/Vertex training & grounding control token (not a crawler)"),
    ("Applebot", "Apple Search / Siri / Spotlight"),
    ("Applebot-Extended", "Apple AI training control token"),
    ("GPTBot", "OpenAI model training"),
    ("OAI-SearchBot", "ChatGPT search results"),
    ("ChatGPT-User", "ChatGPT user-triggered fetches"),
    ("ClaudeBot", "Anthropic model training"),
    ("Claude-SearchBot", "Claude search results"),
    ("Claude-User", "Claude user-triggered fetches"),
    ("PerplexityBot", "Perplexity search index"),
    ("Perplexity-User", "Perplexity user-triggered fetches"),
    ("CCBot", "Common Crawl (used by many AI datasets)"),
    ("Bytespider", "ByteDance"),
    ("meta-externalagent", "Meta AI"),
    ("Amazonbot", "Amazon / Alexa"),
    ("DuckAssistBot", "DuckDuckGo AI answers"),
    ("Baiduspider", "Baidu Search (China)"),
    ("YandexBot", "Yandex Search (also obeys a 'Yandex' group)"),
    ("Yeti", "Naver Search (South Korea)"),
    ("SeznamBot", "Seznam Search (Czech Republic)"),
]


# Crawlers that fall back to another crawler's group when they have no group of their own
# (Google: https://developers.google.com/search/docs/crawling-indexing/overview-google-crawlers).
FALLBACK = {
    "googlebot-image": "googlebot", "googlebot-news": "googlebot", "googlebot-video": "googlebot",
    "storebot-google": "googlebot", "google-inspectiontool": "googlebot",
    "yandexbot": "yandex",
}


def _decode_path(s: str) -> str:
    """Percent-decode, except %2F which must stay distinct from '/'."""
    return urllib.parse.unquote(s.replace("%2F", "\x00").replace("%2f", "\x00")).replace("\x00", "%2F")


class Robots:
    def __init__(self, text: str):
        self.groups: list = []  # [{"agents":[...], "rules":[(allow:bool, pattern)]}]
        self.sitemaps: list = []
        self.crawl_delays: dict = {}
        self.unknown: list = []
        self._parse(text)

    def _parse(self, text: str):
        current = None
        last_was_agent = False
        for lineno, raw in enumerate(text.splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                if line:
                    self.unknown.append({"line": lineno, "text": raw.strip()})
                continue
            key, val = line.split(":", 1)
            key, val = key.strip().lower(), val.strip()
            if key in ("user-agent", "useragent"):
                if not last_was_agent or current is None:
                    current = {"agents": [], "rules": []}
                    self.groups.append(current)
                current["agents"].append(val.lower())
                last_was_agent = True
                continue
            last_was_agent = False
            if key == "sitemap":
                self.sitemaps.append(val)
            elif key in ("allow", "disallow"):
                if current is None:
                    self.unknown.append({"line": lineno, "text": raw.strip(), "why": "rule before any user-agent"})
                    continue
                if key == "disallow" and val == "":
                    continue  # empty disallow == allow all
                current["rules"].append((key == "allow", val))
            elif key == "crawl-delay" and current is not None:
                for a in current["agents"]:
                    self.crawl_delays[a] = val
            else:
                self.unknown.append({"line": lineno, "text": raw.strip()})

    def group_for(self, bot: str):
        """Group for a crawler: exact product-token match (case-insensitive), then documented
        fallbacks (e.g. Googlebot-Image -> Googlebot), then '*'. Same-token groups are merged."""
        token = bot.lower()
        tokens = [token]
        while token in FALLBACK:
            token = FALLBACK[token]
            tokens.append(token)
        for t in tokens:
            rules = [r for g in self.groups if t in g["agents"] for r in g["rules"]]
            if any(t in g["agents"] for g in self.groups):
                return t, rules
        star = [r for g in self.groups if "*" in g["agents"] for r in g["rules"]]
        if any("*" in g["agents"] for g in self.groups):
            return "*", star
        return None, []

    @staticmethod
    def _match(pattern: str, path: str) -> bool:
        anchored = pattern.endswith("$")
        body = pattern[:-1] if anchored else pattern  # only a trailing $ is an anchor
        regex = "".join(".*" if ch == "*" else re.escape(ch) for ch in _decode_path(body))
        return re.match(regex + ("$" if anchored else ""), _decode_path(path)) is not None

    def allowed(self, bot: str, path: str):
        agent, rules = self.group_for(bot)
        best = None  # (length, allow, pattern)
        for allow, pat in rules:
            if self._match(pat, path):
                key = (len(pat), allow)  # longest wins; on tie allow wins (True > False)
                if best is None or key > best[:2]:
                    best = (len(pat), allow, pat)
        if best is None:
            return True, agent, None
        return best[1], agent, ("Allow: " if best[1] else "Disallow: ") + best[2]


def cmd_robots(args) -> dict:
    base = origin(ensure_url(args.url))
    url = base + "/robots.txt"
    r = fetch(url)
    F = []
    if r.error:
        return {"command": "robots", "url": url, "error": r.error,
                "findings": [fetch_failed(r.error, "high")]}
    if r.status == 404 or r.status == 410:
        F.append(finding("info", "robots-missing", "No robots.txt (everything is crawlable). Add one to list your sitemap."))
        text = ""
    elif r.status >= 500 or r.status == 429:
        F.append(finding("blocker", "robots-5xx", "robots.txt returns %d; Google treats prolonged 5xx/429 as 'disallow everything'." % r.status))
        text = ""
    elif r.status >= 400:
        F.append(finding("info", "robots-4xx", "robots.txt returns %d; crawlers treat this as no restrictions." % r.status))
        text = ""
    else:
        text = r.text()
        if r.chain:
            F.append(finding("info", "robots-redirected", "robots.txt redirects.", r.chain))
        if len(r.body) > 500 * 1024:
            F.append(finding("high", "robots-too-big", "robots.txt over 500 KiB; Google ignores content past that limit."))
    rb = Robots(text)
    paths = [_clean_path(p) for p in (args.test or ["/"])]
    results = []
    known = {b.lower() for b, _ in BOTS}
    extra = [(b, "requested with --bot") for b in (getattr(args, "bot", None) or []) if b.lower() not in known]
    for bot, purpose in BOTS + extra:
        row = {"bot": bot, "purpose": purpose}
        for p in paths:
            ok, agent, rule = rb.allowed(bot, p)
            row["group"] = agent or "(none: everything allowed)"
            row[p] = "allow" if ok else "BLOCK"
            if rule and not ok:
                row["rule(%s)" % p] = "%s [group %s]" % (rule, agent)
        results.append(row)
    for row in results:
        if row["bot"] in ("Googlebot", "Bingbot") and "BLOCK" in [row[p] for p in paths]:
            F.append(finding("blocker", "search-bot-blocked", "%s is blocked from %s." % (
                row["bot"], ", ".join(p for p in paths if row[p] == "BLOCK"))))
    if text and not rb.sitemaps:
        F.append(finding("low", "no-sitemap-line", "robots.txt has no Sitemap: line."))
    for sm in rb.sitemaps:
        if not re.match(r"^https?://", sm):
            F.append(finding("medium", "sitemap-relative", "Sitemap URL in robots.txt must be absolute.", sm))
    if rb.unknown:
        F.append(finding("low", "robots-unparsed-lines", "Lines crawlers will ignore.", rb.unknown[:10]))
    if rb.crawl_delays:
        F.append(finding("info", "crawl-delay", "Crawl-delay is ignored by Google (Bing honours it).", rb.crawl_delays))
    return {"command": "robots", "url": url, "status": r.status, "sitemaps": rb.sitemaps,
            "groups": [{"agents": g["agents"], "rule_count": len(g["rules"]),
                        "rules": [("Allow: " if a else "Disallow: ") + pat for a, pat in g["rules"][:100]]}
                       for g in rb.groups],
            "bots": results, "findings": sort_findings(F), "summary": count_findings(F)}


def _clean_path(p: str) -> str:
    """Accept '/x', full URLs, and undo Git Bash (MSYS) path conversion like 'C:/Program Files/Git/x'."""
    if re.match(r"^https?://", p, re.I):
        return path_of(p)
    m = re.match(r"^[A-Za-z]:[/\\].*?[/\\]Git([/\\].*)$", p)
    if m:
        p = m.group(1).replace("\\", "/")
    return p if p.startswith("/") else "/" + p


def path_of(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    return (p.path or "/") + ("?" + p.query if p.query else "")
