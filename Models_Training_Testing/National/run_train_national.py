"""
run_train_national.py
=====================
Master training runner for ALL National models.

Runs the training scripts for all 4 vegetables × 4 models = 16 training jobs.
Each model is run in its own subprocess with proper error handling.

Vegetables: potato, onion, tomato, brinjal
Models:     ARIMA, XGBoost, GRNN, LSTM

Usage:
  python run_train_national.py                        # train all
  python run_train_national.py --vegetable potato     # train all models for potato
  python run_train_national.py --model arima          # train ARIMA for all vegetables
  python run_train_national.py --vegetable potato --model xgboost   # specific combo
"""

import os
import sys
import subprocess
import argparse
import time
from pathlib import Path
from datetime import datetime

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


BASE_DIR = Path(__file__).resolve().parent  # AI-MAKE/National/

# ── Model definitions ────────────────────────────────────────────────────────

VEGETABLES = ["potato", "onion", "tomato", "brinjal"]

MODEL_CONFIGS = {
    "arima": {
        "potato": {"dir": "ARIMA",        "script": "train_national.py"},
        "onion":  {"dir": "ARIMA",        "script": "train_national.py"},
        "tomato": {"dir": "ARIMA",        "script": "train_national.py"},
        "brinjal":{"dir": "ARIMA",        "script": "train_national.py"},
    },
    "xgboost": {
        "potato": {"dir": "XGBoost",     "script": "train_xgb.py"},
        "onion":  {"dir": "XGBoost",     "script": "train_xgb.py"},
        "tomato": {"dir": "XGBoost",     "script": "train_xgb.py"},
        "brinjal":{"dir": "XGBoost",     "script": "train_xgb.py"},
    },
    "grnn": {
        "potato": {"dir": "GRNN",        "script": "train_grnn.py"},
        "onion":  {"dir": "GRNN",        "script": "train_grnn.py"},
        "tomato": {"dir": "GRNN",        "script": "train_grnn.py"},
        "brinjal":{"dir": "GRNN",        "script": "train_grnn.py"},
    },
    "lstm": {
        "potato": {"dir": "lstm",        "script": "train_lstm.py"},
        "onion":  {"dir": "lstm",        "script": "train_lstm.py"},
        "tomato": {"dir": "lstm",        "script": "train_lstm.py"},
        "brinjal":{"dir": "lstm",        "script": "train_lstm.py"},
    },
}


def run_training(vegetable: str, model_name: str) -> dict:
    """Run a single training script and return results."""
    config = MODEL_CONFIGS[model_name][vegetable]
    model_dir = BASE_DIR / vegetable / config["dir"]
    script = model_dir / config["script"]

    if not script.exists():
        return {
            "vegetable": vegetable,
            "model": model_name,
            "status": "SKIPPED",
            "message": f"Script not found: {script}",
            "duration": 0,
        }

    print(f"\n{'='*70}")
    print(f"  TRAINING: {vegetable.upper()} — {model_name.upper()} (National)")
    print(f"  Script:   {script}")
    print(f"{'='*70}")

    start = time.time()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        result = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(model_dir),
            capture_output=False,
            text=True,
            env=env,
            timeout=3600,
        )
        duration = time.time() - start
        status = "SUCCESS" if result.returncode == 0 else "FAILED"
        return {
            "vegetable": vegetable,
            "model": model_name,
            "status": status,
            "returncode": result.returncode,
            "duration": duration,
        }
    except subprocess.TimeoutExpired:
        return {
            "vegetable": vegetable,
            "model": model_name,
            "status": "TIMEOUT",
            "duration": 3600,
        }
    except Exception as e:
        return {
            "vegetable": vegetable,
            "model": model_name,
            "status": "ERROR",
            "message": str(e),
            "duration": time.time() - start,
        }


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run National model training for all vegetables and models."
    )
    parser.add_argument(
        "--vegetable", "-v",
        choices=VEGETABLES,
        default=None,
        help="Train only this vegetable (default: all)"
    )
    parser.add_argument(
        "--model", "-m",
        choices=list(MODEL_CONFIGS.keys()),
        default=None,
        help="Train only this model type (default: all)"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    vegetables = [args.vegetable] if args.vegetable else VEGETABLES
    models = [args.model] if args.model else list(MODEL_CONFIGS.keys())

    total = len(vegetables) * len(models)
    print("╔" + "═"*68 + "╗")
    print("║  NATIONAL MODEL TRAINING RUNNER".ljust(69) + "║")
    print("╠" + "═"*68 + "╣")
    print(f"║  Vegetables : {', '.join(vegetables)}".ljust(69) + "║")
    print(f"║  Models     : {', '.join(models)}".ljust(69) + "║")
    print(f"║  Total jobs : {total}".ljust(69) + "║")
    print(f"║  Started    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}".ljust(69) + "║")
    print("╚" + "═"*68 + "╝")

    results = []
    for vi, veg in enumerate(vegetables, 1):
        for mi, mod in enumerate(models, 1):
            job_num = (vi - 1) * len(models) + mi
            print(f"\n[{job_num}/{total}]  Starting {veg}/{mod}...")
            result = run_training(veg, mod)
            results.append(result)

            status_icon = {"SUCCESS": "✓", "FAILED": "✗", "SKIPPED": "⊘",
                           "TIMEOUT": "⏰", "ERROR": "⚠"}.get(result["status"], "?")
            print(f"  {status_icon}  {result['status']}  "
                  f"({result['duration']:.1f}s)")

    # ── Summary ──────────────────────────────────────────────────────────────
    print("\n\n" + "="*70)
    print("  NATIONAL TRAINING SUMMARY")
    print("="*70)
    print(f"\n  {'Vegetable':<12} {'Model':<12} {'Status':<10} {'Duration'}")
    print("  " + "-"*50)
    for r in results:
        dur = f"{r['duration']:.1f}s"
        print(f"  {r['vegetable']:<12} {r['model']:<12} {r['status']:<10} {dur}")

    n_success = sum(1 for r in results if r["status"] == "SUCCESS")
    n_failed  = sum(1 for r in results if r["status"] == "FAILED")
    n_skipped = sum(1 for r in results if r["status"] == "SKIPPED")
    total_time = sum(r["duration"] for r in results)

    print(f"\n  Total: {n_success} succeeded, {n_failed} failed, "
          f"{n_skipped} skipped  ({total_time:.1f}s total)")

    summary_path = BASE_DIR / "training_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"National Training Summary — {datetime.now()}\n")
        f.write("="*60 + "\n\n")
        for r in results:
            f.write(f"{r['vegetable']:<12} {r['model']:<12} {r['status']:<10} "
                    f"{r['duration']:.1f}s\n")
        f.write(f"\nTotal: {n_success} succeeded, {n_failed} failed, "
                f"{n_skipped} skipped\n")
    print(f"\n  Summary saved -> {summary_path}")


if __name__ == "__main__":
    main()
