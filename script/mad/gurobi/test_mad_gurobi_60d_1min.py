#!/usr/bin/env python3
"""
MAD Gurobi 60d - 1分鐘單期測試
測試新論文公式的性能
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
from datetime import datetime

# Parameters
L_MIN = 0.01
U_MAX = 0.4
REQUIRED_RETURN = 0.0001
TIME_LIMIT = 60  # 1 minute
THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("="*80)
print("  MAD Gurobi 60d - 1分鐘單期測試 (新論文公式)")
print("="*80)
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# Load data
print("載入數據...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"數據: {df.shape[0]} 期 × {df.shape[1]} 股票")

# Extract 60-day window (period 0)
returns_window = df.iloc[0:60]
avg_returns = returns_window.mean(axis=0).values
returns_array = returns_window.values
T, N = returns_array.shape

print(f"\n窗口: {T} 期 × {N} 股票")
print(f"時間限制: {TIME_LIMIT} 秒")
print()

# Build model
print("建立模型...")
model_start = time.time()

model = gp.Model("MAD_60d_test")
model.setParam('OutputFlag', 1)
model.setParam('TimeLimit', TIME_LIMIT)
model.setParam('Threads', THREADS)
model.setParam('MIPGap', 1e-4)

# Variables
w = model.addVars(N, lb=0, ub=U_MAX, vtype=GRB.CONTINUOUS, name='w')
z = model.addVars(N, vtype=GRB.BINARY, name='z')
d = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d')

# Objective
model.setObjective(
    gp.quicksum(d[t] for t in range(T)) / T,
    GRB.MINIMIZE
)

# Constraints
model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name='budget')
model.addConstr(
    gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
    name='min_return'
)

for i in range(N):
    model.addConstr(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
    model.addConstr(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

for t in range(T):
    portfolio_deviation = gp.quicksum(
        (returns_array[t, i] - avg_returns[i]) * w[i] for i in range(N)
    )
    model.addConstr(d[t] + portfolio_deviation >= 0, name=f'dev_lower_{t}')
    model.addConstr(d[t] - portfolio_deviation >= 0, name=f'dev_upper_{t}')

build_time = time.time() - model_start
print(f"建模時間: {build_time:.2f}s")
print(f"變數: {model.NumVars} (其中 {model.NumIntVars} 整數)")
print(f"約束: {model.NumConstrs}")
print()

# Solve
print("開始求解...")
solve_start = time.time()
model.optimize()
solve_time = time.time() - solve_start

print()
print("="*80)
print("結果")
print("="*80)

if model.status == GRB.OPTIMAL:
    print(f"✓ 狀態: Optimal")
    print(f"  求解時間: {solve_time:.2f}s")
    print(f"  MAD: {model.objVal:.8f}")

    w_vals = np.array([w[i].X for i in range(N)])
    num_assets = int(np.sum(w_vals > 1e-6))
    print(f"  資產數: {num_assets}")
    print(f"  MIP Gap: {model.MIPGap*100:.4f}%")
    print(f"  節點數: {model.NodeCount}")

elif model.status == GRB.TIME_LIMIT:
    if model.SolCount > 0:
        print(f"⚠️ 狀態: TimeLimit (有可行解)")
        print(f"  求解時間: {solve_time:.2f}s")
        print(f"  MAD: {model.objVal:.8f}")

        w_vals = np.array([w[i].X for i in range(N)])
        num_assets = int(np.sum(w_vals > 1e-6))
        print(f"  資產數: {num_assets}")
        print(f"  MIP Gap: {model.MIPGap*100:.4f}%")
        print(f"  節點數: {model.NodeCount}")
    else:
        print(f"✗ 狀態: TimeLimit (無可行解)")
        print(f"  求解時間: {solve_time:.2f}s")
else:
    print(f"✗ 狀態: {model.status}")
    print(f"  求解時間: {solve_time:.2f}s")

print()
print(f"完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
