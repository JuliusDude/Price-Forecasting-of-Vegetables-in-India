import os
import sys
import pickle
import warnings
from pathlib import Path
from typing import Dict, List, Any
from contextlib import asynccontextmanager

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Suppress warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"

# Standard fallbacks if pickle files are corrupted or statsmodels mismatch
DEFAULT_ARIMA_ORDERS = {
    ("national", "potato"):  (2, 1, 2),
    ("national", "onion"):   (2, 1, 2),
    ("national", "brinjal"): (2, 1, 2),
    ("tn", "potato"):        (2, 1, 2),
    ("tn", "onion"):         (2, 1, 2),
    ("tn", "tomato"):        (2, 1, 2),
    ("tn", "brinjal"):       (2, 1, 2),
}

# XGBoost configuration
XGB_RMSE = 911.97
XGB_LAG_FEATURES = [1, 2, 3, 5, 7, 14, 21]
XGB_ROLL_WINDOWS = [3, 7, 14, 21]

# In-memory store for loaded configurations
MODELS_CONFIG: Dict[str, Any] = {}

def load_data(region: str, vegetable: str) -> pd.Series:
    """Helper to load and preprocess price series from CSV."""
    csv_path = DATA_DIR / region / f"{vegetable}_prices.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail=f"Data for {vegetable} in region {region} not found.")
    
    df = pd.read_csv(csv_path)
    
    # Parse date
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    else:
        raise HTTPException(status_code=500, detail="Data file missing 'date' column.")
        
    df = df.dropna(subset=["date"]).sort_values("date")
    
    # Normalize price column name
    price_col = None
    for col in ["price", "price_rs_per_quintal", "Price"]:
        if col in df.columns:
            price_col = col
            break
            
    if price_col is None:
        raise HTTPException(status_code=500, detail=f"Price column not found in data for {vegetable}.")
        
    df = df.rename(columns={price_col: "price"})
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.dropna(subset=["price"])
    
    # Handle outlier column if present
    if "outlier" in df.columns:
        df = df[~df["outlier"].astype(bool)]
        
    # Reindex to continuous daily and ffill/bfill gaps
    df = df.set_index("date")
    full_idx = pd.date_range(df.index.min(), df.index.max(), freq="D")
    series = df["price"].reindex(full_idx).ffill().bfill()
    series.name = "price"
    return series

def load_dataframe_for_xgb(region: str, vegetable: str) -> pd.DataFrame:
    """Helper to load full dataframe for XGBoost features."""
    csv_path = DATA_DIR / region / f"{vegetable}_prices.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail=f"Data for {vegetable} in region {region} not found.")
        
    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").set_index("date")
    
    price_col = None
    for col in ["price", "price_rs_per_quintal", "Price"]:
        if col in df.columns:
            price_col = col
            break
    if price_col:
        df = df.rename(columns={price_col: "price"})
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    
    # Reindex and forward fill
    df = df.asfreq("D").ffill()
    return df

def build_xgb_features(df: pd.DataFrame, lags: list, roll_wins: list) -> pd.DataFrame:
    """Recreation of xgb_utils.build_features to avoid external file dependence."""
    feat = df.copy()
    for k in lags:
        feat[f"lag_{k}"] = feat["price"].shift(k)
    for w in roll_wins:
        feat[f"roll_mean_{w}"] = feat["price"].shift(1).rolling(w).mean()
        feat[f"roll_std_{w}"]  = feat["price"].shift(1).rolling(w).std()
    
    feat["momentum_7"]  = feat["price"].shift(1).pct_change(7) * 100
    feat["momentum_14"] = feat["price"].shift(1).pct_change(14) * 100
    feat["dayofweek"]   = feat.index.dayofweek
    feat["dayofmonth"]  = feat.index.day
    feat["month"]       = feat.index.month
    feat["quarter"]     = feat.index.quarter
    
    if "arrivals" in feat.columns:
        feat["arrivals_lag1"] = feat["arrivals"].shift(1)
        feat["arrivals_lag7"] = feat["arrivals"].shift(7)
    return feat

def _load_models():
    """Load model configs."""
    regions = ["national", "tn"]
    vegetables = ["potato", "onion", "tomato", "brinjal"]
    
    for region in regions:
        for veg in vegetables:
            key = f"{region}_{veg}"
            model_path = MODEL_DIR / region / f"{veg}_model.pkl"
            
            if region == "national" and veg == "tomato":
                # This is XGBoost
                if model_path.exists():
                    try:
                        with open(model_path, "rb") as f:
                            saved = pickle.load(f)
                        MODELS_CONFIG[key] = {
                            "type": "xgboost",
                            "model": saved["model"],
                            "feat_cols": saved["feat_cols"],
                            "lag_features": saved.get("lag_features", XGB_LAG_FEATURES),
                            "roll_windows": saved.get("roll_windows", XGB_ROLL_WINDOWS)
                        }
                        print(f"[OK] Loaded XGBoost model for {key}")
                    except Exception as e:
                        print(f"[WARN] Error loading XGBoost model for {key}: {e}. Will fall back to ARIMA.")
                        MODELS_CONFIG[key] = {"type": "arima", "order": (2, 1, 2)}
                else:
                    print(f"[WARN] XGBoost model file {model_path} not found. Fallback to ARIMA.")
                    MODELS_CONFIG[key] = {"type": "arima", "order": (2, 1, 2)}
            else:
                # ARIMA
                order = DEFAULT_ARIMA_ORDERS.get((region, veg), (2, 1, 2))
                if model_path.exists():
                    try:
                        with open(model_path, "rb") as f:
                            saved = pickle.load(f)
                        # Extract order parameter
                        if isinstance(saved, dict) and "order" in saved:
                            order = saved["order"]
                        print(f"[OK] Loaded ARIMA order {order} for {key}")
                    except Exception as e:
                        print(f"[WARN] Error loading ARIMA config for {key}: {e}. Using default {order}.")
                else:
                    print(f"[WARN] ARIMA model file {model_path} not found. Using default {order}.")
                MODELS_CONFIG[key] = {
                    "type": "arima",
                    "order": order
                }
    print(f"\nLoaded {len(MODELS_CONFIG)} model configurations.")


