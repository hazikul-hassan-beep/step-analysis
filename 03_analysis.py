"""Statistics + figures. Run after 01_parse.py and 02_aggregate.py."""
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
R = {}  # results written to results.json

# ---------------------------------------------------------------- load + clean
d = pd.read_csv("data/processed/daily.csv", index_col=0, parse_dates=True)
d = d.loc["2024-02-01":]                       # export is sparse before Feb 2024
d = d.dropna(subset=["steps"])                 # days with no step record at all
low = d.steps < 500                            # phone not carried / not worn that day
R["days_total"], R["days_dropped_low_steps"] = int(len(d)), int(low.sum())
d = d[~low].copy()
d["month"], d["year"] = d.index.month, d.index.year
R["date_range"] = [str(d.index.min().date()), str(d.index.max().date())]
R["mean_steps"], R["median_steps"] = float(d.steps.mean()), float(d.steps.median())

# ---------------------------------------------------------------- H1 seasonality
groups = [g.steps.values for _, g in d.groupby("month")]
H, p = stats.kruskal(*groups)
R["h1_kruskal_H"], R["h1_p"] = float(H), float(p)
mm = d.groupby("month").steps.median()
R["h1_best_month"], R["h1_worst_month"] = int(mm.idxmax()), int(mm.idxmin())
R["h1_best_median"], R["h1_worst_median"] = float(mm.max()), float(mm.min())

fig, ax = plt.subplots(figsize=(8, 4))
d.boxplot(column="steps", by="month", ax=ax, showfliers=False, grid=False,
          boxprops=dict(color=C1), medianprops=dict(color=C2, lw=2), whiskerprops=dict(color=C3), capprops=dict(color=C3))
ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"])
ax.set_title("Daily steps by calendar month (2024-2026 pooled)"); ax.set_xlabel(""); ax.set_ylabel("steps per day")
fig.suptitle(""); fig.tight_layout(); fig.savefig("figures/01_seasonality.png"); plt.close(fig)

# ---------------------------------------------------------------- H2 long-run decline
mon = d.steps.resample("MS").median()
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(d.steps.rolling(30, min_periods=20).median(), color=C1, lw=2, label="30-day rolling median")
ax.scatter(d.index, d.steps, s=4, color=C3, alpha=.35, label="single days")
ax.set_ylim(0, 20000); ax.set_ylabel("steps per day"); ax.legend(frameon=False)
ax.set_title("Three years of daily steps")
fig.tight_layout(); fig.savefig("figures/02_timeline.png"); plt.close(fig)

# like-for-like: same calendar month, different years (removes seasonality)
piv = d.groupby(["year", "month"]).steps.median().unstack(0)
both = piv[[2024, 2025]].dropna()                       # months with both years complete
yoy_a = (both[2025] / both[2024] - 1)
R["h2_2025_vs_2024_median_change_pct"] = float(yoy_a.median() * 100)
bothb = piv[[2025, 2026]].dropna()
yoy_b = (bothb[2026] / bothb[2025] - 1)
R["h2_2026_vs_2025_median_change_pct"] = float(yoy_b.median() * 100)
R["h2_months_down_2026_vs_2025"] = [int((yoy_b < 0).sum()), int(len(yoy_b))]
# sign test on matched months
R["h2_sign_test_p"] = float(stats.binomtest(int((yoy_b < 0).sum()), int(len(yoy_b)), .5).pvalue)
# Theil-Sen trend on deseasonalised log-steps
ds = np.log(d.steps) - d.groupby("month").steps.transform(lambda s: np.log(s).mean())
t = (d.index - d.index[0]).days.values / 365.25
slope, icpt, lo, hi = stats.theilslopes(ds.values, t)
R["h2_trend_pct_per_year"], R["h2_trend_ci_pct"] = float((np.exp(slope) - 1) * 100), [float((np.exp(lo) - 1) * 100), float((np.exp(hi) - 1) * 100)]

fig, ax = plt.subplots(figsize=(8, 4))
for y, c in zip([2024, 2025, 2026], [C3, C1, C2]):
    s = piv[y]; ax.plot(s.index, s.values, marker="o", ms=3, color=c, label=str(y))
ax.set_xticks(range(1, 13)); ax.set_xticklabels(list("JFMAMJJASOND"))
ax.set_ylabel("median steps per day"); ax.legend(frameon=False); ax.set_title("Same month, different year")
fig.tight_layout(); fig.savefig("figures/03_year_over_year.png"); plt.close(fig)

