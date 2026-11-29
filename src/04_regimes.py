"""Test the 'home with car' vs 'uni, no car' explanation.

Regime labels come from my own account of where I lived (not from the data):
  home with car : June - September
  uni, no car   : October - May
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

plt.rcParams.update({"figure.dpi": 140, "axes.spines.top": False, "axes.spines.right": False,
                     "font.size": 10, "axes.titleweight": "bold"})
C1, C2, C3 = "#2b6cb0", "#dd6b20", "#718096"

d = pd.read_csv("data/processed/daily.csv", index_col=0, parse_dates=True).loc["2024-02-07":]
d = d.dropna(subset=["steps"]); d = d[d.steps >= 500]
d["home"] = d.index.month.isin([6, 7, 8, 9])
d["year"] = d.index.year
R = {}

# 1. overall regime effect
a, b = d[~d.home].steps, d[d.home].steps
U, p = stats.mannwhitneyu(a, b)
R["uni_median"], R["home_median"] = float(a.median()), float(b.median())
R["ratio_uni_over_home"] = float(a.median() / b.median())
R["n_uni_days"], R["n_home_days"] = int(len(a)), int(len(b))
R["mannwhitney_p"] = float(p)
# effect size: probability a random uni day beats a random home day
R["prob_uni_day_higher"] = float(U / (len(a) * len(b)))

# bootstrap CI on ratio of medians
rng = np.random.default_rng(0)
bs = [np.median(rng.choice(a.values, len(a))) / np.median(rng.choice(b.values, len(b))) for _ in range(3000)]
R["ratio_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

# 2. regime x year table: is the decline inside each regime?
tab = d.groupby(["year", "home"]).steps.agg(["median", "count"]).round(0)
R["table"] = {f"{y}_{'home' if h else 'uni'}": {"median": float(r["median"]), "days": int(r["count"])}
              for (y, h), r in tab.iterrows()}

# uni-term medians by academic term (Oct-May spans two calendar years)
d["term"] = np.where(d.index.month >= 10, d.index.year, d.index.year - 1)
ut = d[~d.home].groupby("term").steps.agg(["median", "count"])
R["uni_by_term"] = {str(int(k)): {"median": float(v["median"]), "days": int(v["count"])} for k, v in ut.iterrows()}

# within-regime trend (Theil-Sen on log steps, uni only)
u = d[~d.home]
t = (u.index - u.index[0]).days.values / 365.25
s, _, lo, hi = stats.theilslopes(np.log(u.steps.values), t)
R["uni_trend_pct_per_year"] = float((np.exp(s) - 1) * 100)
R["uni_trend_ci"] = [float((np.exp(lo) - 1) * 100), float((np.exp(hi) - 1) * 100)]

# 3. how quickly do steps change at the boundaries? (30-day medians either side)
for name, cut in [("2024-06-01", "2024-06-01"), ("2024-10-01", "2024-10-01"), ("2025-06-01", "2025-06-01"),
                  ("2025-10-01", "2025-10-01"), ("2026-06-01", "2026-06-01"), ("2026-10-01", "2026-10-01")]:
    c = pd.Timestamp(cut)
    before = d.loc[c - pd.Timedelta(days=30): c - pd.Timedelta(days=1)].steps.median()
    after = d.loc[c: c + pd.Timedelta(days=29)].steps.median()
    R.setdefault("boundary_shift", {})[name] = [float(before), float(after)]

# ---- figure: timeline with regimes shaded
roll = d.steps.rolling(30, min_periods=20).median()
fig, ax = plt.subplots(figsize=(9.5, 4.2))
ax.scatter(d.index, d.steps, s=4, color=C3, alpha=.3)
ax.plot(roll, color=C1, lw=2)
for y in (2024, 2025, 2026):
    ax.axvspan(pd.Timestamp(f"{y}-06-01"), pd.Timestamp(f"{y}-09-30"), color=C2, alpha=.14, lw=0)
ax.set_ylim(0, 20000); ax.set_ylabel("steps per day")
ax.set_title("Steps with 'home + car' months shaded (Jun-Sep)")
fig.tight_layout(); fig.savefig("figures/08_regimes_timeline.png"); plt.close(fig)

# ---- figure: distributions by regime and year
fig, ax = plt.subplots(figsize=(7, 4))
labels, data, cols = [], [], []
for y in (2024, 2025, 2026):
    for h in (False, True):
        g = d[(d.year == y) & (d.home == h)].steps
        if len(g) >= 20:
            labels.append(f"{y}\n{'home+car' if h else 'uni'}"); data.append(g.values); cols.append(C2 if h else C1)
bp = ax.boxplot(data, tick_labels=labels, showfliers=False, patch_artist=True, medianprops=dict(color="black"))
for patch, c in zip(bp["boxes"], cols):
    patch.set_facecolor(c); patch.set_alpha(.55)
ax.set_ylabel("steps per day"); ax.set_title("Same regime, different year")
fig.tight_layout(); fig.savefig("figures/09_regime_by_year.png"); plt.close(fig)

json.dump(R, open("data/processed/regime_results.json", "w"), indent=2)
print(json.dumps(R, indent=2))
