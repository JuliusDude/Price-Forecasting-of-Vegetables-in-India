"""
train_xgb.py
============
Trains an XGBoost model on TN Potato price data.

What it does
------------
1. Builds a rich feature matrix (lags, rolling stats, calendar, arrivals).
2. Runs a hyperparameter search across n_estimators × max_depth × learning_rate.
3. Fits the best model on the full training set.
4. Produces GIF 1 — xgb_fit.gif:
     Each frame = more training data fed in (expanding window).
     Shows how the fitted curve tightens as the model sees more history.
     Final frame = full fit with feature importance panel.

Outputs
-------
  output/xgb_fit.gif           — animated fitting GIF
  output/xgb_fit_summary.txt   — best params, metrics, feature importance
  models/best_xgb.pkl          — serialised XGBoost model + feature list
"""

import sys
import pickle
import warnings
import itertools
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
# Add AI-MAKE root to path for evaluation_report module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from xgb_utils import (
    load_potato, train_test_split, build_features, metrics_dict,
    STYLE, apply_style, ensure_dirs,
    OUTPUT_DIR, MODEL_DIR,
)
from evaluation_report import (
    generate_training_report, generate_testing_report, generate_comparison_report
)
import xgboost as xgb


# ══════════════════════════════════════════════════════════════════════════════
#  ★  TUNING ZONE — change values here to experiment
# ══════════════════════════════════════════════════════════════════════════════

# ── Feature engineering ───────────────────────────────────────────────────────
# TUNE: add or remove lag days. More lags -> more memory, slower training.
#       Try [1,2,3,5,7,14,21,30] for a richer model.
LAG_FEATURES  = [1, 2, 3, 5, 7, 14, 21]

# TUNE: rolling window sizes (days). Larger = smoother trend signal.
#       Try adding 60 or 90 for long-term seasonality.
ROLL_WINDOWS  = [3, 7, 14, 21]

# ── Train/test split ──────────────────────────────────────────────────────────
# TUNE: increase to 0.90 if you want more training data; decrease to 0.70
#       for a longer held-out evaluation window.
TRAIN_FRAC    = 0.80

# ── Hyperparameter search grid ────────────────────────────────────────────────
# XGBoost key parameters — each combination is tried, best AIC-equivalent kept.
#
# n_estimators  : number of boosting rounds (trees).
#                 TUNE: [100, 200, 500, 1000] — more rounds + lower lr = better
#                 but slower. Use early stopping to avoid over-searching.
#
# max_depth     : max depth of each tree.
#                 TUNE: 3–6 is the sweet spot for tabular time-series.
#                 Deeper trees (7+) overfit on small datasets like ours.
#
# learning_rate : step size shrinkage (η).
#                 TUNE: lower lr (0.01, 0.05) + more estimators = better
#                 generalisation but much slower. 0.1 is a practical default.
#
# subsample     : fraction of rows sampled per tree.
#                 TUNE: 0.6–0.9 adds regularisation, helps avoid overfitting.
#                 Set below in XGB_FIXED_PARAMS.
#
# colsample_bytree: fraction of features per tree.
#                 TUNE: 0.6–0.9 similarly regularises. Useful when you have
#                 many lag/roll features.

PARAM_GRID = {
    "n_estimators":  [100, 300, 500],    # TUNE: add 800, 1000 for deeper search
    "max_depth":     [3, 4, 5],          # TUNE: try [3, 4, 5, 6]
    "learning_rate": [0.05, 0.1, 0.15],  # TUNE: try [0.01, 0.05, 0.1]
}

# ── Fixed XGBoost params (not searched, but worth tuning manually) ────────────
XGB_FIXED_PARAMS = {
    "objective":         "reg:squarederror",  # regression task — do not change
    "subsample":         0.85,   # TUNE: 0.6 – 1.0  (lower = more regularised)
    "colsample_bytree":  0.80,   # TUNE: 0.5 – 1.0
    "min_child_weight":  3,      # TUNE: 1–10; higher = more conservative splits
    "gamma":             0.1,    # TUNE: 0–5; min loss reduction to split a node
    "reg_alpha":         0.05,   # TUNE: L1 regularisation on leaf weights
    "reg_lambda":        1.0,    # TUNE: L2 regularisation (default=1); increase
                                 #       to 5–10 for smoother forecasts
    "random_state":      42,
    "n_jobs":            -1,     # use all CPU cores
    "verbosity":         0,
}

