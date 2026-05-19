"""
predictor_using_best_model.py  (National XGBoost)
==================================================
Usage:
  python predictor_using_best_model.py              # interactive
  python predictor_using_best_model.py --days 7     # +7 days
  python predictor_using_best_model.py --days 30 --plot
"""
import sys, pickle, argparse, warnings, os

# Fix Windows console encoding for Unicode characters
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"] = "utf-8"

import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from xgb_utils import (load_brinjal, build_features, ensure_dirs,
                        STYLE, apply_style, OUTPUT_DIR, MODEL_DIR)

FIG_W, FIG_H, DPI = 13, 6, 130
BAND_FACTOR = 0.06

def get_model():
    model_path = MODEL_DIR / "best_xgb.pkl"
    if not model_path.exists():
        print("  [ERROR] No saved model. Run train_xgb.py first."); sys.exit(1)
    with open(model_path, "rb") as f:
        saved = pickle.load(f)
    print(f"  [model] Loaded from {model_path}")
    print(f"  [model] Params: {saved.get('params',{})}")
    return saved["model"], saved["feat_cols"], saved["lag_features"], saved["roll_windows"], saved.get("params",{})

def run_forecast(df, model, feat_cols, lag_features, roll_windows, days):
    working = df.copy(); forecasts = []
    for _ in range(days):
        feat_df = build_features(working, lags=lag_features, roll_wins=roll_windows)
        X = feat_df.iloc[[-1]][feat_cols].fillna(0)
        pred = float(model.predict(X)[0]); forecasts.append(pred)
        nd = working.index[-1] + pd.Timedelta(days=1)
        nr = pd.DataFrame({"price":[pred]}, index=[nd])
        if "arrivals" in working.columns:
            nr["arrivals"] = working["arrivals"].iloc[-1]
        working = pd.concat([working, nr])
    idx = pd.date_range(df.index[-1]+pd.Timedelta(days=1), periods=days, freq="D")
    fc = np.array(forecasts); band = fc * BAND_FACTOR
    return pd.DataFrame({"forecast":fc.round(0).astype(int),
        "low":(fc-band).round(0).astype(int),"high":(fc+band).round(0).astype(int)}, index=idx)

def print_table(df, last_price, days, params):
    lr,dep,est = params.get("learning_rate","?"),params.get("max_depth","?"),params.get("n_estimators","?")
    print("\n+" + "-"*66 + "+")
    print(f"|{'NATIONAL BRINJAL PRICE FORECAST - XGBoost':^66}|")
    print(f"|{f'lr={lr} depth={dep} trees={est} | Next {days} Days':^66}|")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    print(f"|{'Date':^14}|{'Forecast (Rs/Q)':^16}|{'Low (Rs/Q)':^16}|{'High (Rs/Q)':^17}|")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    for dt,row in df.iterrows():
        d=dt.strftime("%d %b %Y")
        print(f"|{d:^14}|{row['forecast']:>14,}  |{row['low']:>14,}  |{row['high']:>15,}  |")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    lf=df["forecast"].iloc[-1]; ch=lf-last_price; cp=ch/last_price*100 if last_price else 0
    arrow="UP" if ch>=0 else "DOWN"
    print(f"\n  Last observed: Rs.{last_price:,.0f}/Q")
    print(f"  Day +{days} forecast: Rs.{lf:,.0f}/Q  {arrow} {abs(cp):.1f}% (Rs.{abs(ch):,.0f} {'gain' if ch>=0 else 'drop'})\n")

def save_plot(df_prices, df_fc, days, params):
    fig,ax=plt.subplots(figsize=(FIG_W,FIG_H),dpi=DPI); apply_style(fig,ax)
    hist=df_prices["price"].iloc[-min(90,len(df_prices)):]
    ax.plot(hist.index,hist.values,color=STYLE["actual"],linewidth=1.8,label="Historical Price",zorder=3)
    ax.axvline(df_prices.index[-1],color=STYLE["grid"],linewidth=1.0,linestyle=":",alpha=0.8)
    ax.plot(df_fc.index,df_fc["forecast"],color=STYLE["best"],linewidth=2.4,
            label=f"{days}-Day XGBoost Forecast",zorder=4,marker="o",markersize=3.5)
    ax.fill_between(df_fc.index,df_fc["low"],df_fc["high"],alpha=0.20,color=STYLE["best"],zorder=2,
                    label=f"+/-{int(BAND_FACTOR*100)}% Band")
    lp=df_prices["price"].iloc[-1]
    ax.scatter([df_prices.index[-1]],[lp],color=STYLE["actual"],s=60,zorder=5,label=f"Last Rs.{lp:,.0f}")
    lr,dep,est=params.get("learning_rate","?"),params.get("max_depth","?"),params.get("n_estimators","?")
    ax.set_title(f"National Brinjal - XGBoost (lr={lr},d={dep},t={est}) - {days}-Day Forecast",
                 color=STYLE["best"],fontsize=12,fontweight="bold",pad=10)
    ax.set_ylabel("Price (Rs/Quintal)",color=STYLE["text"],fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    plt.xticks(rotation=35,ha="right")
    ax.legend(facecolor=STYLE["panel"],labelcolor=STYLE["text"],edgecolor=STYLE["grid"],fontsize=9)
    plt.tight_layout(rect=[0,0.04,1,1])
    out=OUTPUT_DIR/f"prediction_{days}d.png"
    fig.savefig(out,dpi=DPI,bbox_inches="tight",facecolor=STYLE["bg"]); plt.close(fig)
    print(f"  Plot saved -> {out}")

def parse_args():
    p=argparse.ArgumentParser(description="National XGBoost Predictor - Brinjal Prices")
    p.add_argument("--days",type=int,default=None,help="Forecast horizon in days")
    p.add_argument("--plot",action="store_true",help="Save forecast chart PNG")
    p.add_argument("days_pos",type=int,nargs="?",default=None,help=argparse.SUPPRESS)
    return p.parse_args()

def main():
    ensure_dirs(); args=parse_args(); days_input=args.days or args.days_pos
    print("\n" + "="*54)
    print("   XGBoost Brinjal Price Predictor - National Average")
    print("="*54 + "\n")
    df=load_brinjal(); lp=float(df["price"].iloc[-1])
    print(f"  Last data point: {df.index[-1].date()} -> Rs.{lp:,.0f}/Quintal")
    model,feat_cols,lag_features,roll_windows,params=get_model()
    if days_input is not None: days=days_input
    else:
        print()
        while True:
            raw=input("  Enter forecast horizon (e.g. 7 for +7 days): ").strip()
            if raw.isdigit() and int(raw)>0: days=int(raw); break
            print("  Please enter a positive integer.")
    if days<1: print("  Error: days must be >= 1"); sys.exit(1)
    if days>90: print("  Warning: horizons > 90 days may be unreliable.")
    print(f"\n  Forecasting +{days} days ahead...")
    df_fc=run_forecast(df,model,feat_cols,lag_features,roll_windows,days)
    print_table(df_fc,lp,days,params)
    if args.plot or (days_input is None and input("  Save plot? [y/N]: ").strip().lower()=="y"):
        save_plot(df,df_fc,days,params)
    print("  Done.\n")

if __name__=="__main__": main()
