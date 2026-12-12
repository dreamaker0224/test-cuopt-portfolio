#!/usr/bin/env python3
"""
簡化 CVaR cuOpt 測試 - Russell 3000 數據集（過濾零回報股票）
"""

import os
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

import pandas as pd
import numpy as np
import time
from datetime import datetime
from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE, LinearExpression
from cuopt.linear_programming.solver_settings import SolverSettings

print("=" * 80)
print("CVaR cuOpt 測試 - Russell 3000 (60d 窗口，過濾零回報股票)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"⏱️  Time Limit: 1800s (30 分鐘)")
print()

# 參數設定
WINDOW_SIZE = 60
TIME_LIMIT = 1800
NUM_THREADS = 10
ALPHA = 0.95
W_MIN = 0.0
W_MAX = 0.4
MIN_RETURN = 0.0001  # 最低預期回報要求（避免選擇零回報股票）

# 載入數據
print("📥 Loading Russell 3000 data...")
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

# 提取窗口數據
returns_window_full = df.iloc[:WINDOW_SIZE]

# 過濾零回報股票
print(f"\n🔍 Filtering stocks...")
non_zero_mask = (returns_window_full != 0).any(axis=0)
returns_window = returns_window_full.loc[:, non_zero_mask]

print(f"   原始股票數: {returns_window_full.shape[1]}")
print(f"   過濾後股票數: {returns_window.shape[1]}")
print(f"   移除零回報股票: {returns_window_full.shape[1] - returns_window.shape[1]}")

stock_names = returns_window.columns.tolist()
N = len(stock_names)
T = len(returns_window)

print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks (N): {N}")
print(f"   Scenarios (T): {T}")
print(f"   Confidence level (α): {ALPHA}")
print(f"   Weight bounds: [{W_MIN}, {W_MAX}]")
print(f"   Minimum return: {MIN_RETURN}")

# 計算統計
avg_returns = returns_window.mean(axis=0).values
returns_matrix = returns_window.values

print(f"\n🚀 Building CVaR model (LP)...")
model_start = time.time()

try:
    problem = Problem("cvar_cuopt_russell3000_60d_filtered")

    # Decision Variables
    print("   Creating variables...")
    w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX, name=f'w_{i}') for i in range(N)]
    VaR = problem.addVariable(vtype=CONTINUOUS, name='VaR')
    u = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'u_{t}') for t in range(T)]

    print(f"   Variables: {N + 1 + T}")

    # Objective
    print("   Setting objective...")
    obj_vars = [VaR] + u
    obj_coeffs = [1.0] + [1.0 / ((1 - ALPHA) * T)] * T
    objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
    problem.setObjective(objective, sense=MINIMIZE)

    # Constraints
    print("   Adding constraints...")

    # Budget constraint
    budget_vars = w.copy()
    budget_coeffs = [1.0] * N
    budget_expr = LinearExpression(budget_vars, budget_coeffs, constant=0.0)
    problem.addConstraint(budget_expr == 1, name='budget')

    # Minimum return constraint
    return_vars = w.copy()
    return_coeffs = avg_returns.tolist()
    return_expr = LinearExpression(return_vars, return_coeffs, constant=0.0)
    problem.addConstraint(return_expr >= MIN_RETURN, name='min_return')

    # CVaR constraints
    print(f"      Adding CVaR constraints (T={T})...")
    for t in range(T):
        vars_list = [u[t], VaR] + [w[i] for i in range(N)]
        coeffs_list = [1.0, 1.0] + [returns_matrix[t, i] for i in range(N)]
        expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
        problem.addConstraint(expr >= 0, name=f'cvar_{t}')

    model_build_time = time.time() - model_start
    print(f"\n✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {N + 1 + T}")
    print(f"   Constraints: {T + 2}")

    # Solver settings
    print(f"\n🔍 Solving with cuOpt...")
    settings = SolverSettings()
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)
    settings.set_parameter("log_to_console", 1)

    solve_start = time.time()
    problem.solve(settings)
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results")
    print("=" * 80)

    status = problem.Status.name
    print(f"Status: {status}")
    print(f"Solve Time: {solve_time:.2f}s")

    if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
        weights = np.array([w[i].getValue() for i in range(N)])
        var_value = VaR.getValue()
        u_values = np.array([u[t].getValue() for t in range(T)])

        portfolio_return = np.sum(avg_returns * weights)
        portfolio_losses = -returns_matrix @ weights
        var_empirical = np.quantile(portfolio_losses, ALPHA)
        cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= var_empirical])

        num_assets = np.sum(weights > 1e-6)
        max_weight = np.max(weights)
        total_weight = np.sum(weights)

        try:
            obj_value = problem.ObjValue
        except:
            obj_value = var_value + np.mean(u_values) / (1 - ALPHA)

        print(f"\n📈 Solution Quality:")
        print(f"   Objective: {obj_value:.6f}")
        print(f"   VaR (α={ALPHA}): {var_value:.6f}")
        print(f"   CVaR (empirical): {cvar_empirical:.6f}")
        print(f"   Expected Return: {portfolio_return:.6f} ({portfolio_return*100:.4f}%)")
        print(f"   Total Weight: {total_weight:.6f}")
        print(f"   Number of Assets: {num_assets}")

        print(f"\n📊 Portfolio Concentration:")
        print(f"   Max position: {max_weight:.4f} ({max_weight*100:.2f}%)")
        print(f"   Positions > 1%: {np.sum(weights > 0.01)}")
        print(f"   Positions > 5%: {np.sum(weights > 0.05)}")
        print(f"   Positions > 10%: {np.sum(weights > 0.10)}")

        top_indices = np.argsort(weights)[-5:][::-1]
        print(f"\n📌 Top 5 Holdings:")
        for idx in top_indices:
            if weights[idx] > 1e-6:
                print(f"   {stock_names[idx]}: {weights[idx]:.4f} ({weights[idx]*100:.2f}%)")

        print(f"\n⚡ Performance:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")

    else:
        print(f"\n❌ Solve failed with status: {status}")

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
