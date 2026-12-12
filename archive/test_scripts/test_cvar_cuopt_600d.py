#!/usr/bin/env python3
import os
os.environ['CUDA_VISIBLE_DEVICES'] = '0'
import pandas as pd
import numpy as np
import time
from datetime import datetime
from cuopt.linear_programming.problem import Problem, CONTINUOUS, MINIMIZE, LinearExpression
from cuopt.linear_programming.solver_settings import SolverSettings

WINDOW_SIZE = 600
TIME_LIMIT = 1800
NUM_THREADS = 10
ALPHA = 0.95
W_MIN = 0.0
W_MAX = 0.4
MIN_RETURN = 0.0001

print("="*80)
print(f"CVaR cuOpt 測試 - Russell 3000 ({WINDOW_SIZE}d 窗口)")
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
problem = Problem(f"cvar_{WINDOW_SIZE}d")

w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX, name=f'w_{i}') for i in range(N)]
VaR = problem.addVariable(vtype=CONTINUOUS, name='VaR')
u = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'u_{t}') for t in range(T)]

obj_vars = [VaR] + u
obj_coeffs = [1.0] + [1.0 / ((1 - ALPHA) * T)] * T
objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
problem.setObjective(objective, sense=MINIMIZE)

budget_expr = LinearExpression(w, [1.0] * N, constant=0.0)
problem.addConstraint(budget_expr == 1, name='budget')

return_expr = LinearExpression(w, avg_returns.tolist(), constant=0.0)
problem.addConstraint(return_expr >= MIN_RETURN, name='min_return')

for t in range(T):
    vars_list = [u[t], VaR] + w
    coeffs_list = [1.0, 1.0] + [returns_matrix[t, i] for i in range(N)]
    expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
    problem.addConstraint(expr >= 0, name=f'cvar_{t}')

model_build_time = time.time() - model_start

settings = SolverSettings()
settings.set_parameter("time_limit", TIME_LIMIT)
settings.set_parameter("num_cpu_threads", NUM_THREADS)
settings.set_parameter("log_to_console", 1)

solve_start = time.time()
problem.solve(settings)
solve_time = time.time() - solve_start

status = problem.Status.name
print(f"\nStatus: {status}, Solve Time: {solve_time:.2f}s")

if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
    weights = np.array([w[i].getValue() for i in range(N)])
    var_value = VaR.getValue()
    
    portfolio_return = np.sum(avg_returns * weights)
    portfolio_losses = -returns_matrix @ weights
    cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= np.quantile(portfolio_losses, ALPHA)])
    
    try:
        obj_value = problem.ObjValue
    except:
        obj_value = var_value + np.mean([u[t].getValue() for t in range(T)]) / (1 - ALPHA)
    
    print(f"Objective: {obj_value:.6f}")
    print(f"CVaR: {cvar_empirical:.6f}")
    print(f"Return: {portfolio_return:.6f} ({portfolio_return*100:.4f}%)")
    print(f"Assets: {np.sum(weights > 1e-6)}")
    print(f"Build: {model_build_time:.2f}s, Solve: {solve_time:.2f}s")
