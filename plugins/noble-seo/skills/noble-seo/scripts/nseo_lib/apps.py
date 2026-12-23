"""`deeplinks` and `store-lint` commands."""
from __future__ import annotations

import json
import os
import re
import urllib.parse

from .core import fetch, finding, sort_findings, count_findings

FP_RE = re.compile(r"^([0-9A-F]{2}:){31}[0-9A-F]{2}$")


def _host(domain: str) -> str:
    d = domain.strip()
    if "://" in d:
        d = urllib.parse.urlsplit(d).netloc
    return d.strip("/")


def _check_wellknown(url: str, F: list, label: str):
    r = fetch(url, follow=False, extra_headers={"Accept": "application/json,*/*"})
    info = {"url": url, "status": r.status, "content_type": r.headers.get("content-type"), "error": r.error}
    if r.error:
        F.append(finding("blocker", label + "-unreachable", "%s could not be fetched: %s" % (url, r.error)))
        return info, None
    if r.status in (301, 302, 303, 307, 308):
        F.append(finding("blocker", label + "-redirect", "%s redirects; it must be served directly with 200." % url,
                         r.headers.get("location")))
        return info, None
    if r.status != 200:
        F.append(finding("blocker", label + "-status", "%s returns %d." % (url, r.status)))
        return info, None
    ctype = (r.headers.get("content-type") or "").lower()
    if "application/json" not in ctype:
        F.append(finding("medium", label + "-content-type", "Serve %s as application/json (got %r)." % (url, ctype)))
    try:
        data = json.loads(r.body.decode("utf-8-sig"))
    except ValueError as e:
        F.append(finding("blocker", label + "-invalid-json", "%s is not valid JSON: %s" % (url, e)))
        return info, None
    info["bytes"] = len(r.body)
    return info, data


def cmd_deeplinks(args) -> dict:
    host = _host(args.domain)
    F: list = []
    # ---- iOS
    aasa_url = "https://%s/.well-known/apple-app-site-association" % host
    aasa_info, aasa = _check_wellknown(aasa_url, F, "aasa")
    ios = {"file": aasa_info}
    if aasa is not None:
        if aasa_info.get("bytes", 0) > 128 * 1024:
            F.append(finding("high", "aasa-too-big", "AASA is over 128 KB; Apple won't read it."))
        details = (aasa.get("applinks") or {}).get("details") if isinstance(aasa, dict) else None
        if not details:
            F.append(finding("blocker", "aasa-no-applinks", "No applinks.details; Universal Links won't work."))
        else:
            ids, paths = [], []
            for d in details:
                ids += d.get("appIDs") or ([d["appID"]] if d.get("appID") else [])
                if "paths" in d:
                    paths += d["paths"]
                    F.append(finding("low", "aasa-legacy-paths", "Uses legacy 'paths'; iOS 13+ prefers 'components'."))
                for c in d.get("components") or []:
                    paths.append(("NOT " if c.get("exclude") else "") + str(c.get("/", "*")))
            ios.update({"app_ids": ids, "paths": paths})
            bad = [i for i in ids if not re.match(r"^[A-Z0-9]{10}\.[\w.-]+$", i)]
            if bad:
                F.append(finding("high", "aasa-bad-appid", "App IDs must be TEAMID.bundle.id.", bad))
            if args.app_id and args.app_id not in ids:
                F.append(finding("blocker", "aasa-appid-missing", "%s is not listed in AASA." % args.app_id, ids))
    # ---- Android
    al_url = "https://%s/.well-known/assetlinks.json" % host
    al_info, al = _check_wellknown(al_url, F, "assetlinks")
    android = {"file": al_info}
    if al is not None:
        if not isinstance(al, list):
            F.append(finding("blocker", "assetlinks-not-list", "assetlinks.json must be a JSON array."))
        else:
            pkgs = {}
            for st in al:
                rel = st.get("relation") or []
                t = st.get("target") or {}
                if t.get("namespace") != "android_app":
                    continue
                if "delegate_permission/common.handle_all_urls" not in rel:
                    F.append(finding("high", "assetlinks-relation", "Statement for %s lacks handle_all_urls." % t.get("package_name")))
                fps = t.get("sha256_cert_fingerprints") or []
                for fp in fps:
                    if not FP_RE.match(fp):
                        F.append(finding("high", "assetlinks-bad-fingerprint", "Fingerprint must be 32 upper-case hex pairs separated by colons.", fp))
                pkgs.setdefault(t.get("package_name"), []).extend(fps)
            android["packages"] = pkgs
            if not pkgs:
                F.append(finding("blocker", "assetlinks-empty", "No android_app statements."))
            if args.package and args.package not in pkgs:
                F.append(finding("blocker", "assetlinks-package-missing", "%s not listed." % args.package, list(pkgs)))
            if args.fingerprint:
                want = args.fingerprint.upper()
                if not any(want in v for v in pkgs.values()):
                    F.append(finding("blocker", "assetlinks-fingerprint-missing",
                                     "Fingerprint not listed. Include the Play App Signing key, not only the upload key.", want))
    return {"command": "deeplinks", "host": host, "ios": ios, "android": android,
            "findings": sort_findings(F), "summary": count_findings(F)}


