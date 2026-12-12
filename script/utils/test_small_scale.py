#!/usr/bin/env python3
"""
Small-scale test for cuOpt - Limited stocks and periods
Tests if cuOpt can complete a full optimization successfully
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import os

print("=" * 80)
print("cuOpt Small-Scale Test - Limited Dataset")
print("=" * 80)

# Limited parameters for testing
WINDOW_NAME = "1d_test"
PERIOD = 7
MAX_STOCKS = 100  # Reduce from 473 to 100
MAX_PERIODS = 50  # Only test 50 periods

# Model parameters (same as full version)
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001

# File paths
DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
OUTPUT_FILE = f'results/cuopt/testing/omega_cuopt_{WINDOW_NAME}.xlsx'

print(f"\nTest Configuration:")
print(f"  Stocks: {MAX_STOCKS}")
print(f"  Periods: {MAX_PERIODS}")
print(f"  Window: {PERIOD}")
print(f"  Output: {OUTPUT_FILE}\n")

# Load and reduce data
print(f"Loading data from {DATA_FILE}...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
print(f"Using {df.shape[1]} stocks, {df.shape[0]} total periods")

stock_names = df.columns.tolist()
N = len(stock_names)
M = len(df)

num_periods = min(MAX_PERIODS, M - PERIOD)
print(f"Will optimize {num_periods} periods\n")

# Helper function
def calculate_avg_returns(returns_window):
    return returns_window.mean(axis=0).values

# Simplified optimization (no period linkage for speed)
def solve_omega_simple(period_idx, returns_window):
    start_time = time.time()
    avg_returns = calculate_avg_returns(returns_window)
    T = len(returns_window)

    model_start = time.time()
    problem = Problem(f"test_{period_idx}")

    # Variables
    buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"buy_{i}") for i in range(N)]
    w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_{i}") for i in range(N)]
    ita = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"ita_{t}") for t in range(T)]
    psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

    model_build_time = time.time() - model_start

    # Objective
    objective = psi - sum(w_plus[i] * TS1 for i in range(N))
    problem.setObjective(objective, sense=MAXIMIZE)

    # Constraints
    problem.addConstraint(sum(w_plus) == 1, name="budget")
    problem.addConstraint(sum(avg_returns[i] * w_plus[i] for i in range(N)) >= REQUIRED_RETURN, name="min_return")

    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_lower_{i}")
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_upper_{i}")

    returns_array = returns_window.values
    for t in range(T):
        port_return_t = sum(returns_array[t, i] * w_plus[i] for i in range(N))
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_{t}")

    avg_port_return = sum(avg_returns[i] * w_plus[i] for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / PERIOD * sum(ita) >= psi,
        name="omega"
    )

    # Solve
    solve_start = time.time()
    settings = SolverSettings()
    settings.set_parameter("time_limit", 60)

    try:
        problem.solve(settings)
        solve_time = time.time() - solve_start

        if problem.Status.name == "Optimal":
            w_vals = np.array([w_plus[i].getValue() for i in range(N)])
            return {
                'status': 'optimal',
                'objective': problem.ObjValue,
                'weights': w_vals,
                'solve_time': solve_time,
                'total_time': time.time() - start_time,
                'num_positions': np.sum(w_vals > 1e-6)
            }
        else:
            return {'status': 'failed', 'solve_time': solve_time}
    except Exception as e:
        return {'status': 'error', 'error': str(e), 'solve_time': time.time() - solve_start}

# Run test
print("Running optimization test...")
print("-" * 80)

results = []
overall_start = time.time()

for period_idx in range(num_periods):
    returns_window = df.iloc[period_idx:period_idx+PERIOD]

    if (period_idx + 1) % 10 == 0 or period_idx == 0 or period_idx == num_periods - 1:
        print(f"Period {period_idx + 1:3d}/{num_periods}: ", end="", flush=True)
        result = solve_omega_simple(period_idx, returns_window)

        if result['status'] == 'optimal':
            print(f"✓ Optimal, Obj={result['objective']:.6f}, Positions={result['num_positions']}, Time={result['solve_time']:.2f}s")
        else:
            print(f"✗ {result['status']}")

        results.append(result)
    else:
        result = solve_omega_simple(period_idx, returns_window)
        results.append(result)

total_time = time.time() - overall_start

print("-" * 80)
print(f"\nTest Summary:")
success = sum(1 for r in results if r['status'] == 'optimal')
print(f"  Success: {success}/{num_periods} ({100*success/num_periods:.1f}%)")
print(f"  Total time: {total_time:.2f}s ({total_time/60:.2f} min)")
print(f"  Avg time/period: {total_time/num_periods:.2f}s")

if success > 0:
    avg_solve = np.mean([r['solve_time'] for r in results if r['status'] == 'optimal'])
    print(f"  Avg solve time: {avg_solve:.2f}s")
    print(f"\n✓ cuOpt is working! Estimated time for full 1d (5066 periods): {avg_solve * 5066 / 60:.1f} minutes")
else:
    print(f"\n✗ All optimizations failed")

print("=" * 80)
