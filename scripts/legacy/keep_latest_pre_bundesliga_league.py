from pathlib import Path

import pandas as pd


ROOT = Path("/Users/larry/Documents/Threshold Analyse")
SRC = ROOT / "player_season_impect_experiment.parquet"
OUT = SRC
AUDIT_OUT = ROOT / "latest_pre_bundesliga_league_audit.csv"


def season_start_year(value):
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    return int(value)


df = pd.read_parquet(SRC)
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

    # If there is more than one competition in the final pre-Bundesliga season,
    # choose the one with the most played minutes, then rows, then name for stability.
    competition_choice = (
        latest_pre_season.groupby("competitionName", dropna=False)
        .agg(played_minutes=("_played_minutes", "sum"), rows=("competitionName", "size"))
        .sort_values(["played_minutes", "rows", "competitionName"], ascending=[False, False, True])
        .index[0]
    )

    selected_pre_league_rows = pre_bundesliga[
        pre_bundesliga["competitionName"] == competition_choice
    ]

    # Keep the selected pre-Bundesliga league plus the later outcome context.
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

filtered.to_parquet(OUT, index=False)
audit.to_csv(AUDIT_OUT, index=False)

print(f"wrote: {OUT}")
print(f"audit: {AUDIT_OUT}")
print(f"source rows: {len(df):,}")
print(f"filtered rows: {len(filtered):,}")
print(f"removed rows: {len(df) - len(filtered):,}")
print(f"players: {filtered['transfermarktId'].nunique():,}")
print()
print("remaining competitions")
print(filtered["competitionName"].value_counts().to_string())
print()
print("selected pre-Bundesliga leagues")
print(audit["selected_pre_bundesliga_competition"].value_counts().to_string())
