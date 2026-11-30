---
name: seo-tickets
description: Turns SEO findings from any noble-seo skill or audit report into well-formed tickets — groups related findings, sets priority from severity, dedupes against open issues, applies labels, and drafts everything for review before creating anything in GitHub Issues (via the gh CLI), Linear, or Jira (via a connected MCP server or browser), or as a markdown file when no tracker is available. Use when the user says "create issues", "file tickets", "make GitHub issues from this audit", "send these to Linear/Jira", "turn findings into a backlog", or "hand this off to the dev team".
---

# seo-tickets

Findings that need a human — copy, design, product decisions, console-only changes, or fixes too
large for one change set — become tickets. Good SEO tickets are few, grouped by fix (not by
symptom), carry evidence, and say how to verify. Nothing is created without the user's OK.

Verification steps in tickets use the `nseo` helper. Run it with
`python "${CLAUDE_PLUGIN_ROOT}/skills/noble-seo/scripts/nseo.py" <command>`. If `CLAUDE_PLUGIN_ROOT`
is not set (skills copied by hand), find `nseo.py` with Glob under `~/.claude/skills/noble-seo/scripts/`
or the project's `.claude/skills/noble-seo/scripts/`. Use `python3` if `python` is not found.

## Ground rules

- **Draft → show → confirm → create.** Never create, edit, comment on, label, or close an issue
  without the user's explicit OK for that batch. Re-confirm if the batch changes.
- Never invent evidence. Each ticket quotes the finding's evidence (file:line, URL, header,
  command output) from the source report.
- Don't paste secrets, tokens, internal URLs the user didn't share, or personal data into tickets.
- Respect the tracker's existing conventions (labels, templates, components) over these defaults.

## Workflow

### 1. Collect findings

Input is one or more of: a findings table from another skill in this session, a report file
(`seo/*.md`, `nseo` JSON output with `--format md` or raw JSON), or findings the user pastes.
Normalize each to: **severity · code · where (file:line or URL) · problem · evidence · suggested fix · source skill**.
Drop items already fixed and verified in this session (say which).

### 2. Group

One ticket per **fix**, not per URL:
- Same root cause in a shared file (layout, template, config) → one ticket listing all affected routes.
- Same problem across many URLs with the same fix (e.g. 340 product pages missing descriptions) →
  one ticket with a count, a sample of 5–10 URLs, and where the full list lives (attach or link a file).
- Unrelated problems in the same file stay separate tickets.
- Large themes (e.g. "migrate SPA marketing pages to prerendering") → one parent/epic with child tickets if the tracker supports it.

### 3. Priority from severity

| Finding severity | Priority | Default label set |
|---|---|---|
| blocker | P0 / Urgent — fix before next deploy | `seo`, `seo:blocker` |
| high | P1 / High — this sprint | `seo`, `seo:high` |
| medium | P2 / Medium — backlog, next few sprints | `seo`, `seo:medium` |
| low | P3 / Low — nice to have | `seo`, `seo:low` |

A group takes the highest severity of its findings. Add an area label when useful
(`seo:indexing`, `seo:metadata`, `seo:schema`, `seo:performance`, `seo:aso`, `seo:deeplinks`).
Map to the tracker's own priority field (Linear priority, Jira priority) instead of labels when it has one.

### 4. Dedupe against open issues

- **GitHub:** `gh issue list --state open --label seo --limit 200 --json number,title,body,labels,url`,
  and a keyword search per draft: `gh issue list --state open --search "<key phrase> in:title,body" --json number,title,url`.
- **Linear / Jira:** use the connected MCP server's search (or JQL like
  `project = X AND statusCategory != Done AND text ~ "canonical"`) if available.
- Match on the same root cause (same file, same code, same URL pattern), not only on similar titles.
- For a match: propose a **comment** on the existing issue with the new evidence instead of a new
  ticket. Show matches to the user; they decide.
- Also check recently closed issues for the same problem — a regression is worth noting in the ticket.

### 5. Draft

Use this template for every ticket:

```markdown
Title: [SEO][<severity>] <imperative fix> — <where>
  e.g. [SEO][blocker] Remove staging noindex from root layout — app/layout.tsx

## Problem
<One or two sentences: what's wrong and the user/search impact.>

## Evidence
- `<file:line>` / `<URL>` — <what was observed>
- Command: `<nseo or curl command>` → <relevant output line>
- Affected: <N routes/URLs>; sample: <up to 10>

## Suggested fix
<Concrete change, framework-native. Code snippet if short.>

## How to verify
- [ ] <e.g. `nseo page https://example.com/x --ua googlebot` shows no `noindex`>
- [ ] <e.g. URL appears in /sitemap.xml with status 200>

## Context
Severity: <blocker|high|medium|low> · Source: <skill name> on <YYYY-MM-DD> · Related: <#issue or link>
```

Write all drafts to `seo/tickets-draft.md` (one `---`-separated block per ticket) and show a summary
table: **# · title · priority · labels · new or comment-on #N**.

### 6. Confirm and create

Ask the user to approve all, some (by number), or edit. Then, for the approved set only:

**GitHub** (if `gh --version` works and `gh auth status` is logged in):
- Create missing labels first, with OK: `gh label create "seo:blocker" --color B60205 --description "SEO blocker"`.
- `gh issue create --title "<title>" --body-file <tmpfile> --label seo --label seo:high`
  (use `--body-file` so markdown survives shell quoting; on Windows write the temp file with the Write tool).
- Comments on duplicates: `gh issue comment <number> --body-file <tmpfile>`.
- Add `--assignee`, `--milestone`, or `--project` only if the user asks.

**Linear / Jira / other trackers:** use a connected MCP server or browser tool the user already has.
Map fields (title, description, priority, labels/components, project/team). If none is connected,
leave `seo/tickets-draft.md` as the deliverable and offer a CSV for bulk import (columns: title,
description, priority, labels) — say that the tracker's importer column names should be checked.

**No tracker:** `seo/tickets-draft.md` is the output; the user copies tickets in.

Record created ticket URLs back into `seo/tickets-draft.md` next to each draft. Report any creation
that failed with the error output.

## Output

1. Summary table: # · title · priority · labels · status (created URL / commented on #N / draft only / skipped by user).
2. Duplicates found and how they were handled.
3. Path to `seo/tickets-draft.md` (and CSV if made).
4. Findings not ticketed and why (already fixed, out of scope, user declined).
