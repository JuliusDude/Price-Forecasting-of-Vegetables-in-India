import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
train_arima.py
==============
Fits an ARIMA model to TN Potato price data with two GIF animations:

  GIF 1 — arima_search.gif
    Each frame = a different (p, d, q) combination being tried.
    Shows how each model fits the historical series.
    Final frame highlights the best model by AIC.

  GIF 2 — walk_forward.gif  (see test_arima.py)

Output:
  AI-MAKE/arima/output/arima_search.gif
  AI-MAKE/arima/models/best_arima.pkl
  AI-MAKE/arima/output/best_model_summary.txt
  AI-MAKE/arima/output/training_evaluation_report.txt
  AI-MAKE/arima/output/training_evaluation_report.csv
"""

import os
import sys
import warnings
import pickle
import itertools
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # headless rendering
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from PIL import Image
from io import BytesIO
from pathlib import Path

warnings.filterwarnings("ignore")

# Add parent to path so arima_utils resolves
sys.path.insert(0, str(Path(__file__).resolve().parent))
# Add AI-MAKE root to path for evaluation_report module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from arima_utils import (
    load_potato, train_test_split, metrics_dict,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR, FRAMES_DIR,
)
from evaluation_report import generate_training_report, generate_comparison_report

from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — ARIMA Hyperparameters
# ══════════════════════════════════════════════════════════════════════════════
#
# ARIMA(p, d, q) has three key parameters:
#
# p (AR order): Number of autoregressive lag terms.
#   TUNE: range(0, 5) -> try range(0, 7) for longer memory.
#   Higher p captures longer-term dependencies but risks overfitting.
#   Start with 0-4, expand only if AIC keeps improving at the boundary.
#
# d (Differencing order): Number of times the series is differenced.
#   TUNE: Determined automatically via ADF test. Usually 1 for price data.
#   d=0 if already stationary, d=1 for trending data, d=2 for strong trends.
#   DO NOT set d>2; over-differencing destroys signal.
#
# q (MA order): Number of moving average lag terms.
#   TUNE: range(0, 5) -> try range(0, 7) for longer error corrections.
#   Higher q smooths out short-term noise. Similar risk to high p.
#
# TRAIN_FRAC: Fraction of data used for training (rest = validation).
#   TUNE: 0.70–0.90. Higher = more training data but less validation.
#
# ══════════════════════════════════════════════════════════════════════════════

# TUNE: Expand p range for longer autoregressive memory (e.g. range(0, 7))
P_RANGE = range(0, 5)

# TUNE: Typically auto-determined by ADF test; override with [0], [1], or [2]
D_RANGE = [1]

# TUNE: Expand q range for longer error correction (e.g. range(0, 7))
Q_RANGE = range(0, 5)

FIG_W, FIG_H = 14, 7      # inches
DPI           = 120
FRAME_DUR     = 0.55       # TUNE: seconds per GIF frame (0.3 = fast, 0.8 = slow)
FINAL_DUR     = 3.0        # TUNE: hold on best-model frame (seconds)

# TUNE: 0.70 = more test data (stricter), 0.90 = more training data
TRAIN_FRAC    = 0.8


# ── ADF stationarity check ────────────────────────────────────────────────────

def check_stationarity(series: pd.Series) -> dict:
    result = adfuller(series.dropna(), autolag="AIC")
    return {
        "adf_stat":  round(result[0], 4),
        "p_value":   round(result[1], 4),
        "stationary": result[1] < 0.05,
    }


# ── Fit one ARIMA model ───────────────────────────────────────────────────────

def fit_arima(series: pd.Series, order: tuple) -> dict | None:
    """
    Fit ARIMA(p,d,q) on series. Returns dict with model, AIC, fitted values.
    Returns None if fitting fails.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = ARIMA(series, order=order,
                          enforce_stationarity=False,
                          enforce_invertibility=False)
            result = model.fit(method_kwargs={"warn_convergence": False})
        fitted = result.fittedvalues
        return {
            "order":  order,
            "model":  result,
            "aic":    round(result.aic, 2),
            "bic":    round(result.bic, 2),
            "fitted": fitted,
        }
    except Exception:
        return None


# ── Build one GIF frame ───────────────────────────────────────────────────────

