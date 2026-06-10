"""Expected aggregation plan for combining player seasons.

Edit `COLUMN_AGGREGATION_OVERRIDES` first when a specific column needs a
different treatment. The fallback rules below cover the metric families.
Run this file to print the resolved strategy for every column.
"""

from __future__ import annotations


ALL_COLUMNS = [
    "playerId",
    "transfermarktId",
    "firstName",
    "lastName",
    "dateOfBirth",
    "height",
    "nationality",
    "mainPosition",
    "positionGroup",
    "season",
    "competitionName",
    "is_bundesliga",
    "position",
    "squadId",
    "teamName",
    "minutes_played",
    "matches_played",
    "total_injury_days",
    "ADDED_OPPONENTS_WITHOUT_SHOTS_AT_GOAL", #?
    "AERIAL_DUELS_NUMBER", #adjust for 90 
    "AERIAL_DUELS_NUMBER_IN_PACKING_ZONE_CB", #adjust for 90 
    "AVAILABILITY_BTL_SCORE", 
    "AVAILABILITY_FDR_SCORE",
    "AVAILABILITY_IN_THE_BOX_SCORE",
    "AVAILABILITY_OUT_WIDE_SCORE",
    "BLOCK_SCORE",
    "CHIPPED_PASS_SCORE",
    "CLEARANCE_SCORE",
    "CLOSE_RANGE_SHOT_SCORE",
    "CORNER_SCORE",
    "DEFENSIVE_HEADER_SCORE",
    "DEFENSIVE_IMPECT_SCORE_PACKING",
    "DEFENSIVE_IMPECT_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_FOULS_AND_SET_PIECES_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_FOULS_AND_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_FOULS_AND_SHOTS_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_FOULS_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_SET_PIECES_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "DEFENSIVE_IMPECT_WITHOUT_SHOTS_SCORE_PXT",
    "DEFENSIVE_POSITIONAL_PLAY_SCORE_PACKING",
    "DEF_PXT",
    "DEF_PXT_PASS_DELTA_DEFEND",
    "DEVIATION_BYPASSED_DEFENDERS", #?
    "DEVIATION_CHANCES", #?
    "DIAGONAL_PASS_SCORE",
    "DRIBBLE_SCORE",
    "FOOT_USAGE_RATIO_LEFT", # How is ratio not 1 in total?
    "FOOT_USAGE_RATIO_RIGHT", # How is ratio not 1 in total?
    "FREE_KICK_SCORE",
    "GK_CAUGHT_AND_PUNCHED_HIGH_BALLS_PERCENT",
    "GK_CAUGHT_HIGH_BALLS_PERCENT",
    "GK_DEFENSIVE_TOUCHES_OUTSIDE_OWN_BOX", # adjust for 90 
    "GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION1V1_AGAINST_GK_SHOT_RATIO", #?
    "GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION_CLOSE_RANGE_SHOT_RATIO", #?
    "GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION_HEADER_SHOT_RATIO", #?
    "GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION_LONG_RANGE_SHOT_RATIO", #?
    "GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION_MID_RANGE_SHOT_RATIO", #?
    "GK_PREVENTED_GOALS_TOTAL_POSTSHOT_XG", #?
    "GK_PREVENTED_GOALS_TOTAL_POSTSHOT_XG_PERCENT", #?
    "GK_PREVENTED_GOALS_TOTAL_SHOT_XG", #?
    "GK_PREVENTED_GOALS_TOTAL_SHOT_XG_PERCENT", #?
    "GK_SUCCESSFUL_LAUNCHES_PERCENT", #?
    "GOAL_KICK_SCORE", 
    "GROUND_DUEL_SCORE", 
    "HEADER_SHOT_SCORE", 
    "HIGH_CROSS_SCORE", 
    "HOLD_UP_PLAY_SCORE", 
    "IMPECT_SCORE_PACKING", #?
    "IMPECT_SCORE_PXT", #?
    "IMPECT_SCORE_WITHOUT_GOALS_PACKING",
    "IMPECT_SCORE_WITH_POSTSHOT_XG_PACKING",
    "IMPECT_WITHOUT_FOULS_AND_SET_PIECES_SCORE_PXT",
    "IMPECT_WITHOUT_FOULS_AND_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "IMPECT_WITHOUT_FOULS_AND_SHOTS_SCORE_PXT",
    "IMPECT_WITHOUT_FOULS_SCORE_PXT",
    "IMPECT_WITHOUT_SET_PIECES_SCORE_PXT",
    "IMPECT_WITHOUT_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "IMPECT_WITHOUT_SHOTS_SCORE_PXT",
    "INTERCEPTION_SCORE",
    "INTERVENTIONS_SCORE_PACKING",
    "LONG_RANGE_SHOT_SCORE",
    "LOOSE_BALL_REGAIN_SCORE",
    "LOW_CROSS_SCORE",
    "LOW_PASS_SCORE",
    "MID_RANGE_SHOT_SCORE",
    "NUMBER_OF_GROUND_DUELS",
    "OFFENSIVE_HEADER_SCORE",
    "OFFENSIVE_IMPECT_SCORE_PACKING",
    "OFFENSIVE_IMPECT_SCORE_PXT",
    "OFFENSIVE_IMPECT_SCORE_WITHOUT_GOALS_PACKING",
    "OFFENSIVE_IMPECT_SCORE_WITH_POSTSHOT_XG_PACKING",
    "OFFENSIVE_IMPECT_WITHOUT_FOULS_AND_SET_PIECES_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_FOULS_AND_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_FOULS_AND_SHOTS_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_FOULS_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_SET_PIECES_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_SHOTS_AND_SET_PIECES_SCORE_PXT",
    "OFFENSIVE_IMPECT_WITHOUT_SHOTS_SCORE_PXT",
    "ONE_VS_ONE_AGAINST_GK_SCORE",
    "OPEN_GOAL_SHOT_SCORE",
    "PASSING_ACCURACY_OVER_EXPECTED",
    "PASS_COMPLETION_OVER_EXPECTED",
    "PENALTY_SCORE",
    "PROGRESSION_SCORE_PACKING",
    "PXT",
    "PXT_BALL_WIN_DELTA_ATTACK",
    "PXT_BALL_WIN_DELTA_DEFEND",
    "PXT_PASS_DELTA_ATTACK",
    "RATIO_ADDED_OPPONENTS",
    "RATIO_ADDED_TEAMMATES",
    "RATIO_ADDED_TEAMMATES_DEFENDERS",
    "RATIO_AERIAL_DUELS",
    "RATIO_AERIAL_DUELS_DEFENSIVE",
    "RATIO_AERIAL_DUELS_OFFENSIVE",
    "RATIO_GOALS_POSTSHOT_XG",
    "RATIO_GOALS_SHOT_XG",
    "RATIO_GROUND_DUELS",
    "RATIO_GROUND_DUELS_DEFENSIVE",
    "RATIO_GROUND_DUELS_OFFENSIVE",
    "RATIO_MINUTES_PER_ASSIST",
    "RATIO_MINUTES_PER_GOAL",
    "RATIO_MINUTES_PER_SHOT_XG",
    "RATIO_PACKING_XG_PER_PACKING_NSXG_PASSIVE",
    "RATIO_PASSING_ACCURACY",
    "RATIO_PASSING_ACCURACY_BY_FOOT_LEFT",
    "RATIO_PASSING_ACCURACY_BY_FOOT_RIGHT",
    "RATIO_POSTSHOT_XG_SHOT_XG",
    "RATIO_REMOVED_OPPONENTS",
    "RATIO_REMOVED_OPPONENTS_DEFENDERS",
    "RATIO_REVERSE_PLAY_ADDED_OPPONENTS",
    "RATIO_SHOTS_ON_TARGET",
    "RATIO_SHOTS_PER_GOAL",
    "RECEIVING_SCORE_PACKING",
    "SCORER_SCORE",
    "SHORT_AERIAL_PASS_SCORE",
    "SUCCESSFUL_PASSES_CLEAN", #adjust for 90 
    "SUFFERED_BYPASSED_OPPONENTS",
    "THROW_IN_SCORE",
    "TOTAL_TOUCHES", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_AM", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_CB", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_CM", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_DM", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_FBL", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_FBR", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IB", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IBWL", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_IBWR", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_WL", #adjust for 90 
    "TOTAL_TOUCHES_IN_PACKING_ZONE_WR", #adjust for 90 
    "UNSUCCESSFUL_PASSES_CLEAN", #adjust for 90 
    "injury_days_in_season_window",
    "percentage_missed",
    "minutes_missed",
    "established",
    "top_5_league",
    "good_transfer",
]