# --------------------------------------------------------------------------- store-lint

APPLE_LIMITS = {"name.txt": 30, "subtitle.txt": 30, "keywords.txt": 100, "promotional_text.txt": 170,
                "description.txt": 4000, "release_notes.txt": 4000}
PLAY_LIMITS = {"title.txt": 30, "short_description.txt": 80, "full_description.txt": 4000}
SKIP_DIRS = {"node_modules", ".git", "target", "dist", "build", ".next", ".nuxt", "out", "vendor",
             ".venv", "venv", "__pycache__", "Pods", ".gradle"}


def _walk(root: str, max_depth: int = 6):
    root_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in (".claude-plugin",)]
        if dirpath.count(os.sep) - root_depth >= max_depth:
            dirnames[:] = []
        yield dirpath, filenames


def _read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def mini_toml(text: str) -> dict:
    """Tiny TOML reader: tables, strings, string arrays, bools, numbers. Enough for manifests."""
    try:
        import tomllib  # Python 3.11+
        return tomllib.loads(text)
    except ImportError:
        pass
    except Exception:
        return {}
    data: dict = {}
    cur = data
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = re.sub(r'\s#(?=(?:[^"]*"[^"]*")*[^"]*$).*$', "", lines[i]).strip()  # comment outside quotes
        i += 1
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\[\[?([^\]]+)\]\]?$", line)
        if m:
            cur = data
            for part in m.group(1).split("."):
                cur = cur.setdefault(part.strip().strip('"'), {})
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip().strip('"'), v.strip()
        if v.startswith("[") and not v.endswith("]"):
            while i < len(lines) and "]" not in lines[i - 1]:
                v += lines[i].strip()
                i += 1
        if v.startswith("["):
            cur[k] = re.findall(r'"((?:[^"\\]|\\.)*)"', v)
        elif v.startswith(('"', "'")):
            cur[k] = v[1:-1] if len(v) > 1 else ""
        elif v in ("true", "false"):
            cur[k] = v == "true"
        elif v.startswith("{"):
            cur[k] = {"_inline": v}
        else:
            cur[k] = v
    return data


def _len_check(path: str, limit: int, F: list, label: str):
    text = _read(path).strip()
    n = len(text)
    if n > limit:
        F.append(finding("blocker", "store-over-limit", "%s is %d chars (limit %d)." % (label, n, limit), path))
    elif n == 0:
        F.append(finding("medium", "store-empty", "%s is empty." % label, path))
    return text


