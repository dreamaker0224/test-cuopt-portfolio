#!/usr/bin/env python3
"""
簡化 CVaR Gurobi 測試 - Russell 3000 數據集
直接使用 Gurobi API
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
from datetime import datetime

print("=" * 80)
print("CVaR Gurobi 測試 - Russell 3000 (60d 窗口)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"⏱️  Time Limit: 1800s (30 分鐘)")
print()

# 參數設定
WINDOW_SIZE = 60
TIME_LIMIT = 1800  # 30 分鐘
NUM_THREADS = 10
ALPHA = 0.95  # CVaR 信心水準
LAMBDA = 1.0  # Risk aversion
W_MIN = 0.0
W_MAX = 0.4

# 載入數據
print("📥 Loading Russell 3000 data...")
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

# 提取窗口數據
returns_window = df.iloc[:WINDOW_SIZE]
stock_names = returns_window.columns.tolist()
N = len(stock_names)
T = len(returns_window)

print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks (N): {N}")
print(f"   Scenarios (T): {T}")
print(f"   Confidence level (α): {ALPHA}")
print(f"   Weight bounds: [{W_MIN}, {W_MAX}]")

# 計算統計
avg_returns = returns_window.mean(axis=0).values
returns_matrix = returns_window.values

print(f"\n🚀 Building CVaR model (LP)...")
model_start = time.time()

try:
    model = gp.Model("cvar_gurobi_russell3000_60d")
    model.setParam('OutputFlag', 1)
    model.setParam('TimeLimit', TIME_LIMIT)
    model.setParam('Threads', NUM_THREADS)

    # Decision Variables
    print("   Creating variables...")
    w = model.addVars(N, lb=W_MIN, ub=W_MAX, vtype=GRB.CONTINUOUS, name='w')
    VaR = model.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='VaR')
    u = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='u')

    model.update()

    print(f"   Variables: {N + 1 + T} ({N} weights + 1 VaR + {T} scenarios)")

    # Objective: minimize VaR + (1/(1-α)*T) * sum(u)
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

    # CVaR constraints: u[t] >= -sum(r[t,i] * w[i]) - VaR for each scenario t
    print(f"      Adding CVaR constraints (T={T})...")
    for t in range(T):
        portfolio_loss = -gp.quicksum(returns_matrix[t, i] * w[i] for i in range(N))
        model.addConstr(
            u[t] >= portfolio_loss - VaR,
            name=f'cvar_{t}'
        )

    model_build_time = time.time() - model_start
    print(f"\n✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {N + 1 + T}")
    print(f"   Constraints: {T + 1}")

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
    print(f"Solve Time: {solve_time:.2f}s")

    if status == GRB.OPTIMAL or status == GRB.TIME_LIMIT:
        # Extract weights
        weights = np.array([w[i].X for i in range(N)])
        var_value = VaR.X
        u_values = np.array([u[t].X for t in range(T)])

        # Calculate portfolio return
        portfolio_return = np.sum(avg_returns * weights)

        # Calculate CVaR (empirical)
        portfolio_losses = -returns_matrix @ weights  # Negative returns = losses
        var_empirical = np.quantile(portfolio_losses, ALPHA)
        cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= var_empirical])

        # Calculate statistics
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
        top_indices = np.argsort(weights)[-5:][::-1]
        print(f"\n📌 Top 5 Holdings:")
        for idx in top_indices:
            if weights[idx] > 1e-6:
                print(f"   {stock_names[idx]}: {weights[idx]:.4f} ({weights[idx]*100:.2f}%)")

        # Status
        if status == GRB.OPTIMAL:
            print(f"\n🎯 Status: ✅ Optimal")
        else:
            print(f"\n🎯 Status: ⏱️  Time limit reached")

        print(f"\n⚡ Performance:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")

        # Gurobi statistics
        if hasattr(model, 'IterCount'):
            print(f"\n🔢 Gurobi Statistics:")
            print(f"   Simplex iterations: {int(model.IterCount)}")
            if hasattr(model, 'BarIterCount'):
                print(f"   Barrier iterations: {int(model.BarIterCount)}")

    else:
        print(f"\n❌ Optimization failed with status: {status}")

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
