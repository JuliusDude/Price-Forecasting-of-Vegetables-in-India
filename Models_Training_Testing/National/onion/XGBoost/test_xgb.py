import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
test_xgb.py
===========
Walk-forward (expanding-window) validation of the XGBoost model.

GIF Output — walk_forward.gif
  Each fold adds STEP_DAYS more training data, refits XGBoost, and
  overlays the N-day ahead iterative forecast vs true held-out prices.

Also produces:
  output/final_forecast.png
  output/walk_forward_metrics.csv

Usage:
  python test_xgb.py                    # default horizon=30
  python test_xgb.py --horizon 14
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
import matplotlib.dates  as mdates
from PIL  import Image
from io   import BytesIO
from pathlib import Path

warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))
from evaluation_report import generate_testing_report
from xgb_utils import (
    load_onion, build_features, get_feature_cols, metrics_dict,
    rmse, mae, mape,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
import xgboost as xgb


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: forecast horizon (days). Longer horizon = harder, MAPE rises.
FORECAST_HORIZON = 30

# TUNE: minimum training window before first fold begins.
#       Must be > max(LAG_FEATURES) + max(ROLL_WINDOWS) + horizon.
INIT_TRAIN_DAYS  = 120   # TUNE: increase if early folds have poor accuracy

# TUNE: days added per fold. Smaller = more folds (smoother animation,
#       slower run). Larger = fewer folds (faster, choppier GIF).
STEP_DAYS        = 7     # TUNE: try 3 (smooth) or 14 (fast)

FIG_W, FIG_H  = 14, 7
DPI           = 120
FRAME_DUR     = 0.22     # TUNE: seconds per GIF frame (0.1 = very fast)
FINAL_PAUSE   = 3.5


# ══════════════════════════════════════════════════════════════════════════════
#  Iterative multi-step forecast helper
# ══════════════════════════════════════════════════════════════════════════════

def iterative_forecast(model: xgb.XGBRegressor,
                       history_df: pd.DataFrame,
                       steps: int,
                       lag_features: list[int],
                       roll_windows: list[int]) -> np.ndarray:
    """
    Predict `steps` days ahead by feeding each prediction back as input.

    ── TUNING NOTE ─────────────────────────────────────────────────────────────
    This "recursive" strategy compounds errors over a long horizon.
    For forecasts beyond ~14 days, consider:
      • Direct multi-output strategy: train a separate model for each horizon
        (more models, but avoids error accumulation).
      • TUNE horizon down to 7–14 days for tighter accuracy.
    ─────────────────────────────────────────────────────────────────────────────
    """
    # Work on an extended copy so we can append synthetic rows
    extended = history_df.copy()
    preds    = []

    for step in range(steps):
        next_date = extended.index[-1] + pd.Timedelta(days=1)

        # Append a placeholder row so rolling/lag features compute correctly
        new_row             = pd.DataFrame(index=[next_date],
                                           columns=extended.columns,
                                           dtype=float)
        # Carry arrivals forward (we don't know future arrivals)
        new_row["arrivals"] = extended["arrivals"].iloc[-1]
        new_row["price"]    = np.nan
        extended            = pd.concat([extended, new_row])

        # Rebuild features for the extended series
        feat_ext   = build_features(extended, lag_features, roll_windows)
        feat_cols  = get_feature_cols(feat_ext)
        feat_ext   = feat_ext.dropna(subset=feat_cols)

        if next_date not in feat_ext.index:
            # Not enough history yet — use last known price as fallback
            preds.append(extended["price"].dropna().iloc[-1])
            extended.at[next_date, "price"] = preds[-1]
            continue

        x_pred = feat_ext.loc[[next_date], feat_cols]
        y_hat  = float(model.predict(x_pred)[0])
        preds.append(y_hat)

        # Inject the prediction so subsequent lags are based on it
        extended.at[next_date, "price"] = y_hat

    return np.array(preds)


# ══════════════════════════════════════════════════════════════════════════════
#  Frame builder
# ══════════════════════════════════════════════════════════════════════════════

def build_wf_frame(
    full_series:   pd.Series,
    train:         pd.Series,
    forecast_mean: pd.Series,
    fold:          int,
    total_folds:   int,
    fold_metrics:  dict,
    is_final:      bool = False,
) -> Image.Image:

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    ax.plot(full_series.index, full_series.values,
            color=STYLE["actual"], alpha=0.15, linewidth=0.8, zorder=1)
    ax.plot(train.index, train.values,
            color=STYLE["actual"], linewidth=1.5,
            label="Training Data", zorder=3)

    test_window = full_series.reindex(forecast_mean.index).dropna()
    if len(test_window) > 0:
        ax.plot(test_window.index, test_window.values,
                color=STYLE["subtext"], linewidth=1.2, linestyle="--",
                label="Actual (held-out)", zorder=3, alpha=0.85)

    fc_color = STYLE["best"] if is_final else STYLE["forecast"]
    ax.plot(forecast_mean.index, forecast_mean.values,
            color=fc_color, linewidth=2.0,
            label=f"{len(forecast_mean)}-day XGBoost Forecast", zorder=4)

    # Uncertainty band: ±RMSE of current fold
    err_est = fold_metrics.get("rmse", 200)
    ax.fill_between(
        forecast_mean.index,
        forecast_mean.values - err_est,
        forecast_mean.values + err_est,
        alpha=0.15, color=fc_color, zorder=2,
        label=f"±RMSE ({err_est:.0f} Rs.)",
    )

    ax.axvline(train.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.8)

    title_color = STYLE["best"] if is_final else STYLE["text"]
    label = "FINAL FORECAST" if is_final else f"Fold {fold}/{total_folds}"
    ax.set_title(
        f"XGBoost  -  {label}  -  Train: {len(train)} days  -  "
        f"RMSE: {fold_metrics.get('rmse','—')}  MAPE: {fold_metrics.get('mape','—')}%",
        color=title_color, fontsize=12, fontweight="bold", pad=10,
    )
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=30, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=9, loc="upper left")

    # Progress bar
    progress = fold / total_folds
    bar_ax   = fig.add_axes([0.12, 0.03, 0.76, 0.018])
    bar_ax.set_xlim(0, 1); bar_ax.set_ylim(0, 1)
    bar_ax.set_facecolor(STYLE["panel"])
    bar_ax.barh(0.5, progress,           height=1.0, color=fc_color, alpha=0.7)
    bar_ax.barh(0.5, 1 - progress, left=progress, height=1.0,
                color=STYLE["grid"], alpha=0.5)
    bar_ax.set_xticks([]); bar_ax.set_yticks([])
    for sp in bar_ax.spines.values(): sp.set_visible(False)
    bar_ax.text(0.5, 0.5, f"Fold {fold}/{total_folds}  ({progress*100:.0f}%)",
                ha="center", va="center", color=STYLE["text"],
                fontsize=8, transform=bar_ax.transAxes)

    fig.text(0.5, 0.005,
             "National Onion Price Forecasting  -  XGBoost Walk-Forward  -  AGMARKET 2024–2026",
             ha="center", color=STYLE["subtext"], fontsize=8)

    plt.tight_layout(rect=[0, 0.06, 1, 1])
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ══════════════════════════════════════════════════════════════════════════════
#  Walk-forward runner
# ══════════════════════════════════════════════════════════════════════════════

