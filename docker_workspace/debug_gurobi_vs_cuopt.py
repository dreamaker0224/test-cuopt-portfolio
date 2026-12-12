#!/usr/bin/env python3
"""
Debug script to test why Gurobi is failing in comparison
"""
import pulp as pl
import pandas as pd
import numpy as np

# Load data
df = pd.read_csv('datasets/sp500_2y_hourly_returns.csv', index_col=0, parse_dates=True)
df = df.iloc[:, :50]  # 50 stocks

# Get one window
window = df.iloc[0:7]
avg_returns = window.mean(axis=0).values
returns_array = window.values
T, N = returns_array.shape

print(f"Data shape: {T} periods, {N} stocks")
print()

# Build model
model = pl.LpProblem("MAD_test", pl.LpMinimize)

w = pl.LpVariable.dicts('w', range(N), lowBound=0, upBound=0.15, cat='Continuous')
z = pl.LpVariable.dicts('z', range(N), cat='Binary')
d = pl.LpVariable.dicts('d', range(T), lowBound=0, cat='Continuous')

# Objective
model += pl.lpSum([d[t] for t in range(T)]) / T

# Constraints
model += pl.lpSum([w[i] for i in range(N)]) == 1
model += pl.lpSum([avg_returns[i] * w[i] for i in range(N)]) >= 0.0001
model += pl.lpSum([z[i] for i in range(N)]) <= 20

for i in range(N):
    model += w[i] >= 0.01 * z[i]
    model += w[i] <= 0.15 * z[i]

for t in range(T):
    portfolio_deviation = pl.lpSum([
        (returns_array[t, i] - avg_returns[i]) * w[i]
        for i in range(N)
    ])
    model += d[t] >= portfolio_deviation
    model += d[t] >= -portfolio_deviation

print("Model built successfully")
print()

# Try to solve with Gurobi
print("="*80)
print("Testing Gurobi...")
print("="*80)

try:
    solver = pl.GUROBI(msg=1)  # Enable output
    print(f"Solver created: {solver}")
    print()

    status = model.solve(solver)

    print()
    print(f"Status: {status}")
    print(f"Status name: {pl.LpStatus[status]}")

    if status == pl.LpStatusOptimal:
        print("✅ Optimal solution found")
        print(f"Objective: {pl.value(model.objective)}")
    else:
        print(f"❌ Not optimal: {pl.LpStatus[status]}")

except Exception as e:
    print(f"❌ Exception: {e}")
    import traceback
    traceback.print_exc()

print()
print("="*80)
print("Testing cuOpt with Integer variables...")
print("="*80)

# Rebuild model with Integer variables
model2 = pl.LpProblem("MAD_test2", pl.LpMinimize)

w2 = pl.LpVariable.dicts('w2', range(N), lowBound=0, upBound=0.15, cat='Continuous')
z2 = pl.LpVariable.dicts('z2', range(N), lowBound=0, upBound=1, cat='Integer')
d2 = pl.LpVariable.dicts('d2', range(T), lowBound=0, cat='Continuous')

model2 += pl.lpSum([d2[t] for t in range(T)]) / T
model2 += pl.lpSum([w2[i] for i in range(N)]) == 1
model2 += pl.lpSum([avg_returns[i] * w2[i] for i in range(N)]) >= 0.0001
model2 += pl.lpSum([z2[i] for i in range(N)]) <= 20

for i in range(N):
    model2 += w2[i] >= 0.01 * z2[i]
    model2 += w2[i] <= 0.15 * z2[i]

for t in range(T):
    portfolio_deviation = pl.lpSum([
        (returns_array[t, i] - avg_returns[i]) * w2[i]
        for i in range(N)
    ])
    model2 += d2[t] >= portfolio_deviation
    model2 += d2[t] >= -portfolio_deviation

try:
    solver2 = pl.CUOPT(msg=1)
    print(f"Solver created: {solver2}")
    print()

    status2 = model2.solve(solver2)

    print()
    print(f"Status: {status2}")
    print(f"Status name: {pl.LpStatus[status2]}")

    if status2 == pl.LpStatusOptimal:
        print("✅ Optimal solution found")
        print(f"Objective: {pl.value(model2.objective)}")
    else:
        print(f"❌ Not optimal: {pl.LpStatus[status2]}")

except Exception as e:
    print(f"❌ Exception: {e}")
    import traceback
    traceback.print_exc()
