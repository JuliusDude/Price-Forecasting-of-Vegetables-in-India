import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
train_national.py — ARIMA parameter search on National Average Brinjal price data.
Outputs: National/output/arima_search_national.gif + National/models/best_arima_national.pkl
"""

import sys
import warnings
import pickle
import itertools
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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
from arima_utils import STYLE, apply_style, rmse as _rmse, mape as _mape
sys.path.insert(0, str(THIS_DIR.parent.parent.parent))
from evaluation_report import generate_training_report, generate_comparison_report
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller

P_RANGE  = range(0, 4)
Q_RANGE  = range(0, 4)
FIG_W, FIG_H = 14, 7
DPI      = 120
FRAME_DUR = 0.45
FINAL_DUR = 3.5


def check_stationarity(series):
    r = adfuller(series.dropna(), autolag="AIC")
    return {"p_value": round(r[1], 4), "stationary": r[1] < 0.05}


def fit_arima(series, order):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = ARIMA(series, order=order,
                      enforce_stationarity=False,
                      enforce_invertibility=False)
            r = m.fit(method_kwargs={"warn_convergence": False})
        return {"order": order, "model": r,
                "aic": round(r.aic, 2), "bic": round(r.bic, 2),
                "fitted": r.fittedvalues}
    except Exception:
        return None


def build_frame(series, result, all_results, best_so_far,
                is_final=False, total=36):
    order  = result["order"]
    aic    = result["aic"]
    fitted = result["fitted"]

    fig, (ax_main, ax_aic) = plt.subplots(
        2, 1, figsize=(FIG_W, FIG_H), dpi=DPI,
        gridspec_kw={"height_ratios": [3, 1]})
    apply_style(fig, [ax_main, ax_aic])

    ax_main.plot(series.index, series.values,
                 color=STYLE["actual"], linewidth=1.2,
                 label="National Avg Price", zorder=3)

    fa = fitted.reindex(series.index)
    lc = STYLE["best"] if is_final else STYLE["fitted"]
    ax_main.plot(fa.index, fa.values, color=lc, linewidth=1.6,
                 alpha=0.9, label=f"ARIMA{order} Fitted", zorder=4)
    ax_main.fill_between(fa.index, series.reindex(fa.index), fa,
                         alpha=0.10, color=lc, zorder=2)

    ya = series.reindex(fa.index).values
    yf = fa.values
    mask = ~np.isnan(ya) & ~np.isnan(yf)
    fr_rmse = _rmse(ya[mask], yf[mask]) if mask.sum() > 0 else float("nan")
    fr_mape = _mape(ya[mask], yf[mask]) if mask.sum() > 0 else float("nan")

    status = "BEST MODEL" if is_final else (
        "New Best!" if (best_so_far is None or aic < best_so_far["aic"]) else "")
    tc = STYLE["best"] if is_final else STYLE["text"]
    ax_main.set_title(
        f"[National] ARIMA{order}   AIC:{aic:.1f}   "
        f"RMSE:{fr_rmse:.0f}   MAPE:{fr_mape:.1f}%   {status}",
        color=tc, fontsize=12, fontweight="bold", pad=10)
    ax_main.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax_main.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}"))
    ax_main.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
                   edgecolor=STYLE["grid"], fontsize=9)
    ax_main.text(0.01, 0.97, f"Iteration {len(all_results)}/{total}",
                 transform=ax_main.transAxes, color=STYLE["subtext"],
                 fontsize=9, va="top")

    aics   = [r["aic"] for r in all_results]
    colors = [
        (STYLE["best"] if is_final else STYLE["fitted"]) if r["order"] == order
        else (STYLE["best"] if best_so_far and r["order"] == best_so_far["order"]
              else STYLE["subtext"])
        for r in all_results
    ]
    ax_aic.bar(range(len(aics)), aics, color=colors, width=0.7, alpha=0.85)
    ax_aic.set_xlim(-0.5, total - 0.5)
    labels = [f"({r['order'][0]},{r['order'][1]},{r['order'][2]})"
              for r in all_results]
    ax_aic.set_xticks(range(len(aics)))
    ax_aic.set_xticklabels(labels, rotation=60, ha="right",
                           fontsize=6.5, color=STYLE["subtext"])
    ax_aic.set_ylabel("AIC", color=STYLE["text"], fontsize=9)
    ax_aic.set_title("Model Comparison (AIC -- lower is better)",
                     color=STYLE["subtext"], fontsize=9, pad=4)
    if best_so_far:
        ax_aic.axhline(best_so_far["aic"], color=STYLE["best"],
                       linewidth=1, linestyle="--", alpha=0.6)

    fig.text(0.5, 0.01,
             "National Brinjal Forecasting  ARIMA Search  AGMARKET 2021-2026",
             ha="center", color=STYLE["subtext"], fontsize=8)
    plt.tight_layout(rect=[0, 0.03, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


def main():
    ensure_dirs()
    print("=" * 60)
    print("  ARIMA Parameter Search -- National Brinjal Price")
    print("=" * 60)

    series = load_national_brinjal()
    train, test = train_test_split(series)
    print(f"\nData  : {len(series)} days "
          f"({series.index[0].date()} to {series.index[-1].date()})")
    print(f"Train : {len(train)} days  |  Test: {len(test)} days")

    adf      = check_stationarity(series)
    adf_diff = check_stationarity(series.diff().dropna())
    print(f"\nADF raw series   : p={adf['p_value']}  "
          f"({'stationary' if adf['stationary'] else 'non-stationary'})")
    print(f"ADF first diff   : p={adf_diff['p_value']}  "
          f"({'stationary' if adf_diff['stationary'] else 'non-stationary'})")
    d = 1
    print(f"=> Forcing d={d} for stationarity")

    orders  = list(itertools.product(P_RANGE, [d], Q_RANGE))
    n_total = len(orders)
    print(f"\nSearching {n_total} combinations (p:0-5, d:{d}, q:0-5)...\n")

    all_results, best_so_far, frames = [], None, []

    for i, order in enumerate(orders, 1):
        print(f"  [{i:>2}/{n_total}] ARIMA{order}  ... ", end="", flush=True)
        result = fit_arima(train, order)
        if result is None:
            print("FAILED")
            continue
        print(f"AIC={result['aic']:.1f}", end="")
        if best_so_far is None or result["bic"] < best_so_far["bic"]:
            best_so_far = result
            print("  <- new best (by BIC)", end="")
        print()
        all_results.append(result)
        frames.append((build_frame(series, result, all_results, best_so_far,
                                   is_final=False, total=n_total), FRAME_DUR))

    if not all_results:
        print("ERROR: No models converged.")
        return

    print(f"\nBest model: ARIMA{best_so_far['order']}  AIC={best_so_far['aic']}")
    frames.append((build_frame(series, best_so_far, all_results, best_so_far,
                               is_final=True, total=n_total), FINAL_DUR))

    gif_path = OUTPUT_DIR / "arima_search_national.gif"
    print(f"\nBuilding GIF ({len(frames)} frames) -> {gif_path}")
    imgs = [f[0] for f in frames]
    durs = [int(f[1] * 1000) for f in frames]
    gifs = [im.convert("RGBA").convert("P", palette=Image.Palette.ADAPTIVE,
                                       colors=256) for im in imgs]
    gifs[0].save(gif_path, save_all=True, append_images=gifs[1:],
                 duration=durs, loop=0, optimize=False)
    print(f"GIF saved  ({gif_path.stat().st_size // 1024} KB)")

    sorted_r  = sorted(all_results, key=lambda x: x["aic"])
    final_fit = None
    for cand in sorted_r:
        print(f"\nRefitting ARIMA{cand['order']} on full series...", end="", flush=True)
        fr = fit_arima(series, cand["order"])
        if fr is not None:
            final_fit = fr
            print(f"  OK  AIC={fr['aic']:.1f}")
            break
        else:
            print("  FAILED")

    if final_fit is None:
        final_fit = best_so_far
        print("  [WARN] Using train-set fit.")

    model_path = MODEL_DIR / "best_arima_national.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({"order": final_fit["order"],
                     "result": final_fit["model"],
                     "aic": final_fit["aic"],
                     "bic": final_fit["bic"],
                     "series_end": series.index[-1],
                     "dataset": "National Brinjal (AGMARKET)"}, f)
    print(f"Model saved -> {model_path}")

    with open(OUTPUT_DIR / "best_model_summary.txt", "w", encoding="utf-8") as f:
        f.write(f"Dataset           : National Average Brinjal\n")
        f.write(f"Best ARIMA Order  : {final_fit['order']}\n")
        f.write(f"AIC               : {final_fit['aic']}\n")
        f.write(f"BIC               : {final_fit['bic']}\n")
        f.write(f"Data period       : {series.index[0].date()} to {series.index[-1].date()}\n")
        f.write(f"N observations    : {len(series)}\n\n")
        f.write(str(final_fit["model"].summary()))
    print(f"Summary saved -> {OUTPUT_DIR / 'best_model_summary.txt'}")

    # ── Generate Evaluation Reports ───────────────────────────────────────────
    print("\n[Report]  Generating Training Evaluation Report...")
    # Use train-split model to avoid data leakage in training metrics
    fitted_vals = best_so_far["model"].fittedvalues
    y_actual = train.reindex(fitted_vals.index).values
    y_fitted = fitted_vals.values
    mask = ~np.isnan(y_actual) & ~np.isnan(y_fitted)

    train_metrics = generate_training_report(
        output_dir=OUTPUT_DIR,
        model_name=f"ARIMA{final_fit['order']}",
        dataset_name="National Brinjal Price (AGMARKET)",
        y_true_train=y_actual[mask],
        y_pred_train=y_fitted[mask],
        hyperparams={
            "Order (p,d,q)": str(final_fit["order"]),
            "AIC": final_fit["aic"],
            "BIC": final_fit["bic"],
            "Train Fraction": 0.8,
            "P Range": str(list(P_RANGE)),
            "Q Range": str(list(Q_RANGE)),
        },
        extra_info={
            "Data Period": f"{series.index[0].date()} to {series.index[-1].date()}",
            "Total Observations": len(series),
        },
    )

    print(f"\nTop 5 models by AIC:")
    for r in sorted_r[:5]:
        print(f"  ARIMA{r['order']}  AIC={r['aic']:.1f}  BIC={r['bic']:.1f}")

    print("\nDone. Run test_national.py for walk-forward GIF.")


if __name__ == "__main__":
    main()
