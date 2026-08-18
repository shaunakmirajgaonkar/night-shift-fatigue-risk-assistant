
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "fatigue_shift_registry.csv"

REQUIRED = [
    "record_id","worker_code","shift_date","shift_type","shift_start","shift_end",
    "consecutive_night_shifts","sleep_hours_24h","commute_minutes","workload_score",
    "shift_duration_hours","overtime_hours","rest_hours_before_shift",
    "days_since_last_rest_day","support_status"
]

df = pd.read_csv(DATA)
missing = [c for c in REQUIRED if c not in df.columns]

if missing:
    raise SystemExit("INVALID: missing columns: " + ", ".join(missing))

numeric = [
    "consecutive_night_shifts","sleep_hours_24h","commute_minutes",
    "workload_score","shift_duration_hours","overtime_hours",
    "rest_hours_before_shift","days_since_last_rest_day"
]

for c in numeric:
    df[c] = pd.to_numeric(df[c], errors="coerce")
    if df[c].isna().any():
        raise SystemExit(f"INVALID: non-numeric or missing values in {c}")

if ((df["workload_score"] < 0) | (df["workload_score"] > 10)).any():
    raise SystemExit("INVALID: workload_score must be 0–10")

if (df["sleep_hours_24h"] < 0).any():
    raise SystemExit("INVALID: sleep_hours_24h cannot be negative")

print(f"VALID: {len(df)} records, {len(df.columns)} columns")
print("Schema, numeric ranges, and required fields passed.")
print("Synthetic/local processing only.")
