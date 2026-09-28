import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
test_lstm.py
============
Tests the trained LSTM model by predicting the next day's price.

Also generates a testing evaluation report with predictions
over the full test set for comprehensive accuracy assessment.

Outputs:
  output/testing_evaluation_report.txt
  output/testing_evaluation_report.csv

Usage:
  python test_lstm.py
"""

import sys
import joblib
import numpy as np
from pathlib import Path
from tensorflow.keras.models import load_model

# Add AI-MAKE root to path for evaluation_report module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from utils.data_loader import load_series, create_sequences
from utils.metrics import rmse, mae, mape
from evaluation_report import generate_testing_report

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "best_lstm.keras"
OUTPUT_DIR = BASE_DIR / "output"

# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — Test Parameters
# ══════════════════════════════════════════════════════════════════════════════
#
# SEQ_LENGTH: Must match the value used during training.
#   TUNE: Only change if you retrained with a different SEQ_LENGTH.
#
# TEST_FRACTION: Fraction of data used as test set.
#   TUNE: Must match training script's TEST_FRACTION for fair comparison.
#
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: Must match training SEQ_LENGTH
SEQ_LENGTH = 30

# TUNE: Must match training TEST_FRACTION
TEST_FRACTION = 0.2


def main():
    print("=" * 60)
    print("  LSTM Model Testing — TN Potato Price")
    print("=" * 60)

    model = load_model(MODEL_PATH)
    print(f"Loaded model from {MODEL_PATH}")

    scaled_data, df = load_series()

    X, y = create_sequences(scaled_data, SEQ_LENGTH)

    # Split to get the same test set as training
    n_test = int(len(X) * TEST_FRACTION)
    X_test = X[-n_test:]
    y_test = y[-n_test:]

    print(f"Test samples: {n_test}")

    # Predict next day price
    latest_sequence = X[-1].reshape(1, SEQ_LENGTH, 1)
    prediction = model.predict(latest_sequence)

    scaler = joblib.load(Path(__file__).resolve().parent / "data" / "processed" / "scaler.pkl")
    predicted_price = scaler.inverse_transform(prediction)
    print(f"\nNext Day Predicted Price: Rs.{predicted_price[0][0]:.2f}")

    # Full test set evaluation
    print("\n[Test]  Evaluating on full test set...")
    test_predictions = model.predict(X_test, verbose=0)

    y_test_inv = scaler.inverse_transform(y_test.reshape(-1, 1))
    pred_inv = scaler.inverse_transform(test_predictions.reshape(-1, 1))

    rmse_val = rmse(y_test_inv, pred_inv)
    mae_val = mae(y_test_inv, pred_inv)
    mape_val = mape(y_test_inv, pred_inv)

    print(f"  Test RMSE : {rmse_val:.2f}")
    print(f"  Test MAE  : {mae_val:.2f}")
    print(f"  Test MAPE : {mape_val:.2f}%")

    # ── Generate Testing Evaluation Report ──────────────────────────────────
    print("\n[Report]  Generating Testing Evaluation Report...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name="LSTM (Long Short-Term Memory)",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_test=y_test_inv.flatten(),
        y_pred_test=pred_inv.flatten(),
        hyperparams={
            "Sequence Length": SEQ_LENGTH,
            "Test Fraction": TEST_FRACTION,
            "Test Samples": n_test,
        },
        extra_info={
            "Next Day Prediction": f"Rs.{predicted_price[0][0]:.2f}",
            "Last Known Date": str(df["date"].iloc[-1]),
        },
    )

    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)


if __name__ == "__main__":
    main()