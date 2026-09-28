import subprocess

scripts = [
    r"AI-MAKE\TN\brinjal\XGBoost-TN\train_xgb.py",
    r"AI-MAKE\TN\brinjal\XGBoost-TN\test_xgb.py",
    r"AI-MAKE\TN\onion\XGBoost-TN\train_xgb.py",
    r"AI-MAKE\TN\onion\XGBoost-TN\test_xgb.py",
    r"AI-MAKE\TN\tomato\XGBoost-TN\train_xgb.py",
    r"AI-MAKE\TN\tomato\XGBoost-TN\test_xgb.py",
    r"AI-MAKE\TN\brinjal\GRNN\train_grnn.py",
    r"AI-MAKE\TN\brinjal\GRNN\test_grnn.py",
    r"AI-MAKE\TN\tomato\GRNN\train_grnn.py",
    r"AI-MAKE\TN\tomato\GRNN\test_grnn.py",
    r"AI-MAKE\National\tomato\GRNN\train_grnn.py",
    r"AI-MAKE\National\tomato\GRNN\test_grnn.py",
    r"scripts\run_unbiased_model_audit.py"
]

for script in scripts:
    print(f"Running {script}...")
    result = subprocess.run(["python", script], cwd=r"F:\Project\TNAU")
    if result.returncode != 0:
        print(f"Failed to run {script}")
