#!/usr/bin/env python3
"""
測試 MAD Gurobi - 單 period (Period 0)
Window: 60d
Time limit: 3 minutes
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
import os
from datetime import datetime

os.environ['GRB_LICENSE_FILE'] = os.path.expanduser('~/lab/lingo-to-cuopt-parser/gurobi.lic')

# Parameters
WINDOW_SIZE = 60
PERIOD_IDX = 0
K_MAX = 50
L_MIN = 0.01
U_MAX = 0.15
REQUIRED_RETURN = 0.0001
STEP = 20
TIME_LIMIT = 180  # 3 minutes
TOLERANCE = 1e-4
THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print(f"MAD Portfolio Optimization (Gurobi) - Single Period Test")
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
print(f"   Threads: {THREADS}\n")

# Calculate mean returns
mu = returns_window.mean().values
T = len(returns_window)
returns_matrix = returns_window.values

print("🚀 Building Gurobi model...")
model_start = time.time()

# Create model
model = gp.Model("mad_test")
model.setParam('OutputFlag', 1)
model.setParam('TimeLimit', TIME_LIMIT)
model.setParam('OptimalityTol', TOLERANCE)
model.setParam('FeasibilityTol', TOLERANCE)
model.setParam('Threads', THREADS)
model.setParam('Method', -1)

# Decision Variables
w = model.addVars(N, lb=0, ub=U_MAX, vtype=GRB.CONTINUOUS, name='w')
z = model.addVars(N, vtype=GRB.BINARY, name='z')
d = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d')
model.update()

# Objective: Minimize MAD
model.setObjective(gp.quicksum(d[t] for t in range(T)) / T, GRB.MINIMIZE)

# Constraints
# Budget constraint
model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name='budget')

# Minimum return
model.addConstr(gp.quicksum(mu[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='min_return')

# Cardinality
model.addConstr(gp.quicksum(z[i] for i in range(N)) <= K_MAX, name='cardinality')

# Buy-in thresholds
for i in range(N):
    model.addConstr(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
    model.addConstr(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

# MAD constraints
print("   Adding MAD deviation constraints...")
for t in range(T):
    portfolio_dev = gp.quicksum((returns_matrix[t, i] - mu[i]) * w[i] for i in range(N))
    model.addConstr(d[t] >= portfolio_dev, name=f'dev_pos_{t}')
    model.addConstr(d[t] >= -portfolio_dev, name=f'dev_neg_{t}')

model.update()
model_build_time = time.time() - model_start

print(f"✅ Model built in {model_build_time:.2f}s")
print(f"   Variables: {model.NumVars} ({model.NumIntVars} integers)")
print(f"   Constraints: {model.NumConstrs}")
print(f"   Non-zeros: {model.NumNZs}\n")

# Solve
print("🔍 Solving with Gurobi...")
solve_start = time.time()
model.optimize()
solve_time = time.time() - solve_start

print("\n" + "=" * 80)
print("📊 Results")
print("=" * 80)
print(f"Status: {model.Status} ({model.Status})")
print(f"Solve Time: {solve_time:.2f}s")

if model.Status in [GRB.OPTIMAL, GRB.TIME_LIMIT]:
    if model.SolCount > 0:
        print(f"Objective (MAD): {model.ObjVal:.6f}")

        # Extract solution
        weights = np.array([w[i].X for i in range(N)])
        selections = np.array([z[i].X for i in range(N)])
        num_assets = int(np.sum(selections > 0.5))

        market_value = np.sum(weights)
        portfolio_return = np.sum(mu * weights)

        print(f"Market Value: {market_value:.6f}")
        print(f"Expected Return: {portfolio_return:.6f}")
        print(f"Number of Assets: {num_assets}")

        if model.Status == GRB.OPTIMAL:
            print(f"MIP Gap: {model.MIPGap * 100:.4f}%")
            print(f"✅ Optimal solution found!")
        else:
            print(f"MIP Gap: {model.MIPGap * 100:.4f}%")
            print(f"⚠️ Time limit reached, feasible solution found")

        # Show top holdings
        print("\n📈 Top 10 Holdings:")
        holdings = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 0.001]
        holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(holdings[:10], 1):
            print(f"   {i}. {stock}: {weight:.4f} ({weight*100:.2f}%)")
    else:
        print("❌ No solution found within time limit")
else:
    print(f"❌ Optimization failed with status: {model.Status}")

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
