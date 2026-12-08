"""Flask application: API backend and frontend routes for food demand prediction."""

from pathlib import Path
import io
import sqlite3
import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file
from data_analysis import weekday_summary
from prediction import build_prediction_features, make_recommendation

ROOT = Path(__file__).parent
DATABASE = ROOT / "instance" / "food_waste.db"
DATA_FILE = ROOT / "data" / "food_waste_data.csv"
MODEL_FILE = ROOT / "models" / "food_demand_model.joblib"

app = Flask(__name__)


def get_connection():
    """Open a SQLite connection and return rows by column name."""
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    """Create the records table and load demo records once, if the table is empty."""
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                day_of_week TEXT NOT NULL,
                venue_type TEXT NOT NULL,
                food_item TEXT NOT NULL,
                unit TEXT NOT NULL,
                attendance INTEGER NOT NULL,
                weather TEXT NOT NULL,
                is_holiday INTEGER NOT NULL DEFAULT 0,
                quantity_prepared REAL NOT NULL,
                quantity_consumed REAL NOT NULL,
                quantity_wasted REAL NOT NULL
            )
        """)
        count = connection.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        if count == 0 and DATA_FILE.exists():
            demo = pd.read_csv(DATA_FILE)
            demo.to_sql("records", connection, if_exists="append", index=False)


def get_history():
    """Return all saved records as a DataFrame."""
    with get_connection() as connection:
        return pd.read_sql_query("SELECT * FROM records ORDER BY date", connection)


def get_model_bundle():
    """Load the trained model or return a helpful error if training has not run."""
    if not MODEL_FILE.exists():
        return None
    return joblib.load(MODEL_FILE)


@app.route("/")
def home():
    """Serve the single-page dashboard."""
    return render_template("index.html")


@app.get("/api/foods")
def foods():
    """Return known food items and their units."""
    history = get_history()
    if history.empty:
        return jsonify([])
    unique = history[["food_item", "unit"]].drop_duplicates().sort_values("food_item")
    return jsonify(unique.to_dict(orient="records"))


@app.get("/api/records")
def records():
    """Return recent food records."""
    history = get_history().tail(500)
    return jsonify(history.to_dict(orient="records"))


@app.post("/api/records")
def add_record():
    """Validate and save a daily record."""
    payload = request.get_json(silent=True) or {}
    required = [
        "date", "venue_type", "food_item", "unit", "attendance", "weather",
        "quantity_prepared", "quantity_consumed"
    ]
    missing = [field for field in required if payload.get(field) in (None, "")]
    if missing:
        return jsonify({"error": "Missing fields: " + ", ".join(missing)}), 400

    try:
        attendance = int(payload["attendance"])
        prepared = float(payload["quantity_prepared"])
        consumed = float(payload["quantity_consumed"])
        if attendance < 0 or prepared < 0 or consumed < 0 or consumed > prepared:
            raise ValueError("Quantities must be non-negative and consumed cannot exceed prepared.")
        
        # Compute day_of_week and wastage to keep the record consistent with the CSV schema.
        day_of_week = pd.Timestamp(payload["date"]).day_name()
        wasted = prepared - consumed
        
        with get_connection() as connection:
            connection.execute("""
                INSERT INTO records
                (date, day_of_week, venue_type, food_item, unit, attendance, weather, is_holiday,
                 quantity_prepared, quantity_consumed, quantity_wasted)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload["date"], day_of_week, payload["venue_type"],
                payload["food_item"].strip(), payload["unit"], attendance,
                payload["weather"], int(bool(payload.get("is_holiday", False))),
                prepared, consumed, wasted
            ))
        return jsonify({"message": "Record saved.", "quantity_wasted": round(wasted, 2)}), 201
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400


@app.post("/api/predict")
def predict():
    """Predict consumption for one or more food items."""
    payload = request.get_json(silent=True) or {}
    required = ["target_date", "venue_type", "attendance", "food_items"]
    missing = [field for field in required if not payload.get(field)]
    if missing:
        return jsonify({"error": "Missing fields: " + ", ".join(missing)}), 400

    bundle = get_model_bundle()
    if bundle is None:
        return jsonify({"error": "Model not found. Run `python train_model.py` first."}), 503

    try:
        attendance = int(payload["attendance"])
        if attendance < 0:
            raise ValueError("Attendance cannot be negative.")
        history = get_history()
        results = []
        for selected in payload["food_items"]:
            item_name = selected.get("food_item", "").strip()
            unit = selected.get("unit", "kg")
            if not item_name:
                continue
            features = build_prediction_features(
                history, payload["venue_type"], item_name, attendance,
                payload["target_date"], payload.get("weather", "Sunny"),
                payload.get("is_holiday", False)
            )
            recommendation = make_recommendation(
                bundle, features, payload.get("safety_buffer_percent", 10)
            )
            recommendation.update({"food_item": item_name, "unit": unit})
            results.append(recommendation)
        if not results:
            return jsonify({"error": "Choose at least one food item."}), 400
        return jsonify({"target_date": payload["target_date"], "results": results})
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400


@app.get("/api/weekday-analysis")
def weekday_analysis():
    """Return weekday averages for a selected food and venue."""
    summary = weekday_summary(
        get_history(), request.args.get("food_item"), request.args.get("venue_type")
    )
    highest = max(summary, key=lambda row: row["average_wasted"]) if summary else None
    return jsonify({"days": summary, "highest_waste_day": highest})


@app.get("/api/dashboard")
def dashboard():
    """Return key totals and overall waste percentage."""
    history = get_history()
    if history.empty:
        return jsonify({"total_prepared": 0, "total_consumed": 0, "total_wasted": 0,
                        "waste_percent": 0, "record_count": 0})
    prepared = float(history["quantity_prepared"].sum())
    consumed = float(history["quantity_consumed"].sum())
    wasted = float(history["quantity_wasted"].sum())
    return jsonify({
        "total_prepared": round(prepared, 2),
        "total_consumed": round(consumed, 2),
        "total_wasted": round(wasted, 2),
        "waste_percent": round((wasted / prepared * 100) if prepared else 0, 2),
        "record_count": int(len(history))
    })


@app.get("/api/export")
def export_records():
    """Download all saved records as a CSV file."""
    history = get_history()
    output = io.BytesIO()
    history.to_csv(output, index=False)
    output.seek(0)
    return send_file(output, mimetype="text/csv", as_attachment=True,
                     download_name="food_waste_records.csv")


initialize_database()

if __name__ == "__main__":
    if not MODEL_FILE.exists():
        print("Model file is missing. Run `python train_model.py` before predicting.")
    app.run(debug=True)