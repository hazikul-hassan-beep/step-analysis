"""Do 'dorm + public transport' months and 'home + car' months differ in HOW I move, not just how much?

Regimes from my own account: Jun-Sep = home with car, Oct-May = uni dorm, walking + public transport.
"""
import json
import pandas as pd
from scipy import stats

d = pd.read_csv("data/processed/daily.csv", index_col=0, parse_dates=True).loc["2024-02-07":]
d = d.dropna(subset=["steps"]); d = d[d.steps >= 500]
d["home"] = d.index.month.isin([6, 7, 8, 9])
R = {}
for col in ["flights", "walk_speed", "step_len", "double_support", "steps"]:
    x = d.loc[~d.home, col].dropna(); y = d.loc[d.home, col].dropna()
    _, p = stats.mannwhitneyu(x, y)
    R[col] = {"uni_median": round(float(x.median()), 3), "home_median": round(float(y.median()), 3),
              "ratio": round(float(x.median() / y.median()), 3), "p": float(p), "n_uni": int(len(x)), "n_home": int(len(y))}
# flights per 1,000 steps (stairs / hills / station stairs, independent of volume)
d["fl_per_1k"] = d.flights / d.steps * 1000
x = d.loc[~d.home, "fl_per_1k"].dropna(); y = d.loc[d.home, "fl_per_1k"].dropna()
_, p = stats.mannwhitneyu(x, y)
R["flights_per_1000_steps"] = {"uni_median": round(float(x.median()), 2), "home_median": round(float(y.median()), 2),
                               "ratio": round(float(x.median() / y.median()), 2), "p": float(p)}
json.dump(R, open("data/processed/mobility_signature.json", "w"), indent=2)
print(json.dumps(R, indent=2))
