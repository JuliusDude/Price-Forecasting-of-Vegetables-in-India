import subprocess
import os

cwd = r"F:\Project\TNAU"
print("Training TN Tomato XGBoost...")
subprocess.run(["python", r"AI-MAKE\TN\tomato\XGBoost-TN\train_xgb.py"], cwd=cwd)
print("Testing TN Tomato XGBoost...")
subprocess.run(["python", r"AI-MAKE\TN\tomato\XGBoost-TN\test_xgb.py"], cwd=cwd)
print("Updating Dashboard...")
subprocess.run(["python", "build_dashboard.py"], cwd=cwd)
print("Updating SQL...")
subprocess.run(["python", r"Dashboard\store_sql_predictions.py"], cwd=cwd)
print("Done!")
