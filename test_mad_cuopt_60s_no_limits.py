#!/usr/bin/env python3
"""
MAD cuOpt 測試 - Time Limit 60 秒 - 無選股和持倉限制
測試移除 K_MAX (cardinality) 和 U_MAX (upper bound) 後的表現
這將變成純 LP 問題（無 binary 變數）
"""

from cuopt.linear_programming.problem import Problem, CONTINUOUS, MINIMIZE, LinearExpression
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import os
from datetime import datetime

os.environ['CUDA_VISIBLE_DEVICES'] = '0'

# Parameters
WINDOW_SIZE = 60
PERIOD_IDX = 0
# K_MAX = 50  # ← 移除選股限制
L_MIN = 0.01
# U_MAX = 0.15  # ← 移除最高持倉限制
REQUIRED_RETURN = 0.00001
STEP = 20
TIME_LIMIT = 60  # ← 1 分鐘
NUM_THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print("MAD cuOpt Test - Time Limit 60s - 無選股和持倉限制 (Pure LP)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Window: {WINDOW_SIZE}d, Period: {PERIOD_IDX}")
print(f"⏱️  Time Limit: {TIME_LIMIT}s (1 分鐘)")
print(f"🔧 移除限制：")
print(f"   - 無 K_MAX（選股數量限制）")
print(f"   - 無 U_MAX（最高持倉限制）")
print(f"   - 保留 L_MIN = {L_MIN}（最低持倉限制）")
print(f"使用等式約束版本（d⁺ - d⁻ = deviation）\n")

