# seo-experiments — data prep and scripts

## Search Console API request (free, OAuth)

`POST https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/searchAnalytics/query`
(`siteUrl` URL-encoded, e.g. `sc-domain%3Aexample.com` or `https%3A%2F%2Fexample.com%2F`)

```json
{
  "startDate": "2026-06-01",
  "endDate": "2026-11-26",
  "dimensions": ["date", "page"],
  "type": "web",
  "dimensionFilterGroups": [{
    "filters": [{ "dimension": "page", "operator": "includingRegex", "expression": "^https://example\\.com/p/" }]
  }],
  "rowLimit": 25000,
  "startRow": 0
}
```

Page through with `startRow` until fewer rows than `rowLimit` come back. Confirm current row and
quota limits in the Search Console API reference ("Search Analytics: query"). Use the user's own
OAuth credentials; never ask them to paste tokens into chat — have them run the script locally.

## Assignment script (stdlib, reproducible)

```python
# assign.py — usage: python assign.py pre_period.csv 42 > assignment.csv
# pre_period.csv columns: date,page,clicks   (pre-period only)
import csv, random, sys
from collections import defaultdict

path, seed = sys.argv[1], int(sys.argv[2])
totals, days = defaultdict(float), set()
with open(path, newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        totals[r["page"]] += float(r["clicks"] or 0)
        days.add(r["date"])
n_days = max(len(days), 1)
pages = sorted(totals, key=lambda p: totals[p] / n_days, reverse=True)
rng = random.Random(seed)
w = csv.writer(sys.stdout)
w.writerow(["page", "group", "pre_mean_clicks"])
for i in range(0, len(pages), 2):
    pair = pages[i:i + 2]
    rng.shuffle(pair)
    for page, group in zip(pair, ["test", "control"]):
        w.writerow([page, group, round(totals[page] / n_days, 3)])
```

An odd page out lands in `test`; drop it if group sizes must match exactly. To stratify by
section, run the script once per section and concatenate the outputs.

Pages with no rows in the export had zero clicks — Search Console omits them. Add them from the
sitemap/route list with 0 if they belong in the experiment.

## Converter: GSC rows + assignment → `nseo abtest` CSV (zero-filled)

```python
# to_abtest.py — usage: python to_abtest.py gsc_rows.csv assignment.csv START END > data.csv
# gsc_rows.csv columns: date,page,clicks   assignment.csv columns: page,group,...
import csv, sys
from datetime import date, timedelta
from urllib.parse import urlsplit, urlunsplit

def norm(u):
    s = urlsplit(u.strip())
    return urlunsplit((s.scheme, s.netloc.lower(), s.path.rstrip("/") or "/", "", ""))

groups = {}
with open(sys.argv[2], newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        groups[norm(r["page"])] = r["group"]

sums = {}
with open(sys.argv[1], newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        p = norm(r["page"])
        if p in groups:
            k = (r["date"], p)
            sums[k] = sums.get(k, 0) + float(r["clicks"] or 0)

start, end = date.fromisoformat(sys.argv[3]), date.fromisoformat(sys.argv[4])
w = csv.writer(sys.stdout)
w.writerow(["date", "page", "group", "clicks"])
d = start
while d <= end:
    ds = d.isoformat()
    for p, g in sorted(groups.items()):
        w.writerow([ds, p, g, int(sums.get((ds, p), 0))])
    d += timedelta(days=1)
```

Zero-filling matters: Search Console omits zero-click days, and dropping them biases daily means
upward for low-traffic pages.

## Reading `nseo abtest` output

- **Estimate** (`estimated_effect_pct`) — ratio-of-ratios difference-in-differences on daily
  group totals: (test post mean ÷ test pre mean) ÷ (control post mean ÷ control pre mean) − 1, as a
  percentage. `test_daily_mean` / `control_daily_mean` give the raw pre/post means in the unit of
  the metric column; show both.
- **95% CI** (`ci95_pct`) — bootstrap over days (seed 42). Days are autocorrelated, so treat the
  interval as optimistic. Wider than the effect you care about → inconclusive. `verdict` is
  `positive` / `negative` / `inconclusive` from whether the CI excludes 0.
- **`pre_period_correlation`** — below 0.5 adds a `groups-not-correlated` finding: control is a
  weak counterfactual.
- **Placebo run** — same CSV restricted to the pre-period, `--change-date` set mid-pre-period.
  A CI that excludes 0 means the groups were already diverging and the real test would be biased.

## Not valid SEO tests

- Serving variant A/B per request or by cookie: Googlebot sees an arbitrary mix. If the user also
  runs a CRO tool, follow Google's "Minimize A/B testing impact in Google Search" guidance
  (`rel=canonical` to the original on variant URLs, 302 for test redirects, no cloaking, end the
  test promptly).
- Before/after on a single page: too noisy; report as anecdotal.
- Year-over-year only: context for seasonality, not a control group.
