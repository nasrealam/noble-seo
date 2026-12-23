"""Shared helpers: HTTP fetching, HTML parsing, findings, output. Stdlib only."""
from __future__ import annotations

import contextlib
import gzip
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser

VERSION = "0.2.0"

UAS = {
    "default": "Mozilla/5.0 (compatible; noble-seo/%s; +https://github.com/nasrealam/noble-seo)" % VERSION,
    "googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "googlebot-mobile": (
        "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36 "
        "(compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    ),
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "browser": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
}

SEVERITIES = ["blocker", "high", "medium", "low", "info"]


def worst_at_or_above(result: dict, threshold: str) -> bool:
    """True if any finding is at least as severe as `threshold`."""
    limit = SEVERITIES.index(threshold)
    return any(SEVERITIES.index(f.get("severity", "info")) <= limit
               for f in result.get("findings") or [] if isinstance(f, dict))

SETTINGS = {"timeout": 20.0, "insecure": False}


def resolve_ua(ua: str | None) -> str:
    if not ua:
        return UAS["default"]
    return UAS.get(ua.lower(), ua)


def finding(severity: str, code: str, message: str, evidence=None) -> dict:
    assert severity in SEVERITIES, severity
    f = {"severity": severity, "code": code, "message": message}
    if evidence is not None:
        f["evidence"] = evidence
    return f


def sort_findings(findings: list) -> list:
    return sorted(findings, key=lambda f: SEVERITIES.index(f["severity"]))


def count_findings(findings: list) -> dict:
    out = {s: 0 for s in SEVERITIES}
    for f in findings:
        out[f["severity"]] += 1
    return out


# --------------------------------------------------------------------------- HTTP


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Response:
    def __init__(self):
        self.url = ""
        self.final_url = ""
        self.status = 0
        self.headers: dict = {}
        self.body = b""
        self.chain: list = []  # [{"url":..., "status":...}] for every hop before final
        self.error = None

    @property
    def ok(self):
        return self.error is None and 200 <= self.status < 300

    def text(self) -> str:
        ctype = self.headers.get("content-type", "")
        m = re.search(r"charset=([\w-]+)", ctype, re.I)
        enc = m.group(1) if m else None
        if not enc:
            m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", self.body[:4096], re.I)
            enc = m.group(1).decode("ascii", "ignore") if m else "utf-8"
        try:
            return self.body.decode(enc, errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "status": self.status,
            "redirects": self.chain,
            "error": self.error,
        }


def _headers(msg) -> dict:
    """Lower-cased header dict; repeated headers are joined with ', ' instead of dropped."""
    out: dict = {}
    for k, v in (msg.items() if msg else []):
        k = k.lower()
        out[k] = out[k] + ", " + v if k in out else v
    return out


def _inflate(raw: bytes, wbits: int, limit: int) -> bytes:
    """Decompress at most `limit` bytes, so a tiny compressed body can't expand without bound."""
    return zlib.decompressobj(wbits).decompress(raw, limit)


def _decode_body(raw: bytes, encoding: str, limit: int = 15_000_000) -> bytes:
    encoding = (encoding or "").lower()
    try:
        if encoding == "gzip" or raw[:2] == b"\x1f\x8b":
            return _inflate(raw, 16 + zlib.MAX_WBITS, limit)
        if encoding == "deflate":
            try:
                return _inflate(raw, zlib.MAX_WBITS, limit)
            except zlib.error:
                return _inflate(raw, -zlib.MAX_WBITS, limit)
    except (OSError, zlib.error):
        return raw
    return raw


def describe_error(e: Exception) -> str:
    """Error text for a failed request, with a hint for the common TLS-trust failure."""
    msg = "%s: %s" % (type(e).__name__, e)
    reason = getattr(e, "reason", e)
    if isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in msg:
        if tls_site_fault(msg):
            msg += (" -- The site's TLS certificate is invalid (expired, wrong host name or self-signed). "
                    "Browsers and crawlers will refuse it too.")
        else:
            msg += (" -- TLS certificate could not be verified. This is usually this machine's trust store "
                    "(proxy, antivirus or missing CA bundle), but an incomplete certificate chain on the "
                    "site looks the same: confirm in a browser or an SSL checker. Use --insecure to proceed "
                    "(findings are then not evidence about the site's certificate).")
    return msg


def tls_site_fault(error: str) -> bool:
    """True when a certificate failure is clearly the site's fault rather than local trust."""
    e = (error or "").lower()
    if "in certificate chain" in e:  # self-signed root injected by a proxy or antivirus
        return False
    return any(x in e for x in ("has expired", "not yet valid", "hostname mismatch", "not valid for",
                                "self-signed certificate", "self signed certificate"))


def fetch_failed(error, severity: str = "blocker", prefix: str = "") -> dict:
    """Finding for a failed fetch. TLS-trust failures are about this machine, not the site."""
    error = str(error)
    if "CERTIFICATE_VERIFY_FAILED" in error:
        if tls_site_fault(error):
            return finding("blocker", "tls-invalid", prefix + error)
        return finding("info", "tls-untrusted", error)
    return finding(severity, "fetch-failed", prefix + error)


