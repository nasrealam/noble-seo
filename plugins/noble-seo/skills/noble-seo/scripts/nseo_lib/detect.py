"""`detect` and `routes` commands: understand a repository before touching it."""
from __future__ import annotations

import glob
import json
import os
import re

from .core import finding, sort_findings, count_findings

SKIP = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".output", ".svelte-kit", "out",
        "target", "vendor", ".venv", "venv", "__pycache__", "Pods", ".gradle", "coverage", ".turbo"}

WEB_DEPS = [  # (dependency, framework label) — order = priority
    ("next", "Next.js"), ("nuxt", "Nuxt"), ("astro", "Astro"), ("@sveltejs/kit", "SvelteKit"),
    ("@react-router/dev", "React Router 7"), ("@remix-run/react", "Remix"), ("gatsby", "Gatsby"),
    ("@angular/core", "Angular"), ("@11ty/eleventy", "Eleventy"), ("vitepress", "VitePress"),
    ("@docusaurus/core", "Docusaurus"), ("vite", "Vite SPA"), ("react-scripts", "Create React App"),
]
APP_DEPS = [("electron", "Electron desktop app"), ("@tauri-apps/api", "Tauri desktop app"),
            ("expo", "Expo / React Native app"), ("react-native", "React Native app"),
            ("@capacitor/core", "Capacitor mobile app"), ("@ionic/core", "Ionic app")]
URL_VARS = re.compile(r"^\s*(?:NEXT_PUBLIC_|NUXT_PUBLIC_|PUBLIC_|VITE_)?(?:SITE|APP|BASE|PUBLIC|CANONICAL)_?URL\s*=\s*['\"]?(https?://[^\s'\"]+)", re.M)


def _walk(root, max_depth=4):
    base = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP and not d.startswith(".")]
        if dirpath.count(os.sep) - base >= max_depth:
            dirnames[:] = []
        yield dirpath, dirnames, files


def _read(p, limit=400_000):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def _installed_version(root, pkgdir, dep):
    """Look up the resolved version in node_modules or package-lock.json."""
    for d in (pkgdir, root):
        pj = os.path.join(d, "node_modules", dep, "package.json")
        if os.path.isfile(pj):
            try:
                return json.loads(_read(pj)).get("version")
            except ValueError:
                pass
        lock = os.path.join(d, "package-lock.json")
        if os.path.isfile(lock):
            try:
                pk = json.loads(_read(lock, 50_000_000)).get("packages", {})
                v = (pk.get("node_modules/" + dep) or {}).get("version")
                if v:
                    return v
            except ValueError:
                pass
    return None


