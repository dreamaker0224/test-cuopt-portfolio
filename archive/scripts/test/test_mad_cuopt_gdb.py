#!/usr/bin/env python3
"""
MAD Model cuOpt Test with Enhanced Debugging
用於 gdb tracing 的版本
"""

import faulthandler
import signal
import sys
import os

# Enable faulthandler to catch segfault
faulthandler.enable()
faulthandler.register(signal.SIGUSR1)

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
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
print("MAD Model cuOpt Test with GDB Tracing")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Period: {PERIOD_IDX}, Window: {WINDOW_SIZE}d, Time Limit: {TIME_LIMIT}s")
print(f"Faulthandler: ENABLED\n")

# Load data
print(f"📥 Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape}\n")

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
print(f"   Model: MAD (Mean Absolute Deviation)\n")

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
print(f"   Min |coef|: {coef_min:.2e}")
print(f"   Max |coef|: {coef_max:.2e}")
print(f"   Range: {coef_range:.2e}")
print(f"   ⚠️  Large range may cause numerical issues\n")

print("🚀 Building MAD model...")
model_start = time.time()

try:
    problem = Problem("mad_cuopt_gdb")

    # Decision Variables
    print("   Creating variables...")
    sys.stdout.flush()

    # Portfolio weights (long only)
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_{i}') for i in range(N)]

    # Position indicators
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}') for i in range(N)]

    # Deviation variables (for MAD calculation)
    d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_plus_{t}') for t in range(T)]
    d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_minus_{t}') for t in range(T)]

    # Transaction variables
    w_buy = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_buy_{i}') for i in range(N)]
    w_sell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_sell_{i}') for i in range(N)]

    print(f"   Variables created: {4*N + 2*T}")
    sys.stdout.flush()

    # Objective: Minimize MAD
    print("   Setting objective...")
    sys.stdout.flush()

    mad = (1/T) * sum(d_plus[t] + d_minus[t] for t in range(T))
    problem.setObjective(mad, sense=MINIMIZE)

    print("   Objective set")
    sys.stdout.flush()

    # Constraints
    print("   Adding constraints...")
    sys.stdout.flush()

    # MAD deviation constraints
    print("      Adding MAD deviation constraints (this may trigger segfault)...")
    sys.stdout.flush()

    for t in range(T):
        if t % 10 == 0:
            print(f"      Progress: {t}/{T}")
            sys.stdout.flush()

        # Calculate deviation: d_plus - d_minus = (portfolio_return - avg_return)
        portfolio_dev = sum(centered_returns[t, i] * w[i] for i in range(N))
        problem.addConstraint(d_plus[t] - d_minus[t] == portfolio_dev, name=f'dev_{t}')

    print(f"   ✅ MAD constraints added: {T}")
    sys.stdout.flush()

    # Budget constraint
    tc = TS1 * sum(w_buy[i] for i in range(N)) + TS2 * sum(w_sell[i] for i in range(N))
    problem.addConstraint(sum(w[i] for i in range(N)) + tc == 1, name='budget')

    # Minimum return
    problem.addConstraint(sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='min_return')

    # Position linkage (period 0: no previous weights)
    for i in range(N):
        problem.addConstraint(w[i] == w_buy[i] - w_sell[i], name=f'link_{i}')

    # Buy-in thresholds
    for i in range(N):
        problem.addConstraint(w[i] >= LOW * z[i], name=f'lower_{i}')
        problem.addConstraint(w[i] <= UP * z[i], name=f'upper_{i}')

    model_build_time = time.time() - model_start
    print(f"✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {4*N + 2*T} ({N} integers)")
    print(f"   Constraints: ~{T + 3*N + 2}\n")
    sys.stdout.flush()

    # Solver settings
    print("🔍 Solving with cuOpt...")
    print("⚠️  準備進入 solver - segfault 可能在此發生")
    sys.stdout.flush()

    settings = SolverSettings()
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    solve_start = time.time()
    print(f"\n{'='*80}")
    print("開始求解 - 如果發生 segfault，faulthandler 會顯示 traceback")
    print(f"{'='*80}\n")
    sys.stdout.flush()

    problem.solve(settings)

    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results (如果看到這行，表示沒有 segfault)")
    print("=" * 80)

    status = problem.Status.name
    print(f"Status: {status}")
    print(f"Solve Time: {solve_time:.2f}s")

except Exception as e:
    print("\n" + "=" * 80)
    print("❌ Exception Caught")
    print("=" * 80)
    print(f"Error: {e}")
    print(f"Type: {type(e).__name__}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
