"""Tests for the nseo helper. Run: python -m unittest discover -s tests -v"""
import contextlib
import csv
import datetime as dt
import functools
import http.server
import io
import json
import os
import struct
import sys
import tempfile
import threading
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "plugins", "noble-seo", "skills", "noble-seo", "scripts")
sys.path.insert(0, os.path.abspath(SCRIPTS))

import nseo  # noqa: E402
from nseo_lib.page import analyze_html  # noqa: E402
from nseo_lib.preview import image_info  # noqa: E402
from nseo_lib.robots import Robots  # noqa: E402
from nseo_lib.sitemap import parse_sitemap  # noqa: E402
from nseo_lib.spam import scan_dir  # noqa: E402


def codes(res):
    return {f["code"] for f in res["findings"]}


def run_cli(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = nseo.main(list(argv))
    return rc, json.loads(buf.getvalue())


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


GOOD = """<!doctype html><html lang="en"><head><title>Blue widgets for small workshops</title>
<meta name="description" content="Compare blue widgets for small workshops: sizes, prices and which one suits your bench.">
<meta name="viewport" content="width=device-width">
<link rel="canonical" href="https://example.com/widgets">
<meta property="og:title" content="Blue widgets"><meta property="og:description" content="d">
<meta property="og:image" content="https://example.com/og.png"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"W","offers":{"@type":"Offer","price":"1"}}</script>
</head><body><h1>Blue widgets</h1><img src="a.png" alt="a" width="10" height="10"><a href="/b">B</a></body></html>"""


class PageTests(unittest.TestCase):
    def test_good_page_has_no_serious_findings(self):
        res = analyze_html(GOOD, url="https://example.com/widgets")
        serious = [f for f in res["findings"] if f["severity"] in ("blocker", "high", "medium")]
        self.assertEqual(serious, [])
        self.assertTrue(res["indexable"])
        self.assertEqual(sorted(res["jsonld_types"]), ["Offer", "Product"])

    def test_noindex_meta_and_header(self):
        html = GOOD.replace("<head>", '<head><meta name="robots" content="noindex, follow">')
        self.assertIn("noindex", codes(analyze_html(html, url="https://example.com/widgets")))
        res = analyze_html(GOOD, url="https://example.com/widgets", headers={"x-robots-tag": "googlebot: noindex"})
        self.assertFalse(res["indexable"])

    def test_broken_bits(self):
        html = ('<html><head><title>x</title><title>y</title><link rel="canonical" href="/a">'
                '<link rel="canonical" href="/b"><script type="application/ld+json">{bad json}</script>'
                '<link rel="alternate" hreflang="english" href="https://example.com/en"></head>'
                '<body><img src="i.png"><div style="display:none"><a href="https://spam.example/x">x</a></div></body></html>')
        c = codes(analyze_html(html, url="https://example.com/a"))
        for expected in ("title-multiple", "canonical-multiple", "canonical-relative", "jsonld-invalid",
                         "hreflang-invalid-code", "h1-missing", "img-alt-missing", "viewport-missing", "lang-missing"):
            self.assertIn(expected, c)

    def test_meta_refresh_and_nosnippet(self):
        html = GOOD.replace("<head>", '<head><meta http-equiv="refresh" content="0; url=https://example.com/new">')
        html = html.replace("<h1>", '<p data-nosnippet>secret</p><h1>')
        res = analyze_html(html, url="https://example.com/widgets")
        self.assertIn("meta-refresh", codes(res))
        self.assertEqual(res["data_nosnippet_elements"], 1)

    def test_cross_host_canonical(self):
        html = GOOD.replace("https://example.com/widgets", "https://other.com/widgets")
        self.assertIn("canonical-cross-host", codes(analyze_html(html, url="https://example.com/widgets")))


class RobotsTests(unittest.TestCase):
    TXT = """
User-agent: *
Disallow: /private/
Allow: /private/public-page
Disallow: /*.pdf$

User-agent: Googlebot
Disallow: /no-google/

User-agent: GPTBot
Disallow: /
"""

    def test_longest_match_and_wildcards(self):
        r = Robots(self.TXT)
        self.assertFalse(r.allowed("Bingbot", "/private/x")[0])
        self.assertTrue(r.allowed("Bingbot", "/private/public-page")[0])
        self.assertFalse(r.allowed("Bingbot", "/files/a.pdf")[0])
        self.assertTrue(r.allowed("Bingbot", "/files/a.pdf?x=1")[0])

    def test_group_selection(self):
        r = Robots(self.TXT)
        # Googlebot uses only its own group, so /private/ is allowed for it.
        self.assertTrue(r.allowed("Googlebot", "/private/x")[0])
        self.assertFalse(r.allowed("Googlebot", "/no-google/a")[0])
        # Googlebot-Image falls back to the Googlebot group.
        self.assertFalse(r.allowed("Googlebot-Image", "/no-google/a")[0])
        self.assertFalse(r.allowed("GPTBot", "/")[0])
        self.assertTrue(r.allowed("ClaudeBot", "/")[0])

    def test_dollar_only_anchors_at_end(self):
        r = Robots("User-agent: *\nDisallow: /a$b\nDisallow: /exact$\n")
        self.assertFalse(r.allowed("X", "/a$b/c")[0])
        self.assertFalse(r.allowed("X", "/exact")[0])
        self.assertTrue(r.allowed("X", "/exact/more")[0])

    def test_empty_disallow_and_tie(self):
        r = Robots("User-agent: *\nDisallow:\n")
        self.assertTrue(r.allowed("X", "/anything")[0])
        r = Robots("User-agent: *\nDisallow: /a\nAllow: /a\n")
        self.assertTrue(r.allowed("X", "/a")[0])


class RobotsMatchingTests(unittest.TestCase):
    def test_exact_token_not_prefix(self):
        r = Robots("User-agent: Google\nDisallow: /\n")
        self.assertTrue(r.allowed("Googlebot", "/")[0])
        r = Robots("User-agent: Applebot\nDisallow: /\n")
        self.assertTrue(r.allowed("Applebot-Extended", "/")[0])
        self.assertFalse(r.allowed("Applebot", "/")[0])

    def test_google_fallback_to_googlebot(self):
        r = Robots("User-agent: Googlebot\nDisallow: /x\nUser-agent: *\nDisallow: /y\n")
        self.assertFalse(r.allowed("Googlebot-Image", "/x")[0])
        self.assertTrue(r.allowed("Googlebot-Image", "/y")[0])

    def test_percent_encoding_normalised(self):
        r = Robots("User-agent: *\nDisallow: /a%7Eb\nDisallow: /c~d\n")
        self.assertFalse(r.allowed("X", "/a~b")[0])
        self.assertFalse(r.allowed("X", "/c%7Ed")[0])
        r = Robots("User-agent: *\nDisallow: /a%2Fb\n")
        self.assertTrue(r.allowed("X", "/a/b")[0])


class FetchTests(unittest.TestCase):
    def test_tls_error_hint_and_severity(self):
        import ssl
        from nseo_lib.core import describe_error, fetch_failed
        msg = describe_error(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))
        self.assertIn("--insecure", msg)
        self.assertEqual(fetch_failed(msg)["code"], "tls-untrusted")
        self.assertEqual(fetch_failed("URLError: refused")["severity"], "blocker")

    def test_crawl_delay_spaces_requests(self):
        import time
        with tempfile.TemporaryDirectory() as d:
            write(d, "index.html", "<html><body>" + "".join('<a href="/p%d.html">x</a>' % i for i in range(4)) + "</body></html>")
            for i in range(4):
                write(d, "p%d.html" % i, "<html><title>t%d</title></html>" % i)
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=d))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                t = time.monotonic()
                _, res = run_cli("crawl", "http://127.0.0.1:%d/" % srv.server_address[1],
                                 "--max", "5", "--delay", "0.2", "--no-sitemap")
                elapsed = time.monotonic() - t
            finally:
                srv.shutdown()
        self.assertEqual(res["pages_crawled"], 5)
        self.assertGreaterEqual(elapsed, 0.8)  # 5 requests, >=0.2s apart