# ── GIF config ────────────────────────────────────────────────────────────────
N_FRAMES      = 28      # TUNE: more frames = smoother animation, larger file
FIG_W, FIG_H  = 14, 7
DPI           = 120
FRAME_DUR     = 0.45    # seconds per frame
FINAL_DUR     = 3.5     # hold time on the final frame


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════════════

def fit_xgb(X_train: pd.DataFrame, y_train: pd.Series,
            params: dict) -> xgb.XGBRegressor:
    """Fit one XGBRegressor with given params."""
    model = xgb.XGBRegressor(**{**XGB_FIXED_PARAMS, **params})
    model.fit(X_train, y_train)
    return model


def get_feature_cols(df_feat: pd.DataFrame) -> list[str]:
    """Return only the engineered feature columns (drop raw price/arrivals)."""
    # TUNE: if you add new columns to build_features(), they are included
    #       automatically as long as they are not in this exclusion list.
    exclude = {"price", "arrivals"}
    return [c for c in df_feat.columns if c not in exclude]


# ══════════════════════════════════════════════════════════════════════════════
#  GIF frame builder
# ══════════════════════════════════════════════════════════════════════════════

def build_fit_frame(
    full_series:   pd.Series,
    train_slice:   pd.Series,
    fitted_values: np.ndarray,
    feat_imp:      pd.Series | None,
    params:        dict,
    frame_idx:     int,
    total_frames:  int,
    metrics:       dict,
    is_final:      bool = False,
) -> Image.Image:
    """Render one frame of the progressive-fit animation."""

    # Final frame: 2-panel (fit + feature importance); others: 2-panel (fit + residuals)
    if is_final and feat_imp is not None:
        fig, axes = plt.subplots(
            1, 2, figsize=(FIG_W, FIG_H),
            gridspec_kw={"width_ratios": [3, 1]},
            dpi=DPI,
        )
        apply_style(fig, axes)
        ax_main, ax_imp = axes
    else:
        fig, axes = plt.subplots(
            2, 1, figsize=(FIG_W, FIG_H),
            gridspec_kw={"height_ratios": [3, 1]},
            dpi=DPI,
        )
        apply_style(fig, axes)
        ax_main, ax_sub = axes

    # ── Main panel: actual vs fitted ─────────────────────────────────────────
    # Faint background (full series)
    ax_main.plot(full_series.index, full_series.values,
                 color=STYLE["actual"], alpha=0.15, linewidth=0.8, zorder=1)

    # Active training slice
    ax_main.plot(train_slice.index, train_slice.values,
                 color=STYLE["actual"], linewidth=1.5,
                 label="Actual Price", zorder=3)

    # Fitted line — aligned to the rows that had enough history for features
    fit_idx   = train_slice.index[-len(fitted_values):]
    line_color = STYLE["best"] if is_final else STYLE["fitted"]
    ax_main.plot(fit_idx, fitted_values,
                 color=line_color, linewidth=1.8, alpha=0.92,
                 label="XGBoost Fitted", zorder=4)

    ax_main.fill_between(
        fit_idx,
        train_slice.values[-len(fitted_values):],
        fitted_values,
        alpha=0.10, color=line_color, zorder=2,
    )

    status = "★  FINAL FIT — FULL TRAINING SET" if is_final else f"Frame {frame_idx}/{total_frames}"
    title_color = STYLE["best"] if is_final else STYLE["text"]

    lr   = params.get("learning_rate", "?")
    dep  = params.get("max_depth", "?")
    est  = params.get("n_estimators", "?")
    ax_main.set_title(
        f"XGBoost  -  lr={lr}  depth={dep}  trees={est}  -  "
        f"RMSE: {metrics.get('rmse','—')}  MAPE: {metrics.get('mape','—')}%  -  {status}",
        color=title_color, fontsize=11, fontweight="bold", pad=10,
    )
    ax_main.set_ylabel("Price (Rs/Quintal)", color=STYLE["text"], fontsize=10)
    ax_main.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
    )
    ax_main.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax_main.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.setp(ax_main.get_xticklabels(), rotation=30, ha="right")
    ax_main.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"],
                   edgecolor=STYLE["grid"], fontsize=9, loc="upper left")
    ax_main.text(0.99, 0.97, f"{len(train_slice)} training days",
                 transform=ax_main.transAxes,
                 color=STYLE["subtext"], fontsize=9, va="top", ha="right")

    # ── Sub panel ─────────────────────────────────────────────────────────────
    if is_final and feat_imp is not None:
        # Feature importance (top 12)
        top_n = feat_imp.nlargest(12)
        bars  = ax_imp.barh(range(len(top_n)), top_n.values,
                            color=STYLE["imp"], alpha=0.8)
        ax_imp.set_yticks(range(len(top_n)))
        ax_imp.set_yticklabels(top_n.index, fontsize=8, color=STYLE["text"])
        ax_imp.set_xlabel("Importance (gain)", color=STYLE["text"], fontsize=9)
        ax_imp.set_title("Feature Importance", color=STYLE["subtext"],
                         fontsize=9, pad=4)
        ax_imp.invert_yaxis()
    else:
        # Residual bar chart
        if len(fitted_values) > 0:
            residuals = train_slice.values[-len(fitted_values):] - fitted_values
            ax_sub.bar(fit_idx, residuals,
                       color=STYLE["shap"], alpha=0.55, width=1.0)
            ax_sub.axhline(0,               color=STYLE["grid"],   linewidth=0.8)
            ax_sub.axhline(+residuals.std(), color=STYLE["subtext"],
                           linewidth=0.7, linestyle="--", alpha=0.6)
            ax_sub.axhline(-residuals.std(), color=STYLE["subtext"],
                           linewidth=0.7, linestyle="--", alpha=0.6)
        ax_sub.set_ylabel("Residual", color=STYLE["text"], fontsize=9)
        ax_sub.set_title("Residuals (Actual − Fitted)",
                         color=STYLE["subtext"], fontsize=9, pad=4)
        ax_sub.yaxis.set_major_formatter(
            mticker.FuncFormatter(lambda x, _: f"Rs.{x:,.0f}")
        )
        ax_sub.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        ax_sub.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
        plt.setp(ax_sub.get_xticklabels(), rotation=30, ha="right")

    fig.text(
        0.5, 0.01,
        "TN Potato Price Forecasting  -  XGBoost Fitting  -  Data: AGMARKET 2024–2026",
        ha="center", color=STYLE["subtext"], fontsize=8,
    )
    plt.tight_layout(rect=[0, 0.03, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=STYLE["bg"])
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).copy()