# ---------------------------------------------------------------- H3 how vs how much
gait = ["walk_speed", "step_len", "double_support"]
cm = d[["steps"] + gait].corr(method="spearman")
R["h3_corr"] = {k: float(v) for k, v in cm.loc["steps", gait].items()}
R["h3_speed_steplen_rho"] = float(cm.loc["walk_speed", "step_len"])
fig, ax = plt.subplots(figsize=(4.8, 4))
im = ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(4)); ax.set_xticklabels(["steps", "speed", "step\nlength", "double\nsupport"])
ax.set_yticks(range(4)); ax.set_yticklabels(["steps", "speed", "step length", "double support"])
for i in range(4):
    for j in range(4):
        ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=9)
ax.set_title("Spearman correlation (daily)"); fig.tight_layout(); fig.savefig("figures/04_gait_corr.png"); plt.close(fig)

# ---------------------------------------------------------------- H4 headphones & pace
wa = pd.read_pickle("data/raw/walk_audio.pkl")
wa = wa[wa.start >= "2024-02-01"]
on, off = wa[wa.headphones_on].value, wa[~wa.headphones_on].value
U, pu = stats.mannwhitneyu(on, off)
R["h4_n_on"], R["h4_n_off"] = int(len(on)), int(len(off))
R["h4_mean_on"], R["h4_mean_off"] = float(on.mean()), float(off.mean())
R["h4_raw_p"] = float(pu)
# control for time of day: compare within hour-of-day, then average the differences
diffs, w = [], []
for h, g in wa.groupby("hour"):
    a, b = g[g.headphones_on].value, g[~g.headphones_on].value
    if len(a) >= 15 and len(b) >= 15:
        diffs.append(a.mean() - b.mean()); w.append(len(a))
wd = float(np.average(diffs, weights=w)); R["h4_hour_adjusted_diff_kmh"] = wd
rng = np.random.default_rng(0); boots = []
for _ in range(2000):
    bs = []
    for h, g in wa.groupby("hour"):
        a, b = g[g.headphones_on].value.values, g[~g.headphones_on].value.values
        if len(a) >= 15 and len(b) >= 15:
            bs.append(rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean())
    boots.append(np.average(bs, weights=w))
R["h4_hour_adjusted_ci"] = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]

fig, ax = plt.subplots(figsize=(5.5, 4))
ax.hist(off, bins=40, density=True, alpha=.6, color=C3, label=f"no headphones (n={len(off):,})")
ax.hist(on, bins=40, density=True, alpha=.6, color=C2, label=f"headphones on (n={len(on):,})")
ax.set_xlabel("walking speed (km/h)"); ax.legend(frameon=False); ax.set_title("Do I walk differently with headphones?")
fig.tight_layout(); fig.savefig("figures/05_headphones_pace.png"); plt.close(fig)

# ---------------------------------------------------------------- H5 loudness
h = d.headphone_db.dropna()
R["h5_days"] = int(len(h)); R["h5_share_ge80"] = float((h >= 80).mean()); R["h5_share_ge85"] = float((h >= 85).mean())
R["h5_mean_db"] = float(h.mean())
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(h.rolling(21, min_periods=10).mean(), color=C1, lw=2)
ax.axhline(80, color=C2, ls="--", lw=1); ax.text(h.index[0], 80.5, "80 dB(A) reference line", color=C2, fontsize=8)
ax.set_ylabel("mean headphone level (dB)"); ax.set_title("Headphone loudness over time (21-day mean of daily means)")
fig.tight_layout(); fig.savefig("figures/06_headphone_db.png"); plt.close(fig)

# ---------------------------------------------------------------- hour-of-week
hw = pd.read_csv("data/processed/steps_hour_of_week.csv", index_col=0)
fig, ax = plt.subplots(figsize=(9, 3.2))
im = ax.imshow(hw.values, aspect="auto", cmap="YlOrRd")
ax.set_yticks(range(7)); ax.set_yticklabels(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])
ax.set_xticks(range(0, 24, 3)); ax.set_xlabel("hour of day"); ax.set_title("Average steps per hour")
fig.colorbar(im, ax=ax, pad=.01); fig.tight_layout(); fig.savefig("figures/07_hour_of_week.png"); plt.close(fig)
pk = hw.stack().idxmax(); R["peak_hour_of_week"] = [int(pk[0]), int(pk[1])]

# ---------------------------------------------------------------- big days
big = d[d.steps > 30000][["steps", "distance_km", "flights"]].round(1)
big.to_csv("data/processed/big_days.csv"); R["big_days"] = len(big)

json.dump(R, open("data/processed/results.json", "w"), indent=2)
print(json.dumps(R, indent=2))
