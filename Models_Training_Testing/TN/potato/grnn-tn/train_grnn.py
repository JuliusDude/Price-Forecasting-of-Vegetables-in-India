import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
train_grnn.py
=============
Trains the GRNN model on TN Potato price data.

GIF Output — grnn_fit.gif
  Each frame shows the model fitting progressively more data (expanding window).
  Demonstrates how the GRNN "learns" the price surface as more patterns are added.
  Final frame highlights the full fit with metrics.

Outputs
-------
  output/grnn_fit.gif          — animated fitting GIF
  output/grnn_fit_summary.txt  — best sigma, metrics, config
  models/best_grnn.pkl         — serialised GRNN model
"""

import sys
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
    load_potato, train_test_split, metrics_dict,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
from evaluation_report import generate_training_report
from grnn_model import GRNN

# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — GRNN Hyperparameters
# ══════════════════════════════════════════════════════════════════════════════
#
# LAG (input window size):
#   The number of past daily prices used as input features.
#   TUNE: 7–30. Shorter lag (7) = faster, captures short-term patterns.
#   Longer lag (21–30) = more context, may capture seasonal effects.
#   Must be < total training samples.
#
# SIGMA (sigma, bandwidth / smoothing parameter):
#   Controls how much influence distant training patterns have.
#   TUNE: Usually auto-optimised via LOO-CV. To fix manually, pass sigma=<value>.
#   Small sigma (≈ data_std × 0.05) = nearly memorises training data (overfitting).
#   Large sigma (≈ data_std × 5.0) = outputs near global mean (underfitting).
#   The LOO-CV search range is set in grnn_model.py: _loo_cv_sigma().
#
# TRAIN_FRAC: Fraction of data for training.
#   TUNE: 0.70–0.90. Less training = stricter test, more training = better fit.
#
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: Input window size (days of history). Try 7, 14, 21, 30.
LAG           = 14

# TUNE: 0.70 = more test data (stricter), 0.90 = more training data
TRAIN_FRAC    = 0.80

# TUNE: Number of progressive-fit frames in the GIF animation
N_FRAMES      = 30
FIG_W, FIG_H  = 14, 7
DPI           = 120
FRAME_DUR     = 0.45        # TUNE: seconds per GIF frame
FINAL_DUR     = 3.5         # TUNE: hold time on final frame


# ── Frame builder ─────────────────────────────────────────────────────────────

def build_fit_frame(
    full_series:   pd.Series,
    train_slice:   pd.Series,
    fitted_values: np.ndarray,
    sigma:         float,
    frame_idx:     int,
    total_frames:  int,
    metrics:       dict,
    is_final:      bool = False,
) -> Image.Image:
    """Render one frame of the progressive-fit GIF."""

    fig, axes = plt.subplots(
        2, 1, figsize=(FIG_W, FIG_H),
        gridspec_kw={"height_ratios": [3, 1]},
        dpi=DPI,
    )
    apply_style(fig, axes)
    ax_main, ax_resid = axes

    # ── Main panel ────────────────────────────────────────────────────────────

    # Full series (faint background)
    ax_main.plot(full_series.index, full_series.values,
                 color=STYLE["actual"], alpha=0.15, linewidth=0.8, zorder=1)

    # Active training slice (actual)
    ax_main.plot(train_slice.index, train_slice.values,
                 color=STYLE["actual"], linewidth=1.5,
                 label="Actual Price", zorder=3)

    # Fitted values (aligned to training window — first `lag` steps have no fit)
    n_lag   = LAG
    fit_idx = train_slice.index[n_lag:]
    fit_len = min(len(fitted_values), len(fit_idx))

    line_color = STYLE["best"] if is_final else STYLE["fitted"]
    ax_main.plot(fit_idx[:fit_len], fitted_values[:fit_len],
                 color=line_color, linewidth=1.8, alpha=0.92,
                 label=f"GRNN Fitted (sigma={sigma:.4f})", zorder=4)

    # Residual shading
    ax_main.fill_between(
        fit_idx[:fit_len],
        train_slice.values[n_lag:n_lag + fit_len],
        fitted_values[:fit_len],
        alpha=0.10, color=line_color, zorder=2,
    )

    # Title
    status = "★  FINAL FIT — FULL TRAINING SET" if is_final else (
        f"Fitting Frame {frame_idx}/{total_frames}"
    )
    title_color = STYLE["best"] if is_final else STYLE["text"]
    ax_main.set_title(
        f"GRNN  -  sigma={sigma:.4f}  -  Lag={LAG}  -  "
        f"RMSE: {metrics.get('rmse', '—')}  "
        f"MAPE: {metrics.get('mape', '—')}%  -  {status}",
        color=title_color, fontsize=12, fontweight="bold", pad=10,
    )
    ax_main.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax_main.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax_main.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax_main.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.setp(ax_main.xaxis.get_majorticklabels(), rotation=30, ha="right")
    ax_main.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
                   edgecolor=STYLE["grid"], fontsize=9, loc="upper left")

    # Progress counter
    ax_main.text(
        0.99, 0.97,
        f"{len(train_slice)} training days",
        transform=ax_main.transAxes,
        color=STYLE["subtext"], fontsize=9, va="top", ha="right",
    )

    # ── Residual panel ────────────────────────────────────────────────────────
    if fit_len > 0:
        residuals = train_slice.values[n_lag:n_lag + fit_len] - fitted_values[:fit_len]
        resid_color = STYLE["sigma"]
        ax_resid.bar(
            fit_idx[:fit_len], residuals,
            color=resid_color, alpha=0.55, width=1.0,
        )
        ax_resid.axhline(0, color=STYLE["grid"], linewidth=0.8)
        ax_resid.axhline(residuals.std(),  color=STYLE["subtext"],
                         linewidth=0.7, linestyle="--", alpha=0.6)
        ax_resid.axhline(-residuals.std(), color=STYLE["subtext"],
                         linewidth=0.7, linestyle="--", alpha=0.6)

    ax_resid.set_ylabel("Residual", color=STYLE["text"], fontsize=9)
    ax_resid.set_title("Residuals (Actual − Fitted)",
                       color=STYLE["subtext"], fontsize=9, pad=4)
    ax_resid.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax_resid.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax_resid.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    plt.setp(ax_resid.xaxis.get_majorticklabels(), rotation=30, ha="right")

    # Footer
    fig.text(
        0.5, 0.01,
        "TN Potato Price Forecasting  -  GRNN Fitting  -  Data: AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.03, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    ensure_dirs()

    print("=" * 60)
    print("  GRNN Training — TN Potato Price Forecasting")
    print("=" * 60)

    # Load data
    data_path = Path(__file__).resolve().parent / "data" / "potato21_26.csv"
    series = load_potato(data_path)
    train, test = train_test_split(series, TRAIN_FRAC)

    print(f"\nData   : {len(series)} days  "
          f"({series.index[0].date()} -> {series.index[-1].date()})")
    print(f"Train  : {len(train)} days")
    print(f"Test   : {len(test)} days")
    print(f"Lag    : {LAG}")

    # ── Fit GRNN on full training set (finds optimal sigma) ──────────────────
    print("\n[1/3]  Fitting GRNN on training set (LOO-CV for sigma)...")
    grnn = GRNN(sigma=None, lag=LAG)
    grnn.fit(train.values, verbose=True)

    sigma   = grnn._sigma_
    fitted  = grnn.predict_insample()

    # Metrics on training set
    actual_aligned = train.values[LAG:]
    m = metrics_dict(actual_aligned, fitted[:len(actual_aligned)])
    print(f"\n  Train RMSE : {m['rmse']:,.0f}")
    print(f"  Train MAE  : {m['mae']:,.0f}")
    print(f"  Train MAPE : {m['mape']:.2f}%")

    # ── Build progressive-fit GIF frames ──────────────────────────────────────
    print(f"\n[2/3]  Building {N_FRAMES}-frame fitting GIF...")

    n_train = len(train)
    # Frame breakpoints: expand from (lag+1) to full training set
    min_pts = LAG + 20
    frame_sizes = np.linspace(min_pts, n_train, N_FRAMES).astype(int)
    frame_sizes = sorted(set(frame_sizes))  # deduplicate

    frames = []
    for fi, sz in enumerate(frame_sizes, 1):
        slice_train = train.iloc[:sz]

        # Fit a sub-GRNN for this slice (use already-found sigma for speed)
        sub_grnn = GRNN(sigma=sigma, lag=LAG)
        sub_grnn.fit(slice_train.values, verbose=False)
        sub_fitted = sub_grnn.predict_insample()

        actual_sub = slice_train.values[LAG:]
        sub_m = metrics_dict(actual_sub, sub_fitted[:len(actual_sub)]) if len(actual_sub) > 0 else {}

        frame = build_fit_frame(
            full_series   = series,
            train_slice   = slice_train,
            fitted_values = sub_fitted,
            sigma         = sigma,
            frame_idx     = fi,
            total_frames  = len(frame_sizes),
            metrics       = sub_m,
            is_final      = False,
        )
        frames.append((frame, FRAME_DUR))

        pct = fi / len(frame_sizes) * 100
        print(f"  Frame {fi:>3}/{len(frame_sizes)}  "
              f"({sz} days)  MAPE={sub_m.get('mape', '?'):.1f}%  "
              f"[{'#'*int(pct/5):<20}] {pct:.0f}%")

    # Final highlight frame on full training set
    final_frame = build_fit_frame(
        full_series   = series,
        train_slice   = train,
        fitted_values = fitted,
        sigma         = sigma,
        frame_idx     = len(frame_sizes),
        total_frames  = len(frame_sizes),
        metrics       = m,
        is_final      = True,
    )
    frames.append((final_frame, FINAL_DUR))

    # ── Save GIF ──────────────────────────────────────────────────────────────
    gif_path = OUTPUT_DIR / "grnn_fit.gif"
    print(f"\n  Saving GIF ({len(frames)} frames) -> {gif_path}")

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
    print(f"  GIF saved  ({gif_path.stat().st_size // 1024} KB)")

    # ── Save model ────────────────────────────────────────────────────────────
    print("\n[3/3]  Saving model...")
    # Fit on training data only to avoid data leakage
    grnn_full = GRNN(sigma=sigma, lag=LAG)
    grnn_full.fit(train.values, verbose=False)
    model_path = MODEL_DIR / "best_grnn.pkl"
    grnn_full.save(model_path)

    # Save summary
    summary_path = OUTPUT_DIR / "grnn_fit_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("GRNN Model Summary — TN Potato Price Forecasting\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Lag (input window)  : {LAG} days\n")
        f.write(f"Optimal sigma (bandwidth): {sigma:.6f}\n")
        f.write(f"Training samples    : {len(train) - LAG}\n\n")
        f.write("Training Metrics\n")
        f.write(f"  RMSE : {m['rmse']:,.2f} Rs/Quintal\n")
        f.write(f"  MAE  : {m['mae']:,.2f} Rs/Quintal\n")
        f.write(f"  MAPE : {m['mape']:.2f}%\n\n")
        f.write(f"Data period: {series.index[0].date()} -> {series.index[-1].date()}\n")
        f.write(f"Total observations: {len(series)}\n")

    print(f"  Summary saved  -> {summary_path}")

    # ── Generate Training Evaluation Report ─────────────────────────────────
    print("\n[Report]  Generating Training Evaluation Report...")
    generate_training_report(
        output_dir=OUTPUT_DIR,
        model_name="GRNN (General Regression Neural Network)",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_train=actual_aligned,
        y_pred_train=fitted[:len(actual_aligned)],
        hyperparams={
            "Lag (input window)": LAG,
            "Optimal sigma (bandwidth)": f"{sigma:.6f}",
            "Train Fraction": TRAIN_FRAC,
            "Training Patterns": len(train) - LAG,
        },
        extra_info={
            "Data Period": f"{series.index[0].date()} -> {series.index[-1].date()}",
            "Total Observations": len(series),
        },
    )

    print("\n" + "=" * 60)
    print("  Done. Run test_grnn.py for walk-forward validation.")
    print(f"  Run predict_grnn.py --days N to forecast N days ahead.")
    print("=" * 60)


if __name__ == "__main__":
    main()
