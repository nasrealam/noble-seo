"""Repository lint: manifests, skill frontmatter, links, and nseo command references.

Run: python scripts/check_skills.py   (exit code 1 on any error)
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PLUGIN = os.path.join(ROOT, "plugins", "noble-seo")
sys.path.insert(0, os.path.join(PLUGIN, "skills", "noble-seo", "scripts"))

errors, warnings = [], []


def frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, text


def main():
    import nseo
    commands = set(nseo.build_parser()._subparsers._group_actions[0].choices)

    mk = json.load(open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8"))
    pj = json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8"))
    entry = mk["plugins"][0]
    if entry["name"] != pj["name"]:
        errors.append("marketplace entry name %r != plugin.json name %r" % (entry["name"], pj["name"]))
    if not os.path.isdir(os.path.join(ROOT, entry["source"])):
        errors.append("marketplace source path missing: %s" % entry["source"])

    skills_dir = os.path.join(PLUGIN, "skills")
    names = sorted(os.listdir(skills_dir))
    for name in names:
        path = os.path.join(skills_dir, name, "SKILL.md")
        if not os.path.isfile(path):
            errors.append("%s: missing SKILL.md" % name)
            continue
        fm, text = frontmatter(path)
        if fm is None:
            errors.append("%s: no YAML frontmatter" % name)
            continue
        if fm.get("name") != name:
            errors.append("%s: frontmatter name %r must equal folder name" % (name, fm.get("name")))
        desc = fm.get("description", "")
        if not desc:
            errors.append("%s: empty description" % name)
        elif len(desc) > 1024:
            errors.append("%s: description is %d chars (max 1024)" % (name, len(desc)))
        lines = text.count("\n")
        if lines > 500:
            warnings.append("%s: SKILL.md is %d lines; consider moving detail to references/" % (name, lines))
        for link in re.findall(r"\]\(((?:references|\.\./)[^)#\s]+)", text):
            if not os.path.exists(os.path.normpath(os.path.join(skills_dir, name, link))):
                errors.append("%s: broken link %s" % (name, link))
        for ref in re.findall(r"`(?:\.\./[\w-]+/)?references/[\w./-]+\.md`", text):
            p = ref.strip("`")
            here = os.path.exists(os.path.normpath(os.path.join(skills_dir, name, p)))
            elsewhere = any(os.path.exists(os.path.join(skills_dir, n, p)) for n in names)
            if not here and not elsewhere:
                errors.append("%s: referenced file not found: %s" % (name, p))
        for sk in set(re.findall(r"`(seo-[a-z-]+)`", text)):
            if sk not in names and not sk.startswith("seo-route") and not sk.startswith("seo-build"):
                warnings.append("%s: mentions unknown skill `%s`" % (name, sk))
        all_md = [text]
        refdir = os.path.join(skills_dir, name, "references")
        if os.path.isdir(refdir):
            for f in os.listdir(refdir):
                all_md.append(open(os.path.join(refdir, f), encoding="utf-8").read())
        for md in all_md:
            for cmd in re.findall(r"\bnseo(?:\.py\"?)?\s+([a-z][a-z-]+)", md):
                if cmd not in commands and cmd not in ("is", "and", "or", "the", "command", "commands", "helper", "needs", "on", "only", "to", "with", "run", "first", "output", "outputs", "itself", "can", "cli", "for"):
                    errors.append("%s: unknown nseo command %r" % (name, cmd))

    agents_dir = os.path.join(PLUGIN, "agents")
    if os.path.isdir(agents_dir):
        for f in sorted(os.listdir(agents_dir)):
            fm, _ = frontmatter(os.path.join(agents_dir, f))
            if not fm or not fm.get("name") or not fm.get("description"):
                errors.append("agents/%s: needs name and description frontmatter" % f)
            elif fm["name"] != f[:-3]:
                errors.append("agents/%s: name %r should match file name" % (f, fm["name"]))

    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print("%d skills, %d errors, %d warnings" % (len(names), len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
