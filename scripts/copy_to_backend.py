import os
import shutil
from pathlib import Path

# Base path
base = Path("F:/Project/TNAU")

# Map of source files to copy to backend
mapping = {
    # National
    "national/potato/model": base / "AI-MAKE/National/potato/ARIMA/models/best_arima_national.pkl",
    "national/potato/data":  base / "AI-MAKE/National/potato/ARIMA/data/N_potatoes21_26.csv",
    
    "national/onion/model":  base / "AI-MAKE/National/onion/ARIMA/models/best_arima_national.pkl",
    "national/onion/data":   base / "AI-MAKE/National/onion/ARIMA/data/N_onion21_26.csv",
    
    "national/tomato/model": base / "AI-MAKE/National/tomato/XGBoost/models/best_xgb.pkl",
    "national/tomato/data":  base / "AI-MAKE/National/tomato/XGBoost/data/N_tomato21_26.csv",
    
    "national/brinjal/model": base / "AI-MAKE/National/brinjal/ARIMA/models/best_arima_national.pkl",
    "national/brinjal/data":  base / "AI-MAKE/National/brinjal/ARIMA/data/N_brinjal21_26.csv",
    
    # TN
    "tn/potato/model":       base / "AI-MAKE/TN/potato/arima/models/best_arima.pkl",
    "tn/potato/data":        base / "AI-MAKE/TN/potato/arima/data/tn_potato_prices.csv",
    
    "tn/onion/model":        base / "AI-MAKE/TN/onion/ARIMA/models/best_arima_tn.pkl",
    "tn/onion/data":         base / "AI-MAKE/TN/onion/ARIMA/data/onion21_26.csv",
    
    "tn/tomato/model":       base / "AI-MAKE/TN/tomato/ARIMA/models/best_arima_tn.pkl",
    "tn/tomato/data":        base / "AI-MAKE/TN/tomato/ARIMA/data/tomato21_26.csv",
    
    "tn/brinjal/model":      base / "AI-MAKE/TN/brinjal/ARIMA/models/best_arima_tn.pkl",
    "tn/brinjal/data":       base / "AI-MAKE/TN/brinjal/ARIMA/data/brinjal21_26.csv",
}

backend_dir = base / "app/backend"
(backend_dir / "models/national").mkdir(parents=True, exist_ok=True)
(backend_dir / "models/tn").mkdir(parents=True, exist_ok=True)
(backend_dir / "data/national").mkdir(parents=True, exist_ok=True)
(backend_dir / "data/tn").mkdir(parents=True, exist_ok=True)

for key, src in mapping.items():
    region, veg, file_type = key.split("/")
    if file_type == "model":
        # Rename to a standardized name in the destination
        ext = src.suffix
        dest = backend_dir / "models" / region / f"{veg}_model{ext}"
    else:
        dest = backend_dir / "data" / region / f"{veg}_prices.csv"
        
    if src.exists():
        shutil.copy2(src, dest)
        print(f"Copied {src.name} -> {dest.relative_to(base)}")
    else:
        print(f"WARNING: Source not found: {src}")

print("Done copying resources.")