def walk_forward(df: pd.DataFrame, saved: dict, horizon: int):
    model        = saved["model"]
    lag_features = saved["lag_features"]
    roll_windows = saved["roll_windows"]
    feat_cols    = saved["feat_cols"]

    n           = len(df)
    fold_starts = list(range(INIT_TRAIN_DAYS, n - horizon, STEP_DAYS))
    total_folds = len(fold_starts)
    frames      = []
    all_metrics = []
    all_y_true  = []
    all_y_pred  = []
    fold        = 0

    print(f"\nWalk-forward validation:")
    print(f"  Init train : {INIT_TRAIN_DAYS} days")
    print(f"  Step       : {STEP_DAYS} days/fold")
    print(f"  Horizon    : {horizon} days")
    print(f"  Total folds: {total_folds}\n")

    for train_end_idx in fold_starts:
        fold += 1
        train_df = df.iloc[:train_end_idx]
        actual   = df["price"].iloc[train_end_idx: train_end_idx + horizon]
        if len(actual) < 3:
            continue

        # Build features and fit on this fold's training window
        feat_df   = build_features(train_df, lag_features, roll_windows)
        fc        = get_feature_cols(feat_df)
        feat_df   = feat_df.dropna(subset=fc)
        X_tr      = feat_df[fc]
        y_tr      = feat_df["price"]

        if len(X_tr) < 10:
            continue

        # Refit XGBoost on this fold
        # TUNE: for speed, you can remove the refit and just use `model`
        #       (the saved model). Accuracy will be slightly lower.
        fold_model = xgb.XGBRegressor(**{**saved["params"],
                                         "objective":        "reg:squarederror",
                                         "subsample":        0.85,
                                         "colsample_bytree": 0.80,
                                         "min_child_weight": 3,
                                         "gamma":            0.1,
                                         "reg_alpha":        0.05,
                                         "reg_lambda":       1.0,
                                         "random_state":     42,
                                         "n_jobs":           -1,
                                         "verbosity":        0})
        fold_model.fit(X_tr, y_tr)

        # Multi-step forecast
        fc_vals = iterative_forecast(fold_model, train_df.copy(),
                                     len(actual), lag_features, roll_windows)
        fc_idx  = actual.index
        fc_mean = pd.Series(fc_vals[:len(fc_idx)], index=fc_idx)

        fold_m = {
            "fold":      fold,
            "train_end": train_df.index[-1].date(),
            "rmse":      round(rmse(actual.values, fc_vals[:len(actual)]), 2),
            "mae":       round(mae(actual.values,  fc_vals[:len(actual)]), 2),
            "mape":      round(mape(actual.values, fc_vals[:len(actual)]), 2),
        }
        all_metrics.append(fold_m)
        all_y_true.extend(actual.values[:len(fc_vals)])
        all_y_pred.extend(fc_vals[:len(actual)])

        pct = fold / total_folds * 100
        print(f"  Fold {fold:>3}/{total_folds}  train={len(train_df)}d  "
              f"RMSE={fold_m['rmse']:>7.1f}  MAPE={fold_m['mape']:>5.1f}%  "
              f"[{'#'*int(pct/5):<20}] {pct:.0f}%")

        # Skip intermediate frame drawing to avoid MemoryError and speed up execution
        if fold == 1 or fold == total_folds:
            frame = build_wf_frame(
                full_series   = df["price"],
                train         = train_df["price"],
                forecast_mean = fc_mean,
                fold          = fold,
                total_folds   = total_folds,
                fold_metrics  = fold_m,
                is_final      = False,
            )
            frames.append((frame, FRAME_DUR))


    return all_metrics, frames, total_folds, np.array(all_y_true), np.array(all_y_pred)


