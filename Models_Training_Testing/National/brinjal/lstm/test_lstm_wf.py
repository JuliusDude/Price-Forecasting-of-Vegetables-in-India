import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import os
import sys
import numpy as np
import pandas as pd
import joblib
import warnings
from pathlib import Path

# Prevent tensorflow verbose logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import tensorflow as tf
warnings.filterwarnings("ignore")

# Add AI-MAKE root and brinjal/lstm to path
THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
sys.path.insert(0, str(THIS_DIR.parent.parent.parent))

from utils.data_loader import load_series
from utils.metrics import rmse, mae, mape
from evaluation_report import generate_testing_report

# Config
FORECAST_HORIZON = 30
INIT_TRAIN_DAYS  = 90
STEP_DAYS        = 7
SEQ_LENGTH       = 30

def main():
    print("=" * 70)
    print("  LSTM Walk-Forward Validation — BRINJAL (Recursive 30-Day Horizon)")
    print("=" * 70)
    
    # Load model and scaler
    model_path = THIS_DIR / "models" / "best_lstm.keras"
    scaler_path = THIS_DIR / "data" / "processed" / "scaler.pkl"
    
    if not model_path.exists():
        print(f"Error: Model not found at {model_path}. Run train_lstm.py first.")
        sys.exit(1)
        
    model = tf.keras.models.load_model(model_path)
    
    @tf.function(input_signature=[tf.TensorSpec(shape=[1, SEQ_LENGTH, 1], dtype=tf.float32)])
    def predict_step(x_in):
        return model(x_in, training=False)
        
    # Warm up compiled TF graph for prediction to prevent slow first call inside the loop
    predict_step(tf.zeros([1, SEQ_LENGTH, 1]))
    
    scaler = joblib.load(scaler_path)
    
    # Load series
    scaled_data, df = load_series()
    series = df.set_index("date")["price"]
    
    n = len(series)
    fold_starts = list(range(INIT_TRAIN_DAYS, n - FORECAST_HORIZON, STEP_DAYS))
    total_folds = len(fold_starts)
    
    print(f"Loaded: {n} days of data.")
    print(f"Total folds to evaluate: {total_folds}")
    print(f"Split logic: Out-Of-Sample (OOS) starts after first 80% of data.")
    
    all_metrics = []
    all_y_true  = []
    all_y_pred  = []
    train_cutoff_idx = int(n * 0.8) # 80% mark where LSTM training stopped
    
    for fold, train_end_idx in enumerate(fold_starts, 1):
        train = series.iloc[:train_end_idx]
        actual = series.iloc[train_end_idx : train_end_idx + FORECAST_HORIZON]
        
        if len(actual) < 3:
            continue
            
        # Get last SEQ_LENGTH days for forecasting input
        window_vals = train.iloc[-SEQ_LENGTH:].values.reshape(-1, 1)
        window_scaled = list(scaler.transform(window_vals).flatten())
        
        preds_scaled = []
        # Recursive forecasting loop
        for _ in range(FORECAST_HORIZON):
            x = np.array(window_scaled[-SEQ_LENGTH:]).reshape(1, SEQ_LENGTH, 1)
            p_tensor = predict_step(x)
            p = float(p_tensor[0][0].numpy())
            preds_scaled.append(p)
            window_scaled.append(p)
            
        preds = scaler.inverse_transform(np.array(preds_scaled).reshape(-1, 1)).flatten()
        
        # Metrics
        y_act = actual.values
        y_pred = preds[:len(y_act)]
        
        is_oos = train_end_idx >= train_cutoff_idx
        
        m = {
            "fold": fold,
            "train_end": train.index[-1].date(),
            "rmse": round(rmse(y_act, y_pred), 2),
            "mae": round(mae(y_act, y_pred), 2),
            "mape": round(mape(y_act, y_pred), 2),
            "type": "OOS" if is_oos else "IS"
        }
        all_metrics.append(m)
        if is_oos:
            all_y_true.extend(y_act[:len(y_pred)])
            all_y_pred.extend(y_pred[:len(y_act)])
        
        print(f"  Fold {fold:>3}/{total_folds}  OOS={is_oos:<5}  RMSE={m['rmse']:>7.1f}  MAPE={m['mape']:>5.1f}%")
              
    df_metrics = pd.DataFrame(all_metrics)
    
    # Summary of results
    print("\n" + "=" * 70)
    print("  WALK-FORWARD SUMMARY (ALL FOLDS)")
    print("=" * 70)
    print(f"  Mean RMSE : {df_metrics['rmse'].mean():.2f} Rs/Quintal")
    print(f"  Mean MAE  : {df_metrics['mae'].mean():.2f} Rs/Quintal")
    print(f"  Mean MAPE : {df_metrics['mape'].mean():.2f}%")
    
    print("\n" + "=" * 70)
    print("  WALK-FORWARD SUMMARY (OUT-OF-SAMPLE / TEST SET FOLDS ONLY)")
    print("=" * 70)
    df_oos = df_metrics[df_metrics["type"] == "OOS"]
    if not df_oos.empty:
        print(f"  OOS Folds Evaluated: {len(df_oos)}")
        print(f"  Mean RMSE : {df_oos['rmse'].mean():.2f} Rs/Quintal")
        print(f"  Mean MAE  : {df_oos['mae'].mean():.2f} Rs/Quintal")
        print(f"  Mean MAPE : {df_oos['mape'].mean():.2f}%")
    else:
        print("  No Out-Of-Sample folds found.")
        
    # Save the walk-forward metrics
    output_dir = THIS_DIR / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    df_metrics.to_csv(output_dir / "walk_forward_metrics_wf.csv", index=False)
    print(f"\nSaved metrics to {output_dir / 'walk_forward_metrics_wf.csv'}")


    # Generate standardized report
    print("\n[Report] Generating Standardized Testing Evaluation Report...")
    df_oos = df_metrics[df_metrics["type"] == "OOS"]
    if df_oos.empty:
        df_oos = df_metrics  # fallback if no OOS folds exist
    
    generate_testing_report(
        output_dir=output_dir,
        model_name="LSTM (Long Short-Term Memory)",
        dataset_name="National Brinjal Price (AGMARKET)",
        y_true_test=np.array(all_y_true),
        y_pred_test=np.array(all_y_pred),
        hyperparams={
            "Sequence Length": SEQ_LENGTH,
            "Forecast Horizon": f"{FORECAST_HORIZON} days",
            "Init Train Days": INIT_TRAIN_DAYS,
            "Step Days": STEP_DAYS,
            "Total Folds": total_folds,
            "OOS Folds": len(df_oos),
        },
        extra_info={
            "Mean OOS RMSE": f"{df_oos['rmse'].mean():.2f}",
            "Mean OOS MAE": f"{df_oos['mae'].mean():.2f}",
            "Mean OOS MAPE": f"{df_oos['mape'].mean():.2f}%",
        },
        fold_metrics_df=df_oos,
    )

if __name__ == "__main__":
    main()
