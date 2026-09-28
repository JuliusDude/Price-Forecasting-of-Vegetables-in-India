import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
predict_grnn.py
===============
Interactive predictor — enter a horizon N, get an N-day-ahead
GRNN price forecast for TN Potatoes.

Usage
-----
  python predict_grnn.py              # interactive prompt
  python predict_grnn.py --days 9     # direct CLI
  python predict_grnn.py --days 30 --plot   # with chart saved

Output
------
  Printed table: Date | Forecast | Low | High
  Optional PNG : output/prediction_Nd.png
"""

import sys
import argparse
import warnings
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
from grnn_utils import (
    load_potato, ensure_dirs,
    STYLE, apply_style,
    OUTPUT_DIR, MODEL_DIR,
)
from grnn_model import GRNN


# ── Config ────────────────────────────────────────────────────────────────────

LAG         = 14
FIG_W       = 13
FIG_H       = 6
DPI         = 130
BAND_FACTOR = 0.06   # ±6% of forecast as uncertainty band


# ── Load or retrain model ─────────────────────────────────────────────────────

def get_model(series: pd.Series) -> GRNN:
    model_path = MODEL_DIR / "best_grnn.pkl"
    if model_path.exists():
        model = GRNN.load(model_path)
        print(f"  [model] Loaded from {model_path}  (sigma={model._sigma_:.5f})")
    else:
        print("  [model] No saved model found. Training now...")
        model = GRNN(sigma=None, lag=LAG)
        model.fit(series.values, verbose=True)
        ensure_dirs()
        model.save(model_path)
    return model


# ── Forecast ──────────────────────────────────────────────────────────────────

def run_forecast(series: pd.Series, model: GRNN, days: int) -> pd.DataFrame:
    """Return a DataFrame with columns: date, forecast, low, high."""
    fc_vals = model.forecast(series.values, steps=days)
    future_idx = pd.date_range(
        series.index[-1] + pd.Timedelta(days=1), periods=days, freq="D"
    )
    band = fc_vals * BAND_FACTOR
    df = pd.DataFrame({
        "date":     future_idx,
        "forecast": fc_vals.round(0).astype(int),
        "low":      (fc_vals - band).round(0).astype(int),
        "high":     (fc_vals + band).round(0).astype(int),
    })
    df.set_index("date", inplace=True)
    return df


# ── Print table ───────────────────────────────────────────────────────────────

def print_table(df: pd.DataFrame, last_price: float, days: int):
    print()
    print("┌" + "─" * 66 + "┐")
    print(f"│{'TN POTATO PRICE FORECAST — GRNN':^66}│")
    print(f"│{'Next ' + str(days) + ' Days':^66}│")
    print("├" + "─" * 14 + "┬" + "─" * 16 + "┬" + "─" * 16 + "┬" + "─" * 17 + "┤")
    print(f"│{'Date':^14}│{'Forecast (Rs./Q)':^16}│{'Low (Rs./Q)':^16}│{'High (Rs./Q)':^17}│")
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
    change_pct = change / last_price * 100
    direction = "▲" if change >= 0 else "▼"
    print(f"\n  Last observed price : Rs.{last_price:,.0f}/Quintal")
    print(f"  Day +{days} forecast     : Rs.{last_fc:,.0f}/Quintal  "
          f"{direction} {abs(change_pct):.1f}%  (Rs.{abs(change):,.0f} {'gain' if change>=0 else 'drop'})")
    print()


# ── Plot ──────────────────────────────────────────────────────────────────────

def save_plot(series: pd.Series, df: pd.DataFrame, days: int):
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
            label=f"{days}-Day GRNN Forecast", zorder=4, marker="o",
            markersize=3.5, markerfacecolor=STYLE["best"])

    # Band
    ax.fill_between(
        df.index, df["low"], df["high"],
        alpha=0.20, color=STYLE["best"], zorder=2,
        label=f"±{int(BAND_FACTOR*100)}% Uncertainty Band",
    )

    # Annotate first and last forecast point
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
        f"TN Potato Price  -  GRNN  -  {days}-Day Ahead Forecast",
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
        "GRNN Model  -  TN Potato Prices  -  AGMARKET 2024–2026",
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
        description="GRNN Predictor — TN Potato Prices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python predict_grnn.py                # interactive mode
  python predict_grnn.py --days 9       # predict 9 days ahead
  python predict_grnn.py --days 30 --plot   # +30 days with chart
        """,
    )
    parser.add_argument("--days",  type=int, default=None,
                        help="Forecast horizon in days (e.g. 9, 14, 30)")
    parser.add_argument("--plot",  action="store_true",
                        help="Save a forecast chart PNG")
    return parser.parse_args()


def main():
    ensure_dirs()
    args = parse_args()

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║   GRNN Potato Price Predictor — Tamil Nadu       ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    # Load data & model - use the same data file as training
    data_path = Path(__file__).resolve().parent / "data" / "potato21_26.csv"
    series = load_potato(data_path)
    model  = get_model(series)

    last_date  = series.index[-1].date()
    last_price = float(series.iloc[-1])
    print(f"  Last data point : {last_date}  ->  Rs.{last_price:,.0f}/Quintal")

    # Get horizon
    if args.days is not None:
        days = args.days
    else:
        print()
        while True:
            raw = input("  Enter forecast horizon (e.g. 9 for +9 days): ").strip()
            if raw.isdigit() and int(raw) > 0:
                days = int(raw)
                break
            print("  Please enter a positive integer.")

    if days < 1:
        print("  Error: days must be ≥ 1")
        sys.exit(1)
    if days > 365:
        print("  Warning: horizons > 365 days may be unreliable for GRNN.")

    print(f"\n  Forecasting +{days} days ahead...")
    df = run_forecast(series, model, days)
    print_table(df, last_price, days)

    if args.plot or (args.days is None and input("  Save plot? [y/N]: ").strip().lower() == "y"):
        save_plot(series, df, days)

    print("  Done.\n")


if __name__ == "__main__":
    main()
