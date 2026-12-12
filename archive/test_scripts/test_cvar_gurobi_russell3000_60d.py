#!/usr/bin/env python3
"""
CVaR Gurobi 測試 - Russell 3000 數據集
使用 60d 窗口，30 分鐘時間限制
"""

import sys
import pandas as pd
import numpy as np
import time
from datetime import datetime

# 添加 script/cvar 到 path
sys.path.insert(0, 'script/cvar')

from cvar_optimizer import CVaR
from cvar_parameters import CvarParameters

print("=" * 80)
print("CVaR Gurobi 測試 - Russell 3000 (60d 窗口)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"⏱️  Time Limit: 1800s (30 分鐘)")
print()

# 參數設定
WINDOW_SIZE = 60
TIME_LIMIT = 1800  # 30 分鐘
NUM_THREADS = 10
CONFIDENCE = 0.95
RISK_AVERSION = 1.0

# 載入數據
print("📥 Loading Russell 3000 data...")
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

# 提取窗口數據
returns_window = df.iloc[:WINDOW_SIZE]
print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks: {df.shape[1]}")
print(f"   Training periods (T): {WINDOW_SIZE}")
print(f"   Confidence level (α): {CONFIDENCE}")
print(f"   Risk aversion (λ): {RISK_AVERSION}")

# 準備數據格式（returns_dict）
print(f"\n🔄 Preparing data...")
returns_dict = {}
for col in returns_window.columns:
    returns_dict[col] = returns_window[col].values

# 設定 CVaR 參數
print(f"\n⚙️  Setting up CVaR parameters...")
cvar_params = CvarParameters(
    w_min=0.0,           # 最小持倉 0%
    w_max=0.4,           # 最大持倉 40%
    c_min=0.0,           # 現金最小 0%
    c_max=1.0,           # 現金最大 100%
    risk_aversion=RISK_AVERSION,
    confidence=CONFIDENCE,
    L_tar=1.6,           # Leverage 限制
    T_tar=None,          # 無 turnover 限制
    cvar_limit=None,     # 無 CVaR 硬限制
    cardinality=None     # 無選股數量限制
)

# 使用 CVXPY（Gurobi 作為後端）
api_settings = {
    "api": "cvxpy"
}

print(f"\n🚀 Building CVaR model with CVXPY (Gurobi backend)...")
model_start = time.time()

try:
    # 創建 CVaR 優化器
    optimizer = CVaR(returns_dict, cvar_params, api_settings=api_settings)

    model_build_time = time.time() - model_start
    print(f"✅ Model built in {model_build_time:.2f}s")

    # 需要 cvxpy 和 Gurobi
    import cvxpy as cp

    # 求解參數
    solver_settings = {
        "solver": cp.GUROBI,
        "verbose": True,
        "TimeLimit": TIME_LIMIT,
        "Threads": NUM_THREADS
    }

    print(f"\n🔍 Solving with Gurobi...")
    print(f"   Time limit: {TIME_LIMIT}s")
    print(f"   Threads: {NUM_THREADS}")

    solve_start = time.time()
    result, portfolio = optimizer.solve_optimization_problem(solver_settings)
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results")
    print("=" * 80)

    print(f"Solve Time: {solve_time:.2f}s")

    # 檢查結果
    if result.success:
        print(f"Status: ✅ Success ({result.status})")

        # 提取權重
        weights = portfolio.weights
        if hasattr(weights, 'values'):
            weights = weights.values

        # 計算統計
        num_assets = np.sum(weights > 1e-6)
        max_weight = np.max(weights)
        total_weight = np.sum(weights)

        # 計算 CVaR
        cvar_value = result.cvar if hasattr(result, 'cvar') else 'N/A'
        expected_return = result.expected_return if hasattr(result, 'expected_return') else 'N/A'

        print(f"\n📈 Solution Quality:")
        print(f"   CVaR (α={CONFIDENCE}): {cvar_value}")
        print(f"   Expected Return: {expected_return}")
        print(f"   Total Weight: {total_weight:.6f}")
        print(f"   Number of Assets: {num_assets}")

        print(f"\n📊 Portfolio Concentration:")
        print(f"   Max position: {max_weight:.4f} ({max_weight*100:.2f}%)")
        print(f"   Positions > 1%: {np.sum(weights > 0.01)}")
        print(f"   Positions > 10%: {np.sum(weights > 0.10)}")

        print(f"\n⚡ Performance:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")

        # Gurobi 統計
        if hasattr(result, 'solver_stats'):
            print(f"\n🔢 Gurobi Statistics:")
            for key, value in result.solver_stats.items():
                print(f"   {key}: {value}")
    else:
        print(f"Status: ❌ Failed ({result.status})")
        print(f"Message: {result.message if hasattr(result, 'message') else 'Unknown error'}")

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
