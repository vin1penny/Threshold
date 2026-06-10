import json
import re
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/larry/Documents/Threshold Analyse")
SRC = ROOT / "player_season_impect_non_bundesliga_players.parquet"
OUT = ROOT / "player_season_impect_non_bundesliga_players_no_promoted_team_entries.parquet"
LIST_OUT = ROOT / "filtered_promoted_team_players.csv"


def season_start(value):
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    if re.fullmatch(r"\d{4}", value):
        return int(value)
    return None


def season_label_from_start(year):
    return f"{str(year)[-2:]}/{str(year + 1)[-2:]}"


df = pd.read_parquet(SRC)
df["_season_start"] = df["season"].map(season_start)

players_to_remove = set()
matches = []

for transfermarkt_id, group in df.groupby("transfermarktId", dropna=False):
    bundesliga = group[
        (group["competitionName"] == "1. Bundesliga")
        & group["_season_start"].notna()
        & group["teamName"].notna()
    ]
    if bundesliga.empty:
        continue

    first_bundesliga_start = int(bundesliga["_season_start"].min())
    first_bundesliga = bundesliga[bundesliga["_season_start"] == first_bundesliga_start]
    previous_start = first_bundesliga_start - 1

    previous_second_division = group[
        (group["competitionName"] == "2. Bundesliga")
        & (group["_season_start"] == previous_start)
        & group["teamName"].notna()
    ]

    promoted_teams = set(first_bundesliga["teamName"]).intersection(
        set(previous_second_division["teamName"])
    )

    if promoted_teams:
        players_to_remove.add(transfermarkt_id)
        identity = group.iloc[0]
        for team in sorted(promoted_teams):
            matches.append(
                {
                    "transfermarktId": transfermarkt_id,
                    "firstName": identity["firstName"],
                    "lastName": identity["lastName"],
                    "teamName": team,
                    "previous_season": season_label_from_start(previous_start),
                    "bundesliga_season": season_label_from_start(first_bundesliga_start),
                }
            )

filtered = df[~df["transfermarktId"].isin(players_to_remove)].drop(columns=["_season_start"])
removed = df[df["transfermarktId"].isin(players_to_remove)].drop(columns=["_season_start"])

filtered.to_parquet(OUT, index=False)
match_df = pd.DataFrame(matches).sort_values(
    ["bundesliga_season", "teamName", "lastName", "firstName"]
)
match_df.to_csv(LIST_OUT, index=False)

summary = {
    "source_rows": len(df),
    "filtered_rows": len(filtered),
    "removed_rows": len(removed),
    "source_players": int(df["transfermarktId"].nunique()),
    "removed_players": len(players_to_remove),
    "kept_players": int(filtered["transfermarktId"].nunique()),
    "output": str(OUT),
    "removed_players_csv": str(LIST_OUT),
}

print(json.dumps(summary, indent=2))
print("removed examples")
print(match_df.head(30).to_string(index=False))
print("remaining competition counts")
print(filtered["competitionName"].value_counts().head(25).to_string())
