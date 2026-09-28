import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import numpy as np
from grnn_utils import load_potato, train_test_split
from grnn_model import GRNN

print('Testing GRNN on real data...\n')

# Load data
data_path = Path(__file__).resolve().parent / "data" / "potato21_26.csv"
series = load_potato(data_path)
print(f'Loaded: {len(series)} days')

# Split data
train, test = train_test_split(series, 0.80)
print(f'Train: {len(train)} days')
print(f'Test: {len(test)} days')

# Train model
print('\nTraining GRNN...')
model = GRNN(sigma=None, lag=14)
model.fit(train.values, verbose=False)
print(f'Model trained with sigma={model._sigma_:.5f}')

# Predict on test set
print('\nGenerating forecasts on test set...')
forecasts = []
for i in range(len(test)):
    # Use expanding window: train on first i+1 test samples
    history = np.concatenate([train.values, test.values[:i+1]])
    fc = model.forecast(history, steps=1)
    forecasts.append(fc[0])
    if (i+1) % 20 == 0:
        print(f'  Step {i+1}/{len(test)}: Forecast={fc[0]:.0f}')

forecasts = np.array(forecasts)
print(f'\nForecast stats:')
print(f'  Min: {forecasts.min():.0f}')
print(f'  Max: {forecasts.max():.0f}')
print(f'  Mean: {forecasts.mean():.0f}')
print(f'  NaN count: {np.isnan(forecasts).sum()}')
print(f'  Inf count: {np.isinf(forecasts).sum()}')

if np.isnan(forecasts).sum() == 0:
    print('\nSUCCESS: No NaN values in forecasts!')
else:
    print('\nFAILURE: Found NaN values in forecasts!')
