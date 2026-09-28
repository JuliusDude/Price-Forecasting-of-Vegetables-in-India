import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import joblib
import numpy as np
from pathlib import Path
from tensorflow.keras.models import load_model

from utils.data_loader import load_series, create_sequences

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "best_lstm.keras"

SEQ_LENGTH = 30


def main():
    model = load_model(MODEL_PATH)

    scaled_data, df = load_series()

    X, y = create_sequences(scaled_data, SEQ_LENGTH)

    latest_sequence = X[-1].reshape(1, SEQ_LENGTH, 1)

    prediction = model.predict(latest_sequence)

    scaler = joblib.load(Path(__file__).resolve().parent / "data" / "processed" / "scaler.pkl")

    predicted_price = scaler.inverse_transform(prediction)

    print(f"\nNext Day Predicted Price: Rs.{predicted_price[0][0]:.2f}")


if __name__ == "__main__":
    main()