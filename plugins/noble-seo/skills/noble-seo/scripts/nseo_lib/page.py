"""`page` and `headers` commands: single-URL / single-file on-page checks."""
from __future__ import annotations

import os
import re
import urllib.parse

import secrets

from .core import (Response, fetch, fetch_failed, finding, is_html, is_local, jsonld_types, normalize_url,
                   origin, parse_html, sort_findings, count_findings, ensure_url)

HREFLANG_RE = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{4})?(-(?!uk$)[a-z]{2})?)$", re.I)  # no UN M.49 (es-419); UK -> GB


def robots_directives(values: list, bots: tuple = ("googlebot",)) -> set:
    """Directives that apply to `bots` (Google by default).

    In X-Robots-Tag a "name: directive" prefix scopes that directive, and the unprefixed ones that
    follow it in the same value, to one crawler: "bingbot: noindex" says nothing about Google."""
    out = set()
    for v in values:
        scope = None  # None = applies to every crawler
        for part in v.split(","):
            part = part.strip().lower()
            if ":" in part and not part.startswith(("max-", "unavailable_after")):
                scope, part = [x.strip() for x in part.split(":", 1)]
            if part and (scope is None or scope in bots):
                out.add(part)
    return out


LINK_CANONICAL_RE = re.compile(r'''<([^>]+)>\s*;[^,]*\brel\s*=\s*["']?canonical\b''', re.I)


def header_canonical(headers: dict):
    """URL from an HTTP `Link: <url>; rel="canonical"` header, if any."""
    m = LINK_CANONICAL_RE.search(headers.get("link", "") or "")
    return m.group(1).strip() if m else None


BUNDLE_RE = re.compile(r"/(?:assets|_next|_nuxt|_app|static/js|build)/|"
                       r"(?:^|/)(?:main|app|index|bundle|runtime|vendor|chunk)(?:[.-][\w.-]*)?\.m?js", re.I)


def _is_app_bundle(script: dict, page_url: str | None) -> bool:
    """True for a first-party script that looks like a JS-app bundle (not analytics or a small
    helper script), so a near-empty page that loads it is probably rendered in the browser."""
    src = script.get("src")
    if not src:
        return False
    host = urllib.parse.urlsplit(src).netloc
    if host and page_url and host != urllib.parse.urlsplit(page_url).netloc:
        return False  # third-party: analytics, widgets, CDNs
    return script.get("type") == "module" or bool(BUNDLE_RE.search(src))