# Strategy labels:
# - first: stable identity value, keep first non-null value
# - latest: keep the value from the latest season
# - unique_list: keep sorted unique values
# - min/max: earliest/latest numeric value
# - sum: additive season totals
# - max: binary ever-happened flag
# - mean: plain average
# - minutes_weighted_mean: weight by played_minutes, i.e. minutes_played / 60
# - recompute_after_aggregation: do not aggregate directly; derive from totals
# - target_max: label/target, keep 1 if it happened anywhere in grouped rows


COLUMN_AGGREGATION_OVERRIDES = {
    "playerId": "first",
    "transfermarktId": "first",
    "firstName": "first",
    "lastName": "first",
    "dateOfBirth": "first",
    "height": "first",
    "nationality": "first",
    "mainPosition": "latest",
    "positionGroup": "latest",
    "season": "latest",
    "competitionName": "latest",
    "is_bundesliga": "max",
    "position": "latest",
    "squadId": "latest",
    "teamName": "latest",
    "minutes_played": "mean",
    "matches_played": "mean",
    "total_injury_days": "sum_or_replace_with_injury_days_in_season_window",
    "injury_days_in_season_window": "mean",
    "percentage_missed": "mean",
    "minutes_missed": "mean",
    "established": "max",
    "top_5_league": "max",
    "good_transfer": "target_max",
}


