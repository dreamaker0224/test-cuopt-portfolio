#!/usr/bin/env python3
"""
Simple cuOpt Tracer - 本地運行，輸出保存到文件
之後手動解析 log 轉 Excel
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import sys

# 配置
MAX_STOCKS = 50
MAX_PERIODS = 10
NUM_THREADS = 4
WINDOW_SIZE = 7

# 參數
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001

print("=" * 80)
print("  cuOpt Simple Tracer - 本地執行")
print("=" * 80)
print(f"Stocks: {MAX_STOCKS}, Periods: {MAX_PERIODS}, Threads: {NUM_THREADS}")
print()
print("⚠️  cuOpt 輸出會直接顯示在控制台")
print("   請將輸出重定向到文件：")
print("   python3 omega_cuopt_simple.py 2>&1 | tee cuopt_output.log")
print()
print("=" * 80)
print()

# 載入數據
df = pd.read_csv('datasets/sp500_2y_hourly_returns.csv', index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
N = len(df.columns)
num_periods = min(len(df) - WINDOW_SIZE, MAX_PERIODS)

print(f"Data loaded: {df.shape}")
print(f"Will run {num_periods} periods\n")

prev_weights = None
results_summary = []

for period_idx in range(num_periods):
    print(f"\n{'='*80}")
    print(f"PERIOD {period_idx + 1}/{num_periods} START")
    print(f"{'='*80}\n")

    start_idx = period_idx
    end_idx = start_idx + WINDOW_SIZE
    returns_window = df.iloc[start_idx:end_idx]
    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T = len(returns_window)

    # 建立問題
    problem = Problem(f"omega_period_{period_idx}")

    buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"buy_{i}") for i in range(N)]
    short_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"short_{i}") for i in range(N)]
    w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_plus_{i}") for i in range(N)]
    w_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_minus_{i}") for i in range(N)]
    w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_buying_{i}") for i in range(N)]
    w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_selling_{i}") for i in range(N)]
    w_shortsell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_shortsell_{i}") for i in range(N)]
    w_repurchase = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_repurchase_{i}") for i in range(N)]
    ita = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"ita_{t}") for t in range(T)]
    psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

    transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                           TS3 * w_shortsell[i] + TS4 * w_repurchase[i] for i in range(N))
    objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    problem.addConstraint(
        sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1
    )
    problem.addConstraint(
        sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN
    )

    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i])
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i])
        problem.addConstraint(w_minus[i] >= LOW * short_pos[i])
        problem.addConstraint(w_minus[i] <= UP * short_pos[i])
        problem.addConstraint(buy_pos[i] + short_pos[i] <= 1)

    if prev_weights is not None:
        for i in range(N):
            problem.addConstraint(
                w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i]
            )
            problem.addConstraint(
                w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i]
            )

    for t in range(T):
        port_return_t = sum(returns_array[t, i] * (w_plus[i] - w_minus[i]) for i in range(N))
        problem.addConstraint(ita[t] + port_return_t >= TAU)

    avg_port_return = sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / WINDOW_SIZE * sum(ita[t] for t in range(T)) >= psi
    )

    # 求解
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    start_time = time.time()
    try:
        problem.solve(settings)
        solve_time = time.time() - start_time
        status = problem.Status.name

        if status == 'Optimal':
            w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
            w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])
            prev_weights = {'w_plus': w_plus_vals, 'w_minus': w_minus_vals}
            objective_val = problem.ObjValue

            print(f"\n✅ PERIOD {period_idx + 1} SUCCESS: {solve_time:.3f}s, Obj: {objective_val:.6f}")
        else:
            print(f"\n⚠️  PERIOD {period_idx + 1} STATUS: {status}, Time: {solve_time:.3f}s")

        results_summary.append({
            'period': period_idx + 1,
            'status': status,
            'time': solve_time
        })

    except Exception as e:
        solve_time = time.time() - start_time
        print(f"\n❌ PERIOD {period_idx + 1} FAILED: {e}, Time: {solve_time:.3f}s")
        results_summary.append({
            'period': period_idx + 1,
            'status': 'error',
            'time': solve_time,
            'error': str(e)
        })

    print(f"\n{'='*80}")
    print(f"PERIOD {period_idx + 1}/{num_periods} END")
    print(f"{'='*80}")

# 總結
print("\n\n" + "=" * 80)
print("  ALL PERIODS COMPLETED")
print("=" * 80)
print("\nSummary:")
for r in results_summary:
    print(f"  Period {r['period']}: {r['status']} ({r['time']:.3f}s)")
print()
