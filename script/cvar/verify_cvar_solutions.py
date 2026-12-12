#!/usr/bin/env python3
"""
驗證 Gurobi 解在 cuOpt 中的目標值
"""

import pandas as pd
import numpy as np

# 載入數據
df = pd.read_csv('datasets/russell3000/us_stocks_30y_daily_returns.csv', index_col=0, parse_dates=True)
returns_window = df.iloc[:60]
N = len(returns_window.columns)
T = 60
ALPHA = 0.95

returns_matrix = returns_window.values

# Gurobi 找到的解（從日誌中提取 top 5，其他假設為0）
# 這只是示意，實際應該讀取完整權重
gurobi_top5 = {
    'ROCK': 0.0716,
    'URBN': 0.0704,
    'PENN': 0.0662,
    'CNMD': 0.0621,
    'DCO': 0.0593
}

# cuOpt 找到的解
cuopt_solution = {
    'A': 0.4,
    'UNG': 0.4,
    'CM': 0.2
}

print("比較兩個解的目標值（基於相同的數據）：")
print()

# 檢查 cuOpt 解
print("=== cuOpt 解 ===")
cuopt_weights = np.zeros(N)
for ticker, weight in cuopt_solution.items():
    if ticker in returns_window.columns:
        idx = returns_window.columns.get_loc(ticker)
        cuopt_weights[idx] = weight

portfolio_returns_cuopt = returns_matrix @ cuopt_weights
portfolio_losses_cuopt = -portfolio_returns_cuopt

var_cuopt = np.quantile(portfolio_losses_cuopt, ALPHA)
cvar_cuopt = np.mean(portfolio_losses_cuopt[portfolio_losses_cuopt >= var_cuopt])

print(f"VaR (α=0.95): {var_cuopt:.6f}")
print(f"CVaR (empirical): {cvar_cuopt:.6f}")
print(f"Expected Return: {np.mean(portfolio_returns_cuopt):.6f}")
print()

# 檢查這 3 支股票在這 60 天的回報
print("cuOpt 解的 3 支股票每日回報統計:")
for ticker in cuopt_solution.keys():
    if ticker in returns_window.columns:
        stock_returns = returns_window[ticker].values
        print(f"  {ticker}: min={stock_returns.min():.6f}, max={stock_returns.max():.6f}, mean={stock_returns.mean():.6f}")
        print(f"        負回報天數: {np.sum(stock_returns < 0)}/{T}")
