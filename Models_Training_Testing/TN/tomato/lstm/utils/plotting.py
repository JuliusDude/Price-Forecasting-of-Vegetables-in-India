import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import matplotlib.pyplot as plt
from pathlib import Path

OUTPUT_DIR = Path("../output")


def plot_loss(history):
    plt.figure(figsize=(10, 5), facecolor='white')

    plt.plot(history.history["loss"], label="Train Loss")
    plt.plot(history.history["val_loss"], label="Validation Loss")

    plt.title("LSTM Training Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")

    plt.legend()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_DIR / "training_loss.png", facecolor='white', edgecolor='none')
    plt.close()


def plot_predictions(actual, predicted):
    plt.figure(figsize=(14, 6), facecolor='white')

    plt.plot(actual, label="Actual")
    plt.plot(predicted, label="Predicted")

    plt.title("LSTM Forecast")
    plt.xlabel("Time")
    plt.ylabel("Price")

    plt.legend()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_DIR / "predictions.png", facecolor='white', edgecolor='none')
    plt.close()