"""
Comprehensive Metrics Analysis — All Models After Leakage Fixes
================================================================
Extract walk-forward validation metrics from LSTM, XGBoost, ARIMA, and GRNN
Compare all 4 models on equal footing (OOS/test metrics only)
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path("f:/Project/TNAU/AI-MAKE/National")
COMMODITIES = ["potato", "onion", "tomato", "brinjal"]
MODELS = ["lstm", "xgboost", "arima", "grnn"]

def extract_lstm_metrics():
    """Extract LSTM OOS (Out-Of-Sample) metrics from walk-forward CSV"""
    print("\n" + "="*70)
    print("EXTRACTING LSTM WALK-FORWARD METRICS (OOS ONLY)")
    print("="*70)
    
    lstm_results = {}
    for comm in COMMODITIES:
        csv_path = BASE_DIR / comm / "lstm" / "output" / "walk_forward_metrics_wf.csv"
        
        if not csv_path.exists():
            print(f"  {comm.upper()}: File not found yet ({csv_path})")
            lstm_results[comm] = None
            continue
            
        try:
            df = pd.read_csv(csv_path)
            df_oos = df[df["type"] == "OOS"]
            
            if len(df_oos) > 0:
                mape_mean = df_oos["mape"].mean()
                rmse_mean = df_oos["rmse"].mean()
                mae_mean = df_oos["mae"].mean()
                
                lstm_results[comm] = {
                    "MAPE": round(mape_mean, 2),
                    "RMSE": round(rmse_mean, 2),
                    "MAE": round(mae_mean, 2),
                    "OOS_Folds": len(df_oos)
                }
                print(f"  {comm.upper():>8}  MAPE={mape_mean:.2f}%  RMSE={rmse_mean:.2f}  MAE={mae_mean:.2f}  ({len(df_oos)} OOS folds)")
            else:
                print(f"  {comm.upper()}: No OOS folds found")
                lstm_results[comm] = None
        except Exception as e:
            print(f"  {comm.upper()}: Error reading {csv_path}: {e}")
            lstm_results[comm] = None
    
    return lstm_results

def extract_xgboost_metrics():
    """Extract XGBoost walk-forward metrics"""
    print("\n" + "="*70)
    print("EXTRACTING XGBOOST WALK-FORWARD METRICS (OOS ONLY)")
    print("="*70)
    
    xgb_results = {}
    for comm in COMMODITIES:
        csv_path = BASE_DIR / comm / "XGBoost-TN" / "output" / "walk_forward_metrics_wf.csv"
        
        if not csv_path.exists():
            print(f"  {comm.upper()}: File not found yet ({csv_path})")
            xgb_results[comm] = None
            continue
            
        try:
            df = pd.read_csv(csv_path)
            df_oos = df[df["type"] == "OOS"]
            
            if len(df_oos) > 0:
                mape_mean = df_oos["mape"].mean()
                rmse_mean = df_oos["rmse"].mean()
                mae_mean = df_oos["mae"].mean()
                
                xgb_results[comm] = {
                    "MAPE": round(mape_mean, 2),
                    "RMSE": round(rmse_mean, 2),
                    "MAE": round(mae_mean, 2),
                    "OOS_Folds": len(df_oos)
                }
                print(f"  {comm.upper():>8}  MAPE={mape_mean:.2f}%  RMSE={rmse_mean:.2f}  MAE={mae_mean:.2f}  ({len(df_oos)} OOS folds)")
            else:
                print(f"  {comm.upper()}: No OOS folds found")
                xgb_results[comm] = None
        except Exception as e:
            print(f"  {comm.upper()}: Error reading {csv_path}: {e}")
            xgb_results[comm] = None
    
    return xgb_results

def extract_arima_metrics():
    """Extract ARIMA walk-forward metrics"""
    print("\n" + "="*70)
    print("EXTRACTING ARIMA WALK-FORWARD METRICS (OOS ONLY)")
    print("="*70)
    
    arima_results = {}
    for comm in COMMODITIES:
        csv_path = BASE_DIR / comm / "ARIMA" / "output" / "walk_forward_metrics_wf.csv"
        
        if not csv_path.exists():
            print(f"  {comm.upper()}: File not found yet ({csv_path})")
            arima_results[comm] = None
            continue
            
        try:
            df = pd.read_csv(csv_path)
            df_oos = df[df["type"] == "OOS"]
            
            if len(df_oos) > 0:
                mape_mean = df_oos["mape"].mean()
                rmse_mean = df_oos["rmse"].mean()
                mae_mean = df_oos["mae"].mean()
                
                arima_results[comm] = {
                    "MAPE": round(mape_mean, 2),
                    "RMSE": round(rmse_mean, 2),
                    "MAE": round(mae_mean, 2),
                    "OOS_Folds": len(df_oos)
                }
                print(f"  {comm.upper():>8}  MAPE={mape_mean:.2f}%  RMSE={rmse_mean:.2f}  MAE={mae_mean:.2f}  ({len(df_oos)} OOS folds)")
            else:
                print(f"  {comm.upper()}: No OOS folds found")
                arima_results[comm] = None
        except Exception as e:
            print(f"  {comm.upper()}: Error reading {csv_path}: {e}")
            arima_results[comm] = None
    
    return arima_results

def extract_grnn_metrics():
    """Extract GRNN walk-forward metrics"""
    print("\n" + "="*70)
    print("EXTRACTING GRNN WALK-FORWARD METRICS (OOS ONLY)")
    print("="*70)
    
    grnn_results = {}
    for comm in COMMODITIES:
        csv_path = BASE_DIR / comm / "GRNN" / "output" / "walk_forward_metrics_wf.csv"
        
        if not csv_path.exists():
            print(f"  {comm.upper()}: File not found yet ({csv_path})")
            grnn_results[comm] = None
            continue
            
        try:
            df = pd.read_csv(csv_path)
            df_oos = df[df["type"] == "OOS"]
            
            if len(df_oos) > 0:
                mape_mean = df_oos["mape"].mean()
                rmse_mean = df_oos["rmse"].mean()
                mae_mean = df_oos["mae"].mean()
                
                grnn_results[comm] = {
                    "MAPE": round(mape_mean, 2),
                    "RMSE": round(rmse_mean, 2),
                    "MAE": round(mae_mean, 2),
                    "OOS_Folds": len(df_oos)
                }
                print(f"  {comm.upper():>8}  MAPE={mape_mean:.2f}%  RMSE={rmse_mean:.2f}  MAE={mae_mean:.2f}  ({len(df_oos)} OOS folds)")
            else:
                print(f"  {comm.upper()}: No OOS folds found")
                grnn_results[comm] = None
        except Exception as e:
            print(f"  {comm.upper()}: Error reading {csv_path}: {e}")
            grnn_results[comm] = None
    
    return grnn_results

def create_comparison_report(lstm_m, xgb_m, arima_m, grnn_m):
    """Create comprehensive comparison table"""
    print("\n" + "="*100)
    print("HONEST METRICS COMPARISON — ALL MODELS (OOS/TEST METRICS ONLY)")
    print("="*100)
    
    for comm in COMMODITIES:
        print(f"\n{'─'*100}")
        print(f"  {comm.upper()}")
        print(f"{'─'*100}")
        
        print(f"  {'Model':<12} {'MAPE':<12} {'RMSE':<12} {'MAE':<12} {'Rank':<8}")
        print(f"  {'-'*12} {'-'*12} {'-'*12} {'-'*12} {'-'*8}")
        
        models_data = []
        if lstm_m.get(comm):
            models_data.append(("LSTM", lstm_m[comm]["MAPE"], "LSTM"))
        if xgb_m.get(comm):
            models_data.append(("XGBoost", xgb_m[comm]["MAPE"], "XGBoost"))
        if arima_m.get(comm):
            models_data.append(("ARIMA", arima_m[comm]["MAPE"], "ARIMA"))
        if grnn_m.get(comm):
            models_data.append(("GRNN", grnn_m[comm]["MAPE"], "GRNN"))
        
        # Sort by MAPE
        models_data.sort(key=lambda x: x[1])
        
        for rank, (name, mape, key) in enumerate(models_data, 1):
            if key == "LSTM":
                m = lstm_m[comm]
            elif key == "XGBoost":
                m = xgb_m[comm]
            elif key == "ARIMA":
                m = arima_m[comm]
            else:
                m = grnn_m[comm]
            
            medal = ["[1st]", "[2nd]", "[3rd]", "  "][rank-1]
            print(f"  {medal} {name:<10} {m['MAPE']:<12.2f} {m['RMSE']:<12.2f} {m['MAE']:<12.2f} {rank}/4")

if __name__ == "__main__":
    print("\n[Search] COMPREHENSIVE METRICS ANALYSIS")
    print("Data Leakage Fixes Applied — Walk-Forward Validation Only")
    print("="*70)
    
    lstm_metrics = extract_lstm_metrics()
    xgb_metrics = extract_xgboost_metrics()
    arima_metrics = extract_arima_metrics()
    grnn_metrics = extract_grnn_metrics()
    
    create_comparison_report(lstm_metrics, xgb_metrics, arima_metrics, grnn_metrics)
    
    print("\n" + "="*100)
    print("Analysis Complete")
    print("="*100)
