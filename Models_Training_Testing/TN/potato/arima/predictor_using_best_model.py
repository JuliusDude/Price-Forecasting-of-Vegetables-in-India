"""
predictor_using_best_model.py  (ARIMA)
======================================
Interactive predictor — enter a horizon N, get an N-day-ahead
ARIMA price forecast for TN Potatoes.

Usage
-----
  python predictor_using_best_model.py              # interactive prompt
  python predictor_using_best_model.py --days 7     # predict +7 days
  python predictor_using_best_model.py --days 30 --plot   # +30 days with chart

Output
------
  Printed table: Date | Forecast | Lower 95% | Upper 95%
  Optional PNG : output/prediction_Nd.png
"""

import sys
import os
import pickle
import argparse
import warnings

# Fix Windows console encoding for Unicode characters (Rs., ▲, ▼, box-drawing)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"] = "utf-8"
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
from pathlib import Path

warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arima_utils import (
    ensure_dirs,
    STYLE, apply_style,
    OUTPUT_DIR, MODEL_DIR,
)
from statsmodels.tsa.arima.model import ARIMA

BASE_DIR  = Path(__file__).resolve().parent
DATA_DIR  = BASE_DIR / "data"

def load_potato_local() -> pd.Series:
    """Load TN Potato price series from best available CSV."""
    # Try local data dir first (has the actual data)
    candidates = [
        DATA_DIR / "tn_potato_prices.csv",
        BASE_DIR.parent / "cleaned" / "TN_potato_clean.csv",
        BASE_DIR.parent.parent / "cleaned" / "TN_potato_clean.csv",
    ]
    csv_path = None
    for c in candidates:
        if c.exists():
            csv_path = c; break
    if csv_path is None:
        print("  [ERROR] No data file found. Checked:", [str(c) for c in candidates])
        sys.exit(1)

    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"], dayfirst=True)
    df = df.sort_values("date").set_index("date")

    # Normalise column names
    if "price_rs_per_quintal" in df.columns:
        df = df.rename(columns={"price_rs_per_quintal": "price"})

    # Handle outlier column if present
    if "outlier" in df.columns:
        df = df[~df["outlier"]]

    # Reindex to continuous daily, forward-fill gaps
    full_idx = pd.date_range(df.index.min(), df.index.max(), freq="D")
    series = df["price"].reindex(full_idx).ffill().bfill()
    series.name = "price"
    print(f"  [data] Loaded {len(series)} days from {csv_path.name}")
    return series


# ── Config ────────────────────────────────────────────────────────────────────

FIG_W     = 13
FIG_H     = 6
DPI       = 130


# ── Load saved model ─────────────────────────────────────────────────────────

def get_model_and_order(series: pd.Series):
    """
    Load the best saved ARIMA model.
    Returns (fitted_result, order_tuple).
    If no saved model, refits from scratch using order (2,1,2) as default.
    """
    model_path = MODEL_DIR / "best_arima.pkl"
    if model_path.exists():
        with open(model_path, "rb") as f:
            saved = pickle.load(f)
        order = saved["order"]
        print(f"  [model] Loaded saved ARIMA{order}  AIC={saved['aic']}")
        # Re-fit on the current full series for fresh forecasting
        print(f"  [model] Refitting ARIMA{order} on latest data...")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = ARIMA(series, order=order,
                          enforce_stationarity=False,
                          enforce_invertibility=False)
            result = model.fit(method_kwargs={"warn_convergence": False})
        return result, order
    else:
        print("  [model] No saved model found. Fitting ARIMA(2,1,2) as default...")
        order = (2, 1, 2)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = ARIMA(series, order=order,
                          enforce_stationarity=False,
                          enforce_invertibility=False)
            result = model.fit(method_kwargs={"warn_convergence": False})
        return result, order


# ── Forecast ──────────────────────────────────────────────────────────────────

def run_forecast(series: pd.Series, result, days: int) -> pd.DataFrame:
    """Return a DataFrame with columns: forecast, low, high."""
    fc = result.get_forecast(steps=days)
    fc_mean = fc.predicted_mean
    fc_ci   = fc.conf_int(alpha=0.05)

    future_idx = pd.date_range(
        series.index[-1] + pd.Timedelta(days=1), periods=days, freq="D"
    )
    fc_mean.index = future_idx
    fc_ci.index   = future_idx

    df = pd.DataFrame({
        "forecast": fc_mean.round(0).astype(int),
        "low":      fc_ci.iloc[:, 0].round(0).astype(int),
        "high":     fc_ci.iloc[:, 1].round(0).astype(int),
    }, index=future_idx)
    df.index.name = "date"
    return df


# ── Print table ───────────────────────────────────────────────────────────────

