import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
test_arima.py
=============
Walk-forward (expanding window) validation of the best ARIMA model.

  GIF 2 — walk_forward.gif
    Each frame adds ~7 more training days, refits ARIMA, and shows
    the 30-day ahead forecast vs the true held-out prices.
    This is the "learning through epochs" visualization.

  Also produces:
    - final_forecast.png   : 30-day forecast from last available data
    - walk_forward_metrics.csv : RMSE / MAE / MAPE per fold

Usage:
  python test_arima.py                     # use saved model order
  python test_arima.py --order 2 1 2       # override order
  python test_arima.py --horizon 14        # change forecast horizon
"""

import sys
import pickle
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

from arima_utils import (
    load_potato, metrics_dict, rmse, mae, mape,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
from evaluation_report import generate_testing_report
from statsmodels.tsa.arima.model import ARIMA


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — Walk-Forward Test Parameters
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: How many days ahead to forecast each fold.
#   Shorter (7–14) = more accurate. Longer (30–60) = more useful but noisier.
FORECAST_HORIZON = 30

# TUNE: Minimum training window before first fold begins.
#   Must be > 2× forecast horizon. Increase for more stable initial fits.
INIT_TRAIN_DAYS  = 180

# TUNE: Days added per fold. Smaller (3–5) = smoother GIF + more folds.
#   Larger (14–30) = faster execution, fewer folds.
STEP_DAYS        = 14

FIG_W, FIG_H     = 14, 7
DPI              = 120
FRAME_DUR        = 0.22       # TUNE: seconds per GIF frame
FINAL_PAUSE      = 3.5        # TUNE: seconds to hold the final frame


# ── Build one walk-forward frame ──────────────────────────────────────────────

def build_wf_frame(
    full_series: pd.Series,
    train: pd.Series,
    forecast_mean: pd.Series,
    forecast_ci: pd.DataFrame,
    fold: int,
    total_folds: int,
    fold_metrics: dict,
    is_final: bool = False,
) -> Image.Image:

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    # Full series in background (faint)
    ax.plot(full_series.index, full_series.values,
            color=STYLE["actual"], alpha=0.18, linewidth=0.8, zorder=1)

    # Training data
    ax.plot(train.index, train.values,
            color=STYLE["actual"], linewidth=1.5, label="Training Data", zorder=3)

    # Test window (actual values in forecast range — may be empty for future dates)
    test_window = full_series.reindex(forecast_mean.index)
    ax.plot(test_window.index, test_window.values,
            color=STYLE["subtext"], linewidth=1.2, linestyle="--",
            label="Actual (test)", zorder=3, alpha=0.85)

    # Forecast
    fc_color = STYLE["best"] if is_final else STYLE["forecast"]
    ax.plot(forecast_mean.index, forecast_mean.values,
            color=fc_color, linewidth=2.0, label=f"{FORECAST_HORIZON}-day Forecast",
            zorder=4)

    # Confidence intervals
    if forecast_ci is not None:
        ax.fill_between(
            forecast_ci.index,
            forecast_ci.iloc[:, 0],
            forecast_ci.iloc[:, 1],
            alpha=0.18, color=fc_color, zorder=2,
            label="95% Confidence Interval",
        )

    # Vertical divider: train | forecast
    ax.axvline(train.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.8)

    # Annotations
    order = fold_metrics.get("order", "?")
    n_train = len(train)

    if is_final:
        title_txt = (
            f"ARIMA{order}  -  FINAL 30-Day Forecast  -  "
            f"Train: {n_train} days  -  "
            f"RMSE: {fold_metrics.get('rmse','—')}  "
            f"MAPE: {fold_metrics.get('mape','—')}%"
        )
        title_color = STYLE["best"]
    else:
        title_txt = (
            f"ARIMA{order}  -  Walk-Forward Fold {fold}/{total_folds}  -  "
            f"Train: {n_train} days  -  "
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

    # Progress bar in subplot area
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
    bar_ax.text(0.5, 0.5, f"Fold {fold}/{total_folds}  ({progress*100:.0f}%)",
                ha="center", va="center", color=STYLE["text"], fontsize=8,
                transform=bar_ax.transAxes)

    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9, loc="upper left")

    fig.text(
        0.5, 0.005,
        "TN Potato Price Forecasting  -  Walk-Forward Validation  -  Data: AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ── Walk-forward runner ───────────────────────────────────────────────────────

def walk_forward_validation(series: pd.Series, order: tuple,
                             horizon: int = FORECAST_HORIZON) -> tuple:
    """
    Expanding-window walk-forward validation.
    Returns (all_metrics, frames)
    """
    frames        = []
    all_metrics   = []
    all_y_true    = []
    all_y_pred    = []
    fold          = 0

    # Calculate total folds
    n = len(series)
    fold_starts = range(INIT_TRAIN_DAYS, n - horizon, STEP_DAYS)
    total_folds = len(list(fold_starts))

    print(f"\nWalk-forward validation:")
    print(f"  Init train: {INIT_TRAIN_DAYS} days")
    print(f"  Step      : {STEP_DAYS} days/fold")
    print(f"  Horizon   : {horizon} days")
    print(f"  Total folds: {total_folds}")
    print()

    for train_end_idx in fold_starts:
        fold += 1
        train  = series.iloc[:train_end_idx]
        actual = series.iloc[train_end_idx: train_end_idx + horizon]

        if len(actual) < 3:
            continue

        # Fit ARIMA
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                model  = ARIMA(train, order=order,
                               enforce_stationarity=False,
                               enforce_invertibility=False)
                result = model.fit(method_kwargs={"warn_convergence": False})

            fc = result.get_forecast(steps=len(actual))
            fc_mean = fc.predicted_mean
            fc_ci   = fc.conf_int(alpha=0.05)

            # Align forecast index to actual dates
            fc_mean.index = actual.index
            fc_ci.index   = actual.index

        except Exception as e:
            print(f"  Fold {fold}: FAILED ({e})")
            continue

        # Metrics
        y_act  = actual.values
        y_pred = fc_mean.values
        fold_m = {
            "fold":   fold,
            "order":  order,
            "train_end": train.index[-1].date(),
            "rmse":   round(rmse(y_act, y_pred), 2),
            "mae":    round(mae(y_act, y_pred), 2),
            "mape":   round(mape(y_act, y_pred), 2),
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
            forecast_ci   = fc_ci,
            fold          = fold,
            total_folds   = total_folds,
            fold_metrics  = fold_m,
            is_final      = False,
        )
        frames.append((frame, FRAME_DUR))

    return all_metrics, frames, total_folds, np.array(all_y_true), np.array(all_y_pred)


# ── Final forecast ────────────────────────────────────────────────────────────

def final_forecast(series: pd.Series, order: tuple, horizon: int = 30) -> None:
    """Fit on full series and forecast `horizon` days ahead."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model  = ARIMA(series, order=order,
                       enforce_stationarity=False,
                       enforce_invertibility=False)
        result = model.fit(method_kwargs={"warn_convergence": False})

    fc     = result.get_forecast(steps=horizon)
    fc_mean = fc.predicted_mean
    fc_ci   = fc.conf_int(alpha=0.05)

    # Build index for future dates
    future_idx = pd.date_range(
        series.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D"
    )
    fc_mean.index = future_idx
    fc_ci.index   = future_idx

    # ── Plot ─────────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    # Last 120 days of history
    hist = series.iloc[-120:]
    ax.plot(hist.index, hist.values,
            color=STYLE["actual"], linewidth=1.6, label="Historical Price", zorder=3)

    ax.axvline(series.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.9)

    ax.plot(fc_mean.index, fc_mean.values,
            color=STYLE["best"], linewidth=2.2, label=f"{horizon}-Day Forecast", zorder=4)
    ax.fill_between(
        fc_ci.index, fc_ci.iloc[:, 0], fc_ci.iloc[:, 1],
        alpha=0.2, color=STYLE["best"], label="95% CI", zorder=2,
    )

    # Annotate last observed and first/last forecast
    last_price = series.iloc[-1]
    ax.annotate(
        f"Last: Rs.{last_price:,.0f}",
        xy=(series.index[-1], last_price),
        xytext=(-60, 20), textcoords="offset points",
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
        f"ARIMA{order}  -  {horizon}-Day Price Forecast  -  TN Potato",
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
        "TN Potato Price Forecasting  -  AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.03, 1, 1])
    out = OUTPUT_DIR / "final_forecast.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"])
    plt.close(fig)
    print(f"\nFinal forecast plot -> {out}")

    # Print forecast table
    print(f"\n  {'Date':<14} {'Forecast (Rs/Q)':<18} {'Lower 95%':<14} {'Upper 95%':<14}")
    print("  " + "-" * 60)
    for dt, fc_val, lo, hi in zip(
        fc_mean.index, fc_mean.values,
        fc_ci.iloc[:, 0].values, fc_ci.iloc[:, 1].values
    ):
        print(f"  {str(dt.date()):<14} {fc_val:>14,.0f}   {lo:>11,.0f}   {hi:>11,.0f}")

    return fc_mean, fc_ci