# ══════════════════════════════════════════════════════════════════════════════
#  Hyperparameter search
# ══════════════════════════════════════════════════════════════════════════════

def search_params(X_train: pd.DataFrame, y_train: pd.Series) -> tuple[dict, float]:
    """
    Grid search over PARAM_GRID using 5-fold time-series cross-validation.
    Returns (best_params, best_rmse).

    ── TUNING NOTE ──────────────────────────────────────────────────────────
    CV_FOLDS controls how many time-ordered folds are evaluated per combo.
    More folds = more robust estimate but longer search time.
    Typical values: 3 (fast), 5 (balanced), 10 (thorough).
    ─────────────────────────────────────────────────────────────────────────
    """
    CV_FOLDS   = 5      # TUNE: 3–10
    n          = len(X_train)
    fold_size  = n // (CV_FOLDS + 1)

    combos     = list(itertools.product(
        PARAM_GRID["n_estimators"],
        PARAM_GRID["max_depth"],
        PARAM_GRID["learning_rate"],
    ))
    n_combos   = len(combos)
    best_rmse  = np.inf
    best_params= combos[0]

    print(f"\n  Grid search: {n_combos} combinations × {CV_FOLDS} folds "
          f"= {n_combos * CV_FOLDS} fits")

    for i, (n_est, depth, lr) in enumerate(combos, 1):
        params  = {"n_estimators": n_est, "max_depth": depth, "learning_rate": lr}
        cv_rmse = []

        for fold in range(CV_FOLDS):
            # Expanding-window split (respects time order)
            train_end = fold_size * (fold + 2)
            val_end   = min(train_end + fold_size, n)
            if val_end <= train_end:
                continue

            Xtr, ytr = X_train.iloc[:train_end], y_train.iloc[:train_end]
            Xvl, yvl = X_train.iloc[train_end:val_end], y_train.iloc[train_end:val_end]

            model  = fit_xgb(Xtr, ytr, params)
            y_pred = model.predict(Xvl)
            cv_rmse.append(np.sqrt(np.mean((yvl.values - y_pred) ** 2)))

        mean_rmse = np.mean(cv_rmse) if cv_rmse else np.inf
        marker    = "  ← best" if mean_rmse < best_rmse else ""

        print(f"    [{i:>2}/{n_combos}]  n_est={n_est:<4}  depth={depth}  "
              f"lr={lr:.2f}  ->  CV-RMSE={mean_rmse:>7.1f}{marker}")

        if mean_rmse < best_rmse:
            best_rmse   = mean_rmse
            best_params = params

    return best_params, best_rmse


# ══════════════════════════════════════════════════════════════════════════════
#  Main
# ══════════════════════════════════════════════════════════════════════════════