def detect(root: str) -> dict:
    root = os.path.abspath(root)
    surfaces, urls = [], set()
    pkgs = []
    for dirpath, dirnames, files in _walk(root):
        rel = os.path.relpath(dirpath, root)
        fs = set(files)
        if "package.json" in fs:
            try:
                pkg = json.loads(_read(os.path.join(dirpath, "package.json")))
            except ValueError:
                pkg = {}
            deps = {}
            for k in ("dependencies", "devDependencies", "peerDependencies"):
                deps.update(pkg.get(k) or {})
            pkgs.append(rel)
            for dep, label in WEB_DEPS:
                if dep in deps:
                    surfaces.append({"type": "website", "framework": label, "path": rel,
                                     "declared": deps[dep], "installed": _installed_version(root, dirpath, dep),
                                     "scripts": {k: v for k, v in (pkg.get("scripts") or {}).items()
                                                 if k in ("dev", "build", "start", "preview", "export", "generate")}})
                    break
            for dep, label in APP_DEPS:
                if dep in deps:
                    surfaces.append({"type": "app", "framework": label, "path": rel, "declared": deps[dep]})
            if "vscode" in (pkg.get("engines") or {}):
                surfaces.append({"type": "vscode-extension", "path": rel})
            if pkg.get("name") and not pkg.get("private") and "vscode" not in (pkg.get("engines") or {}) \
                    and not any(s["path"] == rel and s["type"] == "website" for s in surfaces):
                surfaces.append({"type": "npm-package", "name": pkg["name"], "path": rel})
            if isinstance(pkg.get("homepage"), str) and pkg["homepage"].startswith("http"):
                urls.add(pkg["homepage"])
        if "manifest.json" in fs:
            try:
                if "manifest_version" in json.loads(_read(os.path.join(dirpath, "manifest.json"))):
                    surfaces.append({"type": "browser-extension", "path": rel})
            except ValueError:
                pass
        if "Cargo.toml" in fs:
            txt = _read(os.path.join(dirpath, "Cargo.toml"))
            if re.search(r"^\[package\]", txt, re.M):
                kind = "tauri-backend" if "tauri" in txt else "rust-crate"
                if not re.search(r"^publish\s*=\s*false", txt, re.M) or kind == "tauri-backend":
                    surfaces.append({"type": kind, "path": rel})
            elif "[workspace]" in txt:
                surfaces.append({"type": "rust-workspace", "path": rel})
        if "tauri.conf.json" in fs:
            surfaces.append({"type": "app", "framework": "Tauri desktop app", "path": rel})
        if "pubspec.yaml" in fs and "flutter" in _read(os.path.join(dirpath, "pubspec.yaml")):
            surfaces.append({"type": "app", "framework": "Flutter app", "path": rel})
        if "AndroidManifest.xml" in fs:
            surfaces.append({"type": "android-native", "path": rel})
        if any(d.endswith(".xcodeproj") for d in os.listdir(dirpath) if os.path.isdir(os.path.join(dirpath, d))):
            surfaces.append({"type": "ios-or-mac-native", "path": rel})
        if fs & {"Package.appxmanifest", "AppxManifest.xml"}:
            surfaces.append({"type": "msix-package", "path": rel})
        if fs & {"hugo.toml", "hugo.yaml"} or ("config.toml" in fs and os.path.isdir(os.path.join(dirpath, "content"))):
            surfaces.append({"type": "website", "framework": "Hugo", "path": rel})
        if "_config.yml" in fs and ("Gemfile" in fs or os.path.isdir(os.path.join(dirpath, "_posts"))):
            surfaces.append({"type": "website", "framework": "Jekyll", "path": rel})
        if "wp-config.php" in fs or "wp-content" in dirnames or ("style.css" in fs and "functions.php" in fs):
            surfaces.append({"type": "website", "framework": "WordPress", "path": rel})
        if "manage.py" in fs:
            surfaces.append({"type": "website", "framework": "Django", "path": rel})
        if "Gemfile" in fs and os.path.isfile(os.path.join(dirpath, "config", "routes.rb")):
            surfaces.append({"type": "website", "framework": "Rails", "path": rel})
        if "artisan" in fs:
            surfaces.append({"type": "website", "framework": "Laravel", "path": rel})
        if "CNAME" in fs:
            c = _read(os.path.join(dirpath, "CNAME")).strip()
            if c and " " not in c:
                urls.add("https://" + c)
        for f in files:
            if f.startswith(".env") and ("example" in f or "sample" in f) or f in ("netlify.toml", "vercel.json", "wrangler.toml"):
                for m in URL_VARS.finditer(_read(os.path.join(dirpath, f))):
                    urls.add(m.group(1))
            if re.match(r"^(next|astro|nuxt|svelte|gatsby)\.config\.(m?[jt]s)$", f) or f in ("gatsby-config.js",):
                txt = _read(os.path.join(dirpath, f))
                for m in re.finditer(r"(?:site|siteUrl|url)\s*:\s*['\"](https?://[^'\"]+)", txt):
                    urls.add(m.group(1))
        for d in ("app", "src/app"):
            lay = glob.glob(os.path.join(dirpath, d, "layout.*"))
            for l in lay:
                for m in re.finditer(r"metadataBase\s*:\s*new URL\(\s*['\"](https?://[^'\"]+)", _read(l)):
                    urls.add(m.group(1))
    # Built output often has the real origin baked in (env vars resolved at build time).
    for s in [x for x in surfaces if x["type"] == "website"]:
        for out_dir in ("dist", "build", "out", "public", "_site", "docs"):
            idx = os.path.join(root, s["path"], out_dir, "index.html")
            if os.path.isfile(idx):
                html = _read(idx, 200_000)
                for m in re.finditer(r"<(?:link[^>]+rel=[\"']canonical[\"'][^>]+href|meta[^>]+property=[\"']og:url[\"'][^>]+content)"
                                     r"=[\"'](https?://[^\"']+)", html, re.I):
                    urls.add(m.group(1).rstrip("/"))
    seen, uniq = set(), []
    for s in surfaces:  # one entry per app framework (e.g. Tauri found via dep and tauri.conf.json)
        key = (s["type"], s.get("framework")) if s["type"] == "app" else (s["type"], s.get("framework"), s["path"])
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    surfaces = uniq
    hosting = [h for h, f in (("Vercel", "vercel.json"), ("Netlify", "netlify.toml"), ("Cloudflare", "wrangler.toml"),
                               ("Firebase", "firebase.json"), ("GitHub Pages", "CNAME")) if os.path.exists(os.path.join(root, f))]
    is_monorepo = len(pkgs) > 1 or os.path.exists(os.path.join(root, "pnpm-workspace.yaml")) \
        or os.path.exists(os.path.join(root, "turbo.json")) or os.path.exists(os.path.join(root, "nx.json"))
    return {"command": "detect", "root": root, "monorepo": is_monorepo, "surfaces": surfaces,
            "production_url_candidates": sorted(urls), "hosting_hints": hosting,
            "next": "Run `nseo routes <path>` for each website surface; `nseo store-lint` for app/package surfaces."}


