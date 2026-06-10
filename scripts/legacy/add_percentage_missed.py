from datetime import date, datetime
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/larry/Documents/Threshold Analyse")
PLAYER_SRC = ROOT / "player_season_impect_competitions_filtered.parquet"
INJURY_SRC = Path("/Users/larry/Downloads/df_player_injuries.parquet")
OUT = ROOT / "player_season_impect_with_percentage_missed.parquet"

SEASON_START_MONTH = 8
SEASON_START_DAY = 20
SEASON_END_MONTH = 5
SEASON_END_DAY = 15


def season_start_year(value):
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    return int(value)


def season_window(value):
    start_year = season_start_year(value)
    return (
        pd.Timestamp(date(start_year, SEASON_START_MONTH, SEASON_START_DAY)),
        pd.Timestamp(date(start_year + 1, SEASON_END_MONTH, SEASON_END_DAY)),
    )


def merge_intervals(intervals):
    if not intervals:
        return []

    intervals = sorted(intervals)
    merged = [list(intervals[0])]
    for start, end in intervals[1:]:
        last = merged[-1]
        if start <= last[1]:
            last[1] = max(last[1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def overlap_days(intervals, window_start, window_end):
    overlaps = []
    for start, end in intervals:
        if pd.isna(start) or pd.isna(end):
            continue
        clipped_start = max(start, window_start)
        clipped_end = min(end, window_end)
        if clipped_end > clipped_start:
            overlaps.append((clipped_start, clipped_end))

    total = 0
    for start, end in merge_intervals(overlaps):
        total += (end - start).days
    return total


players = pd.read_parquet(PLAYER_SRC)
injuries = pd.read_parquet(INJURY_SRC)

injuries = injuries.dropna(subset=["injury_from", "injury_to"]).copy()
injuries["transfermarktId"] = injuries["transfermarktId"].astype(str)
players["transfermarktId"] = players["transfermarktId"].astype(str)

injury_intervals = {
    transfermarkt_id: list(zip(group["injury_from"], group["injury_to"]))
    for transfermarkt_id, group in injuries.groupby("transfermarktId")
}

season_windows = {
    season: season_window(season) for season in players["season"].dropna().astype(str).unique()
}

cache = {}
injury_days = []
percentages = []

for row in players[["transfermarktId", "season"]].itertuples(index=False):
    transfermarkt_id = str(row.transfermarktId)
    season = str(row.season)
    cache_key = (transfermarkt_id, season)

    if cache_key not in cache:
        window_start, window_end = season_windows[season]
        season_days = (window_end - window_start).days
        missed_days = overlap_days(
            injury_intervals.get(transfermarkt_id, []), window_start, window_end
        )
        missed_games_estimate = missed_days / season_days * 34
        percentage_missed = min(missed_games_estimate / 34 * 100, 100)
        cache[cache_key] = (missed_days, missed_games_estimate, percentage_missed)

    missed_days, missed_games_estimate, percentage_missed = cache[cache_key]
    injury_days.append(missed_days)
    percentages.append(percentage_missed)

players["injury_days_in_season_window"] = injury_days
players["percentage_missed"] = percentages
players["minutes_missed"] = players["percentage_missed"] / 100 * 34 * 90
played_minutes = players["minutes_played"]
players["established"] = (
    ((played_minutes + players["minutes_missed"]) >= (0.4 * 34 * 90))
    & (players["minutes_missed"] <= played_minutes)
).astype(int)
top_5_leagues = {
    "1. Bundesliga",
    "Premier League",
    "Ligue 1",
    "Serie A",
    "LaLiga",
    "La Liga",
    "Primera División",
}
players["top_5_league"] = players["competitionName"].isin(top_5_leagues).astype(int)

players.to_parquet(OUT, index=False)

print(f"wrote: {OUT}")
print(f"rows: {len(players):,}")
print(f"players: {players['transfermarktId'].nunique():,}")
print(f"season window: Aug {SEASON_START_DAY} to May {SEASON_END_DAY}")
print()
print(players["percentage_missed"].describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99]).round(2))
print()
print(players["minutes_missed"].describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99]).round(2))
print()
print(players["established"].value_counts().sort_index().rename("rows").to_string())
print()
bins = [-0.1, 0, 5, 10, 20, 40, 60, 80, 100]
labels = ["0%", "0-5%", "5-10%", "10-20%", "20-40%", "40-60%", "60-80%", "80-100%"]
bucket = pd.cut(players["percentage_missed"], bins=bins, labels=labels)
print(pd.DataFrame({
    "rows": bucket.value_counts().reindex(labels),
    "pct": (bucket.value_counts().reindex(labels) / len(players) * 100).round(1),
}).to_string())
