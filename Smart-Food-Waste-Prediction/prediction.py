"""Prediction and food-preparation recommendation helpers."""

from datetime import datetime
import numpy as np
import pandas as pd


def build_prediction_features(history, venue_type, food_item, attendance, target_date,
                              weather, is_holiday):
    """Create model features using only records dated before the target date."""
    target = pd.Timestamp(target_date)
    relevant = history[
        (history["venue_type"] == venue_type)
        & (history["food_item"].str.casefold() == food_item.casefold())
        & (pd.to_datetime(history["date"]) < target)
    ].sort_values("date")

    consumed = relevant["quantity_consumed"].astype(float).tolist()
    previous_day = consumed[-1] if consumed else np.nan
    same_weekday = [
        float(row["quantity_consumed"])
        for _, row in relevant.iterrows()
        if pd.Timestamp(row["date"]).weekday() == target.weekday()
    ]
    last_week_same_day = same_weekday[-1] if same_weekday else np.nan
    recent_average = float(np.mean(consumed[-7:])) if consumed else np.nan

    # Use a broader item average only when a venue/food pair has no history.
    item_history = history[
        (history["food_item"].str.casefold() == food_item.casefold())
        & (pd.to_datetime(history["date"]) < target)
    ]
    item_average = float(item_history["quantity_consumed"].mean()) if not item_history.empty else 0.0
    fallback = item_average
    return {
        "venue_type": venue_type,
        "food_item": food_item,
        "weather": weather,
        "attendance": int(attendance),
        "weekday_number": target.weekday(),
        "month": target.month,
        "is_holiday": int(bool(is_holiday)),
        "previous_day_consumption": previous_day if not np.isnan(previous_day) else fallback,
        "same_weekday_last_week": last_week_same_day if not np.isnan(last_week_same_day) else fallback,
        "recent_average_consumption": recent_average if not np.isnan(recent_average) else fallback,
        "history_count": len(consumed),
        "fallback_average": fallback,
    }


def make_recommendation(model_bundle, features, safety_buffer_percent=10):
    """Predict consumption and add a safety buffer to recommend preparation quantity."""
    model = model_bundle["model"]
    feature_columns = model_bundle["features"]
    row = pd.DataFrame([{key: features[key] for key in feature_columns}])
    predicted = max(0.0, float(model.predict(row)[0]))

    # A small-history item should not be presented as a highly reliable ML forecast.
    if features["history_count"] < 7 and features["fallback_average"] > 0:
        predicted = max(predicted, features["fallback_average"] * 0.90)

    buffer_fraction = max(0.0, min(float(safety_buffer_percent), 50.0)) / 100.0
    recommended = predicted * (1.0 + buffer_fraction)
    estimated_leftover = max(0.0, recommended - predicted)
    return {
        "predicted_consumption": round(predicted, 2),
        "recommended_preparation": round(recommended, 2),
        "estimated_leftover": round(estimated_leftover, 2),
        "safety_buffer_percent": round(buffer_fraction * 100, 1),
        "history_count": features["history_count"],
        "limited_history": features["history_count"] < 7,
    }
