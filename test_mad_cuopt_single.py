#!/usr/bin/env python3
"""
測試 MAD cuOpt - 單 period (Period 0)
Window: 60d
Time limit: 3 minutes
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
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
K_MAX = 50
L_MIN = 0.01
U_MAX = 0.15
REQUIRED_RETURN = 0.0001
STEP = 20
TIME_LIMIT = 180  # 3 minutes
NUM_THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print(f"MAD Portfolio Optimization (cuOpt) - Single Period Test")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Period: {PERIOD_IDX}, Window: {WINDOW_SIZE}d, Time Limit: {TIME_LIMIT}s\n")

# Load data
print(f"📥 Loading data from {DATA_FILE}...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape} ({df.shape[0]} days × {df.shape[1]} stocks)\n")

stock_names = df.columns.tolist()
N = len(stock_names)

# Extract window
start_idx = PERIOD_IDX * STEP
end_idx = start_idx + WINDOW_SIZE
predict_idx = end_idx

returns_window = df.iloc[start_idx:end_idx]
actual_return = df.iloc[predict_idx].values if predict_idx < len(df) else None

print(f"📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Number of stocks: {N}")
print(f"   Training periods: {len(returns_window)}")
print(f"   Max assets (K): {K_MAX}")
print(f"   Buy-in range: [{L_MIN}, {U_MAX}]")
print(f"   Threads: {NUM_THREADS}\n")

# Calculate mean returns
mu = returns_window.mean().values
T = len(returns_window)
returns_matrix = returns_window.values

print("🚀 Building cuOpt model...")
model_start = time.time()

# Create problem
problem = Problem("mad_test")

# Decision Variables
print("   Creating variables...")
w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f'w_{i}') for i in range(N)]
z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}') for i in range(N)]
d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

# Objective: Minimize MAD
print("   Setting objective...")
problem.setObjective(sum(d[t] for t in range(T)) / T, sense=MINIMIZE)

# Constraints
print("   Adding constraints...")
# Budget constraint
problem.addConstraint(sum(w[i] for i in range(N)) == 1, name='budget')

# Minimum return
problem.addConstraint(sum(mu[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='min_return')

# Cardinality
problem.addConstraint(sum(z[i] for i in range(N)) <= K_MAX, name='cardinality')

# Buy-in thresholds
for i in range(N):
    problem.addConstraint(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
    problem.addConstraint(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

# MAD constraints
print("   Adding MAD deviation constraints...")
for t in range(T):
    portfolio_dev = sum((returns_matrix[t, i] - mu[i]) * w[i] for i in range(N))
    problem.addConstraint(d[t] >= portfolio_dev, name=f'dev_pos_{t}')
    problem.addConstraint(d[t] + portfolio_dev >= 0, name=f'dev_neg_{t}')

model_build_time = time.time() - model_start

print(f"✅ Model built in {model_build_time:.2f}s")
print(f"   Variables: {N + N + T} ({N} integers)")
print(f"   Constraints: ~{3 + 2*N + 2*T}\n")

# Solver settings
print("🔍 Solving with cuOpt...")
settings = SolverSettings()
settings.set_parameter("time_limit", TIME_LIMIT)
settings.set_parameter("num_cpu_threads", NUM_THREADS)

solve_start = time.time()
problem.solve(settings)
solve_time = time.time() - solve_start

print("\n" + "=" * 80)
print("📊 Results")
print("=" * 80)

status = problem.Status.name
print(f"Status: {status}")
print(f"Solve Time: {solve_time:.2f}s")

if status in ["Optimal", "TimeLimit", "FeasibleFound"]:
    try:
        # Extract solution
        weights = np.array([w[i].getValue() for i in range(N)])
        selections = np.array([z[i].getValue() for i in range(N)])
        num_assets = int(np.sum(selections > 0.5))

        market_value = np.sum(weights)
        portfolio_return = np.sum(mu * weights)

        # Try to get objective value
        try:
            mad_value = problem.ObjValue
        except:
            # Calculate manually if not available
            deviations = []
            for t in range(T):
                dev = np.abs(np.sum((returns_matrix[t] - mu) * weights))
                deviations.append(dev)
            mad_value = np.mean(deviations)

        print(f"Objective (MAD): {mad_value:.6f}")
        print(f"Market Value: {market_value:.6f}")
        print(f"Expected Return: {portfolio_return:.6f}")
        print(f"Number of Assets: {num_assets}")

        if status == "Optimal":
            print(f"✅ Optimal solution found!")
        elif status == "FeasibleFound":
            print(f"⚠️ Feasible solution found (not proven optimal)")
        else:
            print(f"⚠️ Time limit reached, feasible solution found")

        # Show top holdings
        print("\n📈 Top 10 Holdings:")
        holdings = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 0.001]
        holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(holdings[:10], 1):
            print(f"   {i}. {stock}: {weight:.4f} ({weight*100:.2f}%)")

    except Exception as e:
        print(f"❌ Error extracting solution: {e}")
        import traceback
        traceback.print_exc()
else:
    print(f"❌ Optimization failed with status: {status}")

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