# ══════════════════════════════════════════════════════════════════════════════
#  Final forecast static plot
# ══════════════════════════════════════════════════════════════════════════════

def final_forecast_plot(df: pd.DataFrame, saved: dict, horizon: int,
                        mean_rmse: float):
    model        = saved["model"]
    lag_features = saved["lag_features"]
    roll_windows = saved["roll_windows"]

    fc_vals  = iterative_forecast(model, df.copy(), horizon,
                                  lag_features, roll_windows)
    future   = pd.date_range(df.index[-1] + pd.Timedelta(days=1),
                             periods=horizon, freq="D")
    fc_mean  = pd.Series(fc_vals, index=future)

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    apply_style(fig, ax)

    hist = df["price"].iloc[-120:]
    ax.plot(hist.index, hist.values,
            color=STYLE["actual"], linewidth=1.6,
            label="Historical Price", zorder=3)
    ax.axvline(df.index[-1], color=STYLE["grid"],
               linewidth=1.2, linestyle=":", alpha=0.9)
    ax.plot(fc_mean.index, fc_mean.values,
            color=STYLE["best"], linewidth=2.2,
            label=f"{horizon}-Day XGBoost Forecast", zorder=4)
    ax.fill_between(fc_mean.index,
                    fc_mean.values - mean_rmse,
                    fc_mean.values + mean_rmse,
                    alpha=0.20, color=STYLE["best"],
                    label=f"±Avg RMSE ({mean_rmse:.0f} Rs.)", zorder=2)

    last_price = df["price"].iloc[-1]
    ax.annotate(f"Last: Rs.{last_price:,.0f}",
                xy=(df.index[-1], last_price),
                xytext=(-70, 20), textcoords="offset points",
                color=STYLE["actual"], fontsize=9,
                arrowprops=dict(arrowstyle="->", color=STYLE["actual"], lw=1.2))
    ax.annotate(f"+{horizon}d: Rs.{fc_mean.iloc[-1]:,.0f}",
                xy=(fc_mean.index[-1], fc_mean.iloc[-1]),
                xytext=(10, -30), textcoords="offset points",
                color=STYLE["best"], fontsize=9,
                arrowprops=dict(arrowstyle="->", color=STYLE["best"], lw=1.2))

    ax.set_title(f"XGBoost  -  {horizon}-Day Price Forecast  -  National Onion",
                 color=STYLE["best"], fontsize=13, fontweight="bold", pad=10)
    ax.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    plt.xticks(rotation=30, ha="right")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
              edgecolor=STYLE["grid"], fontsize=10)

    fig.text(0.5, 0.01,
             "National Onion Price Forecasting  -  XGBoost  -  AGMARKET 2024–2026",
             ha="center", color=STYLE["subtext"], fontsize=8)

    plt.tight_layout(rect=[0, 0.03, 1, 1])
    out = OUTPUT_DIR / "final_forecast.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor=STYLE["bg"])
    plt.close(fig)
    print(f"\nFinal forecast plot -> {out}")

    print(f"\n  {'Date':<14} {'Forecast Rs./Q':<16} {'Low':<14} {'High'}")
    print("  " + "-" * 60)
    for dt, v in zip(fc_mean.index, fc_mean.values):
        print(f"  {str(dt.date()):<14} {v:>13,.0f}   {v-mean_rmse:>11,.0f}   {v+mean_rmse:>11,.0f}")

    return fc_mean


