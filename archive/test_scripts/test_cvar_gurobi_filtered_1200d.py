#!/usr/bin/env python3
"""
CVaR Gurobi 測試 - Russell 3000 數據集（1200d 窗口，過濾零回報股票）
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
from datetime import datetime

print("=" * 80)
print("CVaR Gurobi 測試 - Russell 3000 (1200d 窗口，過濾零回報股票)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"⏱️  Time Limit: 1800s (30 分鐘)")
print()

# 參數設定
WINDOW_SIZE = 1200
TIME_LIMIT = 1800
NUM_THREADS = 10
ALPHA = 0.95
W_MIN = 0.0
W_MAX = 0.4
MIN_RETURN = 0.0001  # 最低預期回報要求

# 載入數據
print("📥 Loading Russell 3000 data...")
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

# 提取窗口數據
if len(df) < WINDOW_SIZE:
    print(f"⚠️  警告: 數據只有 {len(df)} 天，小於窗口大小 {WINDOW_SIZE}")
    WINDOW_SIZE = len(df)
    print(f"   調整窗口大小為: {WINDOW_SIZE}")

returns_window_full = df.iloc[:WINDOW_SIZE]

# 過濾零回報股票
print(f"\n🔍 Filtering stocks...")
non_zero_mask = (returns_window_full != 0).any(axis=0)
returns_window = returns_window_full.loc[:, non_zero_mask]

print(f"   原始股票數: {returns_window_full.shape[1]}")
print(f"   過濾後股票數: {returns_window.shape[1]}")
print(f"   移除零回報股票: {returns_window_full.shape[1] - returns_window.shape[1]}")

stock_names = returns_window.columns.tolist()
N = len(stock_names)
T = len(returns_window)

print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks (N): {N}")
print(f"   Scenarios (T): {T}")
print(f"   Confidence level (α): {ALPHA}")
print(f"   Weight bounds: [{W_MIN}, {W_MAX}]")
print(f"   Minimum return: {MIN_RETURN}")
print(f"\n📐 Problem Size:")
print(f"   Variables: {N + 1 + T} ({N} weights + 1 VaR + {T} scenarios)")
print(f"   Constraints: {T + 2} ({T} CVaR + 1 budget + 1 min return)")

# 計算統計
avg_returns = returns_window.mean(axis=0).values
returns_matrix = returns_window.values

print(f"\n🚀 Building CVaR model (LP)...")
model_start = time.time()

try:
    model = gp.Model("cvar_gurobi_russell3000_1200d_filtered")
    model.setParam('OutputFlag', 1)
    model.setParam('TimeLimit', TIME_LIMIT)
    model.setParam('Threads', NUM_THREADS)

    # Decision Variables
    print("   Creating variables...")
    w = model.addVars(N, lb=W_MIN, ub=W_MAX, vtype=GRB.CONTINUOUS, name='w')
    VaR = model.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='VaR')
    u = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='u')

    model.update()

    # Objective: minimize CVaR
    print("   Setting objective...")
    model.setObjective(
        VaR + (1.0 / ((1 - ALPHA) * T)) * gp.quicksum(u[t] for t in range(T)),
        GRB.MINIMIZE
    )

    # Constraints
    print("   Adding constraints...")

    # Budget constraint: sum(w) = 1
    model.addConstr(
        gp.quicksum(w[i] for i in range(N)) == 1,
        name='budget'
    )

    # Minimum return constraint
    model.addConstr(
        gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= MIN_RETURN,
        name='min_return'
    )

    # CVaR constraints: u[t] >= -sum(r[t,i] * w[i]) - VaR
    print(f"      Adding CVaR constraints (T={T})...")
    for t in range(T):
        portfolio_loss = -gp.quicksum(returns_matrix[t, i] * w[i] for i in range(N))
        model.addConstr(
            u[t] >= portfolio_loss - VaR,
            name=f'cvar_{t}'
        )

        if (t + 1) % 200 == 0:
            print(f"         Progress: {t+1}/{T} constraints added")

    model_build_time = time.time() - model_start
    print(f"\n✅ Model built in {model_build_time:.2f}s")

    # Solve
    print(f"\n🔍 Solving with Gurobi...")
    solve_start = time.time()
    model.optimize()
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results")
    print("=" * 80)

    status = model.status
    print(f"Status Code: {status}")

    status_name = "Unknown"
    if status == GRB.OPTIMAL:
        status_name = "Optimal"
    elif status == GRB.TIME_LIMIT:
        status_name = "TimeLimit"
    elif status == GRB.INFEASIBLE:
        status_name = "Infeasible"
    elif status == GRB.UNBOUNDED:
        status_name = "Unbounded"

    print(f"Status: {status_name}")
    print(f"Solve Time: {solve_time:.2f}s")

    if status == GRB.OPTIMAL or (status == GRB.TIME_LIMIT and model.SolCount > 0):
        # Extract weights
        weights = np.array([w[i].X for i in range(N)])
        var_value = VaR.X
        u_values = np.array([u[t].X for t in range(T)])

        # Calculate portfolio metrics
        portfolio_return = np.sum(avg_returns * weights)
        portfolio_losses = -returns_matrix @ weights
        var_empirical = np.quantile(portfolio_losses, ALPHA)
        cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= var_empirical])

        num_assets = np.sum(weights > 1e-6)
        max_weight = np.max(weights)
        total_weight = np.sum(weights)

        obj_value = model.objVal

        print(f"\n📈 Solution Quality:")
        print(f"   Objective: {obj_value:.6f}")
        print(f"   VaR (α={ALPHA}): {var_value:.6f}")
        print(f"   CVaR (empirical): {cvar_empirical:.6f}")
        print(f"   Expected Return: {portfolio_return:.6f} ({portfolio_return*100:.4f}%)")
        print(f"   Total Weight: {total_weight:.6f}")
        print(f"   Number of Assets: {num_assets}")

        print(f"\n📊 Portfolio Concentration:")
        print(f"   Max position: {max_weight:.4f} ({max_weight*100:.2f}%)")
        print(f"   Positions > 1%: {np.sum(weights > 0.01)}")
        print(f"   Positions > 5%: {np.sum(weights > 0.05)}")
        print(f"   Positions > 10%: {np.sum(weights > 0.10)}")

        # Top holdings
        top_indices = np.argsort(weights)[-10:][::-1]
        print(f"\n📌 Top 10 Holdings:")
        for idx in top_indices:
            if weights[idx] > 1e-6:
                print(f"   {stock_names[idx]}: {weights[idx]:.4f} ({weights[idx]*100:.2f}%)")

        # Optimality status
        if status == GRB.OPTIMAL:
            print(f"\n🎯 Status: ✅ Optimal")
            if hasattr(model, 'MIPGap'):
                print(f"   MIP Gap: {model.MIPGap*100:.4f}%")
        else:
            print(f"\n🎯 Status: ⏱️  Time limit reached")

        print(f"\n⚡ Performance:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")
        print(f"   Time/constraint: {solve_time/T*1000:.3f} ms")

        # Gurobi statistics
        if hasattr(model, 'IterCount'):
            print(f"\n🔢 Gurobi Statistics:")
            print(f"   Simplex iterations: {int(model.IterCount)}")
            if hasattr(model, 'BarIterCount'):
                print(f"   Barrier iterations: {int(model.BarIterCount)}")

    else:
        print(f"\n❌ Optimization failed with status: {status_name} ({status})")

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
