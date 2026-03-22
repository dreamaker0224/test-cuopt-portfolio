#!/usr/bin/env python3
"""
MAD Gurobi 測試 - Time Limit 60 秒 - 無選股限制，U_MAX=0.4
測試配置：
- 移除 K_MAX (cardinality constraint)
- U_MAX = 0.4 (從 0.15 提高到 0.4)
- 保留 L_MIN = 0.01 和 binary variables (仍為 MILP)
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
import os
from datetime import datetime

# Set Gurobi license file path (use system default)
# os.environ['GRB_LICENSE_FILE'] = os.path.expanduser('~/gurobi.lic')

# Parameters
WINDOW_SIZE = 60
PERIOD_IDX = 0
# K_MAX = 50  # ← 移除選股限制
L_MIN = 0.01
U_MAX = 0.4  # ← 提高到 0.4
REQUIRED_RETURN = 0.00001
STEP = 20
TIME_LIMIT = 60  # ← 1 分鐘
NUM_THREADS = 10

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

print("=" * 80)
print("MAD Gurobi Test - 無 K_MAX，U_MAX = 0.4 (MILP)")
print("=" * 80)
print(f"測試時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Window: {WINDOW_SIZE}d, Period: {PERIOD_IDX}")
print(f"⏱️  Time Limit: {TIME_LIMIT}s (1 分鐘)")
print(f"🔧 配置變更：")
print(f"   - 移除 K_MAX（無選股數量限制）")
print(f"   - U_MAX = {U_MAX}（從 0.15 提高到 0.4）")
print(f"   - 保留 L_MIN = {L_MIN} 和 binary variables")
print(f"   - 問題類型：MILP（有 buy-in threshold 的 binary 變數）")
print(f"使用等式約束版本（d⁺ - d⁻ = deviation）\n")

# Load data
print(f"📥 Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape[0]} 天 × {df.shape[1]} 股票")

stock_names = df.columns.tolist()
N = len(stock_names)

# Extract window
start_idx = PERIOD_IDX * STEP
end_idx = start_idx + WINDOW_SIZE
returns_window = df.iloc[start_idx:end_idx]

print(f"\n📊 Problem Configuration:")
print(f"   Training window: {returns_window.index[0]} to {returns_window.index[-1]}")
print(f"   Stocks: {N}")
print(f"   Training periods (T): {len(returns_window)}")
print(f"   Buy-in range: [{L_MIN}, {U_MAX}]")
print(f"   No cardinality limit (can select all stocks)")

# Calculate statistics
avg_returns = returns_window.mean(axis=0).values
T = len(returns_window)
returns_matrix = returns_window.values

# Center returns
centered_returns = returns_matrix - avg_returns

print(f"\n🚀 Building MAD model (MILP with buy-in threshold)...")
model_start = time.time()

try:
    model = gp.Model("mad_gurobi_60s_umax04")
    model.setParam('OutputFlag', 1)
    model.setParam('TimeLimit', TIME_LIMIT)
    model.setParam('Threads', NUM_THREADS)
    model.setParam('MIPGap', 1e-4)

    # Decision Variables
    print("   Creating variables...")
    w = model.addVars(N, lb=0, ub=U_MAX, vtype=GRB.CONTINUOUS, name='w')
    z = model.addVars(N, vtype=GRB.BINARY, name='z')  # Binary for buy-in
    d_plus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d_plus')
    d_minus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d_minus')

    model.update()

    print(f"   Variables: {3*N + 2*T} ({N} binary)")

    # Objective
    print("   Setting objective...")
    model.setObjective(
        gp.quicksum(d_plus[t] + d_minus[t] for t in range(T)) / T,
        GRB.MINIMIZE
    )

    # Constraints
    print("   Adding constraints...")

    # MAD deviation constraints (equality version)
    print(f"      Adding MAD constraints (T={T})...")
    for t in range(T):
        if t % 20 == 0:
            print(f"      Progress: {t}/{T}")

        portfolio_deviation = gp.quicksum(
            centered_returns[t, i] * w[i]
            for i in range(N)
        )
        model.addConstr(
            d_plus[t] - d_minus[t] == portfolio_deviation,
            name=f'dev_{t}'
        )

    # Budget constraint
    model.addConstr(
        gp.quicksum(w[i] for i in range(N)) == 1,
        name='budget'
    )

    # Minimum return
    model.addConstr(
        gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name='min_return'
    )

    # Note: 移除 Cardinality constraint (Σ z_i <= K_MAX)

    # Buy-in thresholds (仍然需要 binary 變數)
    for i in range(N):
        model.addConstr(w[i] >= L_MIN * z[i], name=f'lower_{i}')
        model.addConstr(w[i] <= U_MAX * z[i], name=f'upper_{i}')

    model_build_time = time.time() - model_start
    print(f"\n✅ Model built in {model_build_time:.2f}s")
    print(f"   Variables: {3*N + 2*T} ({N} binary)")
    print(f"   Constraints: ~{T + 3*N + 1} (removed cardinality)")

    # Solve
    print(f"\n🔍 Solving with Gurobi (Time Limit: {TIME_LIMIT}s)...")
    solve_start = time.time()
    model.optimize()
    solve_time = time.time() - solve_start

    print("\n" + "=" * 80)
    print("📊 Results")
    print("=" * 80)

    status = model.status
    print(f"Status Code: {status}")
    print(f"Solve Time: {solve_time:.2f}s")
    print(f"Time Limit: {TIME_LIMIT}s")

    if solve_time < TIME_LIMIT:
        print(f"✅ 在時間限制內完成（剩餘 {TIME_LIMIT - solve_time:.2f}s）")
    else:
        print(f"⏱️  達到時間限制")

    # Check status
    if status == GRB.OPTIMAL or (status == GRB.TIME_LIMIT and model.SolCount > 0):
        # Extract solution
        weights = np.array([w[i].X for i in range(N)])
        selections = np.array([z[i].X for i in range(N)])
        num_assets = int(np.sum(selections > 0.5))

        market_value = np.sum(weights)
        portfolio_return = np.sum(avg_returns * weights)

        # Calculate MAD manually
        deviations = []
        for t in range(T):
            dev = np.abs(np.sum((returns_matrix[t] - avg_returns) * weights))
            deviations.append(dev)
        mad_value = np.mean(deviations)

        obj_value = model.objVal

        print(f"\n📈 Solution Quality:")
        print(f"   Objective (MAD): {obj_value:.6f}")
        print(f"   MAD (verified): {mad_value:.6f}")
        print(f"   Market Value: {market_value:.6f}")
        print(f"   Expected Return: {portfolio_return:.6f}")
        print(f"   Number of Assets: {num_assets} (no limit)")

        # Weight distribution
        max_weight = np.max(weights)
        weights_over_1pct = np.sum(weights > 0.01)
        weights_over_10pct = np.sum(weights > 0.10)
        weights_over_20pct = np.sum(weights > 0.20)
        print(f"\n📊 Portfolio Concentration:")
        print(f"   Max single position: {max_weight:.4f} ({max_weight*100:.2f}%)")
        print(f"   Positions > 1%: {weights_over_1pct}")
        print(f"   Positions > 10%: {weights_over_10pct}")
        print(f"   Positions > 20%: {weights_over_20pct}")
        print(f"   U_MAX constraint: {U_MAX*100:.0f}%")

        # Check market value precision
        mv_error = abs(market_value - 1.0)
        if mv_error < 0.01:
            print(f"   ✅ Market Value precision: ±{mv_error*100:.2f}%")
        else:
            print(f"   ⚠️  Market Value error: {mv_error*100:.2f}%")

        # MIP Gap
        if status == GRB.OPTIMAL:
            gap = 0.0
            status_str = "Optimal"
        else:
            gap = model.MIPGap if hasattr(model, 'MIPGap') else 100.0
            status_str = "TimeLimit"

        print(f"\n🎯 Status Interpretation:")
        if status == GRB.OPTIMAL:
            print(f"   ✅ Optimal solution found!")
            print(f"   證明達到全局最優")
            print(f"   MIP Gap: {gap:.6f}")
        else:
            print(f"   ⏱️  Time limit reached")
            print(f"   找到可行解，但未證明最優")
            print(f"   MIP Gap: {gap*100:.2f}%")

        # Show top holdings
        print("\n📈 Top 20 Holdings:")
        holdings = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 0.001]
        holdings.sort(key=lambda x: x[1], reverse=True)
        for i, (stock, weight) in enumerate(holdings[:20], 1):
            print(f"   {i:2d}. {stock:6s}: {weight:.4f} ({weight*100:.2f}%)")

        if len(holdings) > 20:
            print(f"   ... and {len(holdings) - 20} more positions")

        # Performance metrics
        print(f"\n⚡ Performance Metrics:")
        print(f"   Model build time: {model_build_time:.2f}s")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Total time: {model_build_time + solve_time:.2f}s")
        if solve_time > 0:
            print(f"   Variables per second: {(3*N + 2*T)/solve_time:.0f}")

        # Gurobi-specific stats
        if hasattr(model, 'NodeCount'):
            print(f"\n🔢 Gurobi Statistics:")
            print(f"   Nodes explored: {int(model.NodeCount)}")
            print(f"   Simplex iterations: {int(model.IterCount)}")
            print(f"   Solution count: {model.SolCount}")

    else:
        print(f"\n❌ Optimization failed")
        print(f"   Status: {status}")
        if status == GRB.INFEASIBLE:
            print(f"   問題無可行解")
        elif status == GRB.TIME_LIMIT:
            print(f"   達到時間限制但未找到可行解")
        else:
            print(f"   其他錯誤")

except Exception as e:
    solve_time = time.time() - solve_start if 'solve_start' in locals() else 0
    print("\n" + "=" * 80)
    print("❌ Error during solving")
    print("=" * 80)
    print(f"Error: {e}")
    print(f"Error Type: {type(e).__name__}")
    if solve_time > 0:
        print(f"Solve Time before error: {solve_time:.2f}s")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
