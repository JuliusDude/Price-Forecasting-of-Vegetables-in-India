import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
test_grnn.py
============
Walk-forward (expanding window) validation of the GRNN model.

GIF Output — walk_forward.gif
  Each frame expands the training window by STEP_DAYS, refits GRNN,
  and overlays the N-day-ahead forecast vs true held-out prices.

Also produces:
  output/final_forecast.png
  output/walk_forward_metrics.csv

Usage:
  python test_grnn.py                    # default horizon=30
  python test_grnn.py --horizon 14       # custom horizon
  python test_grnn.py --lag 10           # override lag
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
from PIL import Image
from io import BytesIO
from pathlib import Path

warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Add AI-MAKE root to path for evaluation_report module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from grnn_utils import (
    load_potato, metrics_dict, rmse, mae, mape,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
from evaluation_report import generate_testing_report
from grnn_model import GRNN


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — Walk-Forward Test Parameters
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: How many days ahead to forecast each fold (7–60)
FORECAST_HORIZON = 30

# TUNE: Minimum training window before first fold (must be > LAG + 5)
INIT_TRAIN_DAYS  = 90

# TUNE: Days added per fold (3 = smooth, 14 = fast)
STEP_DAYS        = 7

# TUNE: Input window size (should match train_grnn.py LAG)
LAG              = 14

FIG_W, FIG_H     = 14, 7
DPI              = 120
FRAME_DUR        = 0.22       # TUNE: seconds per GIF frame
FINAL_PAUSE      = 3.5        # TUNE: seconds to hold final frame


# ── Frame builder ─────────────────────────────────────────────────────────────

def build_wf_frame(
    full_series:   pd.Series,
    train:         pd.Series,
    forecast_mean: pd.Series,
    fold:          int,
    total_folds:   int,
    fold_metrics:  dict,
    sigma:         float,
    is_final:      bool = False,
) -> Image.Image:

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    # Faint full series background
    ax.plot(full_series.index, full_series.values,
            color=STYLE["actual"], alpha=0.15, linewidth=0.8, zorder=1)

    # Training data
    ax.plot(train.index, train.values,
            color=STYLE["actual"], linewidth=1.5,
            label="Training Data", zorder=3)

    # Actual values in forecast window (for comparison)
    test_window = full_series.reindex(forecast_mean.index).dropna()
    if len(test_window) > 0:
        ax.plot(test_window.index, test_window.values,
                color=STYLE["subtext"], linewidth=1.2, linestyle="--",
                label="Actual (held-out)", zorder=3, alpha=0.85)

    # GRNN Forecast
    fc_color = STYLE["best"] if is_final else STYLE["forecast"]
    ax.plot(forecast_mean.index, forecast_mean.values,
            color=fc_color, linewidth=2.0,
            label=f"{len(forecast_mean)}-day GRNN Forecast", zorder=4)

    # Simple "uncertainty band" — ±1 rolling std of recent residuals
    if len(test_window) > 0:
        err_est = fold_metrics.get("rmse", 200)
        ax.fill_between(
            forecast_mean.index,
            forecast_mean.values - err_est,
            forecast_mean.values + err_est,
            alpha=0.15, color=fc_color, zorder=2,
            label=f"±RMSE band (~{err_est:.0f} Rs)",
        )

    # Divider
    ax.axvline(train.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.8)

    # Title
    if is_final:
        title_txt = (
            f"GRNN  -  sigma={sigma:.4f}  -  FINAL {len(forecast_mean)}-Day Forecast  -  "
            f"Train: {len(train)} days  -  "
            f"RMSE: {fold_metrics.get('rmse','—')}  "
            f"MAPE: {fold_metrics.get('mape','—')}%"
        )
        title_color = STYLE["best"]
    else:
        title_txt = (
            f"GRNN  -  sigma={sigma:.4f}  -  Fold {fold}/{total_folds}  -  "
            f"Train: {len(train)} days  -  "
            f"RMSE: {fold_metrics.get('rmse','—')}  "
            f"MAPE: {fold_metrics.get('mape','—')}%"
        )
        title_color = STYLE["text"]

    ax.set_title(title_txt, color=title_color, fontsize=12,
                 fontweight="bold", pad=10)
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=30, ha="right")

    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9, loc="upper left")

    # Progress bar
    progress = fold / total_folds
    bar_ax = fig.add_axes([0.12, 0.03, 0.76, 0.018])
    bar_ax.set_xlim(0, 1)
    bar_ax.set_ylim(0, 1)
    bar_ax.set_facecolor(STYLE["panel"])
    bar_ax.barh(0.5, progress, height=1.0, color=fc_color, alpha=0.7)
    bar_ax.barh(0.5, 1 - progress, left=progress, height=1.0,
                color=STYLE["grid"], alpha=0.5)
    bar_ax.set_xticks([])
    bar_ax.set_yticks([])
    for spine in bar_ax.spines.values():
        spine.set_visible(False)
    bar_ax.text(0.5, 0.5,
                f"Fold {fold}/{total_folds}  ({progress*100:.0f}%)",
                ha="center", va="center", color=STYLE["text"],
                fontsize=8, transform=bar_ax.transAxes)

    fig.text(
        0.5, 0.005,
        "TN Potato Price Forecasting  -  GRNN Walk-Forward  -  Data: AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ── Walk-forward ──────────────────────────────────────────────────────────────

def walk_forward_validation(
    series:  pd.Series,
    lag:     int,
    horizon: int,
    sigma:   float | None = None,
):
    frames      = []
    all_metrics = []
    all_y_true  = []
    all_y_pred  = []
    fold        = 0
    n           = len(series)
    fold_starts = list(range(INIT_TRAIN_DAYS, n - horizon, STEP_DAYS))
    total_folds = len(fold_starts)
    used_sigma  = sigma

    print(f"\nWalk-forward validation:")
    print(f"  Init train : {INIT_TRAIN_DAYS} days")
    print(f"  Step       : {STEP_DAYS} days/fold")
    print(f"  Horizon    : {horizon} days")
    print(f"  Total folds: {total_folds}\n")

    for train_end_idx in fold_starts:
        fold += 1
        train  = series.iloc[:train_end_idx]
        actual = series.iloc[train_end_idx: train_end_idx + horizon]

        if len(actual) < 3 or len(train) < lag + 5:
            continue

        try:
            # Re-optimize sigma every 10 folds to resolve pessimistic bias while maintaining speed
            current_sigma = None if (fold == 1 or fold % 10 == 0) else used_sigma
            g = GRNN(sigma=current_sigma, lag=lag)
            g.fit(train.values, verbose=False)
            used_sigma = g._sigma_

            fc_vals = g.forecast(train.values, steps=len(actual))
            fc_idx  = actual.index
            fc_mean = pd.Series(fc_vals, index=fc_idx)
        except Exception as e:
            print(f"  Fold {fold}: FAILED ({e})")
            continue

        y_act  = actual.values
        y_pred = fc_vals
        fold_m = {
            "fold":      fold,
            "lag":       lag,
            "sigma":     round(g._sigma_, 6),
            "train_end": train.index[-1].date(),
            "rmse":      round(rmse(y_act, y_pred), 2),
            "mae":       round(mae(y_act, y_pred), 2),
            "mape":      round(mape(y_act, y_pred), 2),
        }
        all_metrics.append(fold_m)
        all_y_true.extend(y_act[:len(y_pred)])
        all_y_pred.extend(y_pred[:len(y_act)])

        pct = fold / total_folds * 100
        print(f"  Fold {fold:>3}/{total_folds}  train={len(train)}d  "
              f"RMSE={fold_m['rmse']:>7.1f}  MAPE={fold_m['mape']:>5.1f}%  "
              f"[{'#'*int(pct/5):<20}] {pct:.0f}%")

        frame = build_wf_frame(
            full_series   = series,
            train         = train,
            forecast_mean = fc_mean,
            fold          = fold,
            total_folds   = total_folds,
            fold_metrics  = fold_m,
            sigma         = g._sigma_,
            is_final      = False,
        )
        frames.append((frame, FRAME_DUR))

    return all_metrics, frames, total_folds, used_sigma, np.array(all_y_true), np.array(all_y_pred)


# ── Final forecast static plot ────────────────────────────────────────────────

def final_forecast_plot(series: pd.Series, model: GRNN, horizon: int):
    fc_vals = model.forecast(series.values, steps=horizon)
    future_idx = pd.date_range(
        series.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D"
    )
    fc_mean = pd.Series(fc_vals, index=future_idx)
    sigma   = model._sigma_

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    hist = series.iloc[-120:]
    ax.plot(hist.index, hist.values,
            color=STYLE["actual"], linewidth=1.6, label="Historical Price", zorder=3)

    ax.axvline(series.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.9)

    ax.plot(fc_mean.index, fc_mean.values,
            color=STYLE["best"], linewidth=2.2,
            label=f"{horizon}-Day GRNN Forecast", zorder=4)

    rmse_est = 200  # rough estimate for band
    ax.fill_between(
        fc_mean.index,
        fc_mean.values - rmse_est,
        fc_mean.values + rmse_est,
        alpha=0.2, color=STYLE["best"], label="±RMSE band", zorder=2,
    )

    last_price = series.iloc[-1]
    ax.annotate(
        f"Last: Rs.{last_price:,.0f}",
        xy=(series.index[-1], last_price),
        xytext=(-70, 20), textcoords="offset points",
        color=STYLE["actual"], fontsize=9,
        arrowprops=dict(arrowstyle="->", color=STYLE["actual"], lw=1.2),
    )
    ax.annotate(
        f"+{horizon}d: Rs.{fc_mean.iloc[-1]:,.0f}",
        xy=(fc_mean.index[-1], fc_mean.iloc[-1]),
        xytext=(10, -30), textcoords="offset points",
        color=STYLE["best"], fontsize=9,
        arrowprops=dict(arrowstyle="->", color=STYLE["best"], lw=1.2),
    )

    ax.set_title(
        f"GRNN  -  sigma={sigma:.4f}  -  {horizon}-Day Price Forecast  -  TN Potato",
        color=STYLE["best"], fontsize=13, fontweight="bold", pad=10,
    )
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    plt.xticks(rotation=30, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=10)

    fig.text(
        0.5, 0.01,
        "TN Potato Price Forecasting  -  GRNN  -  AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.03, 1, 1])
    out = OUTPUT_DIR / "final_forecast.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"])
    plt.close(fig)
    print(f"\nFinal forecast plot -> {out}")

    print(f"\n  {'Date':<14} {'Forecast Rs./Q':<18} {'Low (−RMSE)':<16} {'High (+RMSE)'}")
    print("  " + "─" * 64)
    for dt, v in zip(fc_mean.index, fc_mean.values):
        print(f"  {str(dt.date()):<14} {v:>14,.0f}   {v-rmse_est:>12,.0f}   {v+rmse_est:>12,.0f}")

    return fc_mean


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="GRNN Walk-Forward Validation")
    parser.add_argument("--horizon", type=int, default=FORECAST_HORIZON)
    parser.add_argument("--lag",     type=int, default=LAG)
    return parser.parse_args()


