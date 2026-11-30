# Contributing

Thanks for helping. The bar for this repo is **accurate, checkable, current**.

## Adding or changing a skill

- One folder per skill in `plugins/noble-seo/skills/<name>/` with a `SKILL.md`.
- Frontmatter: `name` equals the folder name; `description` says what it does and when to use it
  (max 1024 characters, and don't overlap other skills' triggers).
- Keep `SKILL.md` under ~250 lines; put long tables in `references/`.
- Every check must be verifiable: say what evidence to collect (file:line, URL, header, command output).
- Facts that change (limits, policies, rich-result support) need a link to the official doc or a
  "confirm in <doc>" note. No invented numbers.
- Outward actions (commits, pushes, issues, search-engine submissions, store uploads) always need
  the user's explicit OK.

## Changing `nseo`

- Standard library only, Python 3.10+, works on Windows/macOS/Linux.
- Add a test in `tests/test_nseo.py` for every new check.
- Run `python -m unittest discover -s tests -v` and `python scripts/check_skills.py` before opening a PR.

## Reporting outdated advice

Open an issue with the skill name, the statement, and a link to the current official source.
