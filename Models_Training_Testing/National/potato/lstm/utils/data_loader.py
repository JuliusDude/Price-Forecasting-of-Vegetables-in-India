import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import joblib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "raw" / "N_potatoes21_26.csv"
SCALER_PATH = BASE_DIR / "data" / "processed" / "scaler.pkl"


def load_series():
    df = pd.read_csv(DATA_PATH)

    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df = df.sort_values("date")

    prices = df["price"].values.reshape(-1, 1)

    # Fit scaler only on training portion to prevent data leakage
    # (train_lstm.py uses test_size=0.3, so training = first 70%)
    n_train = int(len(prices) * 0.7)
    scaler = MinMaxScaler()
    scaler.fit(prices[:n_train])
    scaled = scaler.transform(prices)

    SCALER_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, SCALER_PATH)

    return scaled, df


def create_sequences(data, seq_length=30):
    X = []
    y = []

    for i in range(seq_length, len(data)):
        X.append(data[i-seq_length:i])
        y.append(data[i])

    return np.array(X), np.array(y)