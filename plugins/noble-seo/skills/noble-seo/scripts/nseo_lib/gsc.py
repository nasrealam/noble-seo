"""`gsc` command: analyse a Google Search Console performance export (CSV). Offline; no API.

Works with the UI export (Queries.csv, Pages.csv, Dates.csv) and with API / BigQuery / Looker
exports that carry several dimensions. What it can report depends on the columns present."""
from __future__ import annotations

import csv
import datetime as dt

from .core import finding, sort_findings, count_findings

ALIASES = {
    "query": ("query", "queries", "top queries", "search query", "keyword"),
    "page": ("page", "pages", "top pages", "landing page", "url", "address"),
    "date": ("date", "day"),
    "clicks": ("clicks", "url clicks"),
    "impressions": ("impressions",),
    "ctr": ("ctr", "url ctr", "site ctr"),
    "position": ("position", "average position", "avg. position", "avg position"),
}
# Rough organic CTR by position, used only to flag results far below typical. Not a Google number:
# real CTR depends on the query, SERP features and brand, so treat hits as leads to inspect.
TYPICAL_CTR = {1: 0.25, 2: 0.13, 3: 0.09, 4: 0.06, 5: 0.045}


def _num(v) -> float:
    s = str(v or "").replace(",", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def read_export(path: str) -> tuple:
    """Return (rows, columns): rows are dicts with canonical keys; numbers are floats."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        names = {}
        for raw in rd.fieldnames or []:
            key = (raw or "").strip().lower()
            for canon, alts in ALIASES.items():
                if key in alts:
                    names[raw] = canon
        rows = []
        for raw in rd:
            row = {names[k]: (v or "").strip() for k, v in raw.items() if k in names}
            for k in ("clicks", "impressions", "position"):
                if k in row:
                    row[k] = _num(row[k])
            if "date" in row:
                try:
                    row["date"] = dt.date.fromisoformat(row["date"][:10])
                except ValueError:
                    continue
            rows.append(row)
    return rows, set(names.values())


def aggregate(rows: list, key: str) -> dict:
    """Sum clicks/impressions per key; position is weighted by impressions."""
    out: dict = {}
    for r in rows:
        k = r.get(key)
        if not k:
            continue
        a = out.setdefault(k, {"clicks": 0.0, "impressions": 0.0, "_pos": 0.0})
        a["clicks"] += r.get("clicks", 0.0)
        a["impressions"] += r.get("impressions", 0.0)
        a["_pos"] += r.get("position", 0.0) * r.get("impressions", 0.0)
    for a in out.values():
        imp = a["impressions"]
        a["position"] = round(a.pop("_pos") / imp, 1) if imp else None
        a["ctr_pct"] = round(100.0 * a["clicks"] / imp, 2) if imp else 0.0
    return out


def _row(key_name: str, key, a: dict) -> dict:
    return {key_name: key, "clicks": int(a["clicks"]), "impressions": int(a["impressions"]),
            "ctr_pct": a["ctr_pct"], "position": a["position"]}


def _losers(before: dict, after: dict, key_name: str, min_clicks: float, top: int) -> list:
    out = []
    for k, b in before.items():
        a = after.get(k, {"clicks": 0.0, "impressions": 0.0, "position": None})
        if b["clicks"] < min_clicks:
            continue
        change = (a["clicks"] - b["clicks"]) / b["clicks"]
        if change <= -0.3:
            out.append({key_name: k, "clicks_before": int(b["clicks"]), "clicks_after": int(a["clicks"]),
                        "change_pct": round(change * 100, 1), "position_before": b["position"],
                        "position_after": a["position"]})
    out.sort(key=lambda r: r["clicks_after"] - r["clicks_before"])
    return out[:top]


def cmd_gsc(args) -> dict:
    rows, cols = read_export(args.csv)
    if not rows or not {"clicks", "impressions"} <= cols:
        return {"command": "gsc", "error": "CSV needs clicks and impressions columns plus at least one of "
                                           "query, page or date (a Search Console performance export)."}
    top = int(args.top or 25)
    min_imp = float(args.min_impressions)
    brand = [b.lower() for b in (args.brand or [])]
    F, skipped = [], []
    out = {"command": "gsc", "file": args.csv, "rows": len(rows), "columns": sorted(cols),
           "totals": {"clicks": int(sum(r["clicks"] for r in rows)),
                      "impressions": int(sum(r["impressions"] for r in rows))}}
    if len(rows) in (1000, 999):
        F.append(finding("info", "export-capped", "Exactly %d rows: the Search Console UI export stops at 1,000 rows, so "
                         "long-tail queries/pages are missing. Use the API or the BigQuery bulk export for a full "
                         "picture." % len(rows)))

    if "query" in cols:
        q = aggregate(rows, "query")
        is_brand = lambda k: any(b in k.lower() for b in brand)  # noqa: E731
        if brand:
            b_clicks = sum(a["clicks"] for k, a in q.items() if is_brand(k))
            out["brand_share_pct"] = round(100.0 * b_clicks / (sum(a["clicks"] for a in q.values()) or 1), 1)
        if "position" in cols:
            near = [(k, a) for k, a in q.items() if a["position"] and 5 <= a["position"] <= 20
                    and a["impressions"] >= min_imp and not is_brand(k)]
            near.sort(key=lambda x: -x[1]["impressions"])
            out["striking_distance"] = [_row("query", k, a) for k, a in near[:top]]
            low = []
            for k, a in q.items():
                pos = a["position"]
                if not pos or pos >= 5.5 or a["impressions"] < min_imp or is_brand(k):
                    continue
                typical = TYPICAL_CTR[max(1, min(5, int(round(pos))))] * 100
                if a["ctr_pct"] < typical * 0.5:
                    row = _row("query", k, a)
                    row["typical_ctr_pct"] = round(typical, 1)
                    low.append(row)
            low.sort(key=lambda r: -r["impressions"])
            out["low_ctr"] = low[:top]
            if low:
                F.append(finding("medium", "low-ctr-queries", "%d queries rank in the top 5 but get under half the typical "
                                 "CTR. Check the title/description and what else is on the results page (ads, AI "
                                 "Overview, featured snippet)." % len(low), [r["query"] for r in low[:10]]))
        else:
            skipped.append("striking_distance, low_ctr: no position column")
        if "page" in cols:
            per: dict = {}
            for r in rows:
                if r.get("query") and r.get("page"):
                    a = per.setdefault(r["query"], {}).setdefault(r["page"], {"clicks": 0.0, "impressions": 0.0, "_pos": 0.0})
                    a["clicks"] += r["clicks"]
                    a["impressions"] += r["impressions"]
                    a["_pos"] += r.get("position", 0.0) * r["impressions"]
            cann = []
            for query, pages in per.items():
                imp = sum(a["impressions"] for a in pages.values())
                if imp < min_imp or len(pages) < 2:
                    continue
                strong = [(p, a) for p, a in pages.items() if a["impressions"] >= 0.2 * imp]
                if len(strong) >= 2:
                    strong.sort(key=lambda x: -x[1]["impressions"])
                    cann.append({"query": query, "impressions": int(imp),
                                 "pages": [{"page": p, "clicks": int(a["clicks"]), "impressions": int(a["impressions"]),
                                            "position": round(a["_pos"] / a["impressions"], 1) if a["impressions"] else None}
                                           for p, a in strong[:4]]})
            cann.sort(key=lambda r: -r["impressions"])
            out["cannibalization"] = cann[:top]
            if cann:
                F.append(finding("medium", "cannibalization", "%d queries split impressions between two or more pages "
                                 "(each with 20%%+). Confirm the pages serve the same intent before merging: different "
                                 "intents ranking for one query is normal." % len(cann), [r["query"] for r in cann[:10]]))
        else:
            skipped.append("cannibalization: needs query and page in the same export (API, BigQuery or Looker Studio; "
                           "the UI export has one dimension per file)")
    else:
        skipped.append("striking_distance, low_ctr, cannibalization: no query column")

    # ---- decline: --compare PREVIOUS.csv, or the two halves of a dated export
    key = "page" if "page" in cols else "query" if "query" in cols else None
    before = after = None
    if args.compare:
        prev, pcols = read_export(args.compare)
        if key and key in pcols:
            before, after = aggregate(prev, key), aggregate(rows, key)
            out["compared_with"] = args.compare
        else:
            skipped.append("decline: --compare file has no %s column" % (key or "query/page"))
    elif "date" in cols and key:
        days = sorted({r["date"] for r in rows})
        if len(days) >= 14:
            mid = days[len(days) // 2]
            before = aggregate([r for r in rows if r["date"] < mid], key)
            after = aggregate([r for r in rows if r["date"] >= mid], key)
            out["periods"] = {"before": [days[0].isoformat(), (mid - dt.timedelta(days=1)).isoformat()],
                              "after": [mid.isoformat(), days[-1].isoformat()]}
        else:
            skipped.append("decline: fewer than 14 days of data")
    else:
        skipped.append("decline: pass --compare PREVIOUS.csv (same export, earlier period) or include a date column")
    if before is not None:
        losers = _losers(before, after, key, float(args.min_clicks), top)
        out["declining"] = losers
        if losers:
            F.append(finding("high" if len(losers) >= 10 else "medium", "declining-" + key + "s",
                             "%d %ss lost 30%%+ of their clicks between the two periods. Rule out seasonality and "
                             "tracking gaps before treating it as decay." % (len(losers), key),
                             [r[key] for r in losers[:10]]))
    if "date" in cols:
        daily = aggregate([dict(r, date=r["date"].isoformat()) for r in rows], "date")
        out["daily"] = [_row("date", d, daily[d]) for d in sorted(daily)][-90:]
    for k in ("query", "page"):
        if k in cols:
            agg = aggregate(rows, k)
            best = sorted(agg.items(), key=lambda x: -x[1]["clicks"])[:top]
            out["top_" + ("queries" if k == "query" else "pages")] = [_row(k, name, a) for name, a in best]
    out["skipped"] = skipped
    out["note"] = ("Search Console data is sampled and anonymised queries are left out, so totals by query are lower "
                   "than totals by page. Position is an impression-weighted average.")
    out["findings"] = sort_findings(F)
    out["summary"] = count_findings(F)
    return out
