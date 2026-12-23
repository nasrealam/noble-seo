"""`preview` and `llms` commands."""
from __future__ import annotations

import re
import struct
import urllib.parse

from .core import (fetch, fetch_failed, finding, sort_findings, count_findings, ensure_url, is_local, origin,
                   parse_html, rebase)


def image_info(data: bytes) -> dict:
    """Type and pixel size from the first bytes of PNG / JPEG / GIF / WebP / SVG."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return {"type": "png", "width": w, "height": h}
    if data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
        return {"type": "gif", "width": w, "height": h}
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
        elif chunk == b"VP8L":
            b = data[21:25]
            w = 1 + (((b[1] & 0x3F) << 8) | b[0])
            h = 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
        else:  # VP8 lossy
            w, h = struct.unpack("<HH", data[26:30])
            w, h = w & 0x3FFF, h & 0x3FFF
        return {"type": "webp", "width": w, "height": h}
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return {"type": "jpeg", "width": w, "height": h}
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg
        return {"type": "jpeg"}
    head = data[:512].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in data[:2048]):
        return {"type": "svg"}
    if data[4:12] in (b"ftypavif", b"ftypavis"):
        return {"type": "avif"}
    return {"type": "unknown"}


def cmd_preview(args) -> dict:
    url = ensure_url(args.url)
    r = fetch(url, ua="facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)")
    if r.error or r.status >= 400:
        return {"command": "preview", "url": url, "error": r.error or r.status,
                "findings": [fetch_failed(r.error or r.status, "blocker", "Preview scrapers can't load the page: ")]}
    p = parse_html(r.text())
    tags = {}
    og_images = []
    for m in p.metas:
        k = (m.get("property") or m.get("name") or "").lower()
        if k.startswith(("og:", "twitter:")) and "content" in m:
            tags.setdefault(k, m["content"])
            if k in ("og:image", "og:image:url"):
                og_images.append(m["content"])
    F = []
    local = is_local(r.final_url)
    if len(set(og_images)) > 1:
        F.append(finding("info", "og-image-multiple", "%d different og:image tags; most platforms use the first one, "
                         "so put the best image first." % len(set(og_images)), og_images[:5]))
    for k in ("og:title", "og:description", "og:image", "og:url", "og:type"):
        if k not in tags:
            F.append(finding("high" if k in ("og:title", "og:image") else "medium", "missing-" + k.replace(":", "-"),
                             "Missing %s." % k))
    if "twitter:card" not in tags:
        F.append(finding("medium", "missing-twitter-card", "Missing twitter:card (use summary_large_image for big previews)."))
    img = {}
    src = tags.get("og:image") or tags.get("twitter:image")
    if src:
        if not re.match(r"^https?://", src, re.I):
            F.append(finding("high", "image-relative", "og:image is relative; most scrapers need an absolute https URL.", src))
            src = urllib.parse.urljoin(r.final_url, src)
        fetch_src = src
        if local and not is_local(src):
            fetch_src = rebase(src, r.final_url)  # check the image this build serves, not production's
        ir = fetch(fetch_src, ua="facebookexternalhit/1.1", max_bytes=12_000_000)
        img = {"url": src, "fetched": fetch_src, "status": ir.status or ir.error, "content_type": ir.headers.get("content-type"),
               "bytes": len(ir.body)}
        if ir.error or ir.status != 200:
            F.append(finding("high", "image-unreachable", "og:image does not load (%s)." % (ir.error or ir.status), src))
        else:
            img.update(image_info(ir.body))
            t = img.get("type")
            if t in ("svg", "avif", "unknown"):
                F.append(finding("high", "image-format", "og:image is %s; use PNG or JPEG for broad support." % t))
            elif t == "webp":
                F.append(finding("low", "image-webp", "WebP works on most platforms but not all; JPEG/PNG is safest."))
            size = len(ir.body)
            if size > 8 * 1024 * 1024:
                F.append(finding("high", "image-too-big", "Image is %.1f MB (Facebook limit 8 MB, X 5 MB)." % (size / 1048576)))
            elif size > 5 * 1024 * 1024:
                F.append(finding("medium", "image-big", "Image is %.1f MB; over X/Twitter's 5 MB limit." % (size / 1048576)))
            elif size > 300 * 1024:
                F.append(finding("low", "image-heavy", "Image is %d KB; WhatsApp and other messaging apps may skip previews "
                                 "over roughly 300 KB (practical limit, not an official spec)." % (size // 1024)))
            w, h = img.get("width"), img.get("height")
            dw, dh = tags.get("og:image:width"), tags.get("og:image:height")
            if not (dw and dh):
                F.append(finding("low", "og-image-no-dimensions", "No og:image:width / og:image:height. Without them "
                                 "the first share on Facebook and some other platforms can show no image."))
            elif w and h and (str(w), str(h)) != (dw.strip(), dh.strip()):
                F.append(finding("medium", "og-image-dimensions-wrong", "og:image:width/height say %sx%s but the image "
                                 "is %dx%d." % (dw, dh, w, h)))
            if w and h:
                if w < 200 or h < 200:
                    F.append(finding("high", "image-too-small", "%dx%d is below the 200x200 minimum many platforms use." % (w, h)))
                elif w < 1200:
                    F.append(finding("medium", "image-small", "%dx%d; 1200x630 is the safe large-card size." % (w, h)))
                ratio = w / float(h)
                if not 1.7 <= ratio <= 2.1:
                    F.append(finding("low", "image-ratio", "Aspect %.2f:1; large cards crop to ~1.91:1." % ratio))
        if "og:image:alt" not in tags and "twitter:image:alt" not in tags:
            F.append(finding("low", "image-no-alt", "No og:image:alt."))
    if not local and tags.get("og:url") and urllib.parse.urlsplit(tags["og:url"]).netloc != urllib.parse.urlsplit(r.final_url).netloc:
        F.append(finding("medium", "og-url-host", "og:url is on another host.", tags["og:url"]))
    debuggers = {
        "Facebook / WhatsApp / Instagram": "https://developers.facebook.com/tools/debug/",
        "LinkedIn": "https://www.linkedin.com/post-inspector/",
        "X / Twitter": "X retired its public Card Validator; check the preview by composing a post (it caches cards).",
        "Slack": "Unfurls are cached; append a query string to test a fresh fetch.",
        "Discord": "Embeds are cached; append a query string to test.",
        "Telegram": "@WebpageBot can refresh a cached preview.",
    }
    return {"command": "preview", "url": url, "final_url": r.final_url, "tags": tags, "image": img,
            "title_fallback": p.title, "refresh_tools": debuggers,
            "findings": sort_findings(F), "summary": count_findings(F)}


def cmd_llms(args) -> dict:
    base = origin(ensure_url(args.url))
    F = []
    out = {"command": "llms", "site": base,
           "note": "llms.txt is a proposal (llmstxt.org). Google Search says it does not use it; other AI engines "
                   "have not confirmed using it. Useful mainly for docs read by coding agents."}
    r = fetch(base + "/llms.txt")
    out["llms_txt"] = {"status": r.status or r.error, "content_type": r.headers.get("content-type")}
    if r.ok and "html" not in (r.headers.get("content-type") or ""):
        text = r.text()
        lines = [l for l in text.splitlines() if l.strip()]
        h1 = lines[0] if lines else ""
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text)
        sections = [l[3:].strip() for l in lines if l.startswith("## ")]
        out["llms_txt"].update({"h1": h1, "sections": sections, "links": len(links), "bytes": len(r.body)})
        if not h1.startswith("# "):
            F.append(finding("medium", "llms-no-h1", "First line should be '# <Project name>' per the llms.txt proposal."))
        if not any(l.startswith(">") for l in lines[:5]):
            F.append(finding("low", "llms-no-summary", "No '> summary' blockquote under the title."))
        if not links:
            F.append(finding("low", "llms-no-links", "No markdown links to key pages."))
        if args.check and links:
            bad = []
            for _, href in links[: int(args.check)]:
                u = urllib.parse.urljoin(base + "/", href)
                lr = fetch(u, method="GET")
                if lr.error or lr.status >= 400:
                    bad.append((u, lr.status or lr.error))
            if bad:
                F.append(finding("medium", "llms-broken-links", "Links in llms.txt that fail.", bad))
    elif r.ok:
        F.append(finding("low", "llms-is-html", "/llms.txt returns HTML (probably an app fallback route), not a text file."))
    else:
        F.append(finding("info", "llms-missing", "No /llms.txt. Optional; low cost to add for docs-heavy sites."))
    rf = fetch(base + "/llms-full.txt", method="HEAD")
    out["llms_full_txt"] = {"status": rf.status or rf.error}
    out["findings"] = sort_findings(F)
    out["summary"] = count_findings(F)
    return out