# --------------------------------------------------------------------------- routes

META_PATTERNS = {
    "Next.js app": re.compile(r"export\s+(?:const\s+metadata\b|(?:async\s+)?function\s+generateMetadata\b|const\s+generateMetadata\b)"),
    "Next.js pages": re.compile(r"from\s+['\"]next/head['\"]|<Head[\s>]|next-seo|<NextSeo"),
    "Nuxt": re.compile(r"use(?:Server)?SeoMeta\s*\(|useHead\s*\("),
    "Astro": re.compile(r"<title[\s>]|\btitle\s*=\s*[{'\"]|^title\s*:", re.M),
    "SvelteKit": re.compile(r"<svelte:head"),
    "Remix": re.compile(r"export\s+(?:const|function|async function)\s+meta\b"),
    "Gatsby": re.compile(r"export\s+(?:const|function)\s+Head\b|<Seo[\s/>]|<SEO[\s/>]"),
    "HTML": re.compile(r"<title[\s>]", re.I),
}
DESC_PAT = re.compile(r"description", re.I)


def _route_from_parts(parts):
    segs = []
    for p in parts:
        if p.startswith("(") and p.endswith(")"):
            continue  # route group
        if p.startswith("@") or p.startswith("_"):
            return None  # parallel slot / private folder
        segs.append(p)
    return "/" + "/".join(segs)


def _rows_next_app(app_dir, root):
    rows = []
    layouts = {}
    for dirpath, dirnames, files in os.walk(app_dir):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for f in files:
            if re.match(r"^layout\.(t|j)sx?$", f):
                layouts[dirpath] = bool(META_PATTERNS["Next.js app"].search(_read(os.path.join(dirpath, f))))
    for dirpath, dirnames, files in os.walk(app_dir):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for f in files:
            if not re.match(r"^page\.(t|j)sx?$|^page\.mdx?$", f):
                continue
            rel_parts = os.path.relpath(dirpath, app_dir).replace("\\", "/").split("/")
            rel_parts = [] if rel_parts == ["."] else rel_parts
            if any(p.startswith("(.") or p.startswith("(..") for p in rel_parts):
                continue  # intercepting route
            route = _route_from_parts(rel_parts)
            if route is None:
                continue
            src = _read(os.path.join(dirpath, f))
            own = bool(META_PATTERNS["Next.js app"].search(src))
            inherited = False
            d = dirpath
            while True:
                if layouts.get(d):
                    inherited = True
                    break
                if os.path.normpath(d) == os.path.normpath(app_dir):
                    break
                d = os.path.dirname(d)
            rows.append({"route": route, "file": os.path.relpath(os.path.join(dirpath, f), root),
                         "dynamic": "[" in route, "metadata": "own" if own else ("inherited" if inherited else "none"),
                         "client_component": src.lstrip().startswith(("'use client'", '"use client"'))})
    return rows


def _rows_simple(pages_dir, root, exts, framework, route_fn):
    rows = []
    pat = META_PATTERNS[framework]
    for dirpath, dirnames, files in os.walk(pages_dir):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for f in files:
            if not f.endswith(exts):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), pages_dir).replace("\\", "/")
            route = route_fn(rel)
            if route is None:
                continue
            src = _read(os.path.join(dirpath, f))
            rows.append({"route": route, "file": os.path.relpath(os.path.join(dirpath, f), root),
                         "dynamic": bool(re.search(r"\[|\$|:", route)),
                         "metadata": "own" if pat.search(src) else "none",
                         "has_description": bool(DESC_PAT.search(src))})
    return rows