def cmd_store_lint(args) -> dict:
    root = os.path.abspath(args.dir or ".")
    F: list = []
    found = []
    for dirpath, files in _walk(root):
        rel = os.path.relpath(dirpath, root)
        norm = rel.replace("\\", "/")
        # Fastlane Apple: fastlane/metadata/<locale>/name.txt
        if "/metadata/" in "/" + norm + "/" and "android" not in norm.split("/") and any(f in APPLE_LIMITS for f in files):
            found.append({"surface": "App Store listing (Fastlane)", "path": rel})
            texts = {}
            for f, lim in APPLE_LIMITS.items():
                if f in files:
                    texts[f] = _len_check(os.path.join(dirpath, f), lim, F, "%s/%s" % (norm, f))
            kw = texts.get("keywords.txt", "")
            if re.search(r",\s", kw):
                F.append(finding("low", "aso-keyword-spaces", "Spaces after commas waste keyword characters.", norm + "/keywords.txt"))
            name_words = set(re.findall(r"\w+", (texts.get("name.txt", "") + " " + texts.get("subtitle.txt", "")).lower()))
            dup = [w for w in re.split(r",", kw.lower()) if w.strip() in name_words]
            if dup:
                F.append(finding("low", "aso-keyword-duplicate", "Keywords repeat words already in name/subtitle (already indexed).", [d.strip() for d in dup]))
        # Fastlane/Play: .../metadata/android/<locale>/title.txt
        if any(f in PLAY_LIMITS for f in files) and "android" in norm.split("/"):
            found.append({"surface": "Google Play listing (Fastlane)", "path": rel})
            for f, lim in PLAY_LIMITS.items():
                if f in files:
                    _len_check(os.path.join(dirpath, f), lim, F, "%s/%s" % (norm, f))
            cl = os.path.join(dirpath, "changelogs")
            if os.path.isdir(cl):
                for f in os.listdir(cl):
                    _len_check(os.path.join(cl, f), 500, F, "%s/changelogs/%s" % (norm, f))
        for f in files:
            p = os.path.join(dirpath, f)
            if f == "package.json":
                _lint_package_json(p, rel, F, found)
            elif f == "Cargo.toml":
                _lint_cargo(p, rel, F, found)
            elif f == "pyproject.toml":
                _lint_pyproject(p, rel, F, found)
            elif f == "manifest.json":
                _lint_ext_manifest(p, rel, F, found)
            elif f == "app.json":
                _lint_expo(p, rel, F, found)
            elif f == "pubspec.yaml":
                _lint_pubspec(p, rel, F, found)
            elif f.endswith((".yaml", ".yml")) and ".locale." in f:
                _lint_winget(p, rel, f, F, found)
            elif f.endswith(".rb") and os.path.basename(dirpath) in ("Formula", "Casks", "HomebrewFormula"):
                _lint_homebrew(p, rel, f, F, found)
            elif f.lower() == "package.appxmanifest" or f.lower() == "appxmanifest.xml":
                found.append({"surface": "Microsoft Store package (MSIX)", "path": os.path.join(rel, f)})
                txt = _read(p)
                if "<DisplayName>" not in txt:
                    F.append(finding("medium", "msix-no-displayname", "No <DisplayName>; it must match the name reserved in Partner Center.", p))
    if not found:
        F.append(finding("info", "no-listings", "No store/package listing metadata found in this directory."))
    return {"command": "store-lint", "dir": root, "surfaces": found,
            "note": "Limits are store limits as of 2025; confirm in each store's current docs.",
            "findings": sort_findings(F), "summary": count_findings(F)}


def _lint_package_json(p, rel, F, found):
    try:
        pkg = json.loads(_read(p))
    except ValueError:
        return
    if pkg.get("private") and "vscode" not in (pkg.get("engines") or {}):
        return
    where = os.path.join(rel, "package.json")
    if "vscode" in (pkg.get("engines") or {}):
        found.append({"surface": "VS Code Marketplace extension", "path": where})
        for k, sev in (("displayName", "high"), ("description", "high"), ("icon", "medium"),
                       ("categories", "medium"), ("repository", "low"), ("galleryBanner", "low")):
            if not pkg.get(k):
                F.append(finding(sev, "vscode-missing-" + k, "VS Code extension has no %s." % k, where))
        kws = pkg.get("keywords") or []
        if len(kws) > 30:
            F.append(finding("high", "vscode-too-many-keywords", "%d keywords; vsce rejects more than 30." % len(kws), where))
        elif len(kws) > 10:
            F.append(finding("low", "vscode-keywords-over-10", "%d keywords; the Marketplace announced a 10-keyword limit "
                             "(rollout paused). Keep the best 10 to be safe." % len(kws), where))
        elif not kws:
            F.append(finding("medium", "vscode-no-keywords", "No keywords (Marketplace search tags).", where))
        return
    if not pkg.get("name") or pkg.get("private"):
        return
    found.append({"surface": "npm package", "path": where})
    for k, sev in (("description", "medium"), ("keywords", "low"), ("repository", "low"), ("homepage", "low"), ("license", "low")):
        if not pkg.get(k):
            F.append(finding(sev, "npm-missing-" + k, "package.json has no %s." % k, where))


def _lint_cargo(p, rel, F, found):
    data = mini_toml(_read(p))
    pk = data.get("package")
    if not isinstance(pk, dict) or pk.get("publish") is False:
        return
    where = os.path.join(rel, "Cargo.toml")
    found.append({"surface": "crates.io crate", "path": where, "name": pk.get("name")})
    if not pk.get("description"):
        F.append(finding("medium", "crate-no-description", "No description (required to publish).", where))
    kws = pk.get("keywords") or []
    if isinstance(kws, dict):  # keywords.workspace = true
        kws = []
    if len(kws) > 5:
        F.append(finding("high", "crate-too-many-keywords", "crates.io allows at most 5 keywords.", where))
    for k in kws:
        if len(k) > 20 or not re.match(r"^[A-Za-z0-9][A-Za-z0-9_+-]*$", k):
            F.append(finding("high", "crate-bad-keyword", "Keyword %r: ASCII letters/digits/_/-/+, start alphanumeric, ≤20 chars." % k, where))
    if not kws:
        F.append(finding("low", "crate-no-keywords", "No keywords.", where))
    cats = pk.get("categories") or []
    if isinstance(cats, list) and len(cats) > 5:
        F.append(finding("high", "crate-too-many-categories", "crates.io allows at most 5 categories.", where))
    for k in ("repository", "readme", "homepage", "documentation", "license"):
        if not pk.get(k) and k != "readme":
            F.append(finding("low", "crate-missing-" + k, "No %s." % k, where))