MEAN_COLUMNS = {
    "ADDED_OPPONENTS_WITHOUT_SHOTS_AT_GOAL",
    "AERIAL_DUELS_NUMBER",
    "AERIAL_DUELS_NUMBER_IN_PACKING_ZONE_CB",
    "GK_DEFENSIVE_TOUCHES_OUTSIDE_OWN_BOX",
    "GK_PREVENTED_GOALS_TOTAL_POSTSHOT_XG",
    "GK_PREVENTED_GOALS_TOTAL_SHOT_XG",
    "NUMBER_OF_GROUND_DUELS",
    "SUCCESSFUL_PASSES_CLEAN",
    "SUFFERED_BYPASSED_OPPONENTS",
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
}


def expected_aggregation(column: str) -> str:
    if column in COLUMN_AGGREGATION_OVERRIDES:
        return COLUMN_AGGREGATION_OVERRIDES[column]
    if column in MEAN_COLUMNS:
        return "mean"
    if column.startswith("RATIO_"):
        return "minutes_weighted_mean_or_recompute_if_components_exist"
    if column.startswith("GK_PREVENTED_GOALS_POST_SHOT_XG_BY_ACTION"):
        return "minutes_weighted_mean"
    if column.startswith("FOOT_USAGE_RATIO_"):
        return "minutes_weighted_mean"
    if column.startswith("GK_") and column.endswith("_PERCENT"):
        return "minutes_weighted_mean"
    if "_SCORE" in column:
        return "minutes_weighted_mean"
    if "_IMPECT" in column or column.startswith("IMPECT_"):
        return "minutes_weighted_mean"
    if column == "PXT" or column.startswith("PXT_") or column.startswith("DEF_PXT"):
        return "minutes_weighted_mean"
    if column.startswith("DEVIATION_"):
        return "minutes_weighted_mean"
    if column.endswith("_PERCENT"):
        return "minutes_weighted_mean"
    if column.endswith("_OVER_EXPECTED"):
        return "minutes_weighted_mean"
    return "review_manually"


COLUMN_AGGREGATIONS = {
    column: expected_aggregation(column)
    for column in ALL_COLUMNS
}


def print_plan() -> None:
    width = max(len(column) for column in COLUMN_AGGREGATIONS)
    for column, strategy in COLUMN_AGGREGATIONS.items():
        print(f"{column:<{width}}  {strategy}")


if __name__ == "__main__":
    print_plan()