# ══════════════════════════════════════════════════════════════════════════════
#  Main
# ══════════════════════════════════════════════════════════════════════════════

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--horizon", type=int, default=FORECAST_HORIZON)
    return p.parse_args()


def main():
    ensure_dirs()
    args = parse_args()

    print("=" * 60)
    print("  XGBoost Walk-Forward Validation — National Onion")
    print("=" * 60)

    df = load_onion()
    model_path = MODEL_DIR / "best_xgb.pkl"
    if not model_path.exists():
        print("ERROR: Run train_xgb.py first.")
        sys.exit(1)

    with open(model_path, "rb") as f:
        saved = pickle.load(f)
    print(f"Loaded model  params={saved['params']}")

    all_metrics, frames, total_folds, wf_y_true, wf_y_pred = walk_forward(df, saved, args.horizon)

    if not frames:
        print("ERROR: No frames produced.")
        sys.exit(1)

    df_m = pd.DataFrame(all_metrics)
    print(f"\nWalk-Forward Summary ({len(df_m)} folds):")
    print(f"  Mean RMSE : {df_m['rmse'].mean():.2f}")
    print(f"  Mean MAE  : {df_m['mae'].mean():.2f}")
    print(f"  Mean MAPE : {df_m['mape'].mean():.2f}%")
    print(f"  Best MAPE : {df_m['mape'].min():.2f}%")
    print(f"  Worst MAPE: {df_m['mape'].max():.2f}%")
    df_m.to_csv(OUTPUT_DIR / "walk_forward_metrics.csv", index=False)

    # ── Generate Testing Evaluation Report ──────────────────────────────────
    print("\n[Report]  Generating Testing Evaluation Report...")
    generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name="XGBoost Regressor",
        dataset_name="National Onion Price (AGMARKET)",
        y_true_test=wf_y_true,
        y_pred_test=wf_y_pred,
        hyperparams={
            "Model Params": str(saved["params"]),
            "Forecast Horizon": f"{args.horizon} days",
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

    mean_rmse = df_m["rmse"].mean()
    fc_mean   = final_forecast_plot(df, saved, args.horizon, mean_rmse)

    # Append final GIF frame
    last_m    = {"rmse": round(mean_rmse, 2),
                 "mape": round(df_m["mape"].mean(), 2)}
    final_frm = build_wf_frame(
        full_series   = df["price"],
        train         = df["price"],
        forecast_mean = fc_mean,
        fold          = total_folds,
        total_folds   = total_folds,
        fold_metrics  = last_m,
        is_final      = True,
    )
    frames.append((final_frm, FINAL_PAUSE))

    gif_path  = OUTPUT_DIR / "walk_forward.gif"
    images    = [f[0] for f in frames]
    durations = [int(f[1] * 1000) for f in frames]
    gif_imgs  = [img.convert("RGBA").convert("P",
                 palette=Image.Palette.ADAPTIVE, colors=256)
                 for img in images]
    gif_imgs[0].save(gif_path, save_all=True, append_images=gif_imgs[1:],
                     duration=durations, loop=0, optimize=False)
    print(f"\nGIF saved  ({gif_path.stat().st_size // 1024} KB)  -> {gif_path}")

    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)


if __name__ == "__main__":
    main()
