#!/usr/bin/env python3
import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
from datetime import datetime

WINDOW_SIZE = 120
TIME_LIMIT = 1800
NUM_THREADS = 10
ALPHA = 0.95
W_MIN = 0.0
W_MAX = 0.4
MIN_RETURN = 0.0001

print("="*80)
print(f"CVaR Gurobi 測試 - Russell 3000 ({WINDOW_SIZE}d 窗口)")
print("="*80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

df = pd.read_csv('datasets/russell3000/us_stocks_30y_daily_returns.csv', index_col=0, parse_dates=True)
returns_window_full = df.iloc[:WINDOW_SIZE]
non_zero_mask = (returns_window_full != 0).any(axis=0)
returns_window = returns_window_full.loc[:, non_zero_mask]

stock_names = returns_window.columns.tolist()
N = len(stock_names)
T = len(returns_window)

print(f"Stocks (N): {N}, Scenarios (T): {T}")
print(f"Variables: {N + 1 + T}, Constraints: {T + 2}")

avg_returns = returns_window.mean(axis=0).values
returns_matrix = returns_window.values

model_start = time.time()
model = gp.Model(f"cvar_{WINDOW_SIZE}d")
model.setParam('OutputFlag', 1)
model.setParam('TimeLimit', TIME_LIMIT)
model.setParam('Threads', NUM_THREADS)

w = model.addVars(N, lb=W_MIN, ub=W_MAX, vtype=GRB.CONTINUOUS, name='w')
VaR = model.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='VaR')
u = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='u')
model.update()

model.setObjective(VaR + (1.0 / ((1 - ALPHA) * T)) * gp.quicksum(u[t] for t in range(T)), GRB.MINIMIZE)
model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name='budget')
model.addConstr(gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= MIN_RETURN, name='min_return')

for t in range(T):
    portfolio_loss = -gp.quicksum(returns_matrix[t, i] * w[i] for i in range(N))
    model.addConstr(u[t] >= portfolio_loss - VaR, name=f'cvar_{t}')

model_build_time = time.time() - model_start

solve_start = time.time()
model.optimize()
solve_time = time.time() - solve_start

status = model.status
print(f"\nStatus: {status}, Solve Time: {solve_time:.2f}s")

if status == GRB.OPTIMAL or (status == GRB.TIME_LIMIT and model.SolCount > 0):
    weights = np.array([w[i].X for i in range(N)])
    var_value = VaR.X
    
    portfolio_return = np.sum(avg_returns * weights)
    portfolio_losses = -returns_matrix @ weights
    cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= np.quantile(portfolio_losses, ALPHA)])
    
    obj_value = model.objVal
    
    print(f"Objective: {obj_value:.6f}")
    print(f"CVaR: {cvar_empirical:.6f}")
    print(f"Return: {portfolio_return:.6f} ({portfolio_return*100:.4f}%)")
    print(f"Assets: {np.sum(weights > 1e-6)}")
    print(f"Build: {model_build_time:.2f}s, Solve: {solve_time:.2f}s")
    if hasattr(model, 'IterCount'):
        print(f"Iterations: {int(model.IterCount)}")
