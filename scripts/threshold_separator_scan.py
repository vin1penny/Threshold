"""Scan one-column thresholds by league and position group.

Target:
    established

Groups:
    competitionName + positionGroup

For every numeric feature inside each group, the script searches thresholds in
both directions:
    high_good: values >= threshold should have higher established rate
    low_good:  values <= threshold should have higher established rate

The score rewards separation while penalizing tiny splits:
    score = separation * sqrt(min(left_n, right_n) / total_n)

The score balances clean negatives and clean positives equally.

Only rows outside the Bundesliga target league are scanned. In this project,
"Bundesliga" means the top division only, represented by is_bundesliga == True.

Output:
    threshold_separator_scan_results.csv
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "player_season_impect_experiment.parquet"
OUTPUT = ROOT / "outputs" / "threshold_separator_scan_results.csv"

TARGET = "established"
GROUP_COLUMNS = ["competitionName", "positionGroup"]

MIN_GROUP_ROWS = 30
MIN_CLASS_COUNT = 5
MIN_SIDE_SUPPORT = 10
MAX_THRESHOLDS_PER_COLUMN = 200
NEGATIVE_PURITY_WEIGHT = 0.5
POSITIVE_PURITY_WEIGHT = 0.5

EXCLUDE_COLUMNS = {
    "playerId",
    "transfermarktId",
    "firstName",
    "lastName",
    "dateOfBirth",
    "season",
    "competitionName",
    "is_bundesliga",
    "position",
    "squadId",
    "teamName",
    TARGET,
    # Directly label-derived or future/context flags. Keep these out of the
    # feature scan so they do not dominate with leakage.
    "good_transfer",
    "top_5_league",
}


def candidate_thresholds(values: pd.Series) -> np.ndarray:
    clean = values.dropna().astype(float)
    unique = np.sort(clean.unique())
    if len(unique) <= 1:
        return np.array([])
    if len(unique) <= MAX_THRESHOLDS_PER_COLUMN:
        return unique

    quantiles = np.linspace(0.01, 0.99, MAX_THRESHOLDS_PER_COLUMN)
    return np.unique(np.nanquantile(clean, quantiles))


def scan_column(group: pd.DataFrame, column: str) -> list[dict]:
    data = group[[column, TARGET]].dropna()
    if len(data) < MIN_GROUP_ROWS:
        return []

    positives = int(data[TARGET].sum())
    negatives = int(len(data) - positives)
    if positives < MIN_CLASS_COUNT or negatives < MIN_CLASS_COUNT:
        return []

    values = data[column].astype(float)
    target = data[TARGET].astype(int)
    base_rate = positives / len(data)
    rows = []

    for threshold in candidate_thresholds(values):
        left = values < threshold
        right = ~left
        left_n = int(left.sum())
        right_n = int(right.sum())
        if left_n < MIN_SIDE_SUPPORT or right_n < MIN_SIDE_SUPPORT:
            continue

        left_pos = int(target[left].sum())
        right_pos = int(target[right].sum())
        left_rate = left_pos / left_n
        right_rate = right_pos / right_n

        high_good_separation = right_rate - left_rate
        low_good_separation = left_rate - right_rate
        support_factor = math.sqrt(min(left_n, right_n) / len(data))

        high_good_negative_purity = 1 - left_rate
        high_good_positive_purity = right_rate
        high_good_weighted_purity = (
            NEGATIVE_PURITY_WEIGHT * high_good_negative_purity
            + POSITIVE_PURITY_WEIGHT * high_good_positive_purity
        )
        high_good_score = (
            max(high_good_separation, 0)
            * support_factor
            * high_good_weighted_purity
        )

        low_good_negative_purity = 1 - right_rate
        low_good_positive_purity = left_rate
        low_good_weighted_purity = (
            NEGATIVE_PURITY_WEIGHT * low_good_negative_purity
            + POSITIVE_PURITY_WEIGHT * low_good_positive_purity
        )
        low_good_score = (
            max(low_good_separation, 0)
            * support_factor
            * low_good_weighted_purity
        )

        rows.append(
            {
                "column": column,
                "direction": "high_good",
                "threshold": float(threshold),
                "score": high_good_score,
                "separation": high_good_separation,
                "negative_purity": high_good_negative_purity,
                "positive_purity": high_good_positive_purity,
                "weighted_purity": high_good_weighted_purity,
                "predicted_negative_n": left_n,
                "predicted_positive_n": right_n,
                "false_negative_rate_in_negative_side": left_rate,
                "false_positive_rate_in_positive_side": 1 - right_rate,
                "left_n": left_n,
                "right_n": right_n,
                "left_established_rate": left_rate,
                "right_established_rate": right_rate,
                "base_established_rate": base_rate,
                "left_established": left_pos,
                "right_established": right_pos,
                "total_n": len(data),
                "total_established": positives,
            }
        )
        rows.append(
            {
                "column": column,
                "direction": "low_good",
                "threshold": float(threshold),
                "score": low_good_score,
                "separation": low_good_separation,
                "negative_purity": low_good_negative_purity,
                "positive_purity": low_good_positive_purity,
                "weighted_purity": low_good_weighted_purity,
                "predicted_negative_n": right_n,
                "predicted_positive_n": left_n,
                "false_negative_rate_in_negative_side": right_rate,
                "false_positive_rate_in_positive_side": 1 - left_rate,
                "left_n": left_n,
                "right_n": right_n,
                "left_established_rate": left_rate,
                "right_established_rate": right_rate,
                "base_established_rate": base_rate,
                "left_established": left_pos,
                "right_established": right_pos,
                "total_n": len(data),
                "total_established": positives,
            }
        )

    return rows


def main() -> None:
    df = pd.read_parquet(INPUT)
    if TARGET not in df.columns:
        raise ValueError(f"Missing target column: {TARGET}")
    if "is_bundesliga" not in df.columns:
        raise ValueError("Missing required column: is_bundesliga")

    source_rows = len(df)
    df = df[~df["is_bundesliga"]].copy()

    numeric_columns = [
        column
        for column in df.select_dtypes(include=["number", "bool"]).columns
        if column not in EXCLUDE_COLUMNS
    ]

    all_rows = []
    for group_key, group in df.groupby(GROUP_COLUMNS, dropna=False):
        if len(group) < MIN_GROUP_ROWS:
            continue

        group_target_count = int(group[TARGET].sum())
        group_negative_count = int(len(group) - group_target_count)
        if group_target_count < MIN_CLASS_COUNT or group_negative_count < MIN_CLASS_COUNT:
            continue

        for column in numeric_columns:
            rows = scan_column(group, column)
            for row in rows:
                for key, value in zip(GROUP_COLUMNS, group_key):
                    row[key] = value
            all_rows.extend(rows)

    if not all_rows:
        result = pd.DataFrame()
    else:
        result = pd.DataFrame(all_rows)
        result = result[result["score"] > 0].copy()
        result = result.sort_values(
            ["competitionName", "positionGroup", "column", "score", "separation"],
            ascending=[True, True, True, False, False],
        )
        result = result.drop_duplicates(
            ["competitionName", "positionGroup", "column"], keep="first"
        )
        result = result.sort_values(
            ["competitionName", "positionGroup", "score", "separation"],
            ascending=[True, True, False, False],
        )

    OUTPUT.parent.mkdir(exist_ok=True)
    result.to_csv(OUTPUT, index=False)
    print(f"wrote: {OUTPUT}")
    print(f"source rows: {source_rows:,}")
    print(f"non-1.Bundesliga rows scanned: {len(df):,}")
    print(f"rows: {len(result):,}")
    if not result.empty:
        print()
        print("top 25 thresholds")
        columns = [
            "competitionName",
            "positionGroup",
            "column",
            "direction",
            "threshold",
            "score",
            "separation",
            "negative_purity",
            "positive_purity",
            "left_n",
            "right_n",
            "left_established_rate",
            "right_established_rate",
        ]
        print(result[columns].head(25).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
