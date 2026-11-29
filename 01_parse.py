"""Parse an Apple Health export.xml into tidy tables.

The raw export stays in data/raw (gitignored: it contains date of birth, sex, etc.).
Only aggregated tables are written to data/processed (safe to commit).
"""
import sys
import xml.etree.ElementTree as ET
import pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw/apple_health_export/export.xml"

KEEP = {
    "HKQuantityTypeIdentifierStepCount": "steps",
    "HKQuantityTypeIdentifierDistanceWalkingRunning": "distance_km",
    "HKQuantityTypeIdentifierFlightsClimbed": "flights",
    "HKQuantityTypeIdentifierActiveEnergyBurned": "active_kcal",
    "HKQuantityTypeIdentifierBasalEnergyBurned": "basal_kcal",
    "HKQuantityTypeIdentifierWalkingSpeed": "walk_speed",
    "HKQuantityTypeIdentifierWalkingStepLength": "step_len",
    "HKQuantityTypeIdentifierWalkingDoubleSupportPercentage": "double_support",
    "HKQuantityTypeIdentifierWalkingAsymmetryPercentage": "asymmetry",
    "HKQuantityTypeIdentifierAppleWalkingSteadiness": "steadiness",
    "HKQuantityTypeIdentifierHeadphoneAudioExposure": "headphone_db",
}

rows = []
for _, el in ET.iterparse(RAW, events=("end",)):
    if el.tag == "Record" and el.get("type") in KEEP:
        rows.append((KEEP[el.get("type")], el.get("startDate")[:19], el.get("endDate")[:19],
                     float(el.get("value")), el.get("unit")))
    if el.tag in ("Record", "Workout", "Correlation", "ActivitySummary"):
        el.clear()

df = pd.DataFrame(rows, columns=["metric", "start", "end", "value", "unit"])
df["start"] = pd.to_datetime(df["start"])  # local wall-clock time
df["end"] = pd.to_datetime(df["end"])
print(df.groupby("metric").agg(n=("value", "size"), unit=("unit", "first")))
df.to_pickle("data/raw/records.pkl")  # gitignored, full resolution
