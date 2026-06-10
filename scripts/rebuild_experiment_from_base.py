"""Rebuild the experiment file from the frozen analysis base.

Important filter rule:
    The 450-minute cutoff applies only to non-Bundesliga rows.
    Bundesliga outcome rows are kept even below 450 minutes.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUTS_DIR = ROOT / "outputs"
BASE = DATA_DIR / "player_season_impect_analysis_base.parquet"
OUT = DATA_DIR / "player_season_impect_experiment.parquet"
CSV_OUT = DATA_DIR / "player_season_impect_experiment.csv"
LATEST_LEAGUE_AUDIT = OUTPUTS_DIR / "latest_pre_bundesliga_league_audit.csv"
OUTLIER_AUDIT = OUTPUTS_DIR / "extreme_metric_outliers_removed.csv"

MIN_NON_BUNDESLIGA_MINUTES = 450
OUTLIER_IQR_MULTIPLIER = 10
MIN_NON_NULL_VALUES = 30

RAW_COLUMNS_TO_PER90 = [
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

OUTLIER_EXCLUDE_COLUMNS = {
    "playerId",
    "transfermarktId",
    "squadId",
    "is_bundesliga",
    "established",
    "top_5_league",
    "good_transfer",
    "minutes_played_original_seconds",
}


def season_start_year(value):
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    return int(value)


def choose_latest_pre_bundesliga_league(df):
    df = df.copy()
    df["_season_start"] = df["season"].map(season_start_year)
    df["_played_minutes"] = df["minutes_played"]

    keep_indices = []
    audit_rows = []

    for transfermarkt_id, group in df.groupby("transfermarktId", dropna=False):
        bundesliga = group[group["is_bundesliga"]]
        if bundesliga.empty:
            continue

        first_bundesliga_start = int(bundesliga["_season_start"].min())
        pre_bundesliga = group[
            (~group["is_bundesliga"]) & (group["_season_start"] < first_bundesliga_start)
        ]
        if pre_bundesliga.empty:
            continue

        latest_pre_start = int(pre_bundesliga["_season_start"].max())
        latest_pre_season = pre_bundesliga[pre_bundesliga["_season_start"] == latest_pre_start]
        competition_choice = (
            latest_pre_season.groupby("competitionName", dropna=False)
            .agg(played_minutes=("_played_minutes", "sum"), rows=("competitionName", "size"))
            .sort_values(["played_minutes", "rows", "competitionName"], ascending=[False, False, True])
            .index[0]
        )

        selected_pre_league_rows = pre_bundesliga[
            pre_bundesliga["competitionName"] == competition_choice
        ]
        outcome_rows = group[group["_season_start"] >= first_bundesliga_start]
        keep_indices.extend(selected_pre_league_rows.index.tolist())
        keep_indices.extend(outcome_rows.index.tolist())

        identity = group.iloc[0]
        audit_rows.append(
            {
                "transfermarktId": transfermarkt_id,
                "firstName": identity["firstName"],
                "lastName": identity["lastName"],
                "first_bundesliga_season": bundesliga.sort_values("_season_start")["season"].iloc[0],
                "selected_pre_bundesliga_competition": competition_choice,
                "selected_pre_bundesliga_seasons": ", ".join(
                    sorted(
                        selected_pre_league_rows["season"].astype(str).unique(),
                        key=season_start_year,
                    )
                ),
                "removed_pre_bundesliga_competitions": ", ".join(
                    sorted(
                        set(pre_bundesliga["competitionName"].dropna().astype(str))
                        - {str(competition_choice)}
                    )
                ),
            }
        )

    filtered = (
        df.loc[sorted(set(keep_indices))]
        .drop(columns=["_season_start", "_played_minutes"])
        .reset_index(drop=True)
    )
    audit = pd.DataFrame(audit_rows).sort_values(
        ["selected_pre_bundesliga_competition", "lastName", "firstName"]
    )
    return filtered, audit


def convert_minutes_to_actual_minutes(df):
    df = df.copy()
    if "minutes_played_original_seconds" not in df.columns:
        df["minutes_played_original_seconds"] = df["minutes_played"]
    # The frozen base stores minutes_played as seconds-like values.
    if df["minutes_played"].median() > 4500:
        df["minutes_played"] = df["minutes_played"] / 60
    return df


def recompute_established(df):
    df = df.copy()
    threshold = 0.4 * 34 * 90
    df["established"] = (
        ((df["minutes_played"] + df["minutes_missed"]) >= threshold)
        & (df["minutes_missed"] <= df["minutes_played"])
    ).astype(int)
    return df


def filter_low_minute_non_bundesliga_rows(df):
    return df[
        df["is_bundesliga"] | (df["minutes_played"] > MIN_NON_BUNDESLIGA_MINUTES)
    ].reset_index(drop=True)


def add_per90_and_drop_raw(df):
    df = df.copy()
    safe_minutes = df["minutes_played"].where(df["minutes_played"] > 0, np.nan)
    missing = [column for column in RAW_COLUMNS_TO_PER90 if column not in df.columns]
    if missing:
        raise ValueError(f"Missing raw columns for per90 conversion: {missing}")

    for column in RAW_COLUMNS_TO_PER90:
        df[f"{column}_PER90"] = df[column] / safe_minutes * 90

    return df.drop(columns=[column for column in RAW_COLUMNS_TO_PER90 if column in df.columns])


def remove_extreme_outlier_cells(df):
    df = df.copy()
    numeric_columns = [
        column
        for column in df.select_dtypes(include=["number"]).columns
        if column not in OUTLIER_EXCLUDE_COLUMNS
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

        lower = q1 - OUTLIER_IQR_MULTIPLIER * iqr
        upper = q3 + OUTLIER_IQR_MULTIPLIER * iqr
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
    return df, audit


df = pd.read_parquet(BASE)
source_rows = len(df)
DATA_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

df, latest_league_audit = choose_latest_pre_bundesliga_league(df)
after_latest_league_rows = len(df)
df = convert_minutes_to_actual_minutes(df)
df = recompute_established(df)
before_minute_filter_rows = len(df)
df = filter_low_minute_non_bundesliga_rows(df)
after_minute_filter_rows = len(df)
df = add_per90_and_drop_raw(df)
df, outlier_audit = remove_extreme_outlier_cells(df)

df.to_parquet(OUT, index=False)
df.to_csv(CSV_OUT, index=False)
latest_league_audit.to_csv(LATEST_LEAGUE_AUDIT, index=False)
outlier_audit.to_csv(OUTLIER_AUDIT, index=False)

print(f"source base rows: {source_rows:,}")
print(f"after latest pre-Bundesliga league rows: {after_latest_league_rows:,}")
print(f"before 450-minute filter rows: {before_minute_filter_rows:,}")
print(f"after 450-minute non-Bundesliga-only filter rows: {after_minute_filter_rows:,}")
print(f"final rows: {len(df):,}")
print(f"final players: {df['transfermarktId'].nunique():,}")
print(f"Bundesliga rows <=450 minutes: {int((df['is_bundesliga'] & (df['minutes_played'] <= 450)).sum()):,}")
print(f"non-Bundesliga rows <=450 minutes: {int(((~df['is_bundesliga']) & (df['minutes_played'] <= 450)).sum()):,}")
print(f"outlier cells nulled: {len(outlier_audit):,}")
print(f"wrote: {OUT}")
print(f"wrote: {CSV_OUT}")
