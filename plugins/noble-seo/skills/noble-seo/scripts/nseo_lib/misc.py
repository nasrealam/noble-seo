"""`indexnow` and `abtest` commands."""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import random
import secrets
import urllib.parse

from .core import fetch, finding, sort_findings, count_findings

INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"


def cmd_indexnow(args) -> dict:
    if args.keygen:
        key = secrets.token_hex(16)
        return {"command": "indexnow", "key": key,
                "next": "Serve a UTF-8 text file containing exactly the key at https://<host>/%s.txt, "
                        "then run: nseo indexnow --host <host> --key %s <urls...>" % (key, key)}
    if not args.host or not args.key or not args.urls:
        return {"command": "indexnow", "error": "--host, --key and at least one URL are required (or --keygen)."}
    host = args.host.replace("https://", "").replace("http://", "").strip("/")
    F = []
    urls = list(dict.fromkeys(args.urls))
    wrong = [u for u in urls if urllib.parse.urlsplit(u).netloc != host]
    if wrong:
        F.append(finding("high", "indexnow-host-mismatch", "All URLs must be on %s." % host, wrong[:10]))
    if len(urls) > 10000:
        F.append(finding("high", "indexnow-too-many", "Max 10,000 URLs per request; split the batch."))
    key_location = args.key_location or "https://%s/%s.txt" % (host, args.key)
    kr = fetch(key_location)
    key_ok = kr.ok and kr.text().strip() == args.key
    if not key_ok:
        F.append(finding("blocker", "indexnow-key-file", "Key file not found or content doesn't match the key.",
                         {"url": key_location, "status": kr.status or kr.error}))
    payload = {"host": host, "key": args.key, "urlList": urls[:10000]}
    if args.key_location:
        payload["keyLocation"] = args.key_location
    out = {"command": "indexnow", "endpoint": INDEXNOW_ENDPOINT, "payload": payload, "sent": False}
    if args.send:
        if any(f["severity"] in ("blocker", "high") for f in F):
            out["error"] = "Not sent: fix the blocker/high findings first."
        else:
            r = fetch(INDEXNOW_ENDPOINT, method="POST", data=json.dumps(payload).encode("utf-8"),
                      extra_headers={"Content-Type": "application/json; charset=utf-8"}, follow=False)
            meaning = {200: "OK, URLs submitted", 202: "Accepted; key validation pending",
                       400: "Bad request", 403: "Key not valid (file missing or wrong)",
                       422: "URLs don't belong to host or key/URL mismatch", 429: "Too many requests"}
            out.update({"sent": True, "status": r.status or r.error, "meaning": meaning.get(r.status, "")})
    else:
        out["note"] = "Dry run. Add --send to submit (shares these URLs with IndexNow engines: Bing, Yandex, Seznam, Naver, Yep...)."
    out["findings"] = sort_findings(F)
    out["summary"] = count_findings(F)
    return out


# --------------------------------------------------------------------------- abtest


def _parse_date(s: str) -> dt.date:
    return dt.date.fromisoformat(s.strip()[:10])


def _pearson(x: list, y: list):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    if not sx or not sy:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def _effect(pre_t, post_t, pre_c, post_c):
    mt0, mt1 = sum(pre_t) / len(pre_t), sum(post_t) / len(post_t)
    mc0, mc1 = sum(pre_c) / len(pre_c), sum(post_c) / len(post_c)
    if not mt0 or not mc0 or not mc1:
        return None
    # Ratio-of-ratios: how much test moved relative to control.
    return (mt1 / mt0) / (mc1 / mc0) - 1.0