def main():
    ensure_dirs()
    args = parse_args()

    print("=" * 60)
    print("  GRNN Walk-Forward Validation — TN Potato")
    print("=" * 60)

    # Load data using the same data file as training
    data_path = Path(__file__).resolve().parent / "data" / "potato21_26.csv"
    series = load_potato(data_path)
    print(f"\nLoaded: {len(series)} days  "
          f"({series.index[0].date()} -> {series.index[-1].date()})")

    # Try loading saved sigma from trained model
    model_path = MODEL_DIR / "best_grnn.pkl"
    saved_sigma = None
    if model_path.exists():
        saved_model = GRNN.load(model_path)
        saved_sigma = saved_model._sigma_
        print(f"Loaded saved model sigma={saved_sigma:.5f}")
    else:
        print("No saved model found — sigma will be found by LOO-CV on first fold.")

    horizon = args.horizon
    lag     = args.lag

    # ── Walk-forward ──────────────────────────────────────────────────────────
    all_metrics, frames, total_folds, final_sigma, wf_y_true, wf_y_pred = walk_forward_validation(
        series, lag, horizon, sigma=saved_sigma
    )

    if not frames:
        print("ERROR: No frames produced.")
        sys.exit(1)

    df_metrics = pd.DataFrame(all_metrics)
    print(f"\nWalk-Forward Summary ({len(df_metrics)} folds):")
    print(f"  Mean RMSE  : {df_metrics['rmse'].mean():.2f}")
    print(f"  Mean MAE   : {df_metrics['mae'].mean():.2f}")
    print(f"  Mean MAPE  : {df_metrics['mape'].mean():.2f}%")
    print(f"  Best MAPE  : {df_metrics['mape'].min():.2f}%")
    print(f"  Worst MAPE : {df_metrics['mape'].max():.2f}%")

    df_metrics.to_csv(OUTPUT_DIR / "walk_forward_metrics.csv", index=False)
    print(f"Metrics -> {OUTPUT_DIR / 'walk_forward_metrics.csv'}")

    # ── Generate Testing Evaluation Report ──────────────────────────────────
    print("\n[Report]  Generating Testing Evaluation Report...")
    generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name="GRNN (General Regression Neural Network)",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_test=wf_y_true,
        y_pred_test=wf_y_pred,
        hyperparams={
            "Lag": lag,
            "Sigma": f"{final_sigma:.6f}" if final_sigma else "auto (LOO-CV)",
            "Forecast Horizon": f"{horizon} days",
            "Init Train Days": INIT_TRAIN_DAYS,
            "Step Days": STEP_DAYS,
            "Total Folds": len(df_metrics),
        },
        extra_info={
            "Mean RMSE": f"{df_metrics['rmse'].mean():.2f}",
            "Mean MAE": f"{df_metrics['mae'].mean():.2f}",
            "Mean MAPE": f"{df_metrics['mape'].mean():.2f}%",
            "Best MAPE": f"{df_metrics['mape'].min():.2f}%",
            "Worst MAPE": f"{df_metrics['mape'].max():.2f}%",
        },
        fold_metrics_df=df_metrics,
    )

    # ── Final forecast ────────────────────────────────────────────────────────
    if model_path.exists():
        final_model = saved_model
    else:
        final_model = GRNN(sigma=final_sigma, lag=lag)
        final_model.fit(series.values, verbose=False)

    fc_mean = final_forecast_plot(series, final_model, horizon)

    # ── Append final GIF frame ────────────────────────────────────────────────
    last_m = {
        "order": (lag, 0, 0),
        "rmse":  round(df_metrics["rmse"].mean(), 2),
        "mape":  round(df_metrics["mape"].mean(), 2),
    }
    final_frame = build_wf_frame(
        full_series   = series,
        train         = series,
        forecast_mean = fc_mean,
        fold          = total_folds,
        total_folds   = total_folds,
        fold_metrics  = last_m,
        sigma         = final_model._sigma_,
        is_final      = True,
    )
    frames.append((final_frame, FINAL_PAUSE))

    # ── Save GIF ──────────────────────────────────────────────────────────────
    gif_path = OUTPUT_DIR / "walk_forward.gif"
    print(f"\nBuilding GIF ({len(frames)} frames) -> {gif_path}")

    images    = [f[0] for f in frames]
    durations = [int(f[1] * 1000) for f in frames]

    gif_images = [img.convert("RGBA").convert("P",
                  palette=Image.Palette.ADAPTIVE, colors=256)
                  for img in images]

    gif_images[0].save(
        gif_path, save_all=True, append_images=gif_images[1:],
        duration=durations, loop=0, optimize=False,
    )
    print(f"GIF saved  ({gif_path.stat().st_size // 1024} KB)")

    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)
    print(f"  grnn_fit.gif           : {OUTPUT_DIR}/grnn_fit.gif")
    print(f"  walk_forward.gif       : {gif_path}")
    print(f"  final_forecast.png     : {OUTPUT_DIR}/final_forecast.png")
    print(f"  walk_forward_metrics.csv")


if __name__ == "__main__":
    main()