def _strip_ext(rel):
    return re.sub(r"\.[^./]+$", "", rel)


def _pages_route(rel):
    r = _strip_ext(rel)
    if r.startswith("api/") or r.split("/")[-1] in ("_app", "_document", "_error", "404", "500") or r.startswith("_"):
        return None
    r = re.sub(r"(^|/)index$", "", r)
    return "/" + r


def _svelte_route(rel):
    if not rel.endswith("+page.svelte"):
        return None
    parts = [p for p in rel.split("/")[:-1] if not (p.startswith("(") and p.endswith(")"))]
    return "/" + "/".join(parts)


def _remix_route(rel):
    r = _strip_ext(rel)
    if "/" in r:  # folder routes: routes/foo/route.tsx
        if not r.endswith("/route"):
            return None
        r = r[: -len("/route")]
    if r.startswith("resources") or r.startswith("api"):
        return None
    segs = []
    for s in r.split("."):
        if s == "_index":
            continue
        if s.startswith("_"):
            continue  # pathless layout
        s = s.rstrip("_")
        segs.append(":" + s[1:] if s.startswith("$") and len(s) > 1 else ("*" if s == "$" else s))
    return "/" + "/".join(segs)


def cmd_routes(args) -> dict:
    root = os.path.abspath(args.dir or ".")
    rows, framework, notes = [], None, []
    F = []
    j = os.path.join
    is_next = bool(glob.glob(j(root, "next.config.*"))) or os.path.isfile(j(root, "next-env.d.ts"))
    app_dir = next((d for d in (j(root, "app"), j(root, "src", "app")) if os.path.isdir(d) and is_next), None)
    pages_dir = next((d for d in (j(root, "pages"), j(root, "src", "pages")) if os.path.isdir(d)), None)
    if is_next:
        framework = "Next.js"
        if app_dir:
            rows += _rows_next_app(app_dir, root)
            root_layouts = glob.glob(j(app_dir, "layout.*"))
            if root_layouts and "metadataBase" not in _read(root_layouts[0]):
                F.append(finding("medium", "next-no-metadatabase", "Root layout sets no metadataBase; relative OG/canonical URLs won't resolve to your domain.", os.path.relpath(root_layouts[0], root)))
            if not glob.glob(j(app_dir, "sitemap.*")) and not os.path.isfile(j(root, "public", "sitemap.xml")):
                F.append(finding("medium", "no-sitemap-source", "No app/sitemap.ts or public/sitemap.xml."))
            if not glob.glob(j(app_dir, "robots.*")) and not os.path.isfile(j(root, "public", "robots.txt")):
                F.append(finding("low", "no-robots-source", "No app/robots.ts or public/robots.txt."))
        if pages_dir:
            rows += _rows_simple(pages_dir, root, (".tsx", ".jsx", ".ts", ".js", ".mdx"), "Next.js pages", _pages_route)
    elif glob.glob(j(root, "nuxt.config.*")):
        framework = "Nuxt"
        pd = j(root, "pages") if os.path.isdir(j(root, "pages")) else j(root, "app", "pages")
        rows = _rows_simple(pd, root, (".vue",), "Nuxt", _pages_route)
        notes.append("Nuxt: defaults in nuxt.config app.head / app.vue apply to every page; 'none' means no page-level override.")
    elif glob.glob(j(root, "astro.config.*")):
        framework = "Astro"
        rows = _rows_simple(j(root, "src", "pages"), root, (".astro", ".md", ".mdx", ".html"), "Astro", _pages_route)
        notes.append("Astro: titles usually come from a layout prop (title=...); 'none' means no title passed or set.")
    elif glob.glob(j(root, "svelte.config.*")):
        framework = "SvelteKit"
        rows = _rows_simple(j(root, "src", "routes"), root, (".svelte",), "SvelteKit", _svelte_route)
        layouts = [p for p in glob.glob(j(root, "src", "routes", "**", "+layout.svelte"), recursive=True)
                   if META_PATTERNS["SvelteKit"].search(_read(p))]
        if layouts:
            notes.append("SvelteKit layouts with <svelte:head>: %s" % [os.path.relpath(p, root) for p in layouts])
    elif os.path.isdir(j(root, "app", "routes")):
        framework = "Remix / React Router"
        rows = _rows_simple(j(root, "app", "routes"), root, (".tsx", ".jsx", ".ts", ".js", ".mdx"), "Remix", _remix_route)
        if os.path.isfile(j(root, "app", "routes.ts")):
            notes.append("app/routes.ts exists: routes may be config-based; read it to confirm URL paths.")
    elif glob.glob(j(root, "gatsby-config.*")):
        framework = "Gatsby"
        rows = _rows_simple(j(root, "src", "pages"), root, (".tsx", ".jsx", ".ts", ".js"), "Gatsby", _pages_route)
        notes.append("Gatsby: pages created in gatsby-node createPages are not listed here.")
    else:
        html, nested = [], []
        for dirpath, dirnames, files in os.walk(root):
            keep = []
            for d in dirnames:
                if d in SKIP or d.startswith("."):
                    continue
                if os.path.isfile(j(dirpath, d, "package.json")):  # a separate project: audit it on its own
                    nested.append(os.path.relpath(j(dirpath, d), root))
                    continue
                keep.append(d)
            dirnames[:] = keep
            html += [j(dirpath, f) for f in files if f.endswith(".html")]
        if nested:
            notes.append("Skipped nested projects (run `nseo routes` on each): %s" % ", ".join(nested))
        if html:
            is_vite = bool(glob.glob(j(root, "vite.config.*")))
            framework = "Vite (HTML entry points)" if is_vite else "Static HTML"
            if is_vite:
                notes.append("Vite: each .html file is a page entry. If the body is rendered by JavaScript, "
                             "crawlers and link previews only see what's in the HTML file - check the built "
                             "output with `nseo page dist/index.html`.")
            for p in html[:2000]:
                src = _read(p)
                if not re.search(r"<html|<!doctype", src[:2000], re.I):
                    continue  # component template / fragment, not a page
                rel = os.path.relpath(p, root).replace("\\", "/")
                rows.append({"route": "/" + re.sub(r"(^|/)index\.html$", "", rel), "file": rel, "dynamic": False,
                             "metadata": "own" if META_PATTERNS["HTML"].search(src) else "none",
                             "has_description": bool(re.search(r"<meta[^>]+name=[\"']description", src, re.I))})
    if framework is None:
        return {"command": "routes", "root": root, "error": "No supported web framework found here. "
                "Run `nseo detect` to find the website folder in a monorepo."}
    none = [r for r in rows if r["metadata"] == "none"]
    if none and framework not in ("Nuxt",):
        # Astro/SvelteKit titles usually come from layouts we can't attribute statically: verify, don't assume.
        layout_based = framework in ("Astro", "SvelteKit")
        F.append(finding("medium" if layout_based else "high", "route-no-metadata",
                         "%d routes define no title/metadata of their own%s." % (
                             len(none), " (check whether a layout supplies it, then verify in the built HTML)"
                             if layout_based else " and inherit none"),
                         [r["route"] for r in none[:30]]))
    no_desc = [r for r in rows if r.get("has_description") is False and r["metadata"] == "own"]
    if no_desc and framework in ("Static HTML", "Vite (HTML entry points)"):
        F.append(finding("medium", "route-no-description", "%d pages have a title but no meta description." % len(no_desc),
                         [r["route"] for r in no_desc[:30]]))
    dyn_inh = [r for r in rows if r.get("dynamic") and r["metadata"] == "inherited"]
    if dyn_inh:
        F.append(finding("medium", "dynamic-generic-metadata", "Dynamic routes only inherit layout metadata, so every item shares one title.",
                         [r["route"] for r in dyn_inh[:30]]))
    client = [r for r in rows if r.get("client_component") and r["metadata"] == "own"]
    if client:
        F.append(finding("high", "metadata-in-client-component", "metadata exports are ignored in 'use client' pages.",
                         [r["file"] for r in client]))
    return {"command": "routes", "root": root, "framework": framework, "route_count": len(rows),
            "routes": sorted(rows, key=lambda r: r["route"]), "notes": notes,
            "findings": sort_findings(F), "summary": count_findings(F)}
