#!/usr/bin/env python3
"""
MAD Model cuOpt Test - 使用 Skills 最佳實踐 + 不等式約束
基於 skills/cuopt-lp-milp-api-python/ 的建議重新實現
Window: 60d, Period: 0
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE, LinearExpression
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
TS1 = TS2 = 0.0025
LOW = 0.01
UP = 1.0
REQUIRED_RETURN = 0.00001
STEP = 20
TIME_LIMIT = 180
NUM_THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print("MAD Model cuOpt Test - Skills Best Practices + INEQUALITY Constraints")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Period: {PERIOD_IDX}, Window: {WINDOW_SIZE}d, Time Limit: {TIME_LIMIT}s")
print(f"⚠️  使用不等式約束 + LinearExpression（Skills 最佳實踐）\n")

# Load data
print(f"📥 Loading cleaned dataset...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

# Verify no outliers
outliers = (df.abs() > 1.0).sum().sum()
print(f"   異常值檢查（|值| > 1）: {outliers} 個")
if outliers > 0:
    print(f"   ⚠️  警告: 數據集仍有異常值！")
else:
    print(f"   ✅ 數據集已清理乾淨\n")

stock_names = df.columns.tolist()
N = len(stock_names)

# Extract window
start_idx = PERIOD_IDX * STEP
end_idx = start_idx + WINDOW_SIZE
returns_window = df.iloc[start_idx:end_idx]

print(f"📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks: {N}")
print(f"   Training periods (T): {len(returns_window)}")
print(f"   Model: MAD - INEQUALITY + LinearExpression (Skills)\n")

# Calculate statistics
avg_returns = returns_window.mean(axis=0).values
T = len(returns_window)
returns_matrix = returns_window.values

# Center returns (r - mean)
centered_returns = returns_matrix - avg_returns

# Check coefficient range
coef_min = np.min(np.abs(centered_returns[centered_returns != 0]))
coef_max = np.max(np.abs(centered_returns))
coef_range = coef_max / coef_min if coef_min > 0 else float('inf')

print(f"📈 Coefficient Statistics:")
print(f"   Min |coef|: {coef_min:.6e}")
print(f"   Max |coef|: {coef_max:.6e}")
print(f"   Range: {coef_range:.2e}")

if coef_range > 1e6:
    print(f"   ⚠️  Large coefficient range may cause numerical issues")
else:
    print(f"   ✅ Coefficient range is reasonable\n")

print("🚀 Building MAD model (INEQUALITY + LinearExpression)...")
model_start = time.time()

try:
    problem = Problem("mad_cuopt_inequality_skill")

    # Decision Variables
    print("   Creating variables...")

    # Portfolio weights (long only)
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_{i}') for i in range(N)]

    # Position indicators
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}') for i in range(N)]

    # Deviation variables (SINGLE variable for absolute value via TWO INEQUALITIES)
    d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

    # Transaction variables
    w_buy = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_buy_{i}') for i in range(N)]
    w_sell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_sell_{i}') for i in range(N)]

    print(f"   Variables created: {3*N + T} ({N} integers)")

    # Objective: Minimize MAD (using LinearExpression for large sum)
    print("   Setting objective...")
    # Build objective with LinearExpression to avoid recursion
    obj_vars = d.copy()
    obj_coeffs = [1.0/T] * T
    objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
    problem.setObjective(objective, sense=MINIMIZE)

    # Constraints
    print("   Adding constraints...")

    # MAD deviation constraints (INEQUALITY version with LinearExpression)
    print("      Adding MAD deviation constraints (TWO inequalities per period)...")
    print("      Using LinearExpression to avoid recursion depth issues...")

    for t in range(T):
        if t % 10 == 0:
            print(f"      Progress: {t}/{T}")

        # Build portfolio_dev using LinearExpression
        # portfolio_dev = sum(centered_returns[t, i] * w[i] for i in range(N))
        vars_list = [w[i] for i in range(N)]
        coeffs_list = [centered_returns[t, i] for i in range(N)]
        portfolio_dev = LinearExpression(vars_list, coeffs_list, constant=0.0)

        # d[t] >= portfolio_dev
        # Rewrite as: d[t] - portfolio_dev >= 0
        constraint1_vars = [d[t]] + vars_list
        constraint1_coeffs = [1.0] + [-c for c in coeffs_list]
        expr1 = LinearExpression(constraint1_vars, constraint1_coeffs, constant=0.0)
        problem.addConstraint(expr1 >= 0, name=f'dev_pos_{t}')

        # d[t] >= -portfolio_dev
        # Rewrite as: d[t] + portfolio_dev >= 0
        constraint2_vars = [d[t]] + vars_list
        constraint2_coeffs = [1.0] + coeffs_list
        expr2 = LinearExpression(constraint2_vars, constraint2_coeffs, constant=0.0)
        problem.addConstraint(expr2 >= 0, name=f'dev_neg_{t}')

    print(f"   ✅ MAD constraints added: {2*T} inequalities")

    # Budget constraint (using LinearExpression)
    budget_vars = w + w_buy + w_sell
    budget_coeffs = [1.0]*N + [TS1]*N + [TS2]*N
    budget_expr = LinearExpression(budget_vars, budget_coeffs, constant=0.0)
    problem.addConstraint(budget_expr == 1, name='budget')

    # Minimum return (using LinearExpression)
    return_vars = [w[i] for i in range(N)]
    return_coeffs = [avg_returns[i] for i in range(N)]
    return_expr = LinearExpression(return_vars, return_coeffs, constant=0.0)
    problem.addConstraint(return_expr >= REQUIRED_RETURN, name='min_return')

    # Position linkage (period 0: no previous weights)
    for i in range(N):
        link_vars = [w[i], w_buy[i], w_sell[i]]
        link_coeffs = [1.0, -1.0, 1.0]
        link_expr = LinearExpression(link_vars, link_coeffs, constant=0.0)
        problem.addConstraint(link_expr == 0, name=f'link_{i}')

    # Buy-in thresholds
    for i in range(N):
        # w[i] >= LOW * z[i]
        lower_vars = [w[i], z[i]]
        lower_coeffs = [1.0, -LOW]
        lower_expr = LinearExpression(lower_vars, lower_coeffs, constant=0.0)
        problem.addConstraint(lower_expr >= 0, name=f'lower_{i}')

        # w[i] <= UP * z[i]
        upper_vars = [w[i], z[i]]
        upper_coeffs = [1.0, -UP]
        upper_expr = LinearExpression(upper_vars, upper_coeffs, constant=0.0)
        problem.addConstraint(upper_expr <= 0, name=f'upper_{i}')

    model_build_time = time.time() - model_start

    print(f"\n✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {3*N + T} ({N} integers)")
    print(f"   Constraints: ~{2*T + 3*N + 2}")
    print(f"   All constraints built with LinearExpression (避免遞迴深度錯誤)\n")

    # Solver settings (following Skills best practices)
    print("🔍 Solving with cuOpt (Skills settings)...")
    print("⚠️  進入 Dual Simplex - 測試不等式約束是否仍會 segfault\n")

    settings = SolverSettings()
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)
    settings.set_parameter("log_to_console", 1)  # Skills: enable logging

    solve_start = time.time()
    problem.solve(settings)
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results - Skills Implementation")
    print("=" * 80)

    # Status checking (Skills: use PascalCase)
    status = problem.Status.name
    print(f"Status: {status}")
    print(f"Solve Time: {solve_time:.2f}s")

    # Skills: check status with correct PascalCase values
    if status in ["Optimal", "FeasibleFound", "TimeLimit"]:
        # Extract solution
        weights = np.array([w[i].getValue() for i in range(N)])
        selections = np.array([z[i].getValue() for i in range(N)])
        num_assets = int(np.sum(selections > 0.5))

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

        print(f"Objective (MAD): {obj_value:.6f}")
        print(f"MAD (verified): {mad_value:.6f}")
        print(f"Market Value: {market_value:.6f}")
        print(f"Expected Return: {portfolio_return:.6f}")
        print(f"Number of Assets: {num_assets}")

        # Check market value precision
        mv_error = abs(market_value - 1.0)
        if mv_error < 0.01:
            print(f"✅ Market Value precision: ±{mv_error*100:.2f}%")
        else:
            print(f"⚠️  Market Value error: {mv_error*100:.2f}%")

        if status == "Optimal":
            print(f"✅ Optimal solution found!")
        elif status == "FeasibleFound":
            print(f"⚠️  Feasible solution found (not proven optimal)")
        else:
            print(f"⚠️  Time limit reached")

        # Show top holdings
        print("\n📈 Top 10 Holdings:")
        holdings = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 0.001]
        holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(holdings[:10], 1):
            print(f"   {i:2d}. {stock:6s}: {weight:.4f} ({weight*100:.2f}%)")

    else:
        print(f"❌ Optimization failed with status: {status}")

    print("\n🎯 Skills Implementation 測試結果:")
    print("   - 使用 LinearExpression 建構所有約束")
    print("   - 使用正確的 PascalCase 狀態檢查")
    print("   - 使用 Skills 建議的 solver settings")
    print("   - 仍使用不等式約束（兩個不等式模擬絕對值）")

    if solve_time < TIME_LIMIT and status in ["Optimal", "FeasibleFound"]:
        print("\n✅ 結論: Skills 最佳實踐成功避免了 segfault！")
        print("   LinearExpression 可能解決了數值穩定性問題")
    elif solve_time >= TIME_LIMIT:
        print("\n⚠️  結論: 達到時間限制，但沒有 segfault")
    else:
        print("\n❌ 結論: 仍然失敗，但非 segfault")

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
