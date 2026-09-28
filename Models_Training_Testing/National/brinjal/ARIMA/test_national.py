import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
test_national.py
================
Walk-forward validation of the best National ARIMA model + 30-day forecast GIF.
Run AFTER train_national.py has saved models/best_arima_national.pkl.

Usage:
  python test_national.py
  python test_national.py --order 2 1 2
  python test_national.py --horizon 14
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

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))

from national_utils import (
    load_national_brinjal, train_test_split, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
from arima_utils import STYLE, apply_style, rmse, mae, mape

sys.path.insert(0, str(THIS_DIR.parent.parent.parent))
from evaluation_report import generate_testing_report
from statsmodels.tsa.arima.model import ARIMA


# ── Config ────────────────────────────────────────────────────────────────────
FORECAST_HORIZON = 30
INIT_TRAIN_DAYS  = 180   # 6 months initial window (more data available)
STEP_DAYS        = 14    # 2-week steps to keep GIF manageable (~125 folds -> ~63 frames)
FIG_W, FIG_H     = 14, 7
DPI              = 120
FRAME_DUR        = 0.20
FINAL_PAUSE      = 3.5


# ── Frame builder ─────────────────────────────────────────────────────────────

def build_wf_frame(full_series, train, fc_mean, fc_ci,
                   fold, total_folds, fold_metrics, is_final=False):
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    # Faint full history
    ax.plot(full_series.index, full_series.values,
            color=STYLE["actual"], alpha=0.15, linewidth=0.7, zorder=1)

    # Training window
    ax.plot(train.index, train.values,
            color=STYLE["actual"], linewidth=1.4,
            label="Training Data", zorder=3)

    # Actual held-out (may be empty for final future forecast)
    test_w = full_series.reindex(fc_mean.index)
    ax.plot(test_w.index, test_w.values,
            color=STYLE["subtext"], linewidth=1.2, linestyle="--",
            label="Actual (test)", zorder=3, alpha=0.85)

    # Forecast
    fc_color = STYLE["best"] if is_final else STYLE["forecast"]
    ax.plot(fc_mean.index, fc_mean.values,
            color=fc_color, linewidth=2.0,
            label=f"{FORECAST_HORIZON}-day Forecast", zorder=4)

    if fc_ci is not None:
        ax.fill_between(fc_ci.index, fc_ci.iloc[:, 0], fc_ci.iloc[:, 1],
                        alpha=0.18, color=fc_color, zorder=2,
                        label="95% CI")

    ax.axvline(train.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.8)

    order = fold_metrics.get("order", "?")
    if is_final:
        title = (f"[National] ARIMA{order}  FINAL Forecast  "
                 f"Train: {len(train)}d  "
                 f"Mean RMSE: {fold_metrics.get('rmse','--')}  "
                 f"Mean MAPE: {fold_metrics.get('mape','--')}%")
        title_c = STYLE["best"]
    else:
        title = (f"[National] ARIMA{order}  Fold {fold}/{total_folds}  "
                 f"Train: {len(train)}d  "
                 f"RMSE: {fold_metrics.get('rmse','--')}  "
                 f"MAPE: {fold_metrics.get('mape','--')}%")
        title_c = STYLE["text"]

    ax.set_title(title, color=title_c, fontsize=12, fontweight="bold", pad=10)
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    plt.xticks(rotation=30, ha="right")

    # Progress bar
    pct = fold / total_folds
    bar = fig.add_axes([0.12, 0.03, 0.76, 0.018])
    bar.set_xlim(0, 1); bar.set_ylim(0, 1)
    bar.set_facecolor(STYLE["panel"])
    bar.barh(0.5, pct, height=1.0, color=fc_color, alpha=0.7)
    bar.barh(0.5, 1 - pct, left=pct, height=1.0, color=STYLE["grid"], alpha=0.5)
    for sp in bar.spines.values(): sp.set_visible(False)
    bar.set_xticks([]); bar.set_yticks([])
    bar.text(0.5, 0.5, f"Fold {fold}/{total_folds}  ({pct*100:.0f}%)",
             ha="center", va="center", color=STYLE["text"],
             fontsize=8, transform=bar.transAxes)

    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9, loc="upper left")
    fig.text(0.5, 0.005,
             "National Brinjal Price Forecasting  Walk-Forward Validation  AGMARKET 2021-2026",
             ha="center", color=STYLE["subtext"], fontsize=8)

    plt.tight_layout(rect=[0, 0.06, 1, 1])
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ── Walk-forward runner ───────────────────────────────────────────────────────