def cmd_abtest(args) -> dict:
    change = _parse_date(args.change_date)
    metric = args.metric or "clicks"
    daily: dict = {}
    seen: dict = {}  # date -> groups that had at least one row
    with open(args.csv, newline="", encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        need = {"date", "group", metric}
        if not need.issubset({c.strip().lower() for c in rd.fieldnames or []}):
            return {"command": "abtest", "error": "CSV needs columns: date, page, group (test|control), %s" % metric}
        for row in rd:
            row = {(k or "").strip().lower(): v for k, v in row.items()}
            g = (row.get("group") or "").strip().lower()
            if g not in ("test", "control"):
                continue
            d = _parse_date(row.get("date") or "")
            try:
                v = float(row.get(metric) or 0)
            except ValueError:
                continue
            daily.setdefault(d, {"test": 0.0, "control": 0.0})[g] += v
            seen.setdefault(d, set()).add(g)
    days = sorted(daily)
    pre = [d for d in days if d < change]
    post = [d for d in days if d >= change]
    F = []
    if len(pre) < 7 or len(post) < 7:
        return {"command": "abtest", "error": "Need at least 7 days before and after the change date (have %d/%d)." % (len(pre), len(post))}
    for g in ("test", "control"):
        gaps = [d.isoformat() for d in days if g not in seen[d]]
        if len(gaps) == len(days):
            return {"command": "abtest", "error": "No rows for the %s group; label rows test or control in the group column." % g}
        if gaps:
            F.append(finding("medium", "days-missing-group",
                             "%d days have no rows for the %s group and were counted as zero. Search Console "
                             "omits zero-click rows, so this can be real - but check the export isn't truncated." % (len(gaps), g),
                             gaps[:10]))
    if len(pre) < 28:
        F.append(finding("medium", "short-pre-period", "Only %d pre-period days; 4-8 weeks gives a more reliable baseline." % len(pre)))
    if len(post) < 14:
        F.append(finding("medium", "short-post-period", "Only %d post-period days; wait at least 2-4 weeks (re-crawl takes time)." % len(post)))
    pre_t = [daily[d]["test"] for d in pre]
    pre_c = [daily[d]["control"] for d in pre]
    post_t = [daily[d]["test"] for d in post]
    post_c = [daily[d]["control"] for d in post]
    est = _effect(pre_t, post_t, pre_c, post_c)
    if est is None:
        return {"command": "abtest", "error": "A group has zero %s in a period; can't estimate." % metric}
    corr = _pearson(pre_t, pre_c)
    if corr is not None and corr < 0.5:
        F.append(finding("high", "groups-not-correlated", "Test and control moved together poorly before the change "
                         "(r=%.2f); control is a weak counterfactual — pick more similar pages." % corr))
    rng = random.Random(42)
    sims = []
    n_iter = int(args.iterations or 2000)
    for _ in range(n_iter):
        bp = [rng.randrange(len(pre)) for _ in pre]
        bq = [rng.randrange(len(post)) for _ in post]
        e = _effect([pre_t[i] for i in bp], [post_t[i] for i in bq], [pre_c[i] for i in bp], [post_c[i] for i in bq])
        if e is not None:
            sims.append(e)
    sims.sort()
    if not sims:
        return {"command": "abtest", "error": "Bootstrap produced no valid samples (too many zero-%s days)." % metric}
    lo = sims[int(0.025 * len(sims))]
    hi = sims[min(len(sims) - 1, int(0.975 * len(sims)))]
    significant = lo > 0 or hi < 0
    verdict = ("positive" if lo > 0 else "negative" if hi < 0 else "inconclusive")
    return {"command": "abtest", "metric": metric, "change_date": change.isoformat(),
            "pre_days": len(pre), "post_days": len(post),
            "test_daily_mean": {"pre": round(sum(pre_t) / len(pre_t), 2), "post": round(sum(post_t) / len(post_t), 2)},
            "control_daily_mean": {"pre": round(sum(pre_c) / len(pre_c), 2), "post": round(sum(post_c) / len(post_c), 2)},
            "estimated_effect_pct": round(est * 100, 2),
            "ci95_pct": [round(lo * 100, 2), round(hi * 100, 2)],
            "pre_period_correlation": round(corr, 3) if corr is not None else None,
            "verdict": verdict, "significant": significant,
            "method": "Ratio-of-ratios difference-in-differences on daily totals; day-level bootstrap (seed 42). "
                      "Days are autocorrelated, so treat the interval as optimistic.",
            "findings": sort_findings(F), "summary": count_findings(F)}
