# Threshold Analyse

This project builds and explores a player-season dataset for finding threshold-style signals in players who move into the Bundesliga.

The current workflow starts from a frozen analysis base, rebuilds a cleaned experiment file, scans single-metric thresholds by league and position group, and provides plotting tools to compare pre-transfer values with later top-5/Bundesliga outcomes.

## Folder Structure

```text
data/
  player_season_impect_analysis_base.parquet   frozen base file; do not edit
  player_season_impect_experiment.parquet      current experiment dataset
  player_season_impect_experiment.csv          CSV copy of the experiment dataset
  positionscore_22mai.parquet                  reference/source artifact

outputs/
  threshold_separator_scan_results.csv         ranked threshold scan output
  latest_pre_bundesliga_league_audit.csv       selected pre-Bundesliga league per player
  extreme_metric_outliers_removed.csv          metric cells nulled as obvious outliers
  plots/                                       generated metric plots

notebooks/
  metric_scatter_explorer.ipynb                interactive metric plotting notebook

scripts/
  rebuild_experiment_from_base.py              full reproducible rebuild pipeline
  threshold_separator_scan.py                  one-metric threshold scanner
  plot_metric_scatter.py                       CLI plot generator
  column_aggregation_plan.py                   expected multi-season aggregation rules
  legacy/                                      older step-by-step scripts kept for reference
```

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

The main dependencies are:

```text
pandas
pyarrow
matplotlib
numpy
```

## Main Dataset

The experiment file is:

```text
data/player_season_impect_experiment.parquet
```

There is also a CSV copy for quick inspection:

```text
data/player_season_impect_experiment.csv
```

The frozen base is:

```text
data/player_season_impect_analysis_base.parquet
```

Treat the base as immutable. Rebuild the experiment from it whenever the pipeline logic changes.

## Core Feature Definitions

`minutes_played`

Converted to actual minutes. The original source values behaved like seconds, so the rebuild keeps:

```text
minutes_played_original_seconds
```

`percentage_missed`

Estimated share of a 34-game season missed due to injury-date overlap. Injury spells are clipped to the season window.

`minutes_missed`

```text
percentage_missed / 100 * 34 * 90
```

`established`

Binary label:

```text
1 if:
  minutes_played + minutes_missed >= 0.4 * 34 * 90
  and minutes_missed <= minutes_played

0 otherwise
```

`top_5_league`

Binary flag for:

```text
1. Bundesliga
Premier League
Ligue 1
Serie A
LaLiga / La Liga / Primera División
```

`good_transfer`

Binary target-like flag for rows before the player's Bundesliga move when the player later becomes established in a top-5 league.

## Rebuild Pipeline

Run:

```bash
python scripts/rebuild_experiment_from_base.py
```

This rebuilds:

```text
data/player_season_impect_experiment.parquet
data/player_season_impect_experiment.csv
outputs/latest_pre_bundesliga_league_audit.csv
outputs/extreme_metric_outliers_removed.csv
```

The rebuild does the following:

1. Starts from `data/player_season_impect_analysis_base.parquet`.
2. Keeps only the latest pre-Bundesliga league for each player.
3. Keeps Bundesliga outcome rows.
4. Converts `minutes_played` to actual minutes.
5. Recomputes `established`.
6. Applies the 450-minute filter only to non-Bundesliga rows.
7. Adds `_PER90` versions of selected count metrics.
8. Drops the raw count versions where `_PER90` exists.
9. Nulls obvious extreme metric outlier cells and writes an audit CSV.

Important minute rule:

```text
Bundesliga rows are kept even below 450 minutes.
Non-Bundesliga rows must have minutes_played > 450.
```

## Threshold Scan

Run:

```bash
python scripts/threshold_separator_scan.py
```

Output:

```text
outputs/threshold_separator_scan_results.csv
```

The scanner:

- Uses `established` as the target.
- Scans only rows outside `1. Bundesliga`.
- Groups by:

```text
competitionName
positionGroup
```

- Tests every numeric metric in both directions:

```text
high_good: metric >= threshold predicts established
low_good:  metric < threshold predicts established
```

- Keeps only the best threshold per:

```text
competitionName + positionGroup + column
```

The score balances positive and negative purity equally:

```text
NEGATIVE_PURITY_WEIGHT = 0.5
POSITIVE_PURITY_WEIGHT = 0.5
```

## Plotting

Notebook:

```text
notebooks/metric_scatter_explorer.ipynb
```

CLI:

```bash
python scripts/plot_metric_scatter.py --metric minutes_played --league "2. Bundesliga" --position-group attacker
```

Plot encoding:

```text
x-axis: player observation index
y-axis: selected metric
dot color: established
dot size: minutes_played
X marker: same player's first later top-5 season value for the same metric
```

For later top-5 season aggregation:

- Additive metrics like `minutes_played` and `matches_played` are summed.
- Other metrics are minutes-weighted.

Generated plots and plotted-row CSVs go to:

```text
outputs/plots/
```

## Outlier Handling

Extreme metric values are nulled, not row-deleted.

Audit file:

```text
outputs/extreme_metric_outliers_removed.csv
```

The current rule is a conservative IQR rule:

```text
value < Q1 - 10 * IQR
value > Q3 + 10 * IQR
```

Excluded from outlier nulling:

```text
ids
binary labels
minutes_played_original_seconds
```

## Aggregating Seasons

Expected aggregation rules live in:

```text
scripts/column_aggregation_plan.py
```

Run:

```bash
python scripts/column_aggregation_plan.py
```

It prints the expected aggregation strategy for every column.

## Recommended Workflow

After changing any pipeline rule:

```bash
python scripts/rebuild_experiment_from_base.py
python scripts/threshold_separator_scan.py
```

Then inspect:

```text
outputs/threshold_separator_scan_results.csv
notebooks/metric_scatter_explorer.ipynb
```