def _lint_pyproject(p, rel, F, found):
    data = mini_toml(_read(p))
    pj = data.get("project")
    if not isinstance(pj, dict):
        return
    where = os.path.join(rel, "pyproject.toml")
    found.append({"surface": "PyPI package", "path": where})
    for k, sev in (("description", "medium"), ("readme", "medium"), ("keywords", "low"), ("classifiers", "low"), ("urls", "low")):
        if not pj.get(k):
            F.append(finding(sev, "pypi-missing-" + k, "[project] has no %s." % k, where))


def _lint_ext_manifest(p, rel, F, found):
    try:
        m = json.loads(_read(p))
    except ValueError:
        return
    if not isinstance(m, dict) or "manifest_version" not in m:
        return
    where = os.path.join(rel, "manifest.json")
    found.append({"surface": "Browser extension (Chrome Web Store / Edge / Firefox)", "path": where})
    name, desc = m.get("name", ""), m.get("description", "")
    if name.startswith("__MSG_"):
        F.append(finding("info", "ext-localized", "Name/description are localized via _locales; check those files.", where))
        return
    if len(name) > 75:
        F.append(finding("high", "ext-name-long", "Extension name is %d chars (Chrome limit 75)." % len(name), where))
    if not desc:
        F.append(finding("high", "ext-no-description", "No description (Chrome Web Store summary).", where))
    elif len(desc) > 132:
        F.append(finding("high", "ext-description-long", "Description is %d chars (Chrome limit 132)." % len(desc), where))
    if not m.get("icons"):
        F.append(finding("medium", "ext-no-icons", "No icons (128x128 needed for the store).", where))


def _yaml_top(text: str) -> dict:
    """Top-level `key: value` pairs and simple `- item` lists of a YAML file. Enough for manifests."""
    out: dict = {}
    key = None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w.-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).split(" #")[0].strip()
            if val.startswith("[") and val.endswith("]"):
                out[key] = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
            elif val in ("", "|", ">", "|-", ">-"):
                out[key] = [] if val == "" else ""
            else:
                out[key] = val.strip("'\"")
        elif key is not None and re.match(r"^\s*-\s+\S", line) and isinstance(out.get(key), list):
            out[key].append(line.split("-", 1)[1].strip().strip("'\""))
        elif key is not None and line[:1] in " \t" and isinstance(out.get(key), str):
            out[key] = (out[key] + " " + line.strip()).strip()  # folded/literal block text
        elif key is not None and line[:1] in " \t" and out.get(key) == []:
            out[key] = {"_nested": True}  # a mapping we don't read
    return out


def _lint_winget(p, rel, f, F, found):
    text = _read(p)
    if "PackageIdentifier:" not in text or "PackageLocale:" not in text:
        return  # only the locale manifest carries listing text
    y = _yaml_top(text)
    where = os.path.join(rel, f)
    found.append({"surface": "winget manifest", "path": where, "name": y.get("PackageIdentifier")})
    short = y.get("ShortDescription")
    if not short:
        F.append(finding("high", "winget-no-short-description", "No ShortDescription (required; shown in `winget search`/`show`).", where))
    elif len(short) > 256:
        F.append(finding("blocker", "winget-short-description-long", "ShortDescription is %d chars (limit 256)." % len(short), where))
    tags = y.get("Tags") if isinstance(y.get("Tags"), list) else []
    if not tags:
        F.append(finding("medium", "winget-no-tags", "No Tags; `winget search --tag` and plain search match on them.", where))
    elif len(tags) > 16:
        F.append(finding("blocker", "winget-too-many-tags", "%d Tags (limit 16)." % len(tags), where))
    long_tags = [t for t in tags if len(t) > 40]
    if long_tags:
        F.append(finding("blocker", "winget-tag-long", "Tags over 40 chars.", long_tags))
    for k in ("Moniker", "PackageUrl", "License", "Description"):
        if not y.get(k):
            F.append(finding("low", "winget-missing-" + k.lower(), "No %s." % k, where))


