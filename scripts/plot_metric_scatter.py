"""Plot one metric with first-later-top-5 comparison markers.

Examples:
    python plot_metric_scatter.py --metric minutes_played --league "2. Bundesliga" --position-group attacker
    python plot_metric_scatter.py --metric PXT --league "Ligue 1" --position-group midfielder

The dot is the selected league/position observation. The X marker is the same
player's first later top-5 season value for the same metric. When a player has
multiple rows in that later season, additive metrics are summed and other
metrics are minutes-weighted.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "player_season_impect_experiment.parquet"
DEFAULT_OUTPUT_DIR = ROOT / "outputs" / "plots"
ADDITIVE_METRICS = {"minutes_played", "matches_played", "minutes_missed", "injury_days_in_season_window"}


def season_start_year(value) -> int:
    value = str(value)
    if "/" in value:
        return 2000 + int(value.split("/")[0])
    return int(value)


def safe_name(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value).strip())
    return value.strip("_") or "plot"


def scaled_dot_sizes(minutes_played: pd.Series) -> pd.Series:
    minutes = minutes_played.fillna(0).clip(lower=0)
    if minutes.max() == 0:
        return pd.Series(35, index=minutes.index)
    return 20 + np.sqrt(minutes / minutes.max()) * 180


def aggregate_metric(rows: pd.DataFrame, metric: str) -> float:
    values = rows[metric].dropna()
    if values.empty:
        return np.nan
    if metric in ADDITIVE_METRICS:
        return float(values.sum())
    weighted = rows[[metric, "minutes_played"]].dropna()
    weighted = weighted[weighted["minutes_played"] > 0]
    if weighted.empty:
        return float(values.mean())
    return float(np.average(weighted[metric], weights=weighted["minutes_played"]))


def add_next_top5_metric(plot_df: pd.DataFrame, full_df: pd.DataFrame, metric: str, require_different_competition: bool) -> pd.DataFrame:
    full_df = full_df.copy()
    full_df["_season_start"] = full_df["season"].map(season_start_year)
    top5 = full_df[full_df["top_5_league"].eq(1)].copy()

    values = []
    seasons = []
    competitions = []
    for row in plot_df.itertuples(index=False):
        current_start = season_start_year(row.season)
        player_top5 = top5[
            (top5["transfermarktId"].astype(str) == str(row.transfermarktId))
            & (top5["_season_start"] > current_start)
        ]
        if require_different_competition:
            player_top5 = player_top5[player_top5["competitionName"] != row.competitionName]

        if player_top5.empty:
            values.append(np.nan)
            seasons.append(pd.NA)
            competitions.append(pd.NA)
            continue

        next_start = int(player_top5["_season_start"].min())
        next_rows = player_top5[player_top5["_season_start"] == next_start]
        values.append(aggregate_metric(next_rows, metric))
        seasons.append(next_rows.sort_values("_season_start")["season"].iloc[0])
        competitions.append(", ".join(sorted(next_rows["competitionName"].dropna().astype(str).unique())))

    plot_df = plot_df.copy()
    plot_df[f"next_top5_{metric}"] = values
    plot_df["next_top5_season"] = seasons
    plot_df["next_top5_competition"] = competitions
    return plot_df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metric", required=True)
    parser.add_argument("--league")
    parser.add_argument("--position-group")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--sort", choices=["metric", "minutes", "name"], default="metric")
    parser.add_argument("--no-next-top5", action="store_true")
    parser.add_argument("--allow-same-competition-next-top5", action="store_true")
    args = parser.parse_args()

    df = pd.read_parquet(args.input)
    required = {args.metric, "established", "minutes_played", "top_5_league", "season", "transfermarktId"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    plot_df = df.copy()
    if args.league is not None:
        plot_df = plot_df[plot_df["competitionName"].eq(args.league)]
    if args.position_group is not None:
        plot_df = plot_df[plot_df["positionGroup"].eq(args.position_group)]

    plot_df = plot_df.dropna(subset=[args.metric, "established", "minutes_played"]).copy()
    if plot_df.empty:
        raise ValueError("No rows left after filtering and dropping null metric values.")

    if args.sort == "metric":
        plot_df = plot_df.sort_values(args.metric)
    elif args.sort == "minutes":
        plot_df = plot_df.sort_values("minutes_played")
    else:
        plot_df = plot_df.sort_values(["lastName", "firstName", "season"])

    plot_df = plot_df.reset_index(drop=True)
    plot_df["player_index"] = np.arange(1, len(plot_df) + 1)
    plot_df["dot_size"] = scaled_dot_sizes(plot_df["minutes_played"])

    show_next = not args.no_next_top5
    if show_next:
        plot_df = add_next_top5_metric(
            plot_df,
            df,
            args.metric,
            require_different_competition=not args.allow_same_competition_next_top5,
        )
        next_metric = f"next_top5_{args.metric}"

    colors = plot_df["established"].map({0: "#b8c0cc", 1: "#c51b29"}).fillna("#777777")
    fig_width = max(10, min(24, len(plot_df) / 18))
    fig, ax = plt.subplots(figsize=(fig_width, 7))
    ax.scatter(plot_df["player_index"], plot_df[args.metric], s=plot_df["dot_size"], c=colors, alpha=0.72, edgecolors="white", linewidths=0.4)

    if show_next:
        comparison = plot_df.dropna(subset=[next_metric])
        ax.scatter(comparison["player_index"], comparison[next_metric], marker="x", s=80, c="#111111", linewidths=1.35, alpha=0.9)
        for _, row in comparison.iterrows():
            ax.plot([row["player_index"], row["player_index"]], [row[args.metric], row[next_metric]], color="#111111", alpha=0.16, linewidth=0.8)

    established_count = int(plot_df["established"].sum())
    title_parts = [args.metric, f"n={len(plot_df)}", f"established={established_count}"]
    if args.league:
        title_parts.append(args.league)
    if args.position_group:
        title_parts.append(args.position_group)
    ax.set_title(" | ".join(title_parts), fontsize=13)
    ax.set_xlabel("Player observation index")
    ax.set_ylabel(args.metric)
    ax.grid(True, axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    handles = [
        plt.Line2D([0], [0], marker="o", color="w", label="not established", markerfacecolor="#b8c0cc", markersize=8),
        plt.Line2D([0], [0], marker="o", color="w", label="established", markerfacecolor="#c51b29", markersize=8),
        plt.Line2D([0], [0], marker="o", color="w", label="larger dot = more minutes", markerfacecolor="#777777", markersize=12, alpha=0.72),
    ]
    if show_next:
        handles.append(plt.Line2D([0], [0], marker="x", color="#111111", label="first later top-5 season", markersize=8, linestyle="None"))
    ax.legend(handles=handles, frameon=False, loc="best")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    parts = [safe_name(args.metric)]
    if args.league:
        parts.append(safe_name(args.league))
    if args.position_group:
        parts.append(safe_name(args.position_group))
    stem = "_".join(parts) + "_scatter"
    png_path = args.output_dir / f"{stem}.png"
    csv_path = args.output_dir / f"{stem}_plotted_rows.csv"
    fig.tight_layout()
    fig.savefig(png_path, dpi=180)
    plt.close(fig)

    export_columns = [
        "player_index", "transfermarktId", "firstName", "lastName", "season",
        "competitionName", "positionGroup", "position", args.metric,
        "established", "minutes_played", "next_top5_season",
        "next_top5_competition", f"next_top5_{args.metric}",
    ]
    plot_df[[c for c in export_columns if c in plot_df.columns]].to_csv(csv_path, index=False)

    print(f"wrote: {png_path}")
    print(f"wrote: {csv_path}")
    print(f"rows plotted: {len(plot_df):,}")


if __name__ == "__main__":
    main()
