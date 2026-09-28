import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import os
import time
import numpy as np
import tensorflow as tf
import joblib
from pathlib import Path

# Prevent tensorflow verbose logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

THIS_DIR = Path(r"f:\Project\TNAU\AI-MAKE\National\onion\lstm")
model_path = THIS_DIR / "models" / "best_lstm.keras"
scaler_path = THIS_DIR / "data" / "processed" / "scaler.pkl"

if not model_path.exists():
    print("Model not found")
    exit(1)

model = tf.keras.models.load_model(model_path)
print("Loaded model successfully.")

# Let's benchmark 10 folds
seq_length = 30
horizon = 30

# Approach 1: Current loop
start_time = time.time()
for fold in range(20):
    window_scaled = list(np.random.rand(seq_length))
    preds_scaled = []
    for _ in range(horizon):
        x = np.array(window_scaled[-seq_length:]).reshape(1, seq_length, 1)
        p_tensor = model(x, training=False)
        p = float(p_tensor[0][0].numpy())
        preds_scaled.append(p)
        window_scaled.append(p)
end_time = time.time()
print(f"Approach 1 (current loop) for 20 folds took: {end_time - start_time:.4f} seconds")

# Approach 2: Using a compiled predict step
@tf.function(input_signature=[tf.TensorSpec(shape=[1, seq_length, 1], dtype=tf.float32)])
def predict_step_compiled(x):
    return model(x, training=False)

# Warm up
x_dummy = tf.zeros([1, seq_length, 1])
_ = predict_step_compiled(x_dummy)

start_time = time.time()
for fold in range(20):
    window_scaled = list(np.random.rand(seq_length))
    preds_scaled = []
    for _ in range(horizon):
        x = np.array(window_scaled[-seq_length:]).reshape(1, seq_length, 1)
        p_tensor = predict_step_compiled(x)
        p = float(p_tensor[0][0].numpy())
        preds_scaled.append(p)
        window_scaled.append(p)
end_time = time.time()
print(f"Approach 2 (compiled predict step) for 20 folds took: {end_time - start_time:.4f} seconds")

# Approach 3: Compile the entire recursive loop inside tf.function
@tf.function(input_signature=[tf.TensorSpec(shape=[seq_length], dtype=tf.float32)])
def recursive_forecast_compiled(init_window):
    # We use a TensorArray to store predictions
    preds = tf.TensorArray(dtype=tf.float32, size=horizon)
    # We maintain a sliding window of length seq_length
    window = init_window
    
    for i in range(horizon):
        x = tf.reshape(window[-seq_length:], [1, seq_length, 1])
        p_tensor = model(x, training=False)
        p = p_tensor[0, 0]
        preds = preds.write(i, p)
        window = tf.concat([window, tf.reshape(p, [1])], axis=0)
        
    return preds.stack()

# Warm up
init_dummy = tf.zeros([seq_length])
_ = recursive_forecast_compiled(init_dummy)

start_time = time.time()
for fold in range(20):
    init_window = tf.constant(np.random.rand(seq_length), dtype=tf.float32)
    preds = recursive_forecast_compiled(init_window)
    preds_np = preds.numpy()
end_time = time.time()
print(f"Approach 3 (entire loop compiled) for 20 folds took: {end_time - start_time:.4f} seconds")
