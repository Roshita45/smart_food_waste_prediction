"""Weekday and waste-analysis helpers."""

import pandas as pd

WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def weekday_summary(data, food_item=None, venue_type=None):
    """Return average prepared, consumed, and wasted quantities by weekday."""
    filtered = data.copy()
    if food_item:
        filtered = filtered[filtered["food_item"].str.casefold() == food_item.casefold()]
    if venue_type:
        filtered = filtered[filtered["venue_type"] == venue_type]

    if filtered.empty:
        return []

    grouped = filtered.groupby("day_of_week", as_index=False).agg(
        average_prepared=("quantity_prepared", "mean"),
        average_consumed=("quantity_consumed", "mean"),
        average_wasted=("quantity_wasted", "mean"),
        record_count=("quantity_wasted", "count"),
    )
    grouped["day_of_week"] = pd.Categorical(
        grouped["day_of_week"], categories=WEEKDAY_ORDER, ordered=True
    )
    grouped = grouped.sort_values("day_of_week")
    return [
        {
            "day": row.day_of_week,
            "average_prepared": round(float(row.average_prepared), 2),
            "average_consumed": round(float(row.average_consumed), 2),
            "average_wasted": round(float(row.average_wasted), 2),
            "record_count": int(row.record_count),
        }
        for row in grouped.itertuples()
    ]
