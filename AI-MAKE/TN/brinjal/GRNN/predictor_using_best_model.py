"""
predictor_using_best_model.py  (National GRNN)
===============================================
Usage:
  python predictor_using_best_model.py              # interactive
  python predictor_using_best_model.py --days 7     # +7 days
  python predictor_using_best_model.py --days 30 --plot
"""
import sys, argparse, warnings, os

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
from grnn_utils import (load_brinjal, ensure_dirs, STYLE, apply_style, OUTPUT_DIR, MODEL_DIR)
from grnn_model import GRNN

LAG = 14
FIG_W, FIG_H, DPI = 13, 6, 130
BAND_FACTOR = 0.06

def get_model(series):
    model_path = MODEL_DIR / "best_grnn.pkl"
    if model_path.exists():
        model = GRNN.load(model_path)
        print(f"  [model] Loaded from {model_path}  (sigma={model._sigma_:.5f})")
    else:
        print("  [model] No saved model found. Training now...")
        model = GRNN(sigma=None, lag=LAG)
        model.fit(series.values, verbose=True)
        ensure_dirs(); model.save(model_path)
    return model

def run_forecast(series, model, days):
    fc_vals = model.forecast(series.values, steps=days)
    idx = pd.date_range(series.index[-1]+pd.Timedelta(days=1), periods=days, freq="D")
    band = fc_vals * BAND_FACTOR
    return pd.DataFrame({"forecast":fc_vals.round(0).astype(int),
        "low":(fc_vals-band).round(0).astype(int),"high":(fc_vals+band).round(0).astype(int)}, index=idx)

def print_table(df, last_price, days):
    print("\n+" + "-"*66 + "+")
    print(f"|{'NATIONAL Brinjal PRICE FORECAST - GRNN':^66}|")
    print(f"|{'Next '+str(days)+' Days':^66}|")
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

def save_plot(series, df, days):
    fig,ax=plt.subplots(figsize=(FIG_W,FIG_H),dpi=DPI); apply_style(fig,ax)
    hist=series.iloc[-min(90,len(series)):]
    ax.plot(hist.index,hist.values,color=STYLE["actual"],linewidth=1.8,label="Historical Price",zorder=3)
    ax.axvline(series.index[-1],color=STYLE["grid"],linewidth=1.0,linestyle=":",alpha=0.8)
    ax.plot(df.index,df["forecast"],color=STYLE["best"],linewidth=2.4,
            label=f"{days}-Day GRNN Forecast",zorder=4,marker="o",markersize=3.5)
    ax.fill_between(df.index,df["low"],df["high"],alpha=0.20,color=STYLE["best"],zorder=2,
                    label=f"+/-{int(BAND_FACTOR*100)}% Band")
    lp=series.iloc[-1]
    ax.scatter([series.index[-1]],[lp],color=STYLE["actual"],s=60,zorder=5,label=f"Last Rs.{lp:,.0f}")
    ax.set_title(f"National Brinjal - GRNN - {days}-Day Forecast",color=STYLE["best"],fontsize=13,fontweight="bold",pad=10)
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
    p = argparse.ArgumentParser(description="National GRNN Predictor - Brinjal Prices")
    p.add_argument("--days",type=int,default=None,help="Forecast horizon in days")
    p.add_argument("--plot",action="store_true",help="Save forecast chart PNG")
    p.add_argument("days_pos",type=int,nargs="?",default=None,help=argparse.SUPPRESS)
    return p.parse_args()

def main():
    ensure_dirs(); args=parse_args(); days_input=args.days or args.days_pos
    print("\n" + "="*54)
    print("   GRNN Brinjal Price Predictor - National Average")
    print("="*54 + "\n")
    data_path = Path(__file__).resolve().parent / "data" / "N_brinjal21_26.csv"
    series=load_brinjal(data_path)
    lp=float(series.iloc[-1])
    print(f"  Last data point: {series.index[-1].date()} -> Rs.{lp:,.0f}/Quintal")
    model=get_model(series)
    if days_input is not None: days=days_input
    else:
        print()
        while True:
            raw=input("  Enter forecast horizon (e.g. 7 for +7 days): ").strip()
            if raw.isdigit() and int(raw)>0: days=int(raw); break
            print("  Please enter a positive integer.")
    if days<1: print("  Error: days must be >= 1"); sys.exit(1)
    if days>365: print("  Warning: horizons > 365 days may be unreliable.")
    print(f"\n  Forecasting +{days} days ahead...")
    df=run_forecast(series,model,days)
    print_table(df,lp,days)
    if args.plot or (days_input is None and input("  Save plot? [y/N]: ").strip().lower()=="y"):
        save_plot(series,df,days)
    print("  Done.\n")

if __name__=="__main__": main()