# ── Main ──────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="ARIMA Walk-Forward Test")
    parser.add_argument("--order",   nargs=3, type=int, default=None,
                        help="ARIMA order p d q (overrides saved model)")
    parser.add_argument("--horizon", type=int, default=FORECAST_HORIZON,
                        help="Forecast horizon in days")
    return parser.parse_args()


def main():
    ensure_dirs()
    args = parse_args()

    print("=" * 60)
    print("  Walk-Forward Validation — TN Potato ARIMA")
    print("=" * 60)

    # Load data
    series = load_potato()
    print(f"\nLoaded: {len(series)} days  "
          f"({series.index[0].date()} to {series.index[-1].date()})")

    # Load or use provided order
    model_path = MODEL_DIR / "best_arima.pkl"
    if args.order:
        order = tuple(args.order)
        print(f"Using provided order: ARIMA{order}")
    elif model_path.exists():
        with open(model_path, "rb") as f:
            saved = pickle.load(f)
        order = saved["order"]
        print(f"Loaded saved model: ARIMA{order}  AIC={saved['aic']}")
    else:
        print("ERROR: No saved model found. Run train_arima.py first, "
              "or pass --order p d q")
        sys.exit(1)

    horizon = args.horizon

    # ── Walk-forward validation ───────────────────────────────────────────────
    all_metrics, frames, total_folds, wf_y_true, wf_y_pred = walk_forward_validation(series, order, horizon)

    if not frames:
        print("ERROR: Walk-forward produced no frames.")
        sys.exit(1)

    # Summary stats across all folds
    df_metrics = pd.DataFrame(all_metrics)
    print(f"\nWalk-Forward Summary across {len(df_metrics)} folds:")
    print(f"  Mean RMSE  : {df_metrics['rmse'].mean():.2f}")
    print(f"  Mean MAE   : {df_metrics['mae'].mean():.2f}")
    print(f"  Mean MAPE  : {df_metrics['mape'].mean():.2f}%")
    print(f"  Best MAPE  : {df_metrics['mape'].min():.2f}%")
    print(f"  Worst MAPE : {df_metrics['mape'].max():.2f}%")

    df_metrics.to_csv(OUTPUT_DIR / "walk_forward_metrics.csv", index=False)
    print(f"Metrics saved -> {OUTPUT_DIR / 'walk_forward_metrics.csv'}")

    # ── Generate Testing Evaluation Report ──────────────────────────────────
    print("\n[Report]  Generating Testing Evaluation Report...")
    # Aggregate all fold actuals/predictions for overall test metrics
    all_actuals = []
    all_preds   = []
    for m in all_metrics:
        all_actuals.append(m.get("rmse", 0))  # we need raw values
        all_preds.append(0)

    # Use the mean metrics across all folds as a summary
    generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name=f"ARIMA{order}",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_test=wf_y_true,
        y_pred_test=wf_y_pred,  # placeholder
        hyperparams={
            "Order (p,d,q)": str(order),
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

    # ── Final forecast frame ──────────────────────────────────────────────────
    final_mean, final_ci = final_forecast(series, order, horizon)

    # Re-use last frame data for the "final frame" in GIF
    last_train = series
    last_fc_mean = final_mean.copy()
    last_fc_mean = last_fc_mean[:horizon]
    last_fc_ci   = final_ci[:horizon]
    last_fold_metrics = {
        "order": order,
        "rmse":  round(df_metrics["rmse"].mean(), 2),
        "mape":  round(df_metrics["mape"].mean(), 2),
    }

    final_frame = build_wf_frame(
        full_series   = series,
        train         = last_train,
        forecast_mean = last_fc_mean,
        forecast_ci   = last_fc_ci,
        fold          = total_folds,
        total_folds   = total_folds,
        fold_metrics  = last_fold_metrics,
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
        gif_path,
        save_all=True,
        append_images=gif_images[1:],
        duration=durations,
        loop=0,
        optimize=False,
    )
    print(f"GIF saved  ({gif_path.stat().st_size // 1024} KB)")

    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)
    print(f"  arima_search.gif    : {OUTPUT_DIR}/arima_search.gif")
    print(f"  walk_forward.gif    : {gif_path}")
    print(f"  final_forecast.png  : {OUTPUT_DIR}/final_forecast.png")
    print(f"  walk_forward_metrics.csv")


if __name__ == "__main__":
    main()
