#!/usr/bin/env python3
"""
測試 Omega Ratio (Long-Short) + MIP Heuristics Only
Single Period Test - Period 0, 60d window, 3 minutes
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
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
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001
STEP = 20
TIME_LIMIT = 180
NUM_THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print("Omega Ratio (Long-Short) + MIP Heuristics Only - Single Period Test")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Period: {PERIOD_IDX}, Window: {WINDOW_SIZE}d, Time Limit: {TIME_LIMIT}s")
print(f"模式: mip_heuristics_only=True (GPU-only, 跳過 Branch & Bound)\n")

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
print(f"   Model: Long-Short with transaction costs\n")

# Calculate statistics
avg_returns = returns_window.mean(axis=0).values
T = len(returns_window)
returns_matrix = returns_window.values

print("🚀 Building Omega model (Long-Short)...")
model_start = time.time()

problem = Problem("omega_longshort_heuristic")

# Decision Variables
print("   Creating variables...")
# Portfolio weights (long and short)
w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_plus_{i}') for i in range(N)]
w_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_minus_{i}') for i in range(N)]

# Position indicators
long_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'long_pos_{i}') for i in range(N)]
short_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'short_pos_{i}') for i in range(N)]

# Transaction variables
w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_buying_{i}') for i in range(N)]
w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_selling_{i}') for i in range(N)]
w_shortsell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_shortsell_{i}') for i in range(N)]
w_repurchase = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_repurchase_{i}') for i in range(N)]

# Omega ratio variables
ita_upper = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'ita_upper_{t}') for t in range(T)]
ita_lower = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'ita_lower_{t}') for t in range(T)]
PSI = problem.addVariable(vtype=CONTINUOUS, lb=0.0001, name='PSI')

# Objective: Maximize Omega ratio
# Note: Can't divide by Variable in cuOpt, so we normalize lower moment = 1.0
print("   Setting objective...")
omega_upper = sum(ita_upper[t] for t in range(T)) / T
omega_lower = sum(ita_lower[t] for t in range(T)) / T

# Fix lower partial moment to 1.0 (normalization)
# Then maximizing omega_upper is equivalent to maximizing omega_upper/omega_lower
problem.setObjective(omega_upper, sense=MAXIMIZE)

# Constraints
print("   Adding constraints...")
# Normalize: lower partial moment = 1.0
problem.addConstraint(omega_lower == 1.0, name='normalize_lower')
# PSI is just for tracking
problem.addConstraint(PSI == 1.0, name='psi_value')

# Omega ratio constraints
for t in range(T):
    portfolio_return = sum(returns_matrix[t, i] * (w_plus[i] - w_minus[i]) for i in range(N))
    problem.addConstraint(ita_upper[t] >= portfolio_return - TAU, name=f'ita_upper_{t}')
    problem.addConstraint(ita_lower[t] >= TAU - portfolio_return, name=f'ita_lower_{t}')

# Budget constraint (capital = 1.0)
tc_buying = TS1 * sum(w_buying[i] for i in range(N))
tc_selling = TS2 * sum(w_selling[i] for i in range(N))
tc_shortsell = TS3 * sum(w_shortsell[i] for i in range(N))
tc_repurchase = TS4 * sum(w_repurchase[i] for i in range(N))

problem.addConstraint(
    sum(w_plus[i] for i in range(N)) + tc_buying + tc_selling +
    tc_shortsell + tc_repurchase - MARGIN * sum(w_minus[i] for i in range(N)) == 1,
    name='capital'
)

# Minimum return
problem.addConstraint(
    sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
    name='min_return'
)

# Position linkage (no prev_weights for period 0)
for i in range(N):
    problem.addConstraint(w_plus[i] == w_buying[i] - w_selling[i], name=f'link_plus_{i}')
    problem.addConstraint(w_minus[i] == w_shortsell[i] - w_repurchase[i], name=f'link_minus_{i}')

# Buy-in thresholds
for i in range(N):
    problem.addConstraint(w_plus[i] >= LOW * long_pos[i], name=f'long_lower_{i}')
    problem.addConstraint(w_plus[i] <= UP * long_pos[i], name=f'long_upper_{i}')
    problem.addConstraint(w_minus[i] >= LOW * short_pos[i], name=f'short_lower_{i}')
    problem.addConstraint(w_minus[i] <= UP * short_pos[i], name=f'short_upper_{i}')

model_build_time = time.time() - model_start

print(f"✅ Model built in {model_build_time:.2f}s")
print(f"   Variables: ~{8*N + 2*T + 1}")
print(f"   Constraints: ~{3 + 2*T + 6*N}\n")

# Solver settings
print("🔍 Solving with cuOpt (MIP Heuristics Only)...")
settings = SolverSettings()
settings.set_parameter("time_limit", TIME_LIMIT)
settings.set_parameter("num_cpu_threads", NUM_THREADS)
settings.set_parameter("mip_heuristics_only", True)  # GPU-only mode

solve_start = time.time()
try:
    problem.solve(settings)
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results")
    print("=" * 80)

    status = problem.Status.name
    print(f"Status: {status}")
    print(f"Solve Time: {solve_time:.2f}s")

    if status in ["Optimal", "FeasibleFound", "TimeLimit"]:
        # Extract solution
        w_p = np.array([w_plus[i].getValue() for i in range(N)])
        w_m = np.array([w_minus[i].getValue() for i in range(N)])

        num_long = int(np.sum(w_p > 0.001))
        num_short = int(np.sum(w_m > 0.001))

        long_sum = np.sum(w_p)
        short_sum = np.sum(w_m)
        market_value = long_sum - MARGIN * short_sum

        try:
            omega_value = problem.ObjValue
        except:
            omega_value = None

        print(f"Objective (Omega): {omega_value if omega_value else 'N/A'}")
        print(f"Market Value: {market_value:.6f}")
        print(f"Long Sum: {long_sum:.6f}")
        print(f"Short Sum: {short_sum:.6f}")
        print(f"Number of Long: {num_long}")
        print(f"Number of Short: {num_short}")

        if status == "Optimal":
            print(f"✅ Optimal solution found!")
        elif status == "FeasibleFound":
            print(f"⚠️ Feasible solution found (not proven optimal)")
        else:
            print(f"⚠️ Time limit reached")

        # Show top holdings
        print("\n📈 Top Long Positions:")
        long_holdings = [(stock_names[i], w_p[i]) for i in range(N) if w_p[i] > 0.001]
        long_holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(long_holdings[:5], 1):
            print(f"   {i}. {stock}: {weight:.4f} ({weight*100:.2f}%)")

        if num_short > 0:
            print("\n📉 Top Short Positions:")
            short_holdings = [(stock_names[i], w_m[i]) for i in range(N) if w_m[i] > 0.001]
            short_holdings.sort(key=lambda x: x[1], reverse=True)
            for i, (stock, weight) in enumerate(short_holdings[:5], 1):
                print(f"   {i}. {stock}: {weight:.4f} ({weight*100:.2f}%)")
    else:
        print(f"❌ Optimization failed with status: {status}")

except Exception as e:
    solve_time = time.time() - solve_start
    print("\n" + "=" * 80)
    print("❌ Error during solving")
    print("=" * 80)
    print(f"Error: {e}")
    print(f"Solve Time: {solve_time:.2f}s")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