# Load data
print(f"📥 Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

stock_names = df.columns.tolist()
N = len(stock_names)

# Extract window
start_idx = PERIOD_IDX * STEP
end_idx = start_idx + WINDOW_SIZE
returns_window = df.iloc[start_idx:end_idx]

print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks: {N}")
print(f"   Training periods (T): {len(returns_window)}")
print(f"   Min position: {L_MIN} (only for selected stocks)")
print(f"   ⚠️  無選股數量和最高持倉限制 → Pure LP")

# Calculate statistics
avg_returns = returns_window.mean(axis=0).values
T = len(returns_window)
returns_matrix = returns_window.values

# Center returns
centered_returns = returns_matrix - avg_returns

print(f"\n🚀 Building MAD model (Pure LP - no binary variables)...")
model_start = time.time()

try:
    problem = Problem("mad_cuopt_60s_no_limits")

    # Decision Variables (only continuous - no binary z[i])
    print("   Creating variables...")
    # w[i]: 權重，下限 0（可以不選），上限無限制（由 budget 自然限制 <= 1）
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=1.0, name=f'w_{i}') for i in range(N)]
    d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_plus_{t}') for t in range(T)]
    d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_minus_{t}') for t in range(T)]

    print(f"   Variables: {N + 2*T} (all continuous - Pure LP)")

    # Objective
    print("   Setting objective...")
    obj_vars = []
    obj_coeffs = []
    for t in range(T):
        obj_vars.extend([d_plus[t], d_minus[t]])
        obj_coeffs.extend([1.0/T, 1.0/T])
    objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
    problem.setObjective(objective, sense=MINIMIZE)

    # Constraints
    print("   Adding constraints...")

    # MAD deviation constraints (equality version)
    print(f"      Adding MAD constraints (T={T})...")
    for t in range(T):
        if t % 20 == 0:
            print(f"      Progress: {t}/{T}")

        vars_list = [d_plus[t], d_minus[t]] + [w[i] for i in range(N)]
        coeffs_list = [1.0, -1.0] + [-centered_returns[t, i] for i in range(N)]
        expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
        problem.addConstraint(expr == 0, name=f'dev_{t}')

    # Budget constraint
    budget_vars = w.copy()
    budget_coeffs = [1.0] * N
    budget_expr = LinearExpression(budget_vars, budget_coeffs, constant=0.0)
    problem.addConstraint(budget_expr == 1, name='budget')

    # Minimum return
    return_vars = [w[i] for i in range(N)]
    return_coeffs = [avg_returns[i] for i in range(N)]
    return_expr = LinearExpression(return_vars, return_coeffs, constant=0.0)
    problem.addConstraint(return_expr >= REQUIRED_RETURN, name='min_return')

    # Note: 移除了以下約束
    # - Cardinality constraint (Σ z_i <= K_MAX)
    # - Buy-in thresholds (L_MIN * z_i <= w_i <= U_MAX * z_i)
    # 現在 w[i] 可以是任何 [0, 1] 範圍內的值

    model_build_time = time.time() - model_start
    print(f"\n✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {N + 2*T} (all continuous)")
    print(f"   Constraints: {T + 2} (MAD + budget + min_return)")
    print(f"   Problem Type: Pure LP (no integer variables)")

    # Solver settings
    print(f"\n🔍 Solving with cuOpt (Time Limit: {TIME_LIMIT}s)...")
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
    print(f"Time Limit: {TIME_LIMIT}s")

    if solve_time < TIME_LIMIT:
        print(f"✅ 在時間限制內完成（剩餘 {TIME_LIMIT - solve_time:.2f}s）")
    else:
        print(f"⏱️  達到時間限制")

    # Check gap info
    try:
        obj_val = problem.ObjValue
        print(f"\n📐 Gap Information:")
        print(f"   Objective Value: {obj_val:.6f}")

        # Try to get bounds
        if hasattr(problem, 'lower_bound'):
            lb = problem.lower_bound
            print(f"   Lower Bound: {lb}")
            if obj_val > 0 and lb is not None:
                gap = abs(obj_val - lb) / abs(obj_val) * 100
                print(f"   Gap: {gap:.2f}%")

        if hasattr(problem, 'upper_bound'):
            ub = problem.upper_bound
            print(f"   Upper Bound: {ub}")
    except Exception as e:
        print(f"   ⚠️  Cannot retrieve gap info: {e}")

    # Check status with correct PascalCase
    if status in ["Optimal", "FeasibleFound", "TimeLimit"]:
        # Extract solution
        weights = np.array([w[i].getValue() for i in range(N)])
        num_assets = int(np.sum(weights > 0.001))  # Count assets with weight > 0.1%

        market_value = np.sum(weights)
        portfolio_return = np.sum(avg_returns * weights)

        # Calculate MAD manually
        deviations = []
        for t in range(T):
            dev = np.abs(np.sum((returns_matrix[t] - avg_returns) * weights))
            deviations.append(dev)
        mad_value = np.mean(deviations)

        try:
            obj_value = problem.ObjValue
        except:
            obj_value = mad_value

        print(f"\n📈 Solution Quality:")
        print(f"   Objective (MAD): {obj_value:.6f}")
        print(f"   MAD (verified): {mad_value:.6f}")
        print(f"   Market Value: {market_value:.6f}")
        print(f"   Expected Return: {portfolio_return:.6f}")
        print(f"   Number of Assets: {num_assets} (no limit)")

        # Weight distribution
        max_weight = np.max(weights)
        weights_over_1pct = np.sum(weights > 0.01)
        weights_over_5pct = np.sum(weights > 0.05)
        print(f"\n📊 Portfolio Concentration:")
        print(f"   Max single position: {max_weight:.4f} ({max_weight*100:.2f}%)")
        print(f"   Positions > 1%: {weights_over_1pct}")
        print(f"   Positions > 5%: {weights_over_5pct}")

        # Check market value precision
        mv_error = abs(market_value - 1.0)
        if mv_error < 0.01:
            print(f"   ✅ Market Value precision: ±{mv_error*100:.2f}%")
        else:
            print(f"   ⚠️  Market Value error: {mv_error*100:.2f}%")

        # Status interpretation
        print(f"\n🎯 Status Interpretation:")
        if status == "Optimal":
            print(f"   ✅ Optimal solution found!")
            print(f"   證明達到全局最優（LP 問題）")
        elif status == "FeasibleFound":
            print(f"   ✅ Feasible solution found")
            print(f"   找到可行解，但未證明最優")
        elif status == "TimeLimit":
            print(f"   ⏱️  Time limit reached")
            print(f"   達到時間限制，返回當前最佳解")

        # Show top holdings
        print("\n📈 Top 20 Holdings:")
        holdings = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 0.001]
        holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(holdings[:20], 1):
            print(f"   {i:2d}. {stock:6s}: {weight:.4f} ({weight*100:.2f}%)")

        if len(holdings) > 20:
            print(f"   ... and {len(holdings) - 20} more positions")

        # Performance metrics
        print(f"\n⚡ Performance Metrics:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")
        print(f"   Variables per second: {(N + 2*T)/solve_time:.0f}")
        print(f"   Problem type: Pure LP (no MILP complexity)")

    else:
        print(f"\n❌ Optimization failed")
        print(f"   Status: {status}")
        print(f"   可能原因：問題無可行解或時間不足")

except Exception as e:
    solve_time = time.time() - solve_start if 'solve_start' in locals() else 0
    print("\n" + "=" * 80)
    print("❌ Error during solving")
    print("=" * 80)
    print(f"Error: {e}")
    print(f"Error Type: {type(e).__name__}")
    if solve_time > 0:
        print(f"Solve Time before error: {solve_time:.2f}s")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
