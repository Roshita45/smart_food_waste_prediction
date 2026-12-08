"""Data loading and preparation helpers for the food-waste project."""

from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "food_waste_data.csv"


def load_dataset(path=DATA_PATH):
    """Load the CSV and convert the date column to pandas datetime."""
    data = pd.read_csv(path)
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data = data.dropna(subset=["date", "food_item", "quantity_consumed"])
    return data.sort_values("date").reset_index(drop=True)


def add_history_features(data):
    """Add lag and rolling-average features separately for each venue and food."""
    data = data.sort_values("date").copy()
    group_columns = ["venue_type", "food_item"]
    grouped = data.groupby(group_columns, sort=False)["quantity_consumed"]
    data["previous_day_consumption"] = grouped.shift(1)
    data["same_weekday_last_week"] = grouped.shift(7)
    data["recent_average_consumption"] = (
        data.groupby(group_columns, sort=False)["quantity_consumed"]
        .transform(lambda values: values.shift(1).rolling(7, min_periods=1).mean())
    )
    # Early rows have no prior history; use the item's expanding historical average.
    item_mean = data.groupby(group_columns)["quantity_consumed"].transform(
        lambda values: values.shift(1).expanding().mean()
    )
    data["previous_day_consumption"] = data["previous_day_consumption"].fillna(item_mean)
    data["same_weekday_last_week"] = data["same_weekday_last_week"].fillna(item_mean)
    data["recent_average_consumption"] = data["recent_average_consumption"].fillna(item_mean)
    # The first record for a group has no history at all, so use its own target only as a
    # neutral fallback for training feature completeness. It is not used as a live prediction.
    for column in ["previous_day_consumption", "same_weekday_last_week", "recent_average_consumption"]:
        data[column] = data[column].fillna(data["quantity_consumed"])
    return data