def analyze_html(html: str, url: str | None = None, headers: dict | None = None,
                 status: int | None = None) -> dict:
    """Run every on-page check. `url` may be None for local files."""
    headers = headers or {}
    p = parse_html(html)
    F = []
    is_https = bool(url and url.startswith("https://"))
    local = is_local(url)  # a local build normally points its canonical, hreflang and og:url at production

    # --- title / description
    title = p.title
    desc = p.first_meta("description")
    if not title:
        F.append(finding("high", "title-missing", "No <title> element."))
    else:
        if len(title) > 60:
            F.append(finding("low", "title-long", "Title is %d chars; Google truncates by pixel width "
                             "(roughly 50-60 chars) on desktop." % len(title), title))
        if len(title) < 15:
            F.append(finding("low", "title-short", "Title is very short (%d chars)." % len(title), title))
    if p.titles > 1:
        F.append(finding("medium", "title-multiple", "%d <title> elements; keep exactly one." % p.titles))
    if not desc:
        F.append(finding("medium", "description-missing", "No meta description."))
    elif len(desc) > 160:
        F.append(finding("low", "description-long", "Meta description is %d chars; it will likely be "
                         "truncated in results (~155-160)." % len(desc)))
    elif len(desc) < 50:
        F.append(finding("low", "description-short", "Meta description is short (%d chars)." % len(desc), desc))

    # --- robots
    meta_robots = p.meta("robots") + p.meta("googlebot")
    header_robots = [headers["x-robots-tag"]] if headers.get("x-robots-tag") else []
    directives = robots_directives(meta_robots + header_robots)
    indexable = "noindex" not in directives and "none" not in directives
    if not indexable:
        src = "X-Robots-Tag header" if robots_directives(header_robots) & {"noindex", "none"} else "robots meta"
        F.append(finding("blocker", "noindex", "Page is noindex (%s). Fine only if intentional." % src,
                         sorted(directives)))
    if "nofollow" in directives:
        F.append(finding("medium", "nofollow-page", "Page-level nofollow: crawlers won't follow its links."))
    if "nosnippet" in directives:
        F.append(finding("medium", "nosnippet", "nosnippet blocks text snippets and AI Overviews use."))

    # --- canonical
    canon_links = p.link_rel("canonical")
    canon_header = header_canonical(headers)
    canonical = None
    if not canon_links and not canon_header:
        F.append(finding("medium", "canonical-missing", "No rel=canonical."))
    else:
        # The HTML tag wins when both exist; a Link header alone is a valid canonical.
        hrefs = sorted({l.get("href", "") for l in canon_links}) or [canon_header]
        if len(hrefs) > 1:
            F.append(finding("high", "canonical-multiple", "Conflicting canonicals; Google may ignore all.", hrefs))
        raw = hrefs[0]
        if not re.match(r"^https?://", raw, re.I):
            F.append(finding("medium", "canonical-relative", "Canonical should be an absolute URL.", raw))
        canonical = normalize_url(raw, url) if url else raw
        if url and canonical:
            cu, uu = urllib.parse.urlsplit(canonical), urllib.parse.urlsplit(url)
            if cu.netloc and cu.netloc != uu.netloc and local and not is_local(canonical):
                same = (cu.path or "/") == (uu.path or "/")
                F.append(finding("info" if same else "medium", "canonical-production-host",
                                 "Local build: canonical points at the production host%s." % (
                                     " with the same path (expected)" if same else " but a DIFFERENT path than this page"),
                                 canonical))
            elif cu.netloc and cu.netloc != uu.netloc:
                F.append(finding("high", "canonical-cross-host",
                                 "Canonical points to another host; this page will likely drop out of the index.",
                                 canonical))
            elif normalize_url(url) != canonical:
                F.append(finding("info", "canonical-other", "Canonical points to a different URL.", canonical))
            if is_https and canonical.startswith("http://"):
                F.append(finding("high", "canonical-http", "HTTPS page canonicalises to http://.", canonical))
    if canon_header and canon_links:
        from_header = normalize_url(canon_header, url) if url else canon_header
        if from_header != canonical:
            F.append(finding("high", "canonical-header-conflict",
                             "Link header and HTML canonical disagree; Google may ignore both.",
                             {"header": from_header, "html": canonical}))
        else:
            F.append(finding("info", "canonical-header-and-html", "Canonical set in both Link header and HTML (they agree)."))

    # --- headings, lang, viewport
    if not p.h1:
        F.append(finding("medium", "h1-missing", "No <h1>."))
    elif len(p.h1) > 1:
        F.append(finding("low", "h1-multiple", "%d <h1> elements." % len(p.h1), p.h1[:5]))
    if not p.lang:
        F.append(finding("low", "lang-missing", "<html> has no lang attribute."))
    if not p.first_meta("viewport"):
        F.append(finding("medium", "viewport-missing", "No meta viewport; page is not mobile-friendly."))

    # --- social
    og = {k: p.first_meta(k) for k in ("og:title", "og:description", "og:image", "og:url", "og:type")}
    tw = {k: p.first_meta(k) for k in ("twitter:card", "twitter:title", "twitter:image")}
    for k in ("og:title", "og:description", "og:image"):
        if not og[k]:
            F.append(finding("low", "og-missing", "Missing %s (link previews will be weak)." % k))
    if og["og:image"] and not re.match(r"^https?://", og["og:image"], re.I):
        F.append(finding("medium", "og-image-relative", "og:image must be an absolute URL.", og["og:image"]))
    if not tw["twitter:card"]:
        F.append(finding("low", "twitter-card-missing", "No twitter:card (X falls back to OG but card type defaults to summary)."))

    # --- structured data
    ld = p.jsonld()
    types = []
    for block in ld:
        if block["ok"]:
            types += jsonld_types(block["data"])
        else:
            F.append(finding("high", "jsonld-invalid", "JSON-LD block does not parse: %s" % block["error"],
                             block["snippet"]))
    microdata = any("itemtype" in (m or {}) for m in p.metas)  # rough signal only

    # --- hreflang
    alternates = [l for l in p.links if "alternate" in l.get("rel", "").lower().split() and l.get("hreflang")]
    hreflang = [{"hreflang": l.get("hreflang"), "href": l.get("href")} for l in alternates]
    if hreflang:
        bad = [h for h in hreflang if not HREFLANG_RE.match(h["hreflang"] or "")]
        if bad:
            F.append(finding("medium", "hreflang-invalid-code", "Invalid hreflang codes (use ISO 639-1 language, optional ISO 3166-1 region).", bad))
        if url:
            selfs = [h for h in hreflang if normalize_url(h["href"] or "", url) in (normalize_url(url), canonical)]
            if local and not selfs:  # production hrefs on a local build: compare paths only
                here = urllib.parse.urlsplit(url).path or "/"
                selfs = [h for h in hreflang if (urllib.parse.urlsplit(h["href"] or "").path or "/") == here]
            if not selfs:
                F.append(finding("medium", "hreflang-no-self", "hreflang set has no self-referencing entry."))
        if not any((h["hreflang"] or "").lower() == "x-default" for h in hreflang):
            F.append(finding("info", "hreflang-no-x-default", "No x-default alternate."))
        rel = [h for h in hreflang if not re.match(r"^https?://", h["href"] or "", re.I)]
        if rel:
            F.append(finding("medium", "hreflang-relative", "hreflang hrefs must be absolute URLs.", rel[:5]))

    # --- images
    no_alt = [i.get("src") for i in p.images if "alt" not in i]
    no_dims = [i.get("src") for i in p.images if not (i.get("width") and i.get("height"))
               and "fill" not in i and "data-nimg" not in i]
    if no_alt:
        F.append(finding("low", "img-alt-missing", "%d <img> without alt attribute." % len(no_alt), no_alt[:10]))
    if no_dims:
        F.append(finding("low", "img-dimensions-missing", "%d <img> without width/height (CLS risk)." % len(no_dims), no_dims[:10]))

    # --- mixed content
    if is_https:
        insecure = [x.get("src") for x in p.images + p.iframes if (x.get("src") or "").startswith("http://")]
        insecure += [s["src"] for s in p.scripts if (s.get("src") or "").startswith("http://")]
        if insecure:
            F.append(finding("medium", "mixed-content", "HTTP resources on an HTTPS page.", insecure[:10]))

    # --- content / links
    text = p.visible_text()
    words = len(text.split())
    js_app = any(_is_app_bundle(s, url) for s in p.scripts)
    if words < 50 and indexable and js_app:
        F.append(finding("high", "content-js-only", "Only ~%d visible words in the server HTML and the page loads a "
                         "JavaScript app: crawlers that don't run JS, link previews and most AI crawlers see an almost "
                         "empty page. Prerender/SSR public pages (see seo-code)." % words))
    elif words < 200 and indexable:
        F.append(finding("info", "thin-content", "Only ~%d visible words in the server HTML. If the page "
                         "renders content with JavaScript, crawlers may see less." % words))
    links = []
    for a in p.anchors:
        href = a.get("href")
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absu = normalize_url(href, url) if url else href
        if absu:
            links.append({"url": absu, "text": " ".join(a["text"].split())[:80],
                          "nofollow": "nofollow" in a["rel"].lower(), "hidden": a["hidden"]})
    empty_text = [l["url"] for l in links if not l["text"]]
    if len(empty_text) > 5:
        F.append(finding("info", "links-no-text", "%d links have no anchor text (image links need alt)." % len(empty_text)))

    refresh = p.first_meta("refresh")
    if refresh:
        target = refresh.split("url=", 1)[-1].strip(" '\"") if "url=" in refresh.lower() else None
        F.append(finding("high" if target else "low", "meta-refresh",
                         "Meta refresh%s; use a server-side 301/308 redirect instead." % (" redirect" if target else ""),
                         refresh))
    if p.nosnippet_elements:
        F.append(finding("info", "data-nosnippet", "%d elements use data-nosnippet (excluded from snippets and AI answers)."
                         % p.nosnippet_elements))

    if status and status >= 400:
        F.insert(0, finding("blocker", "http-error", "Page returns HTTP %d." % status))

    return {
        "title": title,
        "description": desc,
        "canonical": canonical,
        "indexable": indexable and not (status and status >= 400),
        "robots": sorted(directives),
        "data_nosnippet_elements": p.nosnippet_elements,
        "meta_refresh": refresh,
        "lang": p.lang,
        "h1": p.h1,
        "headings": p.headings[:40],
        "og": og,
        "twitter": tw,
        "jsonld_types": sorted(set(types)),
        "jsonld_blocks": len(ld),
        "hreflang": hreflang,
        "word_count": words,
        "images": len(p.images),
        "links": links,
        "findings": sort_findings(F),
        "summary": count_findings(F),
        "_parser": p,
    }


def cmd_page(args) -> dict:
    target = args.target
    if os.path.isfile(target):
        local = Response()
        with open(target, "rb") as fh:
            local.body = fh.read()
        html = local.text()  # honours <meta charset>, defaults to UTF-8
        res = analyze_html(html, url=args.base_url)
        res.update({"command": "page", "target": target})
    else:
        url = ensure_url(target)
        r = fetch(url, ua=args.ua)
        if r.error:
            return {"command": "page", "target": url, "error": r.error,
                    "findings": [fetch_failed(r.error)]}
        res = analyze_html(r.text(), url=r.final_url, headers=r.headers, status=r.status)
        if r.chain:
            sev = "medium" if len(r.chain) > 1 else "info"
            res["findings"].insert(0, finding(sev, "redirected", "%d redirect hop(s) before the final URL."
                                              % len(r.chain), r.chain))
        if not is_html(r):
            res["findings"].insert(0, finding("info", "not-html", "Content-Type is %r." % r.headers.get("content-type")))
        res.update({"command": "page", "target": url, "http": r.to_dict()})
    res.pop("_parser", None)
    if not getattr(args, "links", False):
        res["links_count"] = len(res.pop("links"))
    return res


def soft_404_probe(url: str, ua: str | None = None):
    """Request a made-up URL on `url`'s host; a 200 answer means the site serves soft 404s."""
    probe = origin(url) + "/nseo-probe-" + secrets.token_hex(6)
    pr = fetch(probe, ua=ua)
    if pr.error or pr.status != 200:
        return None
    return finding("high", "soft-404", "A made-up URL returns 200 instead of 404/410%s. Search engines treat such "
                   "pages as soft 404s and spend crawl budget on them." % (
                       " (after redirecting to %s)" % pr.final_url if pr.chain else ""), probe)


