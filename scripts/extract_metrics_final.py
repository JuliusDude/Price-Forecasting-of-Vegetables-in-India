#!/usr/bin/env python3
"""Extract and compile final OOS metrics from all models."""

import pandas as pd
import os

commodities = ["potato", "onion", "tomato", "brinjal"]
national_lstm = {}
national_xgb = {}
tn_lstm = {}
tn_xgb = {}

print("\n" + "="*70)
print("NATIONAL XGBoost — Walk-Forward OOS MAPE")
print("="*70)
for c in commodities:
    csv_path = f"f:\\Project\\TNAU\\AI-MAKE\\National\\{c}\\XGBoost-TN\\output\\walk_forward_metrics.csv"
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        # XGBoost OOS starts at fold 211 (after 80% of 261 folds)
        oos_df = df[df['fold'] >= 211]
        if len(oos_df) > 0:
            mape_col = [col for col in df.columns if 'mape' in col.lower()][0]
            mean_mape = oos_df[mape_col].mean()
            national_xgb[c] = mean_mape
            print(f"  {c:10} : OOS MAPE = {mean_mape:6.2f}% (n={len(oos_df)} folds)")

print("\n" + "="*70)
print("NATIONAL LSTM — Walk-Forward OOS MAPE")
print("="*70)
for c in commodities:
    csv_path = f"f:\\Project\\TNAU\\AI-MAKE\\National\\{c}\\lstm\\output\\walk_forward_metrics_wf.csv"
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        oos_df = df[df['type'] == 'OOS']
        if len(oos_df) > 0:
            mape_col = [col for col in df.columns if 'mape' in col.lower()][0]
            mean_mape = oos_df[mape_col].mean()
            national_lstm[c] = mean_mape
            print(f"  {c:10} : OOS MAPE = {mean_mape:6.2f}% (n={len(oos_df)} folds)")
    else:
        print(f"  {c:10} : ⏳ Still running...")

print("\n" + "="*70)
print("TAMIL NADU LSTM — Test Split MAPE (70/30)")
print("="*70)
import re
for c in commodities:
    txt_path = f"f:\\Project\\TNAU\\AI-MAKE\\TN\\{c}\\lstm\\output\\metrics.txt"
    if os.path.exists(txt_path):
        with open(txt_path) as f:
            content = f.read()
            match = re.search(r'MAPE\s*:\s*([\d.]+)%', content)
            if match:
                mape = float(match.group(1))
                tn_lstm[c] = mape
                print(f"  {c:10} : Test MAPE = {mape:6.2f}%")
    else:
        print(f"  {c:10} : ❌ No metrics file")

print("\n" + "="*70)
print("TAMIL NADU XGBoost — Test Split MAPE (70/30)")
print("="*70)
from glob import glob
for c in commodities:
    patterns = glob(f"f:\\Project\\TNAU\\AI-MAKE\\TN\\{c}\\XGBoost-TN\\output\\*.csv")
    found = False
    for csv_file in patterns:
        try:
            df = pd.read_csv(csv_file)
            if 'mape' in df.columns or 'MAPE' in df.columns:
                mape_col = [col for col in df.columns if 'mape' in col.lower()][0]
                mape = df[mape_col].iloc[-1]
                tn_xgb[c] = float(mape)
                print(f"  {c:10} : Test MAPE = {float(mape):6.2f}%")
                found = True
                break
        except:
            pass
    if not found:
        print(f"  {c:10} : ❌ No metrics CSV")

print("\n" + "="*70)
print("SUMMARY — All Models Honest Metrics")
print("="*70)
print("\nNational (Walk-Forward OOS):")
lstm_str = ', '.join([f'{c}={national_lstm[c]:.2f}%' if c in national_lstm else f'{c}=N/A' for c in commodities])
xgb_str = ', '.join([f'{c}={national_xgb[c]:.2f}%' if c in national_xgb else f'{c}=N/A' for c in commodities])
print(f"  LSTM:     {lstm_str}")
print(f"  XGBoost:  {xgb_str}")

print("\nTamil Nadu (70/30 Test Split):")
tn_lstm_str = ', '.join([f'{c}={tn_lstm[c]:.2f}%' if c in tn_lstm else f'{c}=N/A' for c in commodities])
tn_xgb_str = ', '.join([f'{c}={tn_xgb[c]:.2f}%' if c in tn_xgb else f'{c}=N/A' for c in commodities])
print(f"  LSTM:     {tn_lstm_str}")
print(f"  XGBoost:  {tn_xgb_str}")

print("\n" + "="*70)