@asynccontextmanager
async def lifespan(app):
    _load_models()
    yield
    MODELS_CONFIG.clear()


app = FastAPI(
    title="Vegetable Price Prediction API",
    description="FastAPI Backend serving price forecasts for Indian vegetables (National & Tamil Nadu regions).",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS so frontend can communicate
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_origin_regex=".*",
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "loaded_models_count": len(MODELS_CONFIG),
        "models": list(MODELS_CONFIG.keys())
    }

@app.get("/vegetables")
def get_vegetables():
    return {
        "regions": ["national", "tn"],
        "vegetables": ["potato", "onion", "tomato", "brinjal"]
    }

@app.get("/predict/{region}/{vegetable}")
def get_predictions(region: str, vegetable: str, days: int = Query(30, ge=1, le=30)):
    region = region.lower()
    vegetable = vegetable.lower()
    
    if region not in ["national", "tn"]:
        raise HTTPException(status_code=400, detail="Invalid region. Must be 'national' or 'tn'.")
    if vegetable not in ["potato", "onion", "tomato", "brinjal"]:
        raise HTTPException(status_code=400, detail="Invalid vegetable. Must be 'potato', 'onion', 'tomato', or 'brinjal'.")
        
    key = f"{region}_{vegetable}"
    config = MODELS_CONFIG.get(key)
    if not config:
        raise HTTPException(status_code=500, detail=f"Model configuration for {key} not loaded.")
        
    try:
        # Determine model file modification time
        model_path = MODEL_DIR / region / f"{vegetable}_model.pkl"
        import datetime
        last_updated = "Unknown"
        if model_path.exists():
            mtime = model_path.stat().st_mtime
            last_updated = datetime.datetime.fromtimestamp(mtime).strftime("%d-%m-%Y %H:%M")
        
        if config["type"] == "arima":
            from statsmodels.tsa.arima.model import ARIMA
            
            # Load price series
            series = load_data(region, vegetable)
            last_price = float(series.iloc[-1])
            last_date = series.index[-1]
            
            # Refit ARIMA using the saved order config
            model = ARIMA(series, order=config["order"], enforce_stationarity=False, enforce_invertibility=False)
            fit_res = model.fit(method_kwargs={"warn_convergence": False})
            
            # Forecast
            fc = fit_res.get_forecast(steps=days)
            fc_mean = fc.predicted_mean.tolist()
            fc_ci = fc.conf_int(alpha=0.05)
            
            prices = []
            for i in range(days):
                forecast_date = last_date + pd.Timedelta(days=i+1)
                low_val = max(0.0, float(fc_ci.iloc[i, 0]))
                high_val = float(fc_ci.iloc[i, 1])
                prices.append({
                    "day": i + 1,
                    "date": forecast_date.strftime("%Y-%m-%d"),
                    "price": round(max(0.0, fc_mean[i]), 2),
                    "low": round(low_val, 2),
                    "high": round(high_val, 2)
                })
                
            return {
                "region": region,
                "vegetable": vegetable,
                "model_type": "arima",
                "model_last_updated": last_updated,
                "last_observed_date": last_date.strftime("%Y-%m-%d"),
                "last_observed_price": round(last_price, 2),
                "forecast_days": days,
                "confidence_source": "model_ci",
                "prices": prices
            }
            
        elif config["type"] == "xgboost":
            df = load_dataframe_for_xgb(region, vegetable)
            last_price = float(df["price"].iloc[-1])
            last_date = df.index[-1]
            
            model = config["model"]
            feat_cols = config["feat_cols"]
            lags = config["lag_features"]
            roll_wins = config["roll_windows"]
            
            working = df.copy()
            forecasts = []
            
            for i in range(days):
                feat_df = build_xgb_features(working, lags=lags, roll_wins=roll_wins)
                X = feat_df.iloc[[-1]][feat_cols].fillna(0)
                pred = float(model.predict(X)[0])
                forecasts.append(pred)
                
                # Append predicted price to series recursively
                next_date = working.index[-1] + pd.Timedelta(days=1)
                next_row = pd.DataFrame({"price": [pred]}, index=[next_date])
                if "arrivals" in working.columns:
                    next_row["arrivals"] = working["arrivals"].iloc[-1]
                working = pd.concat([working, next_row])
                
            prices = []
            for i in range(days):
                forecast_date = last_date + pd.Timedelta(days=i+1)
                pred_price = forecasts[i]
                low_val = max(0.0, pred_price - XGB_RMSE)
                high_val = pred_price + XGB_RMSE
                prices.append({
                    "day": i + 1,
                    "date": forecast_date.strftime("%Y-%m-%d"),
                    "price": round(max(0.0, pred_price), 2),
                    "low": round(low_val, 2),
                    "high": round(high_val, 2)
                })
                
            return {
                "region": region,
                "vegetable": vegetable,
                "model_type": "xgboost",
                "model_last_updated": last_updated,
                "last_observed_date": last_date.strftime("%Y-%m-%d"),
                "last_observed_price": round(last_price, 2),
                "forecast_days": days,
                "confidence_source": "rmse_band",
                "prices": prices
            }
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
