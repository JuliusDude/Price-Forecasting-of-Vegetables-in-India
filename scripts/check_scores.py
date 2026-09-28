import os, csv
from pathlib import Path

BASE_DIR = Path(r"F:\Project\TNAU\AI-MAKE")
regions = ["TN", "National"]
commodities = ["brinjal", "onion", "potato", "tomato"]
models = ["ARIMA", "GRNN", "XGBoost", "XGBoost-TN", "lstm", "grnn-tn", "arima"]

print(f"{'Model':<35} | {'Train MAPE':<10} | {'Test MAPE':<10} | {'Test R2':<10}")
print("-" * 75)

for r in regions:
    r_path = BASE_DIR / r
    if not r_path.exists(): continue
    for c in commodities:
        c_path = r_path / c
        if not c_path.exists(): continue
        for m in models:
            m_path = c_path / m
            if not m_path.exists(): continue
            
            out = m_path / "output"
            train_csv = out / "training_evaluation_report.csv"
            test_csv = out / "testing_evaluation_report.csv"
            
            train_mape = "N/A"
            if train_csv.exists():
                with open(train_csv, 'r') as f:
                    train_m = list(csv.DictReader(f))[0]
                    train_mape = train_m.get("MAPE (%)", train_m.get("mape", "N/A"))
            else:
                metrics_txt = out / "metrics.txt"
                if metrics_txt.exists():
                    with open(metrics_txt, 'r') as f:
                        for line in f:
                            if line.startswith("MAPE"):
                                train_mape = line.split(":")[1].replace("%", "").strip()
            
            test_mape, test_r2 = "N/A", "N/A"
            if test_csv.exists():
                with open(test_csv, 'r') as f:
                    test_m = list(csv.DictReader(f))[0]
                    test_mape = test_m.get("MAPE (%)", test_m.get("mape", "N/A"))
                    test_r2 = test_m.get("R²", test_m.get("r2", "N/A"))
                    
            name = f"{r}_{c}_{m}"
            try:
                t_mape = float(train_mape)
                t_mape_str = f"{t_mape:.2f}%"
            except: t_mape_str = train_mape
            
            try:
                te_mape = float(test_mape)
                te_mape_str = f"{te_mape:.2f}%"
                te_r2 = float(test_r2)
                te_r2_str = f"{te_r2:.3f}"
            except:
                te_mape_str = test_mape
                te_r2_str = test_r2
                
            print(f"{name:<35} | {t_mape_str:<10} | {te_mape_str:<10} | {te_r2_str:<10}")
