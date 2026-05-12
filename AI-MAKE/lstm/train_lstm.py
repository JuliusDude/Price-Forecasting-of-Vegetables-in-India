import numpy as np
from pathlib import Path
import tensorflow as tf

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping

from sklearn.model_selection import train_test_split
import joblib

from utils.data_loader import load_series, create_sequences
from utils.metrics import rmse, mae, mape
from utils.plotting import plot_loss, plot_predictions

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"

SEQ_LENGTH = 30
EPOCHS = 50
BATCH_SIZE = 32


def build_model(input_shape):
    model = Sequential([
        LSTM(64, return_sequences=True, input_shape=input_shape),
        Dropout(0.2),

        LSTM(64),
        Dropout(0.2),

        Dense(32, activation="relu"),
        Dense(1)
    ])

    model.compile(
        optimizer="adam",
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
        test_size=0.2,
        shuffle=False
    )

    print(f"Train samples: {len(X_train)}")
    print(f"Test samples : {len(X_test)}")

    model = build_model((X_train.shape[1], X_train.shape[2]))

    model.summary()

    early_stop = EarlyStopping(
        monitor="val_loss",
        patience=10,
        restore_best_weights=True
    )

    history = model.fit(
        X_train,
        y_train,
        validation_split=0.1,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=[early_stop],
        verbose=1
    )

    predictions = model.predict(X_test)

    scaler = joblib.load(Path(__file__).resolve().parent / "data" / "processed" / "scaler.pkl")

    y_test_inv = scaler.inverse_transform(y_test.reshape(-1, 1))
    pred_inv = scaler.inverse_transform(predictions.reshape(-1, 1))

    rmse_val = rmse(y_test_inv, pred_inv)
    mae_val = mae(y_test_inv, pred_inv)
    mape_val = mape(y_test_inv, pred_inv)

    print(f"\nRMSE : {rmse_val:.2f}")
    print(f"MAE  : {mae_val:.2f}")
    print(f"MAPE : {mape_val:.2f}%")

    MODEL_DIR.mkdir(exist_ok=True)

    model.save(MODEL_DIR / "best_lstm.keras")

    OUTPUT_DIR.mkdir(exist_ok=True)

    with open(OUTPUT_DIR / "metrics.txt", "w") as f:
        f.write(f"RMSE : {rmse_val:.2f}\n")
        f.write(f"MAE  : {mae_val:.2f}\n")
        f.write(f"MAPE : {mape_val:.2f}%\n")

    with open(OUTPUT_DIR / "model_summary.txt", "w") as f:
        model.summary(print_fn=lambda x: f.write(x + "\n"))

    plot_loss(history)
    plot_predictions(y_test_inv, pred_inv)

    print("\nTraining Complete.")


if __name__ == "__main__":
    main()