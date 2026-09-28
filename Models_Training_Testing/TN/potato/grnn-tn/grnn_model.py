import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
grnn_model.py
=============
General Regression Neural Network (GRNN) implementation from scratch.

Architecture
------------
GRNN (Specht, 1991) is a one-pass, memory-based neural network with four layers:
  Input layer   -> feature vector x
  Pattern layer -> one neuron per training sample; computes Gaussian kernel
                  K(x, xᵢ) = exp( -||x - xᵢ||² / (2sigma²) )
  Summation layer -> two neurons:
                    S_D = Σ yᵢ - K(x, xᵢ)   (weighted sum)
                    S_N = Σ K(x, xᵢ)         (normalisation)
  Output layer  -> ŷ = S_D / S_N

For time-series forecasting, the input x is a lag window:
  x = [price(t-1), price(t-2), ..., price(t-lag)]  ->  predict price(t)

Key hyperparameter: sigma (bandwidth / smoothing parameter)
  Small sigma -> interpolates training points (overfitting)
  Large sigma -> global average (underfitting)
  Optimal sigma found by leave-one-out cross-validation on training set.
"""

import numpy as np
import pickle
from pathlib import Path


class GRNN:
    """
    General Regression Neural Network for univariate time-series forecasting.

    Parameters
    ----------
    sigma : float or None
        Bandwidth. If None, optimised automatically by LOO-CV.
        TUNE: To fix manually, pass a specific value (e.g. sigma=0.1).
        Small sigma -> overfitting (memorises data).
        Large sigma -> underfitting (predicts global mean).

    lag : int
        Number of lagged values used as input features.
        TUNE: 7–30. Default=7. Larger lag captures seasonal patterns.
    """

    def __init__(self, sigma: float | None = None, lag: int = 7):
        self.sigma     = sigma
        self.lag       = lag
        self._X_train  = None   # shape (n_patterns, lag)
        self._y_train  = None   # shape (n_patterns,)
        self._sigma_   = None   # fitted sigma (may differ from self.sigma)
        self.is_fitted = False

    # ── Feature engineering ───────────────────────────────────────────────────

    @staticmethod
    def _make_windows(series: np.ndarray, lag: int):
        """Convert 1-D series to (X, y) sliding windows."""
        X, y = [], []
        for i in range(lag, len(series)):
            X.append(series[i - lag: i])
            y.append(series[i])
        return np.array(X, dtype=np.float64), np.array(y, dtype=np.float64)

    # ── Kernel ────────────────────────────────────────────────────────────────

    @staticmethod
    def _kernel(X_query: np.ndarray, X_train: np.ndarray, sigma: float) -> np.ndarray:
        """
        Compute Gaussian kernel weights for all training patterns.
        X_query : (lag,)
        X_train : (n_patterns, lag)
        returns  : (n_patterns,)
        """
        diff = X_train - X_query          # (n, lag)
        dist2 = np.sum(diff ** 2, axis=1) # (n,)
        return np.exp(-dist2 / (2.0 * sigma ** 2))

    # ── Predict one sample ────────────────────────────────────────────────────

    def _predict_one(self, x: np.ndarray) -> float:
        w = self._kernel(x, self._X_train, self._sigma_)
        S_N = w.sum()
        if S_N < 1e-300:
            return float(self._y_train.mean())
        return float((w @ self._y_train) / S_N)

    # ── LOO-CV sigma search ───────────────────────────────────────────────────

    def _loo_cv_sigma(self, X: np.ndarray, y: np.ndarray,
                      sigmas: np.ndarray | None = None) -> float:
        """
        Leave-one-out CV to find optimal sigma.
        Uses a fast vectorised implementation.
        """
        if sigmas is None:
            # TUNE: Adjust search range for sigma.
            # Narrower range -> faster but may miss optimal sigma.
            # Wider range -> thorough but slower.
            # Current: [data_std × 0.05, data_std × 5.0] over 30 points.
            scale = np.std(X) + 1e-8
            sigmas = np.linspace(0.15, 1.5, 30)

        best_sigma  = sigmas[0]
        best_rmse   = np.inf

        for s in sigmas:
            # Vectorised LOO: compute all pairwise kernels at once
            # K[i, j] = kernel(X[i], X[j], s)
            diff   = X[:, None, :] - X[None, :, :]   # (n, n, lag)
            dist2  = np.sum(diff ** 2, axis=-1)        # (n, n)
            K      = np.exp(-dist2 / (2.0 * s ** 2))  # (n, n)

            # Zero diagonal (leave-one-out)
            np.fill_diagonal(K, 0.0)

            S_N    = K.sum(axis=1)          # (n,)
            S_D    = K @ y                  # (n,)

            # Where normalisation is near zero, use global mean
            valid  = S_N > 1e-300
            y_hat  = np.where(valid, S_D / np.where(valid, S_N, 1.0), y.mean())

            cv_rmse = np.sqrt(np.mean((y - y_hat) ** 2))

            if cv_rmse < best_rmse:
                best_rmse  = cv_rmse
                best_sigma = s

        return float(best_sigma)

    # ── Fit ───────────────────────────────────────────────────────────────────

    def fit(self, series: np.ndarray, verbose: bool = True) -> "GRNN":
        """
        Fit GRNN to a 1-D price series.

        Parameters
        ----------
        series  : 1-D array of prices (chronological order)
        verbose : print progress
        """
        series = np.asarray(series, dtype=np.float64)

        # Normalise to [0, 1] for numerical stability
        self._price_min = series.min()
        self._price_max = series.max()
        series_norm = (series - self._price_min) / (self._price_max - self._price_min + 1e-8)

        X, y = self._make_windows(series_norm, self.lag)

        if verbose:
            print(f"  Patterns: {len(X)}  |  Lag: {self.lag}")

        # Sigma optimisation
        if self.sigma is not None:
            self._sigma_ = self.sigma
            if verbose:
                print(f"  Using fixed sigma = {self._sigma_:.5f}")
        else:
            if verbose:
                print("  Searching optimal sigma by LOO-CV ...", end="", flush=True)
            self._sigma_ = self._loo_cv_sigma(X, y)
            if verbose:
                print(f"  sigma* = {self._sigma_:.5f}")

        self._X_train  = X
        self._y_train  = y
        self.is_fitted = True
        return self

    # ── Predict (in-sample) ──────────────────────────────────────────────────

    def predict_insample(self) -> np.ndarray:
        """Return LOO fitted values for the training window (same length as series)."""
        if not self.is_fitted:
            raise RuntimeError("Call fit() first.")
        preds = []
        for i, x in enumerate(self._X_train):
            w = self._kernel(x, self._X_train, self._sigma_)
            w[i] = 0.0  # zero out self-match for LOO
            S_N = w.sum()
            if S_N < 1e-300:
                preds.append(float(self._y_train.mean()))
            else:
                preds.append(float((w @ self._y_train) / S_N))
        y_hat_norm = np.array(preds)
        return y_hat_norm * (self._price_max - self._price_min) + self._price_min

    # ── Forecast n steps ahead ────────────────────────────────────────────────

    def forecast(self, series: np.ndarray, steps: int) -> np.ndarray:
        """
        Iterative multi-step-ahead forecast.

        Parameters
        ----------
        series : full observed series (used to seed the lag window)
        steps  : number of future periods to forecast

        Returns
        -------
        np.ndarray of shape (steps,)
        """
        if not self.is_fitted:
            raise RuntimeError("Call fit() first.")

        series = np.asarray(series, dtype=np.float64)
        series_norm = (series - self._price_min) / (self._price_max - self._price_min + 1e-8)

        window  = list(series_norm[-self.lag:])
        preds   = []

        for _ in range(steps):
            x    = np.array(window[-self.lag:])
            y_hat = self._predict_one(x)
            preds.append(y_hat)
            window.append(y_hat)

        preds_norm = np.array(preds)
        return preds_norm * (self._price_max - self._price_min) + self._price_min

    # ── Persistence ──────────────────────────────────────────────────────────

    def save(self, path: Path):
        with open(path, "wb") as f:
            pickle.dump(self, f)
        print(f"  Model saved -> {path}")

    @staticmethod
    def load(path: Path) -> "GRNN":
        with open(path, "rb") as f:
            return pickle.load(f)