def walk_forward(series, order, horizon):
    frames, metrics_list = [], []
    all_y_true, all_y_pred = [], []
    fold_starts = range(INIT_TRAIN_DAYS, len(series) - horizon, STEP_DAYS)
    total = len(list(fold_starts))
    print(f"\nWalk-forward: {total} folds  "
          f"(init={INIT_TRAIN_DAYS}d, step={STEP_DAYS}d, horizon={horizon}d)\n")

    for fold, end_idx in enumerate(fold_starts, 1):
        train  = series.iloc[:end_idx]
        actual = series.iloc[end_idx: end_idx + horizon]
        if len(actual) < 3:
            continue

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = ARIMA(train, order=order,
                            enforce_stationarity=False,
                            enforce_invertibility=False).fit(
                    method_kwargs={"warn_convergence": False})
            fc      = res.get_forecast(steps=len(actual))
            fc_mean = fc.predicted_mean
            fc_ci   = fc.conf_int(alpha=0.05)
            fc_mean.index = actual.index
            fc_ci.index   = actual.index
        except Exception as e:
            print(f"  Fold {fold}: FAILED ({e})")
            continue

        m = {
            "fold":      fold,
            "order":     order,
            "train_end": train.index[-1].date(),
            "rmse":      round(rmse(actual.values, fc_mean.values), 2),
            "mae":       round(mae(actual.values, fc_mean.values), 2),
            "mape":      round(mape(actual.values, fc_mean.values), 2),
        }
        metrics_list.append(m)
        all_y_true.extend(actual.values[:len(fc_mean)])
        all_y_pred.extend(fc_mean.values[:len(actual)])
        pct = fold / total * 100
        print(f"  Fold {fold:>3}/{total}  n_train={len(train):>4}  "
              f"RMSE={m['rmse']:>7.1f}  MAPE={m['mape']:>5.1f}%  "
              f"[{'#'*int(pct/4):<25}] {pct:.0f}%")

        frames.append((
            build_wf_frame(series, train, fc_mean, fc_ci,
                           fold, total, m, is_final=False),
            FRAME_DUR,
        ))

    return metrics_list, frames, total, np.array(all_y_true), np.array(all_y_pred)


# ── Final forecast plot (static PNG) ─────────────────────────────────────────

def final_forecast_plot(series, order, horizon):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = ARIMA(series, order=order,
                    enforce_stationarity=False,
                    enforce_invertibility=False).fit(
            method_kwargs={"warn_convergence": False})

    fc      = res.get_forecast(steps=horizon)
    fc_mean = fc.predicted_mean
    fc_ci   = fc.conf_int(alpha=0.05)
    fut_idx = pd.date_range(series.index[-1] + pd.Timedelta(days=1),
                            periods=horizon, freq="D")
    fc_mean.index = fut_idx
    fc_ci.index   = fut_idx

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    hist = series.iloc[-150:]
    ax.plot(hist.index, hist.values,
            color=STYLE["actual"], linewidth=1.6, label="Historical", zorder=3)
    ax.axvline(series.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.9)
    ax.plot(fc_mean.index, fc_mean.values,
            color=STYLE["best"], linewidth=2.2,
            label=f"{horizon}-Day Forecast", zorder=4)
    ax.fill_between(fc_ci.index, fc_ci.iloc[:, 0], fc_ci.iloc[:, 1],
                    alpha=0.2, color=STYLE["best"], label="95% CI", zorder=2)

    last = series.iloc[-1]
    ax.annotate(f"Last: Rs.{last:,.0f}",
                xy=(series.index[-1], last),
                xytext=(-70, 20), textcoords="offset points",
                color=STYLE["actual"], fontsize=9,
                arrowprops=dict(arrowstyle="->", color=STYLE["actual"], lw=1.2))
    ax.annotate(f"+{horizon}d: Rs.{fc_mean.iloc[-1]:,.0f}",
                xy=(fc_mean.index[-1], fc_mean.iloc[-1]),
                xytext=(8, -35), textcoords="offset points",
                color=STYLE["best"], fontsize=9,
                arrowprops=dict(arrowstyle="->", color=STYLE["best"], lw=1.2))

    ax.set_title(f"[National] ARIMA{order}  {horizon}-Day Forecast  National Brinjal",
                 color=STYLE["best"], fontsize=13, fontweight="bold", pad=10)
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    plt.xticks(rotation=30, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=10)
    fig.text(0.5, 0.01, "National Avg Brinjal  AGMARKET 2021-2026",
             ha="center", color=STYLE["subtext"], fontsize=8)
    plt.tight_layout(rect=[0, 0.03, 1, 1])
    out = OUTPUT_DIR / "final_forecast_national.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"])
    plt.close(fig)
    print(f"\nForecast plot -> {out}")

    print(f"\n  {'Date':<14} {'Forecast':>14}   {'Lower 95%':>11}   {'Upper 95%':>11}")
    print("  " + "-" * 56)
    for dt, v, lo, hi in zip(fc_mean.index, fc_mean.values,
                              fc_ci.iloc[:, 0].values, fc_ci.iloc[:, 1].values):
        print(f"  {str(dt.date()):<14} {v:>14,.0f}   {lo:>11,.0f}   {hi:>11,.0f}")

    return fc_mean, fc_ci


