import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
train_lstm.py
=============
Trains an LSTM model on TN Potato price data.

Outputs:
  output/training_progress.gif   — animated training GIF (epoch-by-epoch)
  output/loss_curve.png          — training & validation loss curve
  output/predictions.png         — actual vs predicted on test set
  output/metrics.txt             — RMSE, MAE, MAPE
  output/model_summary.txt       — Keras model architecture
  output/training_evaluation_report.txt
  output/training_evaluation_report.csv
  output/testing_evaluation_report.txt
  output/testing_evaluation_report.csv
  output/train_vs_test_comparison.txt
  models/best_lstm.keras         — saved Keras model
"""

import sys
import numpy as np
from pathlib import Path
import tensorflow as tf

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping

from sklearn.model_selection import train_test_split
import joblib
import matplotlib.pyplot as plt
from PIL import Image

# Add AI-MAKE root to path for evaluation_report module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from utils.data_loader import load_series, create_sequences
from utils.metrics import rmse, mae, mape
from utils.plotting import plot_loss, plot_predictions
from evaluation_report import (
    generate_training_report, generate_testing_report, generate_comparison_report
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — LSTM Hyperparameters
# ══════════════════════════════════════════════════════════════════════════════
#
# SEQ_LENGTH (input sequence length):
#   Number of past time steps fed into the LSTM at each prediction.
#   TUNE: 10–60. Shorter (10–15) = fast training, captures recent patterns.
#   Longer (30–60) = more context, captures monthly cycles.
#   Must be much less than total data size.
#
# EPOCHS (training iterations):
#   Number of complete passes through the training data.
#   TUNE: 30–200. More epochs = better convergence but risk of overfitting.
#   Use EarlyStopping to auto-stop when validation loss plateaus.
#
# BATCH_SIZE (samples per gradient update):
#   TUNE: 16–128. Smaller (16) = noisier gradients but better generalisation.
#   Larger (64–128) = smoother training but may miss sharp patterns.
#
# LSTM UNITS (neurons per LSTM layer):
#   TUNE: 32–256. More units = more capacity but more parameters to overfit.
#   Start with 64, increase to 128 only if training RMSE is still high.
#
# DROPOUT (regularisation rate):
#   TUNE: 0.1–0.4. Higher dropout = more regularisation.
#   Use 0.2 as default. Increase to 0.3–0.4 if overfitting (train >> test).
#
# LEARNING RATE (via optimizer):
#   TUNE: Default Adam lr = 0.001. Try 0.0001 for slower, more careful learning.
#   Lower lr + more epochs often gives better results.
#
# VALIDATION_SPLIT (fraction held out during training):
#   TUNE: 0.1–0.2. Used for EarlyStopping and monitoring overfitting.
#
# EARLY_STOPPING_PATIENCE:
#   TUNE: 5–15. Lower = stops sooner (may underfit). Higher = trains longer.
#
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: Input sequence length (time steps). Try 10, 15, 30, 45, 60.
SEQ_LENGTH = 30

# TUNE: Number of training epochs. Increase to 100–200 for better convergence.
EPOCHS = 50

# TUNE: Batch size. Try 16 (more noise, better generalisation) or 64 (smoother).
BATCH_SIZE = 32

# TUNE: Test set fraction. 0.2 = 20% held out for testing.
TEST_FRACTION = 0.2

# TUNE: Fraction of training data used for validation (EarlyStopping monitor).
VALIDATION_SPLIT = 0.1

# TUNE: Number of epochs to wait before stopping when val_loss doesn't improve.
EARLY_STOPPING_PATIENCE = 10


class TrainingPlotCallback(tf.keras.callbacks.Callback):
    def __init__(self, X_test, y_test_inv, scaler, output_dir):
        super().__init__()
        self.X_test = X_test
        self.y_test_inv = y_test_inv
        self.scaler = scaler
        self.output_dir = output_dir
        self.frames_dir = output_dir / "frames"
        self.frames_dir.mkdir(exist_ok=True, parents=True)
        self.frame_paths = []

    def on_epoch_end(self, epoch, logs=None):
        preds = self.model.predict(self.X_test, verbose=0)
        preds_inv = self.scaler.inverse_transform(preds.reshape(-1, 1))

        plt.figure(figsize=(10, 5), facecolor='white')
        plt.plot(self.y_test_inv, label='Actual Price', color='#0066cc', linewidth=1.5)
        plt.plot(preds_inv, label=f'Predicted (Epoch {epoch+1})', color='#ff6600', linestyle='--')
        plt.title(f'LSTM Training Progress - Epoch {epoch+1}')
        plt.xlabel('Days')
        plt.ylabel('Price (Rs.)')
        plt.legend(loc="upper left")
        
        frame_path = self.frames_dir / f"epoch_{epoch+1:03d}.png"
        plt.savefig(frame_path, facecolor='white', edgecolor='none')
        plt.close()
        self.frame_paths.append(frame_path)

    def on_train_end(self, logs=None):
        if not self.frame_paths: return
        images = [Image.open(p) for p in self.frame_paths]
        gif_path = self.output_dir / "training_progress.gif"
        images[0].save(
            gif_path,
            save_all=True,
            append_images=images[1:],
            duration=400,
            loop=0
        )
        print(f"\nSaved training GIF to {gif_path}")


def build_model(input_shape):
    """
    Build the LSTM model architecture.

    ── TUNING NOTES ──────────────────────────────────────────────────────────
    Layer 1 (LSTM):
      TUNE: units=64 -> try 32, 128, or 256.
      return_sequences=True is needed when stacking LSTM layers.

    Layer 2 (Dropout):
      TUNE: rate=0.2 -> try 0.1 (less regularisation) or 0.3–0.4 (more).

    Layer 3 (LSTM):
      TUNE: units=64 -> should be ≤ Layer 1 units.
      This is the last LSTM layer, so return_sequences=False (default).

    Layer 4 (Dropout):
      TUNE: Same rate as Layer 2 usually works well.

    Layer 5 (Dense):
      TUNE: units=32 -> intermediate dense layer. Try 16 or 64.
      activation="relu" -> try "elu" for smoother gradients.

    Layer 6 (Dense):
      units=1, no activation -> outputs the price prediction (regression).

    Optimizer:
      TUNE: "adam" -> try Adam with custom lr: tf.keras.optimizers.Adam(learning_rate=0.0001)
      Try "rmsprop" for comparison.

    Loss:
      TUNE: "mse" -> try "mae" (mean absolute error) or "huber" for robustness.
    ──────────────────────────────────────────────────────────────────────────
    """
    model = Sequential([
        # TUNE: units=64 -> try 32, 128, 256 for different capacity levels
        LSTM(64, return_sequences=True, input_shape=input_shape),
        # TUNE: rate=0.2 -> try 0.1 (less regularisation) or 0.3 (more)
        Dropout(0.2),

        # TUNE: units=64 -> try 32 or 128
        LSTM(64),
        # TUNE: rate=0.2 -> try 0.1 (less regularisation) or 0.3 (more)
        Dropout(0.2),

        # TUNE: units=32 -> intermediate dense layer (try 16 or 64)
        Dense(32, activation="relu"),  # TUNE: activation -> try "elu" or "tanh"
        Dense(1)  # Output layer (regression, no activation)
    ])

    model.compile(
        # TUNE: try tf.keras.optimizers.Adam(learning_rate=0.0001)
        optimizer="adam",
        # TUNE: try "mae" or "huber" loss for robustness to outliers
        loss="mse",
        metrics=["mae"]
    )

    return model


def main():
    print("=" * 60)
    print("LSTM Potato Price Forecasting")
    print("=" * 60)

    scaled_data, df = load_series()

    X, y = create_sequences(scaled_data, SEQ_LENGTH)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=TEST_FRACTION,
        shuffle=False
    )

    print(f"Train samples: {len(X_train)}")
    print(f"Test samples : {len(X_test)}")

    model = build_model((X_train.shape[1], X_train.shape[2]))

    model.summary()

    # Create the callback for the GIF
    scaler = joblib.load(Path(__file__).resolve().parent / "data" / "processed" / "scaler.pkl")
    y_test_inv_cb = scaler.inverse_transform(y_test.reshape(-1, 1))
    gif_callback = TrainingPlotCallback(X_test, y_test_inv_cb, scaler, OUTPUT_DIR)

    early_stop = EarlyStopping(
        monitor="val_loss",
        patience=EARLY_STOPPING_PATIENCE,  # TUNE: 5–15
        restore_best_weights=True
    )

    history = model.fit(
        X_train,
        y_train,
        validation_split=VALIDATION_SPLIT,  # TUNE: 0.1–0.2
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=[early_stop, gif_callback],
        verbose=1
    )

    # ── Evaluate on train and test sets ──────────────────────────────────────
    train_predictions = model.predict(X_train)
    predictions = model.predict(X_test)

    y_train_inv = scaler.inverse_transform(y_train.reshape(-1, 1))
    train_pred_inv = scaler.inverse_transform(train_predictions.reshape(-1, 1))
    y_test_inv = scaler.inverse_transform(y_test.reshape(-1, 1))
    pred_inv = scaler.inverse_transform(predictions.reshape(-1, 1))

    # Test metrics
    rmse_val = rmse(y_test_inv, pred_inv)
    mae_val = mae(y_test_inv, pred_inv)
    mape_val = mape(y_test_inv, pred_inv)

    # Train metrics
    train_rmse = rmse(y_train_inv, train_pred_inv)
    train_mae = mae(y_train_inv, train_pred_inv)
    train_mape = mape(y_train_inv, train_pred_inv)

    print(f"\nTrain RMSE : {train_rmse:.2f}")
    print(f"Train MAE  : {train_mae:.2f}")
    print(f"Train MAPE : {train_mape:.2f}%")

    print(f"\nTest RMSE  : {rmse_val:.2f}")
    print(f"Test MAE   : {mae_val:.2f}")
    print(f"Test MAPE  : {mape_val:.2f}%")

    MODEL_DIR.mkdir(exist_ok=True)

    model.save(MODEL_DIR / "best_lstm.keras")

    OUTPUT_DIR.mkdir(exist_ok=True)

    with open(OUTPUT_DIR / "metrics.txt", "w") as f:
        f.write(f"Train RMSE : {train_rmse:.2f}\n")
        f.write(f"Train MAE  : {train_mae:.2f}\n")
        f.write(f"Train MAPE : {train_mape:.2f}%\n\n")
        f.write(f"Test RMSE  : {rmse_val:.2f}\n")
        f.write(f"Test MAE   : {mae_val:.2f}\n")
        f.write(f"Test MAPE  : {mape_val:.2f}%\n")

    with open(OUTPUT_DIR / "model_summary.txt", "w", encoding="utf-8") as f:
        model.summary(print_fn=lambda x: f.write(x + "\n"))

    plot_loss(history)
    plot_predictions(y_test_inv, pred_inv)

    # ── Generate Evaluation Reports ──────────────────────────────────────────
    print("\n[Report]  Generating Evaluation Reports...")

    hyperparams = {
        "Sequence Length": SEQ_LENGTH,
        "Epochs (max)": EPOCHS,
        "Epochs (actual)": len(history.history['loss']),
        "Batch Size": BATCH_SIZE,
        "Test Fraction": TEST_FRACTION,
        "Validation Split": VALIDATION_SPLIT,
        "Early Stopping Patience": EARLY_STOPPING_PATIENCE,
        "LSTM Layer 1 Units": 64,
        "LSTM Layer 2 Units": 64,
        "Dropout Rate": 0.2,
        "Dense Hidden Units": 32,
        "Optimizer": "Adam",
        "Loss Function": "MSE",
    }

    train_report = generate_training_report(
        output_dir=OUTPUT_DIR,
        model_name="LSTM (Long Short-Term Memory)",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_train=y_train_inv.flatten(),
        y_pred_train=train_pred_inv.flatten(),
        hyperparams=hyperparams,
        extra_info={
            "Total Parameters": model.count_params(),
            "Final Train Loss": f"{history.history['loss'][-1]:.6f}",
            "Final Val Loss": f"{history.history['val_loss'][-1]:.6f}",
        },
    )

    test_report = generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name="LSTM (Long Short-Term Memory)",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_test=y_test_inv.flatten(),
        y_pred_test=pred_inv.flatten(),
        hyperparams=hyperparams,
    )

    generate_comparison_report(
        output_dir=OUTPUT_DIR,
        model_name="LSTM (Long Short-Term Memory)",
        dataset_name="TN Potato Price (AGMARKET)",
        train_metrics=train_report,
        test_metrics=test_report,
        hyperparams=hyperparams,
    )

    print("\nTraining Complete.")


if __name__ == "__main__":
    main()