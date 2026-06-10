from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path("/Users/larry/Bremen/Threshold Analyse")
SRC = ROOT / "player_season_impect_experiment.parquet"
CSV_OUT = ROOT / "player_season_impect_experiment.csv"
AUDIT_OUT = ROOT / "extreme_metric_outliers_removed.csv"

# Conservative: only remove values far outside a column's normal spread.
# This is meant for obvious data errors that destroy plots/threshold scans, not
# normal high performers.
IQR_MULTIPLIER = 10
MIN_NON_NULL_VALUES = 30

EXCLUDE_COLUMNS = {
    "playerId",
    "transfermarktId",
    "squadId",
    "is_bundesliga",
    "established",
    "top_5_league",
    "good_transfer",
    "minutes_played_original_seconds",
}


df = pd.read_parquet(SRC)
numeric_columns = [
    column
    for column in df.select_dtypes(include=["number"]).columns
    if column not in EXCLUDE_COLUMNS
]

audit_rows = []

for column in numeric_columns:
    values = df[column].dropna()
    if len(values) < MIN_NON_NULL_VALUES:
        continue

    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    if not np.isfinite(iqr) or iqr <= 0:
        continue

    lower = q1 - IQR_MULTIPLIER * iqr
    upper = q3 + IQR_MULTIPLIER * iqr
    mask = df[column].notna() & ((df[column] < lower) | (df[column] > upper))

    if not mask.any():
        continue

    for idx, row in df.loc[mask].iterrows():
        audit_rows.append(
            {
                "row_index": idx,
                "column": column,
                "removed_value": row[column],
                "lower_bound": lower,
                "upper_bound": upper,
                "q1": q1,
                "q3": q3,
                "iqr": iqr,
                "transfermarktId": row.get("transfermarktId"),
                "firstName": row.get("firstName"),
                "lastName": row.get("lastName"),
                "season": row.get("season"),
                "competitionName": row.get("competitionName"),
                "positionGroup": row.get("positionGroup"),
                "minutes_played": row.get("minutes_played"),
            }
        )

    df.loc[mask, column] = np.nan

audit = pd.DataFrame(audit_rows)
if not audit.empty:
    audit = audit.sort_values(["column", "removed_value"], ascending=[True, False])

df.to_parquet(SRC, index=False)
df.to_csv(CSV_OUT, index=False)
audit.to_csv(AUDIT_OUT, index=False)

print(f"wrote: {SRC}")
print(f"wrote: {CSV_OUT}")
print(f"audit: {AUDIT_OUT}")
print(f"numeric columns checked: {len(numeric_columns)}")
print(f"outlier cells removed: {len(audit)}")
if not audit.empty:
    print()
    print(audit.groupby("column").size().sort_values(ascending=False).head(30).to_string())
