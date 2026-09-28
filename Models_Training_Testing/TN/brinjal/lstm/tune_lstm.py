import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import os
import joblib
import numpy as np
from pathlib import Path
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping
from sklearn.model_selection import train_test_split
import keras_tuner as kt

from utils.data_loader import load_series, create_sequences
from utils.metrics import rmse, mae, mape

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"
TUNER_DIR = BASE_DIR / "tuner"

SEQ_LENGTH = 30
EPOCHS = 30 # Slightly reduced for faster tuning iteration

def build_model(hp):
    # Hyperparameters to tune
    hp_units_1 = hp.Int('units_1', min_value=32, max_value=128, step=32)
    hp_units_2 = hp.Int('units_2', min_value=32, max_value=128, step=32)
    hp_dropout = hp.Float('dropout', min_value=0.1, max_value=0.4, step=0.1)
    hp_learning_rate = hp.Choice('learning_rate', values=[1e-2, 1e-3, 1e-4])

    model = Sequential()
    
    # Needs explicit input shape initially
    # We will pass dummy shape here, Keras will figure it out via input_shape in the first layer
    model.add(LSTM(hp_units_1, return_sequences=True, input_shape=(SEQ_LENGTH, 1)))
    model.add(Dropout(hp_dropout))

    model.add(LSTM(hp_units_2))
    model.add(Dropout(hp_dropout))

    model.add(Dense(32, activation="relu"))
    model.add(Dense(1))

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=hp_learning_rate),
        loss="mse",
        metrics=["mae"]
    )

    return model

def main():
    print("=" * 60)
    print("LSTM Hyperparameter Tuning")
    print("=" * 60)

    scaled_data, df = load_series()
    X, y = create_sequences(scaled_data, SEQ_LENGTH)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        shuffle=False
    )
    
    # Reshape if necessary
    X_train = np.reshape(X_train, (X_train.shape[0], X_train.shape[1], 1))
    X_test = np.reshape(X_test, (X_test.shape[0], X_test.shape[1], 1))

    tuner = kt.Hyperband(
        build_model,
        objective='val_loss',
        max_epochs=30,
        factor=3,
        directory=TUNER_DIR,
        project_name='brinjal_lstm_tuning'
    )

    early_stop = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)

    print("Starting hyperparameter search...")
    tuner.search(
        X_train, y_train,
        epochs=EPOCHS,
        validation_split=0.1,
        callbacks=[early_stop],
        verbose=1
    )

    # Get the optimal hyperparameters
    best_hps = tuner.get_best_hyperparameters(num_trials=1)[0]
    
    print("\n" + "=" * 60)
    print(f"Optimal Units Layer 1: {best_hps.get('units_1')}")
    print(f"Optimal Units Layer 2: {best_hps.get('units_2')}")
    print(f"Optimal Dropout Rate:  {best_hps.get('dropout'):.2f}")
    print(f"Optimal Learning Rate: {best_hps.get('learning_rate')}")
    print("=" * 60 + "\n")

    # Evaluate the best model on test data
    best_model = tuner.hypermodel.build(best_hps)
    best_model.fit(X_train, y_train, epochs=30, validation_split=0.1, callbacks=[early_stop], verbose=0)
    
    predictions = best_model.predict(X_test)
    
    scaler_path = BASE_DIR / "data" / "processed" / "scaler.pkl"
    scaler = joblib.load(scaler_path)
    
    y_test_inv = scaler.inverse_transform(y_test.reshape(-1, 1))
    pred_inv = scaler.inverse_transform(predictions.reshape(-1, 1))

    rmse_val = rmse(y_test_inv, pred_inv)
    mae_val = mae(y_test_inv, pred_inv)
    mape_val = mape(y_test_inv, pred_inv)

    print(f"RMSE : {rmse_val:.2f}")
    print(f"MAE  : {mae_val:.2f}")
    print(f"MAPE : {mape_val:.2f}%")
    
    # Save the tuned model
    best_model.save(MODEL_DIR / "tuned_lstm.keras")
    print(f"Tuned model saved to {MODEL_DIR / 'tuned_lstm.keras'}")

if __name__ == "__main__":
    main()