def fetch(url: str, ua: str | None = None, method: str = "GET", max_redirects: int = 10,
          max_bytes: int = 15_000_000, follow: bool = True, data: bytes | None = None,
          extra_headers: dict | None = None) -> Response:
    """Fetch a URL, following redirects manually so every hop is recorded."""
    resp = Response()
    resp.url = url
    ctx = ssl.create_default_context()
    if SETTINGS["insecure"]:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=ctx))
    current = url
    for _ in range(max_redirects + 1):
        headers = {
            "User-Agent": resolve_ua(ua),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Accept-Language": "en;q=0.9,*;q=0.5",
        }
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(current, headers=headers, method=method, data=data)
        try:
            with contextlib.closing(opener.open(req, timeout=SETTINGS["timeout"])) as r:
                status = r.status
                hdrs = _headers(r.headers)
                raw = r.read(max_bytes) if method != "HEAD" else b""
        except urllib.error.HTTPError as e:
            with contextlib.closing(e):
                status = e.code
                hdrs = _headers(e.headers)
                try:
                    raw = e.read(max_bytes) if method != "HEAD" else b""
                except Exception:
                    raw = b""
        except Exception as e:  # DNS, TLS, timeout, refused...
            resp.final_url = current
            resp.error = describe_error(e)
            return resp
        if status == 429 and not getattr(resp, "_retried", False):
            resp._retried = True
            try:
                wait = min(float(hdrs.get("retry-after", "3")), 10.0)
            except ValueError:
                wait = 3.0
            time.sleep(wait)
            continue
        if follow and status in (301, 302, 303, 307, 308) and "location" in hdrs:
            resp.chain.append({"url": current, "status": status})
            current = urllib.parse.urljoin(current, hdrs["location"])
            if status == 303:
                method, data = "GET", None
            continue
        resp.final_url = current
        resp.status = status
        resp.headers = hdrs
        resp.body = _decode_body(raw, hdrs.get("content-encoding", ""), max_bytes)
        return resp
    resp.final_url = current
    resp.error = "TooManyRedirects: more than %d hops" % max_redirects
    return resp


def is_html(resp: Response) -> bool:
    ctype = resp.headers.get("content-type", "")
    if "html" in ctype:
        return True
    return not ctype and resp.body.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html"))


def normalize_url(url: str, base: str | None = None) -> str | None:
    if base:
        url = urllib.parse.urljoin(base, url)
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https"):
        return None
    path = p.path or "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), path, p.query, ""))


def origin(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    return "%s://%s" % (p.scheme, p.netloc)


def is_local(url: str | None) -> bool:
    """True for a development host (localhost, loopback, *.localhost, *.local, *.test)."""
    host = (urllib.parse.urlsplit(url or "").hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith((".localhost", ".local", ".test"))


def rebase(url: str, onto: str) -> str:
    """`url`'s path and query on `onto`'s scheme and host (production URL -> local server)."""
    p, o = urllib.parse.urlsplit(url), urllib.parse.urlsplit(onto)
    return urllib.parse.urlunsplit((o.scheme, o.netloc, p.path or "/", p.query, ""))


def ensure_url(target: str) -> str:
    if re.match(r"^https?://", target, re.I):
        return target
    return "https://" + target.lstrip("/")


# --------------------------------------------------------------------------- HTML

_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
         "param", "source", "track", "wbr"}
_HIDDEN_STYLE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d])|"
    r"(?:left|top|text-indent)\s*:\s*-\d{3,}px|opacity\s*:\s*0(?![.\d])", re.I)


class PageParser(HTMLParser):
    """Collects everything the SEO checks need in one pass."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = None
        self.titles = 0
        self.metas: list = []  # dicts of attributes
        self.links: list = []  # <link> attrs
        self.anchors: list = []  # {"href", "rel", "text", "hidden"}
        self.images: list = []
        self.scripts: list = []  # {"type","src","content"}
        self.h1: list = []
        self.headings: list = []
        self.iframes: list = []
        self.nosnippet_elements = 0
        self.text_parts: list = []
        self._stack: list = []
        self._hidden_depth = 0
        self._in = None
        self._buf: list = []
        self._cur_anchor = None
        self._cur_script = None

    # Stack handling (tolerant of sloppy HTML)
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        hidden = ("hidden" in a and tag not in ("input",)) or \
            bool(_HIDDEN_STYLE.search(a.get("style", "")))
        if tag not in _VOID:
            self._stack.append((tag, hidden))
            if hidden:
                self._hidden_depth += 1
        if "data-nosnippet" in a:
            self.nosnippet_elements += 1
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"]
        elif tag == "title":
            self.titles += 1
            if self.title is None and not self._in_svg():
                self._in, self._buf = "title", []
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "a":
            self._cur_anchor = {"href": a.get("href"), "rel": a.get("rel", ""), "text": "",
                                "hidden": self._hidden_depth > 0}
            self.anchors.append(self._cur_anchor)
        elif tag == "img":
            self.images.append(a)
        elif tag == "iframe":
            self.iframes.append(a)
        elif tag == "script":
            self._cur_script = {"type": a.get("type", ""), "src": a.get("src"), "content": ""}
            self.scripts.append(self._cur_script)
            self._in = "script"
        elif tag == "style":
            self._in = "style"
        elif tag in ("h1", "h2", "h3"):
            self._in, self._buf = tag, []

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title" and self._in == "title":
            self.title = " ".join("".join(self._buf).split())
            self._in = None
        elif tag in ("h1", "h2", "h3") and self._in == tag:
            text = " ".join("".join(self._buf).split())
            self.headings.append({"level": tag, "text": text})
            if tag == "h1":
                self.h1.append(text)
            self._in = None
        elif tag == "script":
            self._in, self._cur_script = None, None
        elif tag == "style":
            self._in = None
        elif tag == "a":
            self._cur_anchor = None
        if tag in _VOID:
            return
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                for _, hid in self._stack[i:]:
                    if hid:
                        self._hidden_depth -= 1
                del self._stack[i:]
                break

    def handle_data(self, data):
        if self._in == "script" and self._cur_script is not None:
            self._cur_script["content"] += data
            return
        if self._in == "style":
            return
        if self._in in ("title", "h1", "h2", "h3"):
            self._buf.append(data)
        if self._cur_anchor is not None:
            self._cur_anchor["text"] += data
        if self._hidden_depth == 0 and data.strip():
            self.text_parts.append(data)

    def _in_svg(self):
        return any(t == "svg" for t, _ in self._stack)

    # Convenience accessors
    def meta(self, key: str) -> list:
        key = key.lower()
        out = []
        for m in self.metas:
            k = (m.get("name") or m.get("property") or m.get("http-equiv") or "").lower()
            if k == key and "content" in m:
                out.append(m["content"])
        return out

    def first_meta(self, key: str):
        vals = self.meta(key)
        return vals[0] if vals else None

    def link_rel(self, rel: str) -> list:
        return [l for l in self.links if rel in l.get("rel", "").lower().split()]

    def jsonld(self) -> list:
        out = []
        for s in self.scripts:
            if s["type"].strip().lower() == "application/ld+json":
                raw = s["content"].strip()
                try:
                    out.append({"ok": True, "data": json.loads(raw)})
                except ValueError as e:
                    out.append({"ok": False, "error": str(e), "snippet": raw[:200]})
        return out

    def visible_text(self) -> str:
        return " ".join(" ".join(self.text_parts).split())


def parse_html(html: str) -> PageParser:
    p = PageParser()
    try:
        p.feed(html)
        p.close()
    except Exception:  # never let a broken page kill the run
        pass
    return p


def jsonld_types(data) -> list:
    types: list = []

    def walk(node):
        if isinstance(node, dict):
            t = node.get("@type")
            if isinstance(t, str):
                types.append(t)
            elif isinstance(t, list):
                types.extend(x for x in t if isinstance(x, str))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(data)
    return types


# --------------------------------------------------------------------------- output


def emit(result, fmt: str = "json"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles
    except Exception:
        pass
    if fmt == "md":
        print(to_markdown(result))
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


def _cell(v) -> str:
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False, default=str)
    s = "" if v is None else str(v)
    s = s.replace("|", "\\|").replace("\n", " ")
    return s if len(s) <= 160 else s[:157] + "..."


def _table(rows: list, limit: int = 200) -> str:
    if not rows:
        return "_none_\n"
    cols: list = []
    for r in rows[:limit]:
        for k in r:
            if k not in cols:
                cols.append(k)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows[:limit]:
        out.append("| " + " | ".join(_cell(r.get(c)) for c in cols) + " |")
    if len(rows) > limit:
        out.append("\n_%d more rows omitted_" % (len(rows) - limit))
    return "\n".join(out) + "\n"


def to_markdown(result: dict) -> str:
    lines = ["# nseo %s" % result.get("command", "")]
    scalars = {k: v for k, v in result.items()
               if not isinstance(v, (list, dict)) and k != "command"}
    if scalars:
        lines.append("")
        for k, v in scalars.items():
            lines.append("- **%s:** %s" % (k, _cell(v)))
    first = [k for k in ("summary", "findings") if k in result]
    ordered = first + [k for k in result if k not in first]
    for k in ordered:
        v = result[k]
        if isinstance(v, dict):
            lines += ["", "## %s" % k, ""]
            if all(not isinstance(x, (dict, list)) for x in v.values()):
                for kk, vv in v.items():
                    lines.append("- **%s:** %s" % (kk, _cell(vv)))
            else:
                lines.append("```json\n%s\n```" % json.dumps(v, indent=2, ensure_ascii=False, default=str)[:6000])
        elif isinstance(v, list):
            lines += ["", "## %s (%d)" % (k, len(v)), ""]
            if v and all(isinstance(x, dict) for x in v):
                lines.append(_table(v))
            else:
                lines += ["- %s" % _cell(x) for x in v[:200]]
    return "\n".join(lines)