def _lint_homebrew(p, rel, f, F, found):
    text = _read(p)
    if not re.search(r"^\s*(?:class \w+ < Formula|cask\s+[\"'])", text, re.M):
        return
    where = os.path.join(rel, f)
    cask = bool(re.search(r"^\s*cask\s+[\"']", text, re.M))
    found.append({"surface": "Homebrew %s" % ("cask" if cask else "formula"), "path": where})
    m = re.search(r"^\s*desc\s+[\"'](.*)[\"']\s*$", text, re.M)
    name = os.path.splitext(f)[0]
    if not m:
        F.append(finding("high", "brew-no-desc", "No desc (shown in `brew search --desc` and `brew info`).", where))
    else:
        desc = m.group(1)
        if len(name) + 2 + len(desc) > 80:
            F.append(finding("medium", "brew-desc-long", "Name + desc is %d chars; `brew audit` wants 80 or fewer."
                             % (len(name) + 2 + len(desc)), where))
        if re.match(r"^(a|an|the)\s", desc, re.I):
            F.append(finding("low", "brew-desc-article", "desc should not start with an article (`brew audit`).", desc))
        if desc.endswith("."):
            F.append(finding("low", "brew-desc-period", "desc should not end with a full stop (`brew audit`).", desc))
        if name.lower() in re.findall(r"[\w-]+", desc.lower()):
            F.append(finding("low", "brew-desc-name", "desc should not repeat the %s name." % ("cask" if cask else "formula"), desc))
    hp = re.search(r"^\s*homepage\s+[\"'](.*)[\"']", text, re.M)
    if not hp:
        F.append(finding("medium", "brew-no-homepage", "No homepage.", where))
    elif hp.group(1).startswith("http://"):
        F.append(finding("low", "brew-homepage-http", "homepage should be https.", hp.group(1)))


def _lint_expo(p, rel, F, found):
    try:
        cfg = json.loads(_read(p))
    except ValueError:
        return
    expo = cfg.get("expo") if isinstance(cfg, dict) else None
    if not isinstance(expo, dict):
        return
    where = os.path.join(rel, "app.json")
    found.append({"surface": "Expo app config", "path": where, "name": expo.get("name")})
    name = expo.get("name") or ""
    if not name:
        F.append(finding("high", "expo-no-name", "No expo.name (the default store and home-screen name).", where))
    elif len(name) > 30:
        F.append(finding("medium", "expo-name-long", "expo.name is %d chars; App Store and Play titles allow 30." % len(name), where))
    for plat, key in (("ios", "bundleIdentifier"), ("android", "package")):
        if not (expo.get(plat) or {}).get(key):
            F.append(finding("medium", "expo-missing-%s-id" % plat, "No expo.%s.%s; needed for store builds and for "
                             "Universal Links / App Links." % (plat, key), where))
    if not expo.get("icon"):
        F.append(finding("medium", "expo-no-icon", "No expo.icon.", where))
    if not os.path.exists(os.path.join(os.path.dirname(p), "store.config.json")):
        F.append(finding("info", "expo-no-eas-metadata", "No store.config.json: store listing text is not in the repo. "
                         "EAS Metadata can keep it under version control.", where))


def _lint_pubspec(p, rel, F, found):
    text = _read(p)
    y = _yaml_top(text)
    where = os.path.join(rel, "pubspec.yaml")
    if y.get("publish_to") == "none":
        found.append({"surface": "Flutter app (not published to pub.dev)", "path": where, "name": y.get("name")})
        F.append(finding("info", "flutter-app", "Flutter app: store listing text lives in App Store Connect / Play "
                         "Console or fastlane metadata, not in pubspec.yaml.", where))
        return
    found.append({"surface": "pub.dev package", "path": where, "name": y.get("name")})
    desc = y.get("description") if isinstance(y.get("description"), str) else ""
    if not desc:
        F.append(finding("high", "pub-no-description", "No description (required to publish).", where))
    elif not 60 <= len(desc) <= 180:
        F.append(finding("medium", "pub-description-length", "description is %d chars; pub.dev scoring wants 60-180." % len(desc), where))
    if not (y.get("repository") or y.get("homepage")):
        F.append(finding("medium", "pub-no-repository", "No repository or homepage.", where))
    topics = y.get("topics") if isinstance(y.get("topics"), list) else []
    if len(topics) > 5:
        F.append(finding("high", "pub-too-many-topics", "%d topics; pub.dev allows at most 5." % len(topics), where))
    elif not topics:
        F.append(finding("low", "pub-no-topics", "No topics (pub.dev search facets).", where))
