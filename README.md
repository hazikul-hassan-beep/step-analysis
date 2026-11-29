# Night Walker: three years of steps from my iPhone

I exported my Apple Health data and asked what 1,026 days of passive phone tracking
(Feb 2024 - Nov 2026) say about how I move. No wearable, no workouts logged: just a phone in a pocket.

![Daily steps over three years](figures/02_timeline.png)

## Findings at a glance

| # | Question | Answer |
|---|----------|--------|
| 1 | Is my walking seasonal? | **Yes, strongly.** Median day is ~9,200 steps in October vs ~3,200 in July (Kruskal-Wallis p < 1e-20). |
| 2 | Is it changing over the years? | **Down ~12% per year** after removing seasonality (95% CI: -16% to -7%). 2026 months are lower than the same month in 2025 in 9 of 11 cases (sign test p = 0.065, suggestive only). |
| 3 | Does *how* I walk track *how much* I walk? | **No.** Walking speed and step length move together (rho = 0.88) but are almost unrelated to daily steps (rho = 0.07). |
| 4 | Do I walk faster with headphones on? | **No measurable effect.** Hour-of-day-adjusted difference: +0.002 km/h (95% bootstrap CI -0.03 to +0.03). |
| 5 | How loud is my listening? | Average daily headphone level is **85.6 dB**; 82% of days average at least 80 dB and 60% at least 85 dB. |
| 6 | Do "home with a car" months (Jun-Sep) explain the swings? | **Partly.** Uni-term days have a median of 7,193 steps vs 4,068 at home (1.8x, 95% CI 1.6-2.0x). But the gap is shrinking: 3.0x in 2024, 1.6x in 2025, 1.15x in 2026. |

Also: my steps cluster in the **evening and late night**, with very few before noon (figure 7).

## What explains the swings? (tested)

My own account: **June-September I was home with my own car; October-May I lived at uni with no car**, walking or taking public transport to classes and the gym. I labelled every day with that calendar (from my memory of where I lived, not from the data) and tested it.

![Steps with home months shaded](figures/08_regimes_timeline.png)

| Year | Uni months (Oct-May) median | Home + car (Jun-Sep) median | Ratio |
|------|-----------------------------|-----------------------------|-------|
| 2024 | 8,978 | 3,018 | 3.0x |
| 2025 | 7,431 | 4,625 | 1.6x |
| 2026 | 4,939 | 4,291 | 1.15x |

- **The car story is real.** Across all years uni days beat home days with p < 1e-20, and a random uni day has a 68% chance of out-walking a random home day.
- **But it does not explain the long-term decline.** Even *within* uni months, my median fell each academic year (9,400 in the partial 2023-24 term, 7,877, 5,943, then 4,106 for Oct-Nov 2026), about **-25% per year** (95% CI -30% to -19%).
- **October 2026 broke the pattern.** In Oct 2024 and Oct 2025 my 30-day median jumped from about 4-5k to about 11k steps when term started. In Oct 2026 it barely moved (4,392 to 4,693).

So something about my routine changed in 2025-26 that car-versus-no-car alone cannot account for. *(Fill in: what changed? For example where I live, how I commute, my schedule or gym habits.)*

Caveats: regimes use whole calendar months, so real move-in and move-out dates blur the boundaries; the 2026 term has only about 59 days so far; Apple Health logged only one gym workout, so gym sessions show up only through the steps around them.

## Figures

| | |
|---|---|
| ![](figures/01_seasonality.png) | ![](figures/03_year_over_year.png) |
| ![](figures/04_gait_corr.png) | ![](figures/05_headphones_pace.png) |
| ![](figures/06_headphone_db.png) | ![](figures/07_hour_of_week.png) |
| ![](figures/09_regime_by_year.png) | |

## Method

1. `src/01_parse.py` streams the 150 MB `export.xml` and keeps 11 metrics (steps, distance, flights, energy, walking speed / step length / double support / asymmetry / steadiness, headphone audio level).
2. `src/02_aggregate.py` builds daily and hour-of-week tables, and matches each walking-speed reading to whether a headphone-exposure window was active at that moment.
3. `src/03_analysis.py` runs the tests and draws the figures.
4. `src/04_regimes.py` labels Jun-Sep as "home + car" and Oct-May as "uni, no car" and tests the difference.

Numbers above come from `data/processed/results.json` and `regime_results.json`.

**Cleaning rules:** analysis starts 2024-02-07 (earlier data is sparse); days with fewer than 500 steps are dropped (12 days, phone assumed not carried).
**Tests:** Kruskal-Wallis (seasonality), Theil-Sen slope on de-seasonalised log steps (trend), sign test on matched months, Mann-Whitney and a stratified bootstrap by hour of day (headphones).

## Limitations

- Steps only count when the phone is on me, so absolute levels are underestimates and some drops may mean "phone left at home".
- Observational data from one person: the seasonal swings and the downward trend are measured, but I have not tested their causes.
- Headphone level is Apple's estimate, averaged per day; it is not a time-weighted noise dose and not medical advice.
- Timestamps are local wall-clock time, so travel across time zones would blur the hourly pattern slightly.

## Reproduce

```
pip install -r requirements.txt
# place your own export at data/raw/apple_health_export/export.xml
sh run_all.sh
```

The raw export is not in this repo (it contains date of birth and minute-level records); only aggregated tables in `data/processed/` are.
