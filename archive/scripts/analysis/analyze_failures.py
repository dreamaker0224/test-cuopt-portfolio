#!/usr/bin/env python3
"""
分析 returncode=-6 失敗案例
找出失敗 periods 的數據特徵
"""

import pandas as pd
import numpy as np
import json

# Load data
df = pd.read_csv('datasets/russell3000/us_stocks_30y_daily_returns.csv', index_col=0, parse_dates=True)

# Failed periods
failed_periods = [6, 12, 19, 25, 28]

print("=" * 80)
print("returncode=-6 失敗案例數據分析")
print("=" * 80)
print()

WINDOW_SIZE = 60
STEP = 20

for period in failed_periods:
    start_idx = period * STEP
    end_idx = start_idx + WINDOW_SIZE

    returns_window = df.iloc[start_idx:end_idx]

    # Statistics
    all_values = returns_window.values.flatten()
    all_values = all_values[~np.isnan(all_values)]

    print(f"Period {period}:")
    print(f"  日期範圍: {returns_window.index[0]} 到 {returns_window.index[-1]}")
    print(f"  回報範圍: [{np.min(all_values):.6f}, {np.max(all_values):.6f}]")
    print(f"  極端正回報 (>100%): {np.sum(all_values > 1.0)}")
    print(f"  極端負回報 (<-50%): {np.sum(all_values < -0.5)}")
    print(f"  極小回報 (|r| < 1e-6): {np.sum(np.abs(all_values) < 1e-6)}")
    print(f"  NaN 數量: {np.sum(np.isnan(returns_window.values))}")
    print(f"  標準差: {np.std(all_values):.6f}")
    print()

# Check if there's a pattern
print("=" * 80)
print("失敗模式分析")
print("=" * 80)
print()

print("失敗 periods:", failed_periods)
print("失敗間隔:", [failed_periods[i+1] - failed_periods[i] for i in range(len(failed_periods)-1)])

# Check if these periods share common date ranges
print()
print("失敗 periods 的數據窗口:")
for period in failed_periods:
    start_idx = period * STEP
    end_idx = start_idx + WINDOW_SIZE
    window = df.iloc[start_idx:end_idx]
    print(f"  Period {period}: {window.index[0].strftime('%Y-%m')} 到 {window.index[-1].strftime('%Y-%m')}")