def main():
    ensure_dirs()

    print("=" * 60)
    print("  XGBoost Training — TN Potato Price Forecasting")
    print("=" * 60)

    # ── Load data & build features ────────────────────────────────────────────
    df = load_potato()
    print(f"Rows: {len(df)}  |  Columns: {list(df.columns)}")

    feat_df  = build_features(df, lags=LAG_FEATURES, roll_wins=ROLL_WINDOWS)
    feat_cols = get_feature_cols(feat_df)

    # Drop rows where lags/rolls are NaN (first max_lag rows)
    feat_df  = feat_df.dropna(subset=feat_cols)
    X        = feat_df[feat_cols]
    y        = feat_df["price"]

    # Time-ordered split
    n_train  = int(len(X) * TRAIN_FRAC)
    X_train, X_test = X.iloc[:n_train], X.iloc[n_train:]
    y_train, y_test = y.iloc[:n_train], y.iloc[n_train:]

    print(f"\nFeatures  : {len(feat_cols)}")
    print(f"Train rows: {len(X_train)}  |  Test rows: {len(X_test)}")

    # ── Hyperparameter search ─────────────────────────────────────────────────
    print("\n[1/3]  Hyperparameter search...")
    best_params, cv_rmse = search_params(X_train, y_train)
    print(f"\n  Best params : {best_params}")
    print(f"  CV RMSE     : {cv_rmse:.2f}")

    # ── Fit best model on full training set ──────────────────────────────────
    print("\n[2/3]  Fitting best model on full training set...")
    model      = fit_xgb(X_train, y_train, best_params)
    fitted     = model.predict(X_train)
    m_train    = metrics_dict(y_train.values, fitted)
    m_test     = metrics_dict(y_test.values, model.predict(X_test))

    print(f"  Train  RMSE={m_train['rmse']:,.0f}  MAE={m_train['mae']:,.0f}  MAPE={m_train['mape']:.2f}%")
    print(f"  Test   RMSE={m_test['rmse']:,.0f}   MAE={m_test['mae']:,.0f}   MAPE={m_test['mape']:.2f}%")

    # Feature importance (gain-based)
    feat_imp = pd.Series(
        model.get_booster().get_score(importance_type="gain"),
        # TUNE: try importance_type="weight" (frequency) or "cover" (coverage)
        #       "gain" is usually the most informative for forecasting.
    ).reindex(feat_cols, fill_value=0).sort_values(ascending=False)

    print(f"\n  Top 5 features by gain:")
    for fname, score in feat_imp.head(5).items():
        print(f"    {fname:<22}  {score:.1f}")

    # ── Build progressive-fit GIF ──────────────────────────────────────────────
    print(f"\n[3/3]  Building {N_FRAMES}-frame fitting GIF...")

    full_price  = df["price"]
    min_pts     = max(LAG_FEATURES) + max(ROLL_WINDOWS) + 20
    frame_sizes = np.linspace(min_pts, len(X_train), N_FRAMES).astype(int)
    frame_sizes = sorted(set(frame_sizes))
    frames      = []

    for fi, sz in enumerate(frame_sizes, 1):
        Xsub = X_train.iloc[:sz]
        ysub = y_train.iloc[:sz]

        # Refit on the sub-slice with best params (fixed sigma equivalent)
        sub_model  = fit_xgb(Xsub, ysub, best_params)
        sub_fitted = sub_model.predict(Xsub)
        sub_m      = metrics_dict(ysub.values, sub_fitted)

        train_slice = full_price.reindex(Xsub.index)

        frame = build_fit_frame(
            full_series   = full_price,
            train_slice   = train_slice,
            fitted_values = sub_fitted,
            feat_imp      = None,
            params        = best_params,
            frame_idx     = fi,
            total_frames  = len(frame_sizes),
            metrics       = sub_m,
            is_final      = False,
        )
        frames.append((frame, FRAME_DUR))

        pct = fi / len(frame_sizes) * 100
        print(f"  Frame {fi:>3}/{len(frame_sizes)}  ({sz} days)  "
              f"MAPE={sub_m['mape']:.1f}%  "
              f"[{'#'*int(pct/5):<20}] {pct:.0f}%")

    # Final frame with feature importance
    final_frame = build_fit_frame(
        full_series   = full_price,
        train_slice   = full_price.reindex(X_train.index),
        fitted_values = fitted,
        feat_imp      = feat_imp,
        params        = best_params,
        frame_idx     = len(frame_sizes),
        total_frames  = len(frame_sizes),
        metrics       = m_train,
        is_final      = True,
    )
    frames.append((final_frame, FINAL_DUR))

    # ── Save GIF ───────────────────────────────────────────────────────────────
    gif_path  = OUTPUT_DIR / "xgb_fit.gif"
    images    = [f[0] for f in frames]
    durations = [int(f[1] * 1000) for f in frames]
    gif_imgs  = [img.convert("RGBA").convert("P",
                 palette=Image.Palette.ADAPTIVE, colors=256)
                 for img in images]
    gif_imgs[0].save(gif_path, save_all=True, append_images=gif_imgs[1:],
                     duration=durations, loop=0, optimize=False)
    print(f"\n  GIF saved  ({gif_path.stat().st_size // 1024} KB)  -> {gif_path}")

    # ── Save model ─────────────────────────────────────────────────────────────
    model_path = MODEL_DIR / "best_xgb.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({
            "model":       model,
            "feat_cols":   feat_cols,
            "params":      best_params,
            "lag_features":LAG_FEATURES,
            "roll_windows":ROLL_WINDOWS,
            "series_end":  df.index[-1],
            "feat_imp":    feat_imp,
        }, f)
    print(f"  Model saved -> {model_path}")

    # ── Save summary ───────────────────────────────────────────────────────────
    summary_path = OUTPUT_DIR / "xgb_fit_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("XGBoost Model Summary — TN Potato Price Forecasting\n")
        f.write("=" * 52 + "\n\n")
        f.write(f"Best hyperparameters:\n")
        for k, v in best_params.items():
            f.write(f"  {k:<20}: {v}\n")
        f.write(f"\nFixed params:\n")
        for k, v in XGB_FIXED_PARAMS.items():
            f.write(f"  {k:<20}: {v}\n")
        f.write(f"\nFeatures ({len(feat_cols)}):\n")
        for c in feat_cols:
            f.write(f"  {c}\n")
        f.write(f"\nTraining Metrics:\n")
        f.write(f"  RMSE : {m_train['rmse']:,.2f}\n")
        f.write(f"  MAE  : {m_train['mae']:,.2f}\n")
        f.write(f"  MAPE : {m_train['mape']:.2f}%\n")
        f.write(f"\nTest (held-out) Metrics:\n")
        f.write(f"  RMSE : {m_test['rmse']:,.2f}\n")
        f.write(f"  MAE  : {m_test['mae']:,.2f}\n")
        f.write(f"  MAPE : {m_test['mape']:.2f}%\n")
        f.write(f"\nTop Feature Importances (gain):\n")
        for fname, score in feat_imp.head(10).items():
            f.write(f"  {fname:<22}  {score:.1f}\n")
    print(f"  Summary -> {summary_path}")

    # ── Generate Evaluation Reports ───────────────────────────────────────────
    print("\n[Report]  Generating Evaluation Reports...")
    all_hparams = {**best_params, **{k: v for k, v in XGB_FIXED_PARAMS.items() if k != 'verbosity'}}
    all_hparams["Lag Features"] = str(LAG_FEATURES)
    all_hparams["Roll Windows"] = str(ROLL_WINDOWS)
    all_hparams["N Features"] = len(feat_cols)
    all_hparams["Train Fraction"] = TRAIN_FRAC

    train_report = generate_training_report(
        output_dir=OUTPUT_DIR,
        model_name="XGBoost Regressor",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_train=y_train.values,
        y_pred_train=fitted,
        hyperparams=all_hparams,
        extra_info={
            "Data Period": f"{df.index[0].date()} to {df.index[-1].date()}",
            "Total Features": len(feat_cols),
            "Top Feature": feat_imp.index[0] if len(feat_imp) > 0 else "N/A",
        },
    )

    test_preds = model.predict(X_test)
    test_report = generate_testing_report(
        output_dir=OUTPUT_DIR,
        model_name="XGBoost Regressor",
        dataset_name="TN Potato Price (AGMARKET)",
        y_true_test=y_test.values,
        y_pred_test=test_preds,
        hyperparams=all_hparams,
        extra_info={
            "CV RMSE (search)": f"{cv_rmse:.2f}",
        },
    )

    generate_comparison_report(
        output_dir=OUTPUT_DIR,
        model_name="XGBoost Regressor",
        dataset_name="TN Potato Price (AGMARKET)",
        train_metrics=train_report,
        test_metrics=test_report,
        hyperparams=all_hparams,
    )

    print("\n" + "=" * 60)
    print("  Done. Run test_xgb.py -> walk-forward GIF")
    print("        predict_xgb.py --days N -> N-day forecast")
    print("=" * 60)


if __name__ == "__main__":
    main()
