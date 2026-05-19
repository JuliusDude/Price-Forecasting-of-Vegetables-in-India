import os
import sys
import pickle
import pandas as pd
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))

from national_utils import MODEL_DIR

def main():
    model_path = MODEL_DIR / "best_arima_national.pkl"
    if not model_path.exists():
        print(f"Error: Model file not found at {model_path}")
        print("Please run train_national.py first to train the model.")
        sys.exit(1)
        
    print(f"Loading model from {model_path}...")
    with open(model_path, "rb") as f:
        data = pickle.load(f)
        
    result = data["result"]
    order = data["order"]
    series_end = data["series_end"]
    
    print(f"Model Order: ARIMA{order}")
    print(f"End of training data: {series_end.date()}")
    
    # predictions
    steps_ahead = [1,51,101]
    max_step = max(steps_ahead)
    
    # We can get forecasts up to max_step
    forecast = result.forecast(steps=max_step)
    
    print("\n--- Predictions ---")
    for step in steps_ahead:
        # forecast index is a DateTimeIndex if the original series was a DateTimeIndex
        # forecast is a Series
        pred_value = forecast.iloc[step - 1] 
        pred_date = series_end + pd.Timedelta(days=step)
        print(f"+{step:^3} days ({pred_date.date()}): Rs. {pred_value:.2f} / Quintal")
        
if __name__ == "__main__":
    main()
