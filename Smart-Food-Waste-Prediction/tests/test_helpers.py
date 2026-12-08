"""Small tests for the project's analysis and recommendation calculations."""

import pandas as pd
from data_analysis import weekday_summary


def test_weekday_summary_finds_highest_waste_day():
    sample = pd.DataFrame([
        {"day_of_week": "Monday", "food_item": "Rice", "venue_type": "College Canteen",
         "quantity_prepared": 10, "quantity_consumed": 8, "quantity_wasted": 2},
        {"day_of_week": "Friday", "food_item": "Rice", "venue_type": "College Canteen",
         "quantity_prepared": 12, "quantity_consumed": 7, "quantity_wasted": 5},
    ])
    result = weekday_summary(sample, "Rice", "College Canteen")
    assert result[0]["day"] == "Monday"
    assert result[1]["day"] == "Friday"
    assert result[1]["average_wasted"] == 5
