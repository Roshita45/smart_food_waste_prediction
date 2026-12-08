# Smart Food Waste Prediction System

A beginner-friendly, full-stack AI/ML project that forecasts food demand for **college canteens, hostel messes, and restaurants**. It compares weekday patterns, estimates leftovers, and adds a configurable safety buffer to reduce the risk of food shortages.

> **Dataset notice:** `data/food_waste_data.csv` is synthetic demonstration data generated for this project. It is not real data from a college, hostel, or restaurant. Replace it with verified local records before making operational decisions.

## Features

- Food-item-level demand predictions (rice, dal, sambar, chapati, idli, curry, biryani, curd, plus custom items).
- Supports different measurement units: kg, litres (`L`), and pieces.
- Venue types: college canteen, hostel mess, and restaurant.
- Manual daily record entry, stored in SQLite.
- Weekday comparison: average prepared, consumed, and wasted quantity for each food item.
- Identifies the weekday with the highest average waste.
- Forecasts next-day demand using historical consumption, attendance, weekday, weather, holiday flag, venue, and food item.
- Adds a configurable safety buffer and estimates expected leftover quantity.
- Dashboard charts, shortage-risk message, and CSV report download.
- Flask backend API and HTML/CSS/JavaScript frontend.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript, Chart.js |
| Backend | Python 3.15, Flask |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn RandomForestRegressor |
| Model storage | Joblib |
| Database | SQLite |

## Project structure

```text
Smart-Food-Waste-Prediction/
├── app.py
├── train_model.py
├── prediction.py
├── data_preprocessing.py
├── data_analysis.py
├── requirements.txt
├── README.md
├── data/
│   └── food_waste_data.csv
├── models/
│   └── food_demand_model.joblib       # created by train_model.py
├── instance/
│   └── food_waste.db                  # created automatically on first run
├── templates/
│   └── index.html
├── static/
│   ├── css/style.css
│   └── js/app.js
└── tests/
    └── test_helpers.py
```

## Run locally (Windows)

1. Install Python 3.15 (or 3.10+).
2. Extract the ZIP file.
3. Open Command Prompt or VS Code terminal inside the extracted project folder.
4. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Train the model:

   ```bash
   python train_model.py
   ```

7. Start the website:

   ```bash
   python app.py
   ```

8. Open the local address printed in the terminal (normally `http://127.0.0.1:5000`).

### Run on Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python train_model.py
python app.py
```

## How to use the website

1. Open the dashboard in your browser.
2. Choose the venue type (canteen, hostel, or restaurant).
3. Use **Add daily record** to enter the date, food item, attendance, prepared quantity, consumed quantity, weather, and holiday status.
4. Open **Predict demand**, select a date and food items, and enter expected attendance.
5. The app returns predicted consumption, recommended preparation, safety buffer, and estimated leftover.
6. Use **Weekday analysis** to compare Monday through Sunday for the selected food item.
7. Download the records as a CSV report.

## Prediction logic

The model is a `RandomForestRegressor`. It learns from these features:

- Venue type and food item.
- Expected attendance.
- Day of week and month.
- Holiday/special occasion indicator.
- Weather.
- Previous day's consumption for that item.
- Consumption on the same weekday in the previous week.
- Recent 7-record average consumption.

The model predicts **consumption**, not preparation. The application then calculates:

```text
Safety quantity = predicted consumption × safety buffer percentage
Recommended preparation = predicted consumption + safety quantity
Estimated leftover = max(0, recommended preparation - predicted consumption)
```

The safety buffer is configurable (default 10%). This buffer reduces shortage risk but does not guarantee that shortages can never happen. For better safety, use a higher buffer when attendance or demand is uncertain and review the prediction against real-world constraints. The application also displays a low-history warning when it has little relevant data.

## Model evaluation

`train_model.py` sorts records by date and uses an earlier period for training and a later period for testing. It reports:

- **MAE (Mean Absolute Error):** average absolute difference between predicted and actual consumption, in the target item's unit.
- **R²:** how much variation is explained by the model. It can be negative when predictions perform poorly on the test period.

Do not treat the sample model score as proof of real-world accuracy. Re-train with enough real records and evaluate it on future dates before relying on it.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard` | Dashboard summary |
| GET | `/api/foods` | Available food items |
| GET | `/api/records` | Historical records |
| POST | `/api/records` | Add a daily record |
| POST | `/api/predict` | Predict demand for selected food items |
| GET | `/api/weekday-analysis?food_item=Steamed%20Rice&venue_type=College%20Canteen` | Weekday comparison |
| GET | `/api/export` | Download records as CSV |

## Add your own food items

The food list is not fixed. When entering a record, type a new food name and select its unit (`kg`, `L`, or `pieces`). The model can use the item after enough historical records are available. For a new item with little or no history, the app uses a transparent baseline based on available records and flags the limited history.

## Important limitations

- The demo dataset is synthetic.
- Weather is entered manually; the app does not call a live weather service.
- Food demand differs by recipe, serving size, local habits, and venue. Record those factors consistently in a real deployment.
- A prediction is an estimate, not a guarantee. Keep staff review and a shortage buffer.
- This is a prototype for learning and hackathon demonstration, not a production food-safety or inventory-control system.

## Future improvements

- Integrate a live weather API.
- Add recipe/portion-size tracking and ingredient-level purchasing.
- Add user login and role-based access.
- Add alerts through email/SMS.
- Deploy the Flask app to a cloud platform.
