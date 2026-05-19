"""
predictor_using_best_model.py  (Tamil Nadu ARIMA)
==================================================
Usage:
  python predictor_using_best_model.py              # interactive
  python predictor_using_best_model.py --days 7     # +7 days
  python predictor_using_best_model.py --days 30 --plot
"""

import sys, os, pickle, argparse, warnings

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
from national_utils import (
    load_tn_brinjal, ensure_dirs,
    STYLE, apply_style,
    OUTPUT_DIR, MODEL_DIR,
)
from statsmodels.tsa.arima.model import ARIMA

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
FIG_W, FIG_H, DPI = 13, 6, 130


def load_data() -> pd.Series:
    """Load Tamil Nadu (TN) brinjal price data, trying local data first."""
    candidates = [
        DATA_DIR / "brinjal21_26.csv",
    ]
    csv_path = None
    for c in candidates:
        if c.exists():
            csv_path = c; break

    if csv_path:
        df = pd.read_csv(csv_path)
        df["date"] = pd.to_datetime(df["date"], dayfirst=True)
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df = df.dropna(subset=["date", "price"]).sort_values("date")
        full_idx = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
        series = df.set_index("date")["price"].reindex(full_idx).ffill().bfill()
        series.name = "price"
        print(f"  [data] Loaded {len(series)} days from {csv_path.name}")
        return series
    else:
        # Fallback to tn_utils
        return load_tn_brinjal()


def get_model_and_order(series):
    model_path = MODEL_DIR / "best_arima_tn.pkl"
    if model_path.exists():
        with open(model_path, "rb") as f:
            saved = pickle.load(f)
        order = saved["order"]
        print(f"  [model] Loaded saved ARIMA{order}  AIC={saved['aic']}")
        print(f"  [model] Refitting ARIMA{order} on latest data...")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = ARIMA(series, order=order,
                          enforce_stationarity=False, enforce_invertibility=False)
            result = model.fit(method_kwargs={"warn_convergence": False})
        return result, order
    else:
        print("  [model] No saved model found. Fitting ARIMA(2,1,2) as default...")
        order = (2, 1, 2)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = ARIMA(series, order=order,
                          enforce_stationarity=False, enforce_invertibility=False)
            result = model.fit(method_kwargs={"warn_convergence": False})
        return result, order


def run_forecast(series, result, days):
    fc = result.get_forecast(steps=days)
    fc_mean, fc_ci = fc.predicted_mean, fc.conf_int(alpha=0.05)
    idx = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=days, freq="D")
    fc_mean.index = idx; fc_ci.index = idx
    return pd.DataFrame({"forecast": fc_mean.round(0).astype(int),
        "low": fc_ci.iloc[:,0].round(0).astype(int),
        "high": fc_ci.iloc[:,1].round(0).astype(int)}, index=idx)


def print_table(df, last_price, days, order):
    print("\n+" + "-"*66 + "+")
    print(f"|{'TAMIL NADU (TN) BRINJAL PRICE FORECAST - ARIMA' + str(order):^66}|")
    print(f"|{'Next ' + str(days) + ' Days':^66}|")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    print(f"|{'Date':^14}|{'Forecast (Rs/Q)':^16}|{'Low 95% (Rs/Q)':^16}|{'High 95%(Rs/Q)':^17}|")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    for dt, row in df.iterrows():
        d = dt.strftime("%d %b %Y")
        print(f"|{d:^14}|{row['forecast']:>14,}  |{row['low']:>14,}  |{row['high']:>15,}  |")
    print("+" + "-"*14 + "+" + "-"*16 + "+" + "-"*16 + "+" + "-"*17 + "+")
    lf = df["forecast"].iloc[-1]; ch = lf - last_price
    cp = ch / last_price * 100 if last_price else 0
    arrow = "UP" if ch >= 0 else "DOWN"
    print(f"\n  Last observed price : Rs.{last_price:,.0f}/Quintal")
    print(f"  Day +{days} forecast     : Rs.{lf:,.0f}/Quintal  "
          f"{arrow} {abs(cp):.1f}%  (Rs.{abs(ch):,.0f} {'gain' if ch>=0 else 'drop'})\n")


def save_plot(series, df, days, order):
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)
    hist = series.iloc[-min(90, len(series)):]
    ax.plot(hist.index, hist.values, color=STYLE["actual"], linewidth=1.8,
            label="Historical Price", zorder=3)
    ax.axvline(series.index[-1], color=STYLE["grid"], linewidth=1.0, linestyle=":", alpha=0.8)
    ax.plot(df.index, df["forecast"], color=STYLE["best"], linewidth=2.4,
            label=f"{days}-Day ARIMA Forecast", zorder=4, marker="o", markersize=3.5)
    ax.fill_between(df.index, df["low"], df["high"], alpha=0.20, color=STYLE["best"],
                    zorder=2, label="95% Confidence Interval")
    lp = series.iloc[-1]
    ax.scatter([series.index[-1]], [lp], color=STYLE["actual"], s=60, zorder=5,
               label=f"Last Observed Rs.{lp:,.0f}")
    ax.set_title(f"Tamil Nadu (TN) Brinjal Price - ARIMA{order} - {days}-Day Forecast",
                 color=STYLE["best"], fontsize=13, fontweight="bold", pad=10)
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    plt.xticks(rotation=35, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9)
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    out = OUTPUT_DIR / f"prediction_{days}d.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"]); plt.close(fig)
    print(f"  Plot saved -> {out}")


def parse_args():
    p = argparse.ArgumentParser(description="Tamil Nadu (TN) ARIMA Predictor - Brinjal Prices")
    p.add_argument("--days", type=int, default=None, help="Forecast horizon in days")
    p.add_argument("--plot", action="store_true", help="Save forecast chart PNG")
    p.add_argument("days_pos", type=int, nargs="?", default=None, help=argparse.SUPPRESS)
    return p.parse_args()


def main():
    ensure_dirs(); args = parse_args(); days_input = args.days or args.days_pos
    print("\n" + "="*54)
    print("   ARIMA Brinjal Price Predictor - Tamil Nadu (TN)")
    print("="*54 + "\n")
    series = load_data()
    lp = float(series.iloc[-1])
    print(f"  Last data point: {series.index[-1].date()} -> Rs.{lp:,.0f}/Quintal")
    result, order = get_model_and_order(series)
    if days_input is not None:
        days = days_input
    else:
        print()
        while True:
            raw = input("  Enter forecast horizon (e.g. 7 for +7 days): ").strip()
            if raw.isdigit() and int(raw) > 0: days = int(raw); break
            print("  Please enter a positive integer.")
    if days < 1: print("  Error: days must >= 1"); sys.exit(1)
    if days > 365: print("  Warning: horizons > 365 days may be unreliable.")
    print(f"\n  Forecasting +{days} days ahead...")
    df = run_forecast(series, result, days)
    print_table(df, lp, days, order)
    if args.plot or (days_input is None and input("  Save plot? [y/N]: ").strip().lower() == "y"):
        save_plot(series, df, days, order)
    print("  Done.\n")


if __name__ == "__main__":
    main()