def print_table(df: pd.DataFrame, last_price: float, days: int, order: tuple):
    print()
    print("┌" + "─" * 66 + "┐")
    print(f"│{'TN POTATO PRICE FORECAST — ARIMA' + str(order):^66}│")
    print(f"│{'Next ' + str(days) + ' Days':^66}│")
    print("├" + "─" * 14 + "┬" + "─" * 16 + "┬" + "─" * 16 + "┬" + "─" * 17 + "┤")
    print(f"│{'Date':^14}│{'Forecast (Rs./Q)':^16}│{'Low 95% (Rs./Q)':^16}│{'High 95% (Rs./Q)':^17}│")
    print("├" + "─" * 14 + "┼" + "─" * 16 + "┼" + "─" * 16 + "┼" + "─" * 17 + "┤")

    for dt, row in df.iterrows():
        date_str = dt.strftime("%d %b %Y")
        print(
            f"│{date_str:^14}│"
            f"{row['forecast']:>14,}  │"
            f"{row['low']:>14,}  │"
            f"{row['high']:>15,}  │"
        )

    print("└" + "─" * 14 + "┴" + "─" * 16 + "┴" + "─" * 16 + "┴" + "─" * 17 + "┘")

    last_fc   = df["forecast"].iloc[-1]
    change    = last_fc - last_price
    change_pct = change / last_price * 100 if last_price != 0 else 0
    direction = "▲" if change >= 0 else "▼"
    print(f"\n  Last observed price : Rs.{last_price:,.0f}/Quintal")
    print(f"  Day +{days} forecast     : Rs.{last_fc:,.0f}/Quintal  "
          f"{direction} {abs(change_pct):.1f}%  (Rs.{abs(change):,.0f} {'gain' if change>=0 else 'drop'})")
    print()


# ── Plot ──────────────────────────────────────────────────────────────────────

def save_plot(series: pd.Series, df: pd.DataFrame, days: int, order: tuple):
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    # Recent history (last 90 days or all if shorter)
    hist = series.iloc[-min(90, len(series)):]
    ax.plot(hist.index, hist.values,
            color=STYLE["actual"], linewidth=1.8,
            label="Historical Price", zorder=3)

    ax.axvline(series.index[-1], color=STYLE["grid"],
               linewidth=1.0, linestyle=":", alpha=0.8)

    # Forecast line
    ax.plot(df.index, df["forecast"],
            color=STYLE["best"], linewidth=2.4,
            label=f"{days}-Day ARIMA Forecast", zorder=4, marker="o",
            markersize=3.5, markerfacecolor=STYLE["best"])

    # Confidence band
    ax.fill_between(
        df.index, df["low"], df["high"],
        alpha=0.20, color=STYLE["best"], zorder=2,
        label="95% Confidence Interval",
    )

    # Annotate first and last forecast
    ax.annotate(
        f"  Day +1\n  Rs.{df['forecast'].iloc[0]:,}",
        xy=(df.index[0], df["forecast"].iloc[0]),
        color=STYLE["forecast"], fontsize=8,
    )
    ax.annotate(
        f"  Day +{days}\n  Rs.{df['forecast'].iloc[-1]:,}",
        xy=(df.index[-1], df["forecast"].iloc[-1]),
        color=STYLE["best"], fontsize=9, fontweight="bold",
    )

    # Last observed
    last_price = series.iloc[-1]
    ax.scatter([series.index[-1]], [last_price],
               color=STYLE["actual"], s=60, zorder=5,
               label=f"Last Observed Rs.{last_price:,.0f}")

    ax.set_title(
        f"TN Potato Price  -  ARIMA{order}  -  {days}-Day Ahead Forecast",
        color=STYLE["best"], fontsize=13, fontweight="bold", pad=10,
    )
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
    plt.xticks(rotation=35, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9)

    fig.text(
        0.5, 0.01,
        "ARIMA Model  -  TN Potato Prices  -  AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.04, 1, 1])
    out = OUTPUT_DIR / f"prediction_{days}d.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"])
    plt.close(fig)
    print(f"  Plot saved -> {out}")
    return out


# ── Main ──────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="ARIMA Predictor — TN Potato Prices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python predictor_using_best_model.py                # interactive mode
  python predictor_using_best_model.py --days 7       # predict 7 days ahead
  python predictor_using_best_model.py --days 30 --plot   # +30 days with chart
        """,
    )
    parser.add_argument("--days",  type=int, default=None,
                        help="Forecast horizon in days (e.g. 7, 14, 30)")
    parser.add_argument("--plot",  action="store_true",
                        help="Save a forecast chart PNG")
    # Also accept positional argument for convenience: python predict.py 7
    parser.add_argument("days_pos", type=int, nargs="?", default=None,
                        help=argparse.SUPPRESS)
    return parser.parse_args()


def main():
    ensure_dirs()
    args = parse_args()

    # Support both `--days 7` and positional `7`
    days_input = args.days or args.days_pos

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║   ARIMA Potato Price Predictor — Tamil Nadu      ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    # Load data
    series = load_potato_local()
    last_date  = series.index[-1].date()
    last_price = float(series.iloc[-1])
    print(f"  Last data point : {last_date}  ->  Rs.{last_price:,.0f}/Quintal")

    # Load model and get order
    result, order = get_model_and_order(series)

    # Get horizon
    if days_input is not None:
        days = days_input
    else:
        print()
        while True:
            raw = input("  Enter forecast horizon (e.g. 7 for +7 days): ").strip()
            if raw.isdigit() and int(raw) > 0:
                days = int(raw)
                break
            print("  Please enter a positive integer.")

    if days < 1:
        print("  Error: days must be ≥ 1")
        sys.exit(1)
    if days > 365:
        print("  Warning: horizons > 365 days may be unreliable for ARIMA.")

    print(f"\n  Forecasting +{days} days ahead...")
    df = run_forecast(series, result, days)
    print_table(df, last_price, days, order)

    if args.plot or (days_input is None and input("  Save plot? [y/N]: ").strip().lower() == "y"):
        save_plot(series, df, days, order)

    print("  Done.\n")


if __name__ == "__main__":
    main()