def build_frame(series: pd.Series,
                result: dict,
                all_results: list[dict],
                best_so_far: dict | None,
                is_final: bool = False) -> Image.Image:
    """Render a single frame of the parameter-search GIF."""

    order  = result["order"]
    aic    = result["aic"]
    fitted = result["fitted"]

    fig, axes = plt.subplots(
        2, 1, figsize=(FIG_W, FIG_H),
        gridspec_kw={"height_ratios": [3, 1]},
        dpi=DPI,
    )
    apply_style(fig, axes)
    ax_main, ax_aic = axes

    # ── Main panel: actual vs fitted ─────────────────────────────────────────
    ax_main.plot(series.index, series.values,
                 color=STYLE["actual"], linewidth=1.4,
                 label="Actual Price", zorder=3)

    fitted_aligned = fitted.reindex(series.index)
    line_color = STYLE["best"] if is_final else STYLE["fitted"]
    ax_main.plot(fitted_aligned.index, fitted_aligned.values,
                 color=line_color, linewidth=1.6, alpha=0.9,
                 label=f"ARIMA{order} Fitted", zorder=4)

    # Shade residuals
    ax_main.fill_between(
        fitted_aligned.index,
        series.reindex(fitted_aligned.index),
        fitted_aligned,
        alpha=0.12, color=line_color, zorder=2,
    )

    # Metrics on frame
    y_actual = series.reindex(fitted_aligned.index).values
    y_fit    = fitted_aligned.values
    mask     = ~np.isnan(y_actual) & ~np.isnan(y_fit)
    if mask.sum() > 0:
        from arima_utils import rmse as _rmse, mape as _mape
        frame_rmse = _rmse(y_actual[mask], y_fit[mask])
        frame_mape = _mape(y_actual[mask], y_fit[mask])
    else:
        frame_rmse = frame_mape = float("nan")

    status = "★ BEST MODEL" if is_final else (
        "✓ New Best!" if (best_so_far is None or aic < best_so_far["aic"])
        else ""
    )

    title_color = STYLE["best"] if is_final else STYLE["text"]
    ax_main.set_title(
        f"ARIMA{order}   AIC: {aic:.1f}   "
        f"RMSE: {frame_rmse:.0f}   MAPE: {frame_mape:.1f}%   {status}",
        color=title_color, fontsize=13, fontweight="bold", pad=10,
    )
    ax_main.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax_main.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax_main.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
                   edgecolor=STYLE["grid"], fontsize=9)

    # Iteration counter
    n_tried = len(all_results)
    n_total = len(P_RANGE) * len(D_RANGE) * len(Q_RANGE)
    ax_main.text(
        0.01, 0.97,
        f"Iteration {n_tried}/{n_total}",
        transform=ax_main.transAxes,
        color=STYLE["subtext"], fontsize=9, va="top",
    )

    # ── AIC progress panel ───────────────────────────────────────────────────
    tried_orders = [r["order"] for r in all_results]
    tried_aics   = [r["aic"]   for r in all_results]

    bar_colors = []
    for r in all_results:
        if r["order"] == order:
            bar_colors.append(STYLE["best"] if is_final else STYLE["fitted"])
        elif best_so_far and r["order"] == best_so_far["order"]:
            bar_colors.append(STYLE["best"])
        else:
            bar_colors.append(STYLE["subtext"])

    x_pos = range(len(tried_aics))
    ax_aic.bar(x_pos, tried_aics, color=bar_colors, width=0.7, alpha=0.85)
    ax_aic.set_xlim(-0.5, n_total - 0.5)

    # Label x-axis with order strings every few bars
    xtick_labels = [f"({r['order'][0]},{r['order'][1]},{r['order'][2]})"
                    for r in all_results]
    ax_aic.set_xticks(list(x_pos))
    ax_aic.set_xticklabels(
        xtick_labels, rotation=60, ha="right",
        fontsize=7, color=STYLE["subtext"],
    )
    ax_aic.set_ylabel("AIC", color=STYLE["text"], fontsize=9)
    ax_aic.set_title("Model Comparison (AIC — lower is better)",
                     color=STYLE["subtext"], fontsize=9, pad=4)

    if best_so_far:
        ax_aic.axhline(best_so_far["aic"], color=STYLE["best"],
                       linewidth=1, linestyle="--", alpha=0.6)

    # Footer
    fig.text(
        0.5, 0.01,
        "TN Potato Price Forecasting  -  ARIMA Parameter Search  -  Data: AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.03, 1, 1])

    # Render to PIL Image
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
    print("  ARIMA Parameter Search — TN Potato Price")
    print("=" * 60)

    # Load data
    series = load_potato()
    train, test = train_test_split(series)
    print(f"\nData loaded: {len(series)} days  ({series.index[0].date()} to {series.index[-1].date()})")
    print(f"Train: {len(train)} days  |  Test: {len(test)} days")

    # Stationarity check
    adf = check_stationarity(series)
    adf_diff = check_stationarity(series.diff().dropna())
    print(f"\nADF test on raw series    : p={adf['p_value']}  "
          f"({'stationary' if adf['stationary'] else 'non-stationary'})")
    print(f"ADF test on first diff    : p={adf_diff['p_value']}  "
          f"({'stationary' if adf_diff['stationary'] else 'non-stationary'})")

    # Determine d
    d = 1
    print(f"=> Forcing d={d} for stationarity")

    # Override D_RANGE
    d_range = [d]
    orders  = list(itertools.product(P_RANGE, d_range, Q_RANGE))
    n_total = len(orders)
    print(f"\nSearching {n_total} (p,d,q) combinations (p: 0-4, d: {d}, q: 0-4)...")
    print()

    all_results  = []
    best_so_far  = None
    frames       = []

    for i, order in enumerate(orders, 1):
        print(f"  [{i:>2}/{n_total}] ARIMA{order}  ... ", end="", flush=True)
        result = fit_arima(train, order)

        if result is None:
            print("FAILED")
            continue

        print(f"AIC={result['aic']:.1f}", end="")

        if best_so_far is None or result["bic"] < best_so_far["bic"]:
            best_so_far = result
            print("  ← new best", end="")
        print()

        all_results.append(result)

        # Build GIF frame
        frame = build_frame(series, result, all_results, best_so_far, is_final=False)
        frames.append((frame, FRAME_DUR))

    if not all_results:
        print("ERROR: No models converged. Check data.")
        return

    # Final "best model" highlight frame (hold longer)
    print(f"\nBest model: ARIMA{best_so_far['order']}  AIC={best_so_far['aic']}")
    final_frame = build_frame(series, best_so_far, all_results, best_so_far, is_final=True)
    frames.append((final_frame, FINAL_DUR))

    # ── Save GIF ──────────────────────────────────────────────────────────────
    gif_path = OUTPUT_DIR / "arima_search.gif"
    print(f"\nBuilding GIF ({len(frames)} frames) -> {gif_path}")

    images      = [f[0] for f in frames]
    durations   = [int(f[1] * 1000) for f in frames]   # ms

    # Convert all to same palette for GIF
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

    # ── Save best model ───────────────────────────────────────────────────────
    # Try models from best AIC downward until one converges on full series
    sorted_results = sorted(all_results, key=lambda x: x["aic"])
    full_result = None
    for candidate in sorted_results:
        print(f"\nRefitting ARIMA{candidate['order']} on full series...")
        fr = fit_arima(series, candidate["order"])
        if fr is not None:
            full_result = fr
            print(f"  OK  AIC={fr['aic']}")
            break
        else:
            print(f"  [WARN] Failed — trying next best model.")

    if full_result is None:
        print("  [WARN] All refits failed — using train-set fit of best model.")
        full_result = best_so_far

    # fit_arima returns key "model" (the fitted result object)
    model_obj = full_result.get("model") or full_result.get("result")

    model_path = MODEL_DIR / "best_arima.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({
            "order":      full_result["order"],
            "result":     model_obj,
            "aic":        full_result["aic"],
            "bic":        full_result["bic"],
            "series_end": series.index[-1],
        }, f)
    print(f"Model saved -> {model_path}")

    # ── Save text summary ─────────────────────────────────────────────────────
    summary_path = OUTPUT_DIR / "best_model_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"Best ARIMA Order  : {full_result['order']}\n")
        f.write(f"AIC               : {full_result['aic']}\n")
        f.write(f"BIC               : {full_result['bic']}\n")
        f.write(f"Train period      : {series.index[0].date()} to {series.index[-1].date()}\n")
        f.write(f"N observations    : {len(series)}\n\n")
        f.write(str(model_obj.summary()))
    print(f"Summary saved  -> {summary_path}")

    # ── Generate Evaluation Reports ───────────────────────────────────────────
    print("\n[Report]  Generating Training Evaluation Report...")
    # Use train-split model to avoid data leakage in training metrics
    fitted_vals = best_so_far["model"].fittedvalues
    y_actual = train.reindex(fitted_vals.index).values
    y_fitted = fitted_vals.values
    mask = ~np.isnan(y_actual) & ~np.isnan(y_fitted)

    train_metrics = generate_training_report(
        output_dir=OUTPUT_DIR,
        model_name=f"ARIMA{full_result['order']}",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_train=y_actual[mask],
        y_pred_train=y_fitted[mask],
        hyperparams={
            "Order (p,d,q)": str(full_result["order"]),
            "AIC": full_result["aic"],
            "BIC": full_result["bic"],
            "Train Fraction": TRAIN_FRAC,
            "P Range": str(list(P_RANGE)),
            "Q Range": str(list(Q_RANGE)),
        },
        extra_info={
            "Data Period": f"{series.index[0].date()} to {series.index[-1].date()}",
            "Total Observations": len(series),
        },
    )

    # Print AIC leaderboard
    sorted_results = sorted(all_results, key=lambda x: x["aic"])
    print(f"\nTop 5 models by AIC:")
    for r in sorted_results[:5]:
        print(f"  ARIMA{r['order']}  AIC={r['aic']:.1f}  BIC={r['bic']:.1f}")

    print("\nDone. Run test_arima.py for walk-forward validation GIF.")


if __name__ == "__main__":
    main()
