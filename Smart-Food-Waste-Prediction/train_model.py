"""Train and evaluate the food demand model using a chronological split."""

from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from data_preprocessing import load_dataset, add_history_features

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "food_demand_model.joblib"

CATEGORICAL_FEATURES = ["venue_type", "food_item", "weather"]
NUMERIC_FEATURES = [
    "attendance", "weekday_number", "month", "is_holiday",
    "previous_day_consumption", "same_weekday_last_week",
    "recent_average_consumption",
]
FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def main():
    """Build the pipeline, evaluate on later dates, and save the fitted model."""
    data = add_history_features(load_dataset())
    data["weekday_number"] = data["date"].dt.weekday
    data["month"] = data["date"].dt.month
    data = data.dropna(subset=FEATURES + ["quantity_consumed"]).sort_values("date")

    # Split by date to avoid training on future rows and testing on past rows.
    split_date = data["date"].quantile(0.80)
    train = data[data["date"] <= split_date]
    test = data[data["date"] > split_date]

    preprocessing = ColumnTransformer(
        transformers=[
            ("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ("numbers", "passthrough", NUMERIC_FEATURES),
        ]
    )
    pipeline = Pipeline(steps=[
        ("preprocessing", preprocessing),
        ("regressor", RandomForestRegressor(
            n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=-1
        )),
    ])
    pipeline.fit(train[FEATURES], train["quantity_consumed"])

    predictions = pipeline.predict(test[FEATURES])
    mae = mean_absolute_error(test["quantity_consumed"], predictions)
    r2 = r2_score(test["quantity_consumed"], predictions)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": pipeline, "features": FEATURES}, MODEL_PATH)

    print("Model training complete.")
    print(f"Training rows: {len(train):,} | Test rows: {len(test):,}")
    print(f"MAE: {mae:.2f} (average absolute error in the item's unit)")
    print(f"R²: {r2:.3f}")
    print(f"Saved model to: {MODEL_PATH}")


if __name__ == "__main__":
    main()
