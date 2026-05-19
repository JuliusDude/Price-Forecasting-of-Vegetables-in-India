"""
predictor_using_best_model.py  (National LSTM)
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
import joblib
from pathlib import Path

warnings.filterwarnings("ignore")

BASE_DIR   = Path(__file__).resolve().parent
MODEL_DIR  = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"
DATA_DIR   = BASE_DIR / "data"

SEQ_LENGTH  = 30
FIG_W, FIG_H, DPI = 13, 6, 130
BAND_FACTOR = 0.06

STYLE = {
    "bg":"#ffffff","panel":"#ffffff","text":"#000000","subtext":"#666666",
    "grid":"#cccccc","actual":"#0066cc","fitted":"#ff6600",
    "forecast":"#0099ff","best":"#009900",
}

def apply_style(fig, ax):
    fig.patch.set_facecolor(STYLE["bg"])
    ax_list = ax if hasattr(ax,"__iter__") else [ax]
    for a in ax_list:
        a.set_facecolor(STYLE["panel"]); a.tick_params(colors=STYLE["subtext"])
        a.xaxis.label.set_color(STYLE["text"]); a.yaxis.label.set_color(STYLE["text"])
        for s in a.spines.values(): s.set_edgecolor(STYLE["grid"])
        a.grid(True,color=STYLE["grid"],linewidth=0.5,alpha=0.6)

def ensure_dirs():
    for d in [OUTPUT_DIR, MODEL_DIR]: d.mkdir(parents=True, exist_ok=True)

def load_data():
    csv_path = DATA_DIR / "raw" / "N_brinjal21_26.csv"
    if not csv_path.exists():
        print(f"  [ERROR] Data file not found: {csv_path}"); sys.exit(1)
    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df = df.sort_values("date")
    # Normalise column name
    if "price_rs_per_quintal" in df.columns:
        df = df.rename(columns={"price_rs_per_quintal": "price"})
    return df

def get_model_and_scaler():
    model_path  = MODEL_DIR / "best_lstm.keras"
    scaler_path = DATA_DIR / "processed" / "scaler.pkl"
    if not model_path.exists():
        print(f"  [ERROR] No saved model at {model_path}. Run train_lstm.py first."); sys.exit(1)
    if not scaler_path.exists():
        print(f"  [ERROR] No scaler at {scaler_path}. Run train_lstm.py first."); sys.exit(1)
    import tensorflow as tf
    model  = tf.keras.models.load_model(model_path)
    scaler = joblib.load(scaler_path)
    print(f"  [model] Loaded LSTM from {model_path}")
    print(f"  [model] Loaded scaler from {scaler_path}")
    return model, scaler

def run_forecast(prices, model, scaler, days):
    scaled = scaler.transform(prices.reshape(-1,1)).flatten()
    window = list(scaled[-SEQ_LENGTH:])
    preds_scaled = []
    for _ in range(days):
        x = np.array(window[-SEQ_LENGTH:]).reshape(1, SEQ_LENGTH, 1)
        p = float(model.predict(x, verbose=0)[0][0])
        preds_scaled.append(p)
        window.append(p)
    preds = scaler.inverse_transform(np.array(preds_scaled).reshape(-1,1)).flatten()
    return preds

def print_table(df, last_price, days):
    print("\n+" + "-"*66 + "+")
    print(f"|{'NATIONAL BRINJAL PRICE FORECAST - LSTM':^66}|")
    print(f"|{f'Seq={SEQ_LENGTH} | Next {days} Days':^66}|")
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

def save_plot(dates, prices, df_fc, days):
    fig,ax=plt.subplots(figsize=(FIG_W,FIG_H),dpi=DPI); apply_style(fig,ax)
    n=min(90,len(dates)); hist_dates=dates[-n:]; hist_prices=prices[-n:]
    ax.plot(hist_dates,hist_prices,color=STYLE["actual"],linewidth=1.8,label="Historical Price",zorder=3)
    ax.axvline(dates[-1],color=STYLE["grid"],linewidth=1.0,linestyle=":",alpha=0.8)
    ax.plot(df_fc.index,df_fc["forecast"],color=STYLE["best"],linewidth=2.4,
            label=f"{days}-Day LSTM Forecast",zorder=4,marker="o",markersize=3.5)
    ax.fill_between(df_fc.index,df_fc["low"],df_fc["high"],alpha=0.20,color=STYLE["best"],zorder=2,
                    label=f"+/-{int(BAND_FACTOR*100)}% Band")
    lp=prices[-1]
    ax.scatter([dates[-1]],[lp],color=STYLE["actual"],s=60,zorder=5,label=f"Last Rs.{lp:,.0f}")
    ax.set_title(f"National Brinjal - LSTM - {days}-Day Forecast",color=STYLE["best"],fontsize=13,fontweight="bold",pad=10)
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
    p=argparse.ArgumentParser(description="National LSTM Predictor - Brinjal Prices")
    p.add_argument("--days",type=int,default=None,help="Forecast horizon in days")
    p.add_argument("--plot",action="store_true",help="Save forecast chart PNG")
    p.add_argument("days_pos",type=int,nargs="?",default=None,help=argparse.SUPPRESS)
    return p.parse_args()

def main():
    ensure_dirs(); args=parse_args(); days_input=args.days or args.days_pos
    print("\n" + "="*54)
    print("   LSTM Brinjal Price Predictor - National Average")
    print("="*54 + "\n")
    df=load_data()
    dates=df["date"].values; prices=df["price"].values
    last_date=pd.Timestamp(dates[-1]).date(); last_price=float(prices[-1])
    print(f"  Last data point: {last_date} -> Rs.{last_price:,.0f}/Quintal")
    model,scaler=get_model_and_scaler()
    if days_input is not None: days=days_input
    else:
        print()
        while True:
            raw=input("  Enter forecast horizon (e.g. 7 for +7 days): ").strip()
            if raw.isdigit() and int(raw)>0: days=int(raw); break
            print("  Please enter a positive integer.")
    if days<1: print("  Error: days must be >= 1"); sys.exit(1)
    if days>90: print("  Warning: horizons > 90 days may be unreliable for LSTM.")
    print(f"\n  Forecasting +{days} days ahead...")
    fc_vals=run_forecast(prices,model,scaler,days)
    idx=pd.date_range(pd.Timestamp(dates[-1])+pd.Timedelta(days=1),periods=days,freq="D")
    band=fc_vals*BAND_FACTOR
    df_fc=pd.DataFrame({"forecast":fc_vals.round(0).astype(int),
        "low":(fc_vals-band).round(0).astype(int),"high":(fc_vals+band).round(0).astype(int)},index=idx)
    print_table(df_fc,last_price,days)
    if args.plot or (days_input is None and input("  Save plot? [y/N]: ").strip().lower()=="y"):
        save_plot(pd.to_datetime(dates),prices,df_fc,days)
    print("  Done.\n")

if __name__=="__main__": main()
