"""
Placeholder CSVs for the Power BI dashboard (owner: Mark K).

Bakhita's real files (data/forecast_basic.csv, data/forecast_intermediate.csv,
data/actual_last_year.csv) are not ready yet, so this writes stand-ins with the
SAME columns as the work plan into powerbi/placeholder_data/. When the real files
land, change the DataFolder parameter in Power BI to the data/ folder (see
powerbi/README.md); nothing else changes.

Standard library only, so it runs without the lab environment:
    python powerbi/make_placeholder_data.py
"""
import csv
import math
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "placeholder_data"
H = 63  # forecast horizon in trading days


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def business_days(start, n):
    # shortcut: weekends only, no NYSE holidays; Bakhita's file decides the real dates
    d, out = start, []
    while len(out) < n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            out.append(d)
    return out


def quantile(values, q):
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


prices = read_csv(ROOT / "data" / "target_JPM.csv")
close = [float(r["Close"]) for r in prices]
last_close, last_date = close[-1], date.fromisoformat(prices[-1]["Date"])
log_ret = [math.log(b / a) for a, b in zip(close, close[1:])]
dates = business_days(last_date, H)

# actual_last_year.csv: real JPM closes, last 252 trading days
write_csv(OUT / "actual_last_year.csv",
          [{"date": r["Date"], "close": round(float(r["Close"]), 4)} for r in prices[-252:]])

# Range = last close x exp(10th / 90th percentile of past h-day log returns), as in the plan
lower, upper = [], []
for h in range(1, H + 1):
    sums = [sum(log_ret[i:i + h]) for i in range(len(log_ret) - h + 1)]
    lower.append(last_close * math.exp(quantile(sums, 0.10)))
    upper.append(last_close * math.exp(quantile(sums, 0.90)))

# Each model's central path: average predicted daily log return over its last year
mu = {}
for stem in ("armax", "ridge", "gbm"):
    preds = [float(r["y_pred"]) for r in read_csv(ROOT / "results" / f"{stem}.csv")][-252:]
    mu[stem] = sum(preds) / len(preds)

basic, inter = [], []
for i, d in enumerate(dates):
    h = i + 1
    row = {"date": d.isoformat()}
    basic.append({**row, "forecast": round(last_close * math.exp(mu["ridge"] * h), 4),
                  "lower": round(lower[i], 4), "upper": round(upper[i], 4)})
    inter.append({**row, "naive": round(last_close, 4),
                  **{s: round(last_close * math.exp(mu[s] * h), 4) for s in mu},
                  "lower": round(lower[i], 4), "upper": round(upper[i], 4)})
write_csv(OUT / "forecast_basic.csv", basic)
write_csv(OUT / "forecast_intermediate.csv", inter)

# metrics.csv: Justin's real naive + drift rows, plus stand-in rows for the three models
# (no DM test here: that needs his group_utils, so DM is left blank and flagged)
metrics = read_csv(ROOT / "data" / "metrics.csv")
close_by_date = {r["Date"]: float(r["Close"]) for r in prices}
for stem, name in (("armax", "ARMAX"), ("ridge", "Ridge regression"), ("gbm", "Gradient boosting")):
    res = [r for r in read_csv(ROOT / "results" / f"{stem}.csv") if r["date"] in close_by_date]
    yt = [float(r["y_true"]) for r in res]
    yp = [float(r["y_pred"]) for r in res]
    c = [close_by_date[r["date"]] for r in res]
    e = [a - b for a, b in zip(yt, yp)]
    pe = [ci * (math.exp(a) - math.exp(b)) for ci, a, b in zip(c, yt, yp)]
    metrics.append({
        "Model": name,
        "RMSE (return)": round(math.sqrt(sum(x * x for x in e) / len(e)), 6),
        "MAE (return)": round(sum(abs(x) for x in e) / len(e), 6),
        "R2 out-of-sample": round(1 - sum(x * x for x in e) / sum(x * x for x in yt), 6),
        "Directional accuracy": round(sum((a > 0) == (b > 0) for a, b in zip(yt, yp)) / len(yt), 6),
        "RMSE (price)": round(math.sqrt(sum(x * x for x in pe) / len(pe)), 6),
        "MAE (price)": round(sum(abs(x) for x in pe) / len(pe), 6),
        "DM statistic": "", "DM p-value": "",
        "Verdict vs naive": "PLACEHOLDER (waiting for Justin's table)",
        "Test days": len(res), "Test from": res[0]["date"], "Test to": res[-1]["date"],
    })
write_csv(OUT / "metrics.csv", metrics)

assert all(lo < hi for lo, hi in zip(lower, upper)) and upper[-1] - lower[-1] > upper[0] - lower[0], \
    "the range should be valid and widen with the horizon"
print(f"Wrote 4 placeholder CSVs to {OUT} (last close {last_close:.2f} on {last_date})")
