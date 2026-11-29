"""Build daily and hour-of-week tables, plus the headphone-vs-gait join."""
import numpy as np
import pandas as pd

df = pd.read_pickle("data/raw/records.pkl")
df["date"] = df["start"].dt.normalize()

# ---- daily table -------------------------------------------------------
sums = df[df.metric.isin(["steps", "distance_km", "flights", "active_kcal", "basal_kcal"])]
daily_sum = sums.pivot_table(index="date", columns="metric", values="value", aggfunc="sum")
means = df[df.metric.isin(["walk_speed", "step_len", "double_support", "asymmetry", "steadiness", "headphone_db"])]
daily_mean = means.pivot_table(index="date", columns="metric", values="value", aggfunc="mean")
daily = daily_sum.join(daily_mean, how="outer")
# drop the final partial day and the first partial day
daily = daily.iloc[1:-1]
daily.to_csv("data/processed/daily.csv")

# ---- hour-of-week steps heatmap ---------------------------------------
st = df[df.metric == "steps"].copy()
st["dow"] = st.start.dt.dayofweek
st["hour"] = st.start.dt.hour
n_days = st.groupby("dow")["date"].nunique()
hw = st.groupby(["dow", "hour"])["value"].sum().unstack(fill_value=0)
hw = hw.div(n_days, axis=0)  # mean steps per hour for that weekday
hw.to_csv("data/processed/steps_hour_of_week.csv")

# ---- headphone exposure vs walking speed ------------------------------
hp = df[df.metric == "headphone_db"].sort_values("start")
ws = df[df.metric == "walk_speed"].sort_values("start").copy()
hs, he = hp.start.values, hp.end.values
idx = np.searchsorted(hs, ws.start.values, side="right") - 1  # last headphone window starting before this record
ok = idx >= 0
ws["headphones_on"] = False
ws.loc[ws.index[ok], "headphones_on"] = he[idx[ok]] > ws.start.values[ok]
ws["hour"] = ws.start.dt.hour
ws[["start", "value", "headphones_on", "hour"]].to_pickle("data/raw/walk_audio.pkl")
print(ws.groupby("headphones_on")["value"].agg(["size", "mean", "median"]))
print(daily.describe().T[["count", "mean", "min", "max"]])