# ── Main ──────────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--order",   nargs=3, type=int, default=None)
    p.add_argument("--horizon", type=int, default=FORECAST_HORIZON)
    return p.parse_args()


def main():
    ensure_dirs()
    args = parse_args()
    print("=" * 60)
    print("  Walk-Forward Validation — National Brinjal ARIMA")
    print("=" * 60)

    series = load_national_brinjal()
    print(f"\nLoaded: {len(series)} days  "
          f"({series.index[0].date()} to {series.index[-1].date()})")

    # Load order
    model_path = MODEL_DIR / "best_arima_national.pkl"
    if args.order:
        order = tuple(args.order)
        print(f"Using provided order: ARIMA{order}")
    elif model_path.exists():
        with open(model_path, "rb") as f:
            saved = pickle.load(f)
        order = saved["order"]
        print(f"Loaded model: ARIMA{order}  AIC={saved['aic']}")
    else:
        print("ERROR: No saved model. Run train_national.py first.")
        sys.exit(1)

    horizon = args.horizon

    # Walk-forward
    all_metrics, frames, total_folds, wf_y_true, wf_y_pred = walk_forward(series, order, horizon)

    if not frames:
        print("ERROR: No frames generated.")
        sys.exit(1)

    df_m = pd.DataFrame(all_metrics)
    print(f"\nSummary ({len(df_m)} folds):")
    print(f"  Mean RMSE  : {df_m['rmse'].mean():.2f}")
    print(f"  Mean MAE   : {df_m['mae'].mean():.2f}")
    print(f"  Mean MAPE  : {df_m['mape'].mean():.2f}%")
    print(f"  Best MAPE  : {df_m['mape'].min():.2f}%")
    print(f"  Worst MAPE : {df_m['mape'].max():.2f}%")

    df_m.to_csv(OUTPUT_DIR / "walk_forward_metrics_national.csv", index=False)
    # ── Generate Testing Evaluation Report ──────────────────────────────────
    print("\n[Report]  Generating Testing Evaluation Report...")
    generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name=f"ARIMA{order}",
        dataset_name="National Brinjal Price (AGMARKET)",
        y_true_test=wf_y_true,
        y_pred_test=wf_y_pred,
        hyperparams={
            "Order (p,d,q)": str(order),
            "Forecast Horizon": f"{horizon} days",
            "Init Train Days": INIT_TRAIN_DAYS,
            "Step Days": STEP_DAYS,
            "Total Folds": len(df_m),
        },
        extra_info={
            "Mean RMSE": f"{df_m['rmse'].mean():.2f}",
            "Mean MAE": f"{df_m['mae'].mean():.2f}",
            "Mean MAPE": f"{df_m['mape'].mean():.2f}%",
            "Best MAPE": f"{df_m['mape'].min():.2f}%",
            "Worst MAPE": f"{df_m['mape'].max():.2f}%",
        },
        fold_metrics_df=df_m,
    )
    print(f"Metrics -> {OUTPUT_DIR / 'walk_forward_metrics_national.csv'}")

    # Final forecast
    fc_mean, fc_ci = final_forecast_plot(series, order, horizon)

    # Build and append final GIF frame
    last_m = {
        "order": order,
        "rmse":  round(df_m["rmse"].mean(), 2),
        "mape":  round(df_m["mape"].mean(), 2),
    }
    fc_mean_trimmed = fc_mean.iloc[:horizon]
    fc_ci_trimmed   = fc_ci.iloc[:horizon]
    final_fr = build_wf_frame(series, series, fc_mean_trimmed, fc_ci_trimmed,
                               total_folds, total_folds, last_m, is_final=True)
    frames.append((final_fr, FINAL_PAUSE))

    # Save GIF
    gif_path = OUTPUT_DIR / "walk_forward_national.gif"
    print(f"\nBuilding GIF ({len(frames)} frames) -> {gif_path}")
    imgs = [f[0] for f in frames]
    durs = [int(f[1] * 1000) for f in frames]
    gifs = [im.convert("RGBA").convert("P",
             palette=Image.Palette.ADAPTIVE, colors=256) for im in imgs]
    gifs[0].save(gif_path, save_all=True, append_images=gifs[1:],
                 duration=durs, loop=0, optimize=False)
    print(f"GIF saved ({gif_path.stat().st_size // 1024} KB)")

    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)
    print(f"  arima_search_national.gif  -> output/")
    print(f"  walk_forward_national.gif  -> {gif_path}")
    print(f"  final_forecast_national.png")
    print(f"  walk_forward_metrics_national.csv")


if __name__ == "__main__":
    main()