SECURITY_HEADERS = ["strict-transport-security", "content-security-policy", "x-content-type-options",
                    "x-frame-options", "referrer-policy", "permissions-policy"]


def cmd_headers(args) -> dict:
    url = ensure_url(args.url)
    r = fetch(url, ua=args.ua or "browser")
    F = []
    if r.error:
        return {"command": "headers", "url": url, "error": r.error,
                "findings": [fetch_failed(r.error)]}
    h = r.headers
    if r.status >= 400:
        F.append(finding("blocker", "http-error", "HTTP %d" % r.status))
    if len(r.chain) > 1:
        F.append(finding("medium", "redirect-chain", "%d hops; point links and redirects straight at the final URL." % len(r.chain), r.chain))
    xr = robots_directives([h["x-robots-tag"]]) if h.get("x-robots-tag") else set()
    if xr & {"noindex", "none"}:
        F.append(finding("blocker", "x-robots-noindex", "X-Robots-Tag blocks indexing.", h["x-robots-tag"]))
    ctype = h.get("content-type", "")
    if "html" in ctype and len(r.body) > 1024 and not h.get("content-encoding"):
        F.append(finding("medium", "no-compression", "HTML served without gzip/br compression."))
    if "html" in ctype and "charset" not in ctype.lower():
        F.append(finding("low", "no-charset", "Content-Type has no charset."))
    if not h.get("cache-control"):
        F.append(finding("low", "no-cache-control", "No Cache-Control header."))
    if r.final_url.startswith("https://"):
        if not h.get("strict-transport-security"):
            F.append(finding("low", "no-hsts", "No Strict-Transport-Security header."))
        http_variant = "http://" + r.final_url[len("https://"):]
        hr = fetch(http_variant, ua="browser", follow=False)
        if not hr.error:
            loc = hr.headers.get("location", "")
            if hr.status not in (301, 308) or not loc.startswith("https://"):
                F.append(finding("high", "http-not-redirected",
                                 "http:// does not permanently redirect to https:// (status %d)." % hr.status, loc or None))
    elif is_local(r.final_url):
        F.append(finding("info", "local-host", "Local host: HTTPS, HSTS and http->https redirect checks were skipped. "
                         "Check them on the deployed site."))
    else:
        F.append(finding("high", "not-https", "Final URL is not HTTPS."))
    if r.status == 200:
        soft = soft_404_probe(r.final_url, args.ua or "browser")
        if soft:
            F.append(soft)
    missing_sec = [x for x in SECURITY_HEADERS[1:] if x not in h]
    if missing_sec:
        F.append(finding("info", "security-headers-missing", "Missing security headers (not a ranking factor, but "
                         "a site-quality and hacking-risk signal).", missing_sec))
    keep = ["content-type", "content-encoding", "cache-control", "age", "etag", "last-modified", "vary",
            "x-robots-tag", "link", "server", "x-powered-by", "cf-cache-status", "x-vercel-cache",
            "x-cache"] + SECURITY_HEADERS
    return {"command": "headers", "url": url, "http": r.to_dict(),
            "headers": {k: h[k] for k in keep if k in h},
            "findings": sort_findings(F), "summary": count_findings(F)}