class SitemapTests(unittest.TestCase):
    def test_urlset_and_index(self):
        kind, e = parse_sitemap(b'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                b'xmlns:xhtml="http://www.w3.org/1999/xhtml"><url><loc>https://a.com/</loc>'
                                b'<lastmod>2026-01-01</lastmod><xhtml:link rel="alternate" hreflang="de" href="https://a.com/de"/></url></urlset>')
        self.assertEqual(kind, "urlset")
        self.assertEqual(e[0]["loc"], "https://a.com/")
        self.assertEqual(e[0]["alternates"][0]["hreflang"], "de")
        kind, e = parse_sitemap(b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                b'<sitemap><loc>https://a.com/s1.xml</loc></sitemap></sitemapindex>')
        self.assertEqual((kind, e[0]["loc"]), ("sitemapindex", "https://a.com/s1.xml"))


def _png(w, h):
    raw = b"".join(b"\x00" + b"\x00" * w * 3 for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class ImageTests(unittest.TestCase):
    def test_png_gif_jpeg(self):
        self.assertEqual(image_info(_png(1200, 630)), {"type": "png", "width": 1200, "height": 630})
        self.assertEqual(image_info(b"GIF89a" + struct.pack("<HH", 300, 200) + b"\x00" * 10)["width"], 300)
        jpeg = b"\xff\xd8\xff\xe0" + struct.pack(">H", 16) + b"\x00" * 14 + b"\xff\xc0" + struct.pack(">HBHH", 17, 8, 630, 1200) + b"\x00" * 20
        self.assertEqual(image_info(jpeg), {"type": "jpeg", "width": 1200, "height": 630})
        self.assertEqual(image_info(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>")["type"], "svg")


class AbTestTests(unittest.TestCase):
    def _csv(self, lift):
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        start = dt.date(2026, 1, 1)
        import random
        rnd = random.Random(1)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "page", "group", "clicks"])
            for i in range(70):
                d = start + dt.timedelta(days=i)
                season = 100 + 30 * ((i % 7) in (5, 6))
                noise = rnd.uniform(-3, 3)
                t = season * (1 + lift if i >= 42 else 1) + noise
                c = season + rnd.uniform(-3, 3)
                w.writerow([d.isoformat(), "/t", "test", round(t, 1)])
                w.writerow([d.isoformat(), "/c", "control", round(c, 1)])
        return path

    def test_detects_lift(self):
        path = self._csv(0.20)
        _, res = run_cli("abtest", path, "--change-date", "2026-02-12", "--iterations", "500")
        self.assertEqual(res["verdict"], "positive")
        self.assertAlmostEqual(res["estimated_effect_pct"], 20, delta=3)

    def test_no_effect_is_inconclusive(self):
        path = self._csv(0.0)
        _, res = run_cli("abtest", path, "--change-date", "2026-02-12", "--iterations", "500")
        self.assertEqual(res["verdict"], "inconclusive")


class RepoTests(unittest.TestCase):
    def test_store_lint_limits(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "fastlane/metadata/en-US/name.txt", "A" * 31)
            write(d, "fastlane/metadata/en-US/subtitle.txt", "Notes app")
            write(d, "fastlane/metadata/en-US/keywords.txt", "notes, todo,app")
            write(d, "fastlane/metadata/android/en-US/short_description.txt", "x" * 81)
            write(d, "Cargo.toml", '[package]\nname = "x"\nversion = "0.1.0"\nkeywords = ["a","b","c","d","e","f"]\n')
            write(d, "ext/manifest.json", json.dumps({"manifest_version": 3, "name": "N", "description": "d" * 140}))
            _, res = run_cli("store-lint", d)
            c = codes(res)
            for expected in ("store-over-limit", "aso-keyword-spaces", "crate-too-many-keywords",
                             "crate-no-description", "ext-description-long"):
                self.assertIn(expected, c)
            self.assertGreaterEqual(sum(1 for f in res["findings"] if f["code"] == "store-over-limit"), 2)

    def test_routes_next_app(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "next.config.mjs", "export default {}")
            write(d, "app/layout.tsx", "export const metadata = { title: 'x' }\nexport default function L(){}")
            write(d, "app/page.tsx", "export default function P(){}")
            write(d, "app/blog/[slug]/page.tsx", "export default function P(){}")
            write(d, "app/(marketing)/about/page.tsx", "export async function generateMetadata(){}")
            write(d, "app/settings/page.tsx", "'use client'\nexport const metadata = {}")
            _, res = run_cli("routes", d)
            routes = {r["route"]: r for r in res["routes"]}
            self.assertEqual(set(routes), {"/", "/blog/[slug]", "/about", "/settings"})
            self.assertEqual(routes["/about"]["metadata"], "own")
            self.assertEqual(routes["/blog/[slug]"]["metadata"], "inherited")
            c = codes(res)
            self.assertIn("dynamic-generic-metadata", c)
            self.assertIn("next-no-metadatabase", c)
            self.assertIn("metadata-in-client-component", c)

    def test_detect(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "web/package.json", json.dumps({"name": "web", "private": True, "dependencies": {"next": "15.1.0"},
                                                     "scripts": {"build": "next build"}}))
            write(d, "web/.env.example", "NEXT_PUBLIC_SITE_URL=https://example.com\n")
            write(d, "desktop/package.json", json.dumps({"name": "d", "private": True, "devDependencies": {"electron": "30"}}))
            _, res = run_cli("detect", d)
            fw = {s.get("framework") for s in res["surfaces"]}
            self.assertIn("Next.js", fw)
            self.assertIn("Electron desktop app", fw)
            self.assertIn("https://example.com", res["production_url_candidates"])
            self.assertTrue(res["monorepo"])

    def test_vite_routes_skip_nested_and_flag_description(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "vite.config.ts", "export default {}")
            write(d, "package.json", json.dumps({"name": "site", "private": True, "devDependencies": {"vite": "5"}}))
            write(d, "index.html", "<!doctype html><html><head><title>Home</title><meta name='description' content='x'></head></html>")
            write(d, "about/index.html", "<!doctype html><html><head><title>About</title></head></html>")
            write(d, "dist/index.html", '<!doctype html><html><head><meta property="og:url" content="https://me.example.io/"></head></html>')
            write(d, "other/package.json", "{}")
            write(d, "other/src/index.html", "<!doctype html><html><head><title>Other</title></head></html>")
            _, res = run_cli("routes", d)
            self.assertEqual(res["framework"], "Vite (HTML entry points)")
            self.assertEqual({r["route"] for r in res["routes"]}, {"/", "/about"})
            self.assertIn("route-no-description", codes(res))
            _, det = run_cli("detect", d)
            self.assertIn("https://me.example.io", det["production_url_candidates"])

    def test_js_only_page(self):
        html = ('<!doctype html><html lang="en"><head><title>My portfolio site</title>'
                '<script type="module" src="/assets/index-abc.js"></script></head><body><div id="app"></div></body></html>')
        self.assertIn("content-js-only", codes(analyze_html(html, url="https://example.com/")))

    def test_spam_scan_dir(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "wp/index.php", "<?php eval(base64_decode('ZWNobyAxOw==')); ?>")
            write(d, "wp/.htaccess", "RewriteCond %{HTTP_USER_AGENT} googlebot [NC]\nRewriteRule ^ http://spam.example [R]")
            write(d, "clean.js", "console.log(1)")
            res = scan_dir(d)
            self.assertEqual(len([f for f in res["findings"] if f["code"] == "suspicious-code"]), 2)


class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class LiveServerTests(unittest.TestCase):
    """Crawl a tiny site served from a temp dir on localhost."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        page = ('<!doctype html><html lang="en"><head><title>{t}</title><meta name="viewport" content="x">'
                '<meta name="description" content="Same description on purpose for the duplicate test case.">'
                '</head><body><h1>{t}</h1>{links}</body></html>')
        write(d, "index.html", page.format(t="Home page title here", links='<a href="/a.html">a</a><a href="/missing.html">m</a>'))
        write(d, "a.html", page.format(t="Home page title here", links='<a href="/">home</a>'))
        write(d, "robots.txt", "User-agent: *\nDisallow: /private/\n")
        write(d, "sub/index.html", page.format(t="Sub page title here", links=""))
        write(d, "hidden.html", page.format(t="Hidden anchors", links='<div hidden><a name="x">no href</a></div>'))
        handler = functools.partial(_Handler, directory=d)
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        write(d, "sitemap.xml", '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
              '<url><loc>%s/a.html</loc></url><url><loc>%s/sub</loc></url></urlset>' % (cls.base, cls.base))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.tmp.cleanup()

    def test_crawl(self):
        _, res = run_cli("crawl", self.base + "/", "--max", "10")
        c = codes(res)
        self.assertIn("broken-internal", c)
        self.assertIn("duplicate-titles", c)
        self.assertIn("duplicate-descriptions", c)
        self.assertEqual(res["pages_crawled"], 3)

    def test_missing_sitemap_is_medium_not_unreachable(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "robots.txt", "User-agent: *\nDisallow: /private/\n")
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=d))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                _, res = run_cli("sitemap", "http://127.0.0.1:%d" % srv.server_address[1])
            finally:
                srv.shutdown()
        c = codes(res)
        self.assertIn("sitemap-missing", c)
        self.assertNotIn("sitemap-unreachable", c)

    def test_page_and_robots(self):
        _, res = run_cli("page", self.base + "/a.html")
        self.assertEqual(res["title"], "Home page title here")
        _, rb = run_cli("robots", self.base, "--test", "/", "/private/x")
        g = next(r for r in rb["bots"] if r["bot"] == "Googlebot")
        self.assertEqual((g["/"], g["/private/x"]), ("allow", "BLOCK"))

    def test_sitemap_check_flags_redirects(self):
        _, res = run_cli("sitemap", self.base + "/sitemap.xml", "--check", "2")
        self.assertEqual(res["url_count"], 2)
        self.assertIn("sitemap-non-200", codes(res))  # /sub 301s to /sub/

    def test_spam_scan_url_handles_anchor_without_href(self):
        _, res = run_cli("spam-scan", self.base + "/hidden.html")
        self.assertNotIn("error", res)


class HreflangCodeTests(unittest.TestCase):
    def test_codes(self):
        def bad(code):
            html = GOOD.replace("</head>", '<link rel="alternate" hreflang="%s" href="https://example.com/x">'
                                '<link rel="alternate" hreflang="en" href="https://example.com/widgets"></head>' % code)
            return "hreflang-invalid-code" in codes(analyze_html(html, url="https://example.com/widgets"))
        for ok in ("en", "en-GB", "zh-Hant", "zh-Hant-TW", "x-default"):
            self.assertFalse(bad(ok), ok)
        for wrong in ("en-UK", "es-419", "english", "en_GB"):
            self.assertTrue(bad(wrong), wrong)


class _Routes(http.server.BaseHTTPRequestHandler):
    """Tiny scriptable server. ROUTES maps path -> (status, headers, body) or a callable."""
    ROUTES: dict = {}
    POSTS: list = []

    def log_message(self, *a):
        pass

    def _send(self, status, headers, body):
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        route = self.ROUTES.get(self.path)
        if route is None:
            return self._send(404, {"Content-Type": "text/plain"}, b"nope")
        status, headers, body = route
        self._send(status, headers, body if isinstance(body, bytes) else body.encode())

    do_HEAD = do_GET

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        type(self).POSTS.append(json.loads(self.rfile.read(n) or b"{}"))
        self._send(200, {"Content-Type": "text/plain"}, b"ok")


@contextlib.contextmanager
def serve(routes):
    handler = type("H", (_Routes,), {"ROUTES": routes, "POSTS": []})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    try:
        yield "http://127.0.0.1:%d" % srv.server_address[1], handler
    finally:
        srv.shutdown()
        srv.server_close()


HTML = {"Content-Type": "text/html; charset=utf-8"}


class HeadersTests(unittest.TestCase):
    def test_clean_page_on_local_host(self):
        routes = {"/ok": (200, dict(HTML, **{"Cache-Control": "max-age=60"}), "<html>hi</html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("headers", base + "/ok")
        c = codes(res)
        self.assertNotIn("not-https", c)  # local host: HTTPS checks are skipped
        self.assertNotIn("x-robots-noindex", c)
        self.assertNotIn("no-cache-control", c)
        self.assertNotIn("http-error", c)

    def test_x_robots_noindex_and_missing_cache_control(self):
        routes = {"/n": (200, dict(HTML, **{"X-Robots-Tag": "googlebot: noindex"}), "<html></html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("headers", base + "/n")
        self.assertIn("x-robots-noindex", codes(res))
        self.assertIn("no-cache-control", codes(res))
        self.assertEqual(res["summary"]["blocker"], 1)

    def test_404_is_blocker(self):
        with serve({}) as (base, _):
            rc, res = run_cli("headers", base + "/missing")
        self.assertIn("http-error", codes(res))

    def test_redirect_chain_and_no_charset(self):
        routes = {"/a": (301, {"Location": "/b"}, ""), "/b": (302, {"Location": "/c"}, ""),
                  "/c": (200, {"Content-Type": "text/html"}, "<html></html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("headers", base + "/a")
        c = codes(res)
        self.assertIn("redirect-chain", c)
        self.assertIn("no-charset", c)
        self.assertEqual(len(res["http"]["redirects"]), 2)

    def test_large_html_without_compression(self):
        routes = {"/big": (200, HTML, "<html>" + "x" * 3000 + "</html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("headers", base + "/big")
        self.assertIn("no-compression", codes(res))

    def test_unreachable_host_reports_error(self):
        _, res = run_cli("headers", "http://127.0.0.1:1/", "--timeout", "1")
        self.assertIn("error", res)
        self.assertIn("fetch-failed", codes(res))


class _FakeResponse:
    def __init__(self, status=200, body=b"", ctype="application/json", location=None, error=None):
        self.status, self.body, self.error = status, body, error
        self.headers = {}
        if ctype:
            self.headers["content-type"] = ctype
        if location:
            self.headers["location"] = location


class DeeplinksTests(unittest.TestCase):
    TEAM_APP = "ABCDE12345.com.example.app"
    FP = ":".join(["AB"] * 32)

    def run_with(self, files, *extra):
        from nseo_lib import apps
        def fake(url, **kw):
            for suffix, resp in files.items():
                if url.endswith(suffix):
                    return resp
            return _FakeResponse(status=404, ctype="text/plain")
        orig = apps.fetch
        apps.fetch = fake
        try:
            return run_cli("deeplinks", "example.com", *extra)[1]
        finally:
            apps.fetch = orig

    def aasa(self, **details):
        d = {"applinks": {"details": [dict({"appIDs": [self.TEAM_APP], "components": [{"/": "/a/*"}]}, **details)]}}
        return _FakeResponse(body=json.dumps(d).encode())

    def links(self, pkg="com.example.app", fps=None, rel=None):
        st = [{"relation": rel or ["delegate_permission/common.handle_all_urls"],
               "target": {"namespace": "android_app", "package_name": pkg,
                          "sha256_cert_fingerprints": fps if fps is not None else [self.FP]}}]
        return _FakeResponse(body=json.dumps(st).encode())

    def test_valid_files_have_no_blockers(self):
        res = self.run_with({"apple-app-site-association": self.aasa(), "assetlinks.json": self.links()},
                            "--app-id", self.TEAM_APP, "--package", "com.example.app", "--fingerprint", self.FP.lower())
        self.assertEqual(res["summary"]["blocker"], 0, res["findings"])
        self.assertEqual(res["summary"]["high"], 0, res["findings"])
        self.assertEqual(res["ios"]["app_ids"], [self.TEAM_APP])
        self.assertIn("com.example.app", res["android"]["packages"])

    def test_missing_files_are_blockers(self):
        res = self.run_with({})
        self.assertEqual(codes(res), {"aasa-status", "assetlinks-status"})

    def test_redirect_is_blocker(self):
        res = self.run_with({"apple-app-site-association": _FakeResponse(status=301, location="https://www.example.com/x"),
                             "assetlinks.json": self.links()})
        self.assertIn("aasa-redirect", codes(res))

    def test_bad_ids_legacy_paths_and_wrong_expected_values(self):
        legacy = {"applinks": {"details": [{"appID": "bad.id", "paths": ["/a"]}]}}
        res = self.run_with({"apple-app-site-association": _FakeResponse(body=json.dumps(legacy).encode()),
                             "assetlinks.json": self.links(fps=["aa:bb"], rel=["other"])},
                            "--app-id", self.TEAM_APP, "--package", "com.other", "--fingerprint", self.FP)
        c = codes(res)
        for expected in ("aasa-bad-appid", "aasa-legacy-paths", "aasa-appid-missing", "assetlinks-bad-fingerprint",
                         "assetlinks-relation", "assetlinks-package-missing", "assetlinks-fingerprint-missing"):
            self.assertIn(expected, c)

    def test_invalid_json_and_wrong_shape(self):
        res = self.run_with({"apple-app-site-association": _FakeResponse(body=b"{nope"),
                             "assetlinks.json": _FakeResponse(body=b'{"a": 1}', ctype="text/plain")})
        c = codes(res)
        self.assertIn("aasa-invalid-json", c)
        self.assertIn("assetlinks-content-type", c)
        self.assertIn("assetlinks-not-list", c)

    def test_aasa_without_applinks(self):
        res = self.run_with({"apple-app-site-association": _FakeResponse(body=b"{}"), "assetlinks.json": self.links()})
        self.assertIn("aasa-no-applinks", codes(res))


class LlmsTests(unittest.TestCase):
    GOOD_TXT = "# Project\n\n> One-line summary.\n\n## Docs\n\n- [Guide](/guide)\n- [Gone](/gone)\n"
    TXT = {"Content-Type": "text/plain; charset=utf-8"}

    def test_good_file_and_broken_link_check(self):
        routes = {"/llms.txt": (200, self.TXT, self.GOOD_TXT), "/guide": (200, HTML, "<html></html>"),
                  "/llms-full.txt": (200, self.TXT, "full")}
        with serve(routes) as (base, _):
            _, res = run_cli("llms", base, "--check", "5")
        c = codes(res)
        self.assertEqual(res["llms_txt"]["h1"], "# Project")
        self.assertEqual(res["llms_txt"]["sections"], ["Docs"])
        self.assertEqual(res["llms_txt"]["links"], 2)
        self.assertEqual(res["llms_full_txt"]["status"], 200)
        self.assertEqual(c, {"llms-broken-links"})
        self.assertTrue(res["findings"][0]["evidence"][0][0].endswith("/gone"))

    def test_structure_problems(self):
        routes = {"/llms.txt": (200, self.TXT, "Just some text with no structure\n")}
        with serve(routes) as (base, _):
            _, res = run_cli("llms", base)
        self.assertEqual(codes(res), {"llms-no-h1", "llms-no-summary", "llms-no-links"})

    def test_missing_is_info_only(self):
        with serve({}) as (base, _):
            _, res = run_cli("llms", base)
        self.assertEqual(codes(res), {"llms-missing"})
        self.assertEqual(res["findings"][0]["severity"], "info")

    def test_html_fallback_route(self):
        routes = {"/llms.txt": (200, HTML, "<html>app shell</html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("llms", base)
        self.assertEqual(codes(res), {"llms-is-html"})


class IndexNowTests(unittest.TestCase):
    KEY = "0123456789abcdef0123456789abcdef"

    def test_keygen(self):
        _, res = run_cli("indexnow", "--keygen")
        self.assertRegex(res["key"], r"^[0-9a-f]{32}$")
        self.assertIn(res["key"] + ".txt", res["next"])

    def test_requires_host_key_and_urls(self):
        rc, res = run_cli("indexnow", "--host", "example.com")
        self.assertEqual(rc, 1)
        self.assertIn("error", res)

    def test_dry_run_with_valid_key_file(self):
        with serve({"/%s.txt" % self.KEY: (200, {"Content-Type": "text/plain"}, self.KEY + "\n")}) as (base, h):
            host = base.replace("http://", "")
            _, res = run_cli("indexnow", "--host", host, "--key", self.KEY, "--key-location",
                             "%s/%s.txt" % (base, self.KEY), "http://%s/a" % host, "http://%s/a" % host)
            self.assertEqual(h.POSTS, [])
        self.assertFalse(res["sent"])
        self.assertIn("Dry run", res["note"])
        self.assertEqual(res["payload"]["urlList"], ["http://%s/a" % host])  # de-duplicated
        self.assertEqual(res["payload"]["keyLocation"], "%s/%s.txt" % (base, self.KEY))
        self.assertEqual(res["summary"]["blocker"], 0)

    def test_host_mismatch_and_bad_key_file_block_send(self):
        with serve({"/%s.txt" % self.KEY: (200, {"Content-Type": "text/plain"}, "wrong")}) as (base, h):
            host = base.replace("http://", "")
            _, res = run_cli("indexnow", "--host", host, "--key", self.KEY, "--key-location",
                             "%s/%s.txt" % (base, self.KEY), "--send", "https://other.example/x")
            self.assertEqual(h.POSTS, [])
        self.assertTrue({"indexnow-host-mismatch", "indexnow-key-file"} <= codes(res))
        self.assertFalse(res["sent"])
        self.assertIn("Not sent", res["error"])

    def test_send_posts_payload(self):
        from nseo_lib import misc
        with serve({"/%s.txt" % self.KEY: (200, {"Content-Type": "text/plain"}, self.KEY)}) as (base, h):
            host = base.replace("http://", "")
            orig = misc.INDEXNOW_ENDPOINT
            misc.INDEXNOW_ENDPOINT = base + "/indexnow"
            try:
                _, res = run_cli("indexnow", "--host", host, "--key", self.KEY, "--key-location",
                                 "%s/%s.txt" % (base, self.KEY), "--send", "http://%s/new" % host)
            finally:
                misc.INDEXNOW_ENDPOINT = orig
            posts = list(h.POSTS)
        self.assertTrue(res["sent"])
        self.assertEqual(res["status"], 200)
        self.assertEqual(posts[0]["urlList"], ["http://%s/new" % host])
        self.assertEqual(posts[0]["key"], self.KEY)


class DiffTests(unittest.TestCase):
    def diff(self, before, after):
        with tempfile.TemporaryDirectory() as d:
            a = write(d, "a.json", json.dumps(before))
            b = write(d, "b.json", json.dumps(after))
            return run_cli("diff", a, b)[1]

    @staticmethod
    def page(url, **kw):
        base = {"url": url, "status": 200, "indexable": True, "canonical": url, "title": "T", "description": "D",
                "h1": "H", "findings": []}
        base.update(kw)
        return base

    def test_no_changes(self):
        crawl = {"pages": [self.page("https://e.com/a")], "summary": {"high": 0}}
        res = self.diff(crawl, crawl)
        self.assertEqual(res["changes"], [])
        self.assertEqual(res["findings"], [])

    def test_regressions_new_removed_and_issue_changes(self):
        before = {"pages": [self.page("https://e.com/a"), self.page("https://e.com/b", findings=["title-long"]),
                            self.page("https://e.com/gone"), self.page("https://e.com/c")],
                  "summary": {"high": 1}}
        after = {"pages": [self.page("https://e.com/a", indexable=False),
                           self.page("https://e.com/b", findings=["canonical-missing"], title="New"),
                           self.page("https://e.com/c", status=500),
                           self.page("https://e.com/new")],
                 "summary": {"high": 3}}
        res = self.diff(before, after)
        by = {(c["url"], c["change"]): c for c in res["changes"]}
        self.assertEqual(by[("https://e.com/a", "indexable")]["after"], False)
        self.assertEqual(by[("https://e.com/b", "title")]["after"], "New")
        self.assertEqual(by[("https://e.com/b", "new issues")]["after"], ["canonical-missing"])
        self.assertEqual(by[("https://e.com/b", "fixed issues")]["before"], ["title-long"])
        self.assertIn(("https://e.com/new", "new page"), by)
        self.assertIn(("https://e.com/gone", "not found in new crawl"), by)
        self.assertEqual(res["summary_before"], {"high": 1})
        self.assertEqual(res["summary_after"], {"high": 3})
        regression = res["findings"][0]
        self.assertEqual(regression["code"], "regression")
        self.assertEqual(regression["severity"], "blocker")
        self.assertEqual(len(regression["evidence"]), 2)  # /a became noindex, /c became 500

    def test_improvement_is_not_a_regression(self):
        before = {"pages": [self.page("https://e.com/a", indexable=False, status=404)]}
        after = {"pages": [self.page("https://e.com/a")]}
        res = self.diff(before, after)
        self.assertEqual(res["findings"], [])
        self.assertTrue(any(c["change"] == "status" for c in res["changes"]))


class GapFixTests(unittest.TestCase):
    """Regression tests for gaps found in review."""

    PAGE = ('<!doctype html><html lang="en"><head><title>A perfectly fine page title</title>'
            '<meta name="viewport" content="x">{head}</head><body><h1>Hello</h1>{body}</body></html>')

    def test_x_robots_tag_scoped_to_other_bot_is_not_noindex(self):
        from nseo_lib.page import robots_directives
        self.assertEqual(robots_directives(["bingbot: noindex"]), set())
        self.assertEqual(robots_directives(["googlebot: noindex, nofollow"]), {"noindex", "nofollow"})
        self.assertEqual(robots_directives(["noarchive, bingbot: noindex"]), {"noarchive"})
        self.assertEqual(robots_directives(["max-snippet: 50, noindex"]), {"max-snippet: 50", "noindex"})
        res = analyze_html(GOOD, url="https://example.com/widgets", headers={"x-robots-tag": "bingbot: noindex"})
        self.assertTrue(res["indexable"])

    def test_repeated_headers_are_joined(self):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("X-Robots-Tag", "bingbot: nofollow")
                self.send_header("X-Robots-Tag", "googlebot: noindex")
                self.send_header("Content-Length", "13")
                self.end_headers()
                self.wfile.write(b"<html></html>")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        try:
            _, res = run_cli("headers", "http://127.0.0.1:%d/" % srv.server_address[1])
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertIn("x-robots-noindex", codes(res))

    def test_link_header_canonical(self):
        html = self.PAGE.format(head="", body="")
        res = analyze_html(html, url="https://e.com/a", headers={"link": '<https://e.com/a>; rel="canonical"'})
        self.assertEqual(res["canonical"], "https://e.com/a")
        self.assertNotIn("canonical-missing", codes(res))
        both = self.PAGE.format(head='<link rel="canonical" href="https://e.com/a">', body="")
        res = analyze_html(both, url="https://e.com/a", headers={"link": "<https://e.com/b>; rel=canonical"})
        self.assertIn("canonical-header-conflict", codes(res))
        res = analyze_html(both, url="https://e.com/a", headers={"link": '</style.css>; rel="preload", <https://e.com/a>; rel="canonical"'})
        self.assertNotIn("canonical-header-conflict", codes(res))

    def test_js_only_needs_a_first_party_bundle(self):
        def flagged(script):
            return "content-js-only" in codes(analyze_html(self.PAGE.format(head=script, body=""), url="https://e.com/"))
        self.assertFalse(flagged('<script src="https://www.googletagmanager.com/gtag/js?id=G-1"></script>'))
        self.assertFalse(flagged('<script src="/js/menu.js"></script>'))
        self.assertTrue(flagged('<script src="/static/js/main.3f2a.js"></script>'))
        self.assertTrue(flagged('<script src="/main.js"></script>'))
        self.assertTrue(flagged('<script type="module" src="/src/entry.ts"></script>'))

    def test_out_creates_folders(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "seo", "audits", "today", "detect.json")
            rc, res = run_cli("detect", d, "--out", out)
            self.assertEqual(rc, 0)
            self.assertNotIn("out_error", res)
            with open(out, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["command"], "detect")

    def test_fail_on_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            bad = write(d, "bad.html", '<html><head><meta name="robots" content="noindex"></head><body></body></html>')
            self.assertEqual(run_cli("page", bad)[0], 0)
            self.assertEqual(run_cli("page", bad, "--fail-on", "blocker")[0], 2)
            good = write(d, "good.html", GOOD)
            self.assertEqual(run_cli("page", good, "--base-url", "https://example.com/widgets", "--fail-on", "medium")[0], 0)
            self.assertEqual(run_cli("page", good, "--base-url", "https://example.com/widgets", "--fail-on", "info")[0], 2)

    def test_markdown_lists_findings_first(self):
        from nseo_lib.core import to_markdown
        md = to_markdown({"command": "x", "pages": [{"url": "u"}], "findings": [{"severity": "high", "code": "c"}],
                          "summary": {"high": 1}})
        self.assertLess(md.index("## summary"), md.index("## findings"))
        self.assertLess(md.index("## findings"), md.index("## pages"))

    def test_decompression_is_capped(self):
        import gzip
        from nseo_lib.core import _decode_body
        bomb = gzip.compress(b"a" * 5_000_000)
        self.assertEqual(len(_decode_body(bomb, "gzip", 1000)), 1000)
        self.assertEqual(_decode_body(gzip.compress(b"hello"), "gzip"), b"hello")
        self.assertEqual(_decode_body(zlib.compress(b"hello"), "deflate"), b"hello")
        self.assertEqual(_decode_body(b"plain", ""), b"plain")

    def test_crawl_unreachable_start(self):
        rc, res = run_cli("crawl", "http://127.0.0.1:1/", "--timeout", "1")
        self.assertEqual(res["pages_crawled"], 0)
        self.assertIn("fetch-failed", codes(res))

    def test_tls_failure_is_not_a_site_blocker(self):
        from nseo_lib.core import fetch_failed
        tls = "URLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed"
        self.assertEqual(fetch_failed(tls, "high", "Fetch failed: ")["code"], "tls-untrusted")
        f = fetch_failed(404, "blocker", "Preview scrapers can't load the page: ")
        self.assertEqual((f["severity"], f["message"]), ("blocker", "Preview scrapers can't load the page: 404"))


class AbtestGapTests(unittest.TestCase):
    def run_csv(self, rows):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.csv")
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "page", "group", "clicks"])
                w.writerows(rows)
            return run_cli("abtest", path, "--change-date", "2026-02-01", "--iterations", "200")[1]

    @staticmethod
    def days(n=60):
        start = dt.date(2026, 1, 1)
        return [start + dt.timedelta(days=i) for i in range(n)]

    def test_days_missing_a_group_are_reported(self):
        rows = []
        for i, d in enumerate(self.days()):
            rows.append([d.isoformat(), "/t", "test", 100 + i % 7])
            if i % 10:  # control has no rows every 10th day
                rows.append([d.isoformat(), "/c", "control", 100 + i % 7])
        res = self.run_csv(rows)
        f = [x for x in res["findings"] if x["code"] == "days-missing-group"]
        self.assertEqual(len(f), 1)
        self.assertIn("6 days", f[0]["message"])
        self.assertIn("control", f[0]["message"])

    def test_missing_group_is_an_error(self):
        rows = [[d.isoformat(), "/t", "test", 10] for d in self.days()]
        res = self.run_csv(rows)
        self.assertIn("No rows for the control group", res["error"])

    def test_complete_data_has_no_gap_finding(self):
        rows = []
        for i, d in enumerate(self.days()):
            rows.append([d.isoformat(), "/t", "test", 100 + i % 7])
            rows.append([d.isoformat(), "/c", "control", 90 + i % 7])
        self.assertNotIn("days-missing-group", codes(self.run_csv(rows)))


class TlsClassificationTests(unittest.TestCase):
    def test_site_certificate_faults_stay_blockers(self):
        from nseo_lib.core import fetch_failed
        base = "URLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: "
        for reason in ("certificate has expired", "Hostname mismatch, certificate is not valid for 'x.com'",
                       "self-signed certificate", "certificate is not yet valid"):
            f = fetch_failed(base + reason, "high")
            self.assertEqual((f["code"], f["severity"]), ("tls-invalid", "blocker"), reason)
        for reason in ("unable to get local issuer certificate", "self-signed certificate in certificate chain"):
            f = fetch_failed(base + reason)
            self.assertEqual((f["code"], f["severity"]), ("tls-untrusted", "info"), reason)

    def test_hint_matches_the_fault(self):
        import ssl
        from nseo_lib.core import describe_error
        expired = describe_error(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED certificate has expired"))
        self.assertIn("site's TLS certificate is invalid", expired)
        self.assertNotIn("--insecure", expired)
        local = describe_error(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED unable to get local issuer certificate"))
        self.assertIn("--insecure", local)


PROD_PAGE = ("<html lang='en'><head><title>A perfectly fine page title</title>"
             "<link rel='canonical' href='https://example.com%s'>"
             "<link rel='alternate' hreflang='en' href='https://example.com%s'>"
             "<link rel='alternate' hreflang='x-default' href='https://example.com%s'>"
             "</head><body><h1>Hi</h1></body></html>")


class LocalHostTests(unittest.TestCase):
    """A local build points canonical/hreflang/sitemap at production; that must not raise alarms."""

    def test_is_local(self):
        from nseo_lib.core import is_local, rebase
        for u in ("http://localhost:3000/a", "http://127.0.0.1/", "http://app.localhost/", "http://shop.test/"):
            self.assertTrue(is_local(u), u)
        self.assertFalse(is_local("https://example.com/"))
        self.assertFalse(is_local("https://localhost.example.com/"))
        self.assertEqual(rebase("https://example.com/a/b?x=1", "http://localhost:3000/zzz"),
                         "http://localhost:3000/a/b?x=1")

    def test_production_canonical_on_local_page_is_info(self):
        res = analyze_html(PROD_PAGE % ("/p", "/p", "/p"), url="http://localhost:3000/p")
        c = codes(res)
        self.assertNotIn("canonical-cross-host", c)
        self.assertNotIn("hreflang-no-self", c)
        f = [x for x in res["findings"] if x["code"] == "canonical-production-host"][0]
        self.assertEqual(f["severity"], "info")

    def test_production_canonical_with_wrong_path_is_flagged(self):
        res = analyze_html(PROD_PAGE % ("/other", "/p", "/p"), url="http://localhost:3000/p")
        f = [x for x in res["findings"] if x["code"] == "canonical-production-host"][0]
        self.assertEqual(f["severity"], "medium")

    def test_cross_host_canonical_still_high_on_real_hosts(self):
        res = analyze_html(PROD_PAGE % ("/p", "/p", "/p"), url="https://other.example.org/p")
        self.assertIn("canonical-cross-host", codes(res))

    def test_headers_on_local_host_skips_https_checks(self):
        routes = {"/ok": (200, dict(HTML, **{"Cache-Control": "max-age=60"}), "<html>hi</html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("headers", base + "/ok")
        self.assertIn("local-host", codes(res))
        self.assertNotIn("not-https", codes(res))
        self.assertNotIn("soft-404", codes(res))

    def test_sitemap_check_stays_on_local_host(self):
        sm = ("<?xml version='1.0'?><urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
              "<url><loc>https://example.com/p</loc></url><url><loc>https://example.com/gone</loc></url></urlset>")
        routes = {"/sitemap.xml": (200, {"Content-Type": "application/xml"}, sm),
                  "/p": (200, HTML, PROD_PAGE % ("/p", "/p", "/p"))}
        with serve(routes) as (base, _):
            _, res = run_cli("sitemap", base + "/sitemap.xml", "--check", "2")
        c = codes(res)
        self.assertIn("sitemap-rebased", c)
        self.assertNotIn("sitemap-other-host", c)
        self.assertNotIn("sitemap-non-canonical", c)
        by_url = {r["url"]: r for r in res["checked"]}
        self.assertEqual(by_url["https://example.com/p"]["status"], 200)
        self.assertTrue(by_url["https://example.com/p"]["fetched"].startswith(base))
        self.assertEqual(by_url["https://example.com/gone"]["status"], 404)  # really missing in this build
        self.assertIn("sitemap-non-200", c)


class SoftNotFoundTests(unittest.TestCase):
    def test_site_answering_200_for_anything(self):
        class Any(_Routes):
            def do_GET(self):
                self._send(200, HTML, b"<html><title>Home</title></html>")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Any)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        try:
            _, res = run_cli("headers", "http://127.0.0.1:%d/" % srv.server_address[1])
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertIn("soft-404", codes(res))


class RobotsBotsTests(unittest.TestCase):
    TXT = "User-agent: Yandex\nDisallow: /private/\n\nUser-agent: Baiduspider\nDisallow: /\n\nUser-agent: *\nDisallow: /tmp/\n"

    def test_regional_engines_and_custom_bot(self):
        routes = {"/robots.txt": (200, {"Content-Type": "text/plain"}, self.TXT)}
        with serve(routes) as (base, _):
            _, res = run_cli("robots", base, "--test", "/", "/private/x", "--bot", "PetalBot")
        rows = {r["bot"]: r for r in res["bots"]}
        self.assertEqual(rows["Baiduspider"]["/"], "BLOCK")
        self.assertEqual(rows["YandexBot"]["/private/x"], "BLOCK")  # falls back to the Yandex group
        self.assertEqual(rows["YandexBot"]["group"], "yandex")
        self.assertEqual(rows["Yeti"]["/"], "allow")
        self.assertEqual(rows["SeznamBot"]["group"], "*")
        self.assertIn("PetalBot", rows)
        self.assertEqual(res["groups"][0]["rules"], ["Disallow: /private/"])
        self.assertEqual(len(res["bots"]), 23)


class PreviewGapTests(unittest.TestCase):
    def test_multiple_images_and_wrong_declared_size(self):
        page = ("<html><head><meta property='og:title' content='t'><meta property='og:description' content='d'>"
                "<meta property='og:url' content='https://example.com/p'><meta property='og:type' content='website'>"
                "<meta name='twitter:card' content='summary_large_image'>"
                "<meta property='og:image' content='https://example.com/a.png'>"
                "<meta property='og:image' content='https://example.com/b.png'>"
                "<meta property='og:image:width' content='800'><meta property='og:image:height' content='600'>"
                "</head></html>")
        routes = {"/p": (200, HTML, page), "/a.png": (200, {"Content-Type": "image/png"}, _png(1200, 630))}
        with serve(routes) as (base, _):
            _, res = run_cli("preview", base + "/p")
        c = codes(res)
        self.assertIn("og-image-multiple", c)
        self.assertIn("og-image-dimensions-wrong", c)
        self.assertNotIn("og-url-host", c)  # production og:url on a local build is expected
        self.assertTrue(res["image"]["fetched"].startswith(base))  # image checked on this build
        self.assertEqual(res["image"]["width"], 1200)


class SpamReferrerTests(unittest.TestCase):
    def test_redirect_only_for_search_visitors(self):
        class Hacked(_Routes):
            def do_GET(self):
                if self.path != "/pills" and "google" in (self.headers.get("Referer") or ""):
                    return self._send(302, {"Location": "http://localhost:%d/pills" % self.server.server_address[1]}, b"")
                self._send(200, HTML, b"<html><title>Shop</title><body>Welcome to the shop</body></html>")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hacked)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        try:
            _, res = run_cli("spam-scan", "http://127.0.0.1:%d/" % srv.server_address[1])
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertIn("search-referrer-redirect", codes(res))

    def test_clean_site_has_no_referrer_finding(self):
        routes = {"/": (200, HTML, "<html><title>Shop</title><body>Welcome</body></html>")}
        with serve(routes) as (base, _):
            _, res = run_cli("spam-scan", base + "/")
        self.assertNotIn("search-referrer-redirect", codes(res))
        self.assertIn("search_referrer", res["comparison"])


class StoreLintMoreTests(unittest.TestCase):
    def test_winget_homebrew_expo_pub(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "Formula/foo.rb", 'class Foo < Formula\n  desc "A tool that does foo."\n  homepage "http://example.com"\nend\n')
            write(d, "manifests/Acme.Foo.locale.en-US.yaml",
                  "PackageIdentifier: Acme.Foo\nPackageLocale: en-US\nShortDescription: %s\nTags:\n%s" % (
                      "x" * 300, "".join("- t%d\n" % i for i in range(17))))
            write(d, "app/app.json", json.dumps({"expo": {"name": "My App", "ios": {"bundleIdentifier": "a.b.c"}}}))
            write(d, "pkg/pubspec.yaml", "name: pkg\ndescription: short\ntopics:\n  - a\n")
            write(d, "flutterapp/pubspec.yaml", "name: app\npublish_to: none\n")
            _, res = run_cli("store-lint", d)
        c = codes(res)
        for code in ("brew-desc-article", "brew-desc-period", "brew-desc-name", "brew-homepage-http",
                     "winget-short-description-long", "winget-too-many-tags", "expo-missing-android-id",
                     "pub-description-length", "pub-no-repository", "flutter-app"):
            self.assertIn(code, c)
        self.assertNotIn("expo-missing-ios-id", c)
        self.assertEqual(len(res["surfaces"]), 5)


class ScoreTests(unittest.TestCase):
    def _score(self, *results):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, r in enumerate(results):
                paths.append(os.path.join(d, "%d.json" % i))
                with open(paths[-1], "w", encoding="utf-8") as fh:
                    json.dump(r, fh)
            return run_cli("score", *paths)

    def test_rubric_worked_example(self):
        # scoring-rubric.md: 180 pages; high on 12 pages (6.7% -> 0.7) + medium on 40 pages (22% -> 0.7) = 75.5
        crawl = {"command": "crawl", "start": "https://example.com/", "pages_crawled": 180, "html_pages": 180,
                 "hreflang_pages": 0, "page_issues": {},
                 "findings": [
                     {"severity": "high", "code": "canonical-target-bad", "message": "x", "evidence": list(range(12))},
                     {"severity": "medium", "code": "duplicate-titles", "message": "40 title values are shared."}]}
        rc, res = self._score(crawl)
        self.assertEqual(rc, 0)
        cat3 = [c for c in res["categories"] if c["category"].startswith("3.")][0]
        self.assertEqual(cat3["score"], 75.5)
        self.assertEqual(len(res["categories"]), 7)  # hreflang N/A, weights rescaled
        self.assertAlmostEqual(sum(c["weight"] for c in res["categories"]), 100, delta=0.2)
        self.assertEqual(res["total"], 96)
        self.assertEqual(res["band"], "Healthy")

    def test_blocker_cap_and_no_double_count(self):
        crawl = {"command": "crawl", "pages_crawled": 10, "html_pages": 10, "hreflang_pages": 3,
                 "page_issues": {"noindex": {"severity": "blocker", "pages": 2},
                                 "title-missing": {"severity": "high", "pages": 1}},
                 "findings": [{"severity": "high", "code": "noindex-pages", "message": "2 crawled pages are noindex"},
                              {"severity": "high", "code": "soft-404", "message": "A made-up URL returns 200"}]}
        robots = {"command": "robots", "findings": [{"severity": "blocker", "code": "search-bot-blocked", "message": "x"}]}
        headers = {"command": "headers", "findings": [{"severity": "high", "code": "soft-404", "message": "x"},
                                                      {"severity": "low", "code": "no-cache-control", "message": "x"}]}
        _, res = self._score(crawl, robots, headers)
        self.assertEqual(len(res["categories"]), 8)
        self.assertTrue(res["total"] <= 49)
        self.assertEqual(res["blockers"], ["search-bot-blocked"])  # per-page noindex is covered by noindex-pages
        cat2 = [c for c in res["categories"] if c["category"].startswith("2.")][0]
        self.assertEqual(len(cat2["issues"]), 1)  # soft-404 from two commands counts once
        self.assertEqual(cat2["score"], 75.0)
        self.assertIn("unscored-findings", codes(res))

    def test_needs_crawl_output(self):
        rc, res = self._score({"command": "robots", "findings": []})
        self.assertEqual(rc, 1)
        self.assertIn("error", res)

    def test_every_site_finding_code_has_a_category(self):
        import re as _re
        from nseo_lib import score
        lib = os.path.join(os.path.abspath(SCRIPTS), "nseo_lib")
        outside = {"no-compression", "no-charset", "no-cache-control", "rate-limited", "not-html", "crawl-delay",
                   "changefreq-priority", "data-nosnippet", "start-redirected", "local-host", "regression"}
        missing = []
        for name in ("crawl.py", "page.py", "robots.py", "sitemap.py"):
            with open(os.path.join(lib, name), encoding="utf-8") as fh:
                for code in _re.findall(r'finding\("(?:blocker|high|medium|low|info)"(?: if [^,]+)?,\s*"([a-z0-9-]+)"', fh.read()):
                    if score.category_of(code) is None and code not in outside:
                        missing.append(code)
        self.assertEqual(missing, [])

    def test_crawl_output_feeds_score(self):
        page = "<html lang='en'><head><title>Home page of the test site</title></head><body><h1>x</h1><a href='/b'>b</a></body></html>"
        routes = {"/": (200, HTML, page), "/b": (200, HTML, page)}
        with serve(routes) as (base, _), tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "crawl.json")
            _, crawl = run_cli("crawl", base + "/", "--no-sitemap", "--out", out)
            self.assertEqual(crawl["html_pages"], 2)
            self.assertEqual(crawl["page_issues"]["description-missing"], {"severity": "medium", "pages": 2})
            self.assertNotIn("_issues", crawl["pages"][0])
            rc, res = run_cli("score", out)
        self.assertEqual(rc, 0)
        self.assertTrue(0 < res["total"] < 100)


class GscTests(unittest.TestCase):
    def _csv(self, d, name, header, rows):
        path = os.path.join(d, name)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)
        return path

    def test_ui_queries_export(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._csv(d, "Queries.csv", ["Top queries", "Clicks", "Impressions", "CTR", "Position"], [
                ["acme shoes", "900", "1,000", "90%", "1.0"],
                ["running shoes", "5", "2,000", "0.25%", "2.1"],
                ["trail shoes review", "20", "3,000", "0.67%", "8.4"],
                ["tiny query", "1", "10", "10%", "9.0"]])
            rc, res = run_cli("gsc", p, "--brand", "acme")
        self.assertEqual(rc, 0)
        self.assertEqual(res["totals"], {"clicks": 926, "impressions": 6010})
        self.assertEqual([r["query"] for r in res["striking_distance"]], ["trail shoes review"])
        self.assertEqual([r["query"] for r in res["low_ctr"]], ["running shoes"])
        self.assertIn("low-ctr-queries", codes(res))
        self.assertTrue(any("cannibalization" in s for s in res["skipped"]))
        self.assertGreater(res["brand_share_pct"], 90)

    def test_cannibalization_and_decline_from_dated_export(self):
        rows = []
        start = dt.date(2026, 1, 1)
        for i in range(28):
            day = (start + dt.timedelta(days=i)).isoformat()
            late = i >= 14
            rows.append([day, "blue widgets", "https://e.com/a", 2 if late else 10, 100, 4.0])
            rows.append([day, "blue widgets", "https://e.com/b", 5, 80, 6.0])
            rows.append([day, "red widgets", "https://e.com/c", 8, 90, 3.0])
        with tempfile.TemporaryDirectory() as d:
            p = self._csv(d, "api.csv", ["date", "query", "page", "clicks", "impressions", "position"], rows)
            _, res = run_cli("gsc", p)
        self.assertEqual([c["query"] for c in res["cannibalization"]], ["blue widgets"])
        self.assertEqual(len(res["cannibalization"][0]["pages"]), 2)
        self.assertEqual([r["page"] for r in res["declining"]], ["https://e.com/a"])
        self.assertEqual(res["declining"][0]["change_pct"], -80.0)
        self.assertEqual(len(res["daily"]), 28)
        self.assertIn("declining-pages", codes(res))

    def test_compare_file_and_bad_csv(self):
        with tempfile.TemporaryDirectory() as d:
            head = ["Top pages", "Clicks", "Impressions", "CTR", "Position"]
            old = self._csv(d, "old.csv", head, [["https://e.com/a", 100, 1000, "10%", 3], ["https://e.com/b", 50, 500, "10%", 4]])
            new = self._csv(d, "new.csv", head, [["https://e.com/a", 40, 900, "4.4%", 6], ["https://e.com/b", 55, 500, "11%", 4]])
            _, res = run_cli("gsc", new, "--compare", old)
            self.assertEqual([r["page"] for r in res["declining"]], ["https://e.com/a"])
            bad = self._csv(d, "bad.csv", ["a", "b"], [[1, 2]])
            rc, res = run_cli("gsc", bad)
        self.assertEqual(rc, 1)
        self.assertIn("error", res)


class AbtestMetricTests(unittest.TestCase):
    def test_metric_impressions_column(self):
        rows = []
        for i in range(30):
            day = (dt.date(2026, 3, 1) + dt.timedelta(days=i)).isoformat()
            for g, base in (("test", 100), ("control", 100)):
                rows.append([day, "/p", g, base + (i % 3) + (40 if g == "test" and i >= 15 else 0)])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.csv")
            with open(p, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "page", "group", "impressions"])
                w.writerows(rows)
            _, res = run_cli("abtest", p, "--change-date", "2026-03-16", "--metric", "impressions")
        self.assertEqual(res["metric"], "impressions")
        self.assertEqual(res["verdict"], "positive")


if __name__ == "__main__":
    unittest.main()
