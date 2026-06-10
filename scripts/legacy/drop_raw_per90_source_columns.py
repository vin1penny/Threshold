from pathlib import Path

import pandas as pd


ROOT = Path("/Users/larry/Bremen/Threshold Analyse")
SRC = ROOT / "player_season_impect_experiment.parquet"
CSV_OUT = ROOT / "player_season_impect_experiment.csv"

RAW_COLUMNS_TO_DROP = [
    "AERIAL_DUELS_NUMBER",
    "AERIAL_DUELS_NUMBER_IN_PACKING_ZONE_CB",
    "GK_DEFENSIVE_TOUCHES_OUTSIDE_OWN_BOX",
    "SUCCESSFUL_PASSES_CLEAN",
    "TOTAL_TOUCHES",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_AM",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_CB",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_CM",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_DM",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_FBL",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_FBR",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IB",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IBWL",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IBWR",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_WL",
    "TOTAL_TOUCHES_IN_PACKING_ZONE_WR",
    "UNSUCCESSFUL_PASSES_CLEAN",
]


df = pd.read_parquet(SRC)
missing_per90 = [
    f"{column}_PER90"
    for column in RAW_COLUMNS_TO_DROP
    if f"{column}_PER90" not in df.columns
]
if missing_per90:
    raise ValueError(f"Missing expected per90 columns: {missing_per90}")

existing_raw_columns = [column for column in RAW_COLUMNS_TO_DROP if column in df.columns]
df = df.drop(columns=existing_raw_columns)

df.to_parquet(SRC, index=False)
df.to_csv(CSV_OUT, index=False)

print(f"wrote: {SRC}")
print(f"wrote: {CSV_OUT}")
print(f"dropped raw columns: {len(existing_raw_columns)}")
print("new shape:", df.shape)
