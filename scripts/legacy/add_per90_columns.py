from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path("/Users/larry/Bremen/Threshold Analyse")
SRC = ROOT / "player_season_impect_experiment.parquet"
CSV_OUT = ROOT / "player_season_impect_experiment.csv"

PER90_COLUMNS = [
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

missing = [column for column in PER90_COLUMNS if column not in df.columns]
if missing:
    raise ValueError(f"Missing columns: {missing}")

safe_minutes = df["minutes_played"].where(df["minutes_played"] > 0, np.nan)

for column in PER90_COLUMNS:
    df[f"{column}_PER90"] = df[column] / safe_minutes * 90

df.to_parquet(SRC, index=False)
df.to_csv(CSV_OUT, index=False)

print(f"wrote: {SRC}")
print(f"wrote: {CSV_OUT}")
print(f"added per90 columns: {len(PER90_COLUMNS)}")
print("new shape:", df.shape)
