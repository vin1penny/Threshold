from pathlib import Path

import pandas as pd


ROOT = Path("/Users/larry/Documents/Threshold Analyse")
SRC = ROOT / "player_season_impect_pre_bundesliga_transfers.parquet"
OUT = SRC


def season_start_year(value):
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    return int(value)


df = pd.read_parquet(SRC)
df["_season_start"] = df["season"].map(season_start_year)

good_transfer = pd.Series(0, index=df.index, dtype="int64")

for _, group in df.groupby("transfermarktId", dropna=False):
    bundesliga_starts = group.loc[group["is_bundesliga"], "_season_start"]
    first_bundesliga_start = (
        int(bundesliga_starts.min()) if not bundesliga_starts.empty else None
    )

    later_established_top_5_starts = set(
        group.loc[
            (group["top_5_league"].eq(1)) & (group["established"].eq(1)),
            "_season_start",
        ]
    )

    for index, row in group.iterrows():
        not_in_bundesliga_yet = (
            not row["is_bundesliga"]
            and first_bundesliga_start is not None
            and row["_season_start"] < first_bundesliga_start
        )
        has_later_established_top_5 = any(
            start > row["_season_start"] for start in later_established_top_5_starts
        )

        if not_in_bundesliga_yet and has_later_established_top_5:
            good_transfer.loc[index] = 1

df["good_transfer"] = good_transfer
df = df.drop(columns=["_season_start"])
df.to_parquet(OUT, index=False)

print(f"wrote: {OUT}")
print(df["good_transfer"].value_counts().sort_index().rename("rows").to_string())
print()
print("good_transfer rows by competition")
print(df.loc[df["good_transfer"].eq(1), "competitionName"].value_counts().to_string())
