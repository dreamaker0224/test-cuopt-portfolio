#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization using Gurobi
版本：30年日資料專用
支援窗口：60d, 120d, 240d, 600d, 1200d
每 20 天 rebalancing 一次

Model:
    Minimize: MAD = (1/T) * Σ_t (d⁺_t + d⁻_t)

    Subject to:
    - d⁺_t - d⁻_t = Σ_i (r_it - μ_i) * w_i,  ∀t  [EQUALITY constraint - LP standard form]
    - Σ_i μ_i * w_i >= R_min (minimum return)
    - Σ_i w_i = 1 (budget)
    - L * z_i <= w_i <= U * z_i,  ∀i (buy-in thresholds)
    - z_i ∈ {0,1}, w_i >= 0, d⁺_t >= 0, d⁻_t >= 0

Configuration: No cardinality constraint (K_MAX removed), U_MAX = 0.4
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
import os
import sys
from datetime import datetime

# Set Gurobi license file path
os.environ['GRB_LICENSE_FILE'] = os.path.expanduser('~/lab/lingo-to-cuopt-parser/gurobi.lic')

# ============================================================================
# Parse Command Line Arguments
# ============================================================================
if len(sys.argv) < 2:
    print("Usage: python mad_gurobi_daily.py <window_name> [window_size]")
    print("Examples:")
    print("  python mad_gurobi_daily.py 60d 60")
    print("  python mad_gurobi_daily.py 120d 120")
    print("  python mad_gurobi_daily.py 240d 240")
    print("  python mad_gurobi_daily.py 600d 600")
    print("  python mad_gurobi_daily.py 1200d 1200")
    sys.exit(1)

WINDOW_NAME = sys.argv[1]
PERIOD = int(sys.argv[2]) if len(sys.argv) > 2 else 60

# ============================================================================
# Parameters
# ============================================================================
# MAD model parameters
# K_MAX = 50            # Maximum number of assets in portfolio (cardinality) - REMOVED
L_MIN = 0.01           # Minimum position size (buy-in threshold)
U_MAX = 0.4            # Maximum position size (increased from 0.15)
REQUIRED_RETURN = 0.0001  # Minimum required return

# Rebalancing
STEP = 20  # Rebalance every 20 days

# File paths (使用絕對路徑)
DATA_FILE = os.path.expanduser('~/lab/lingo-to-cuopt-parser/datasets/russell3000/us_stocks_30y_daily_returns_clean.csv')
OUTPUT_FILE = os.path.expanduser(f'~/lab/lingo-to-cuopt-parser/results/gurobi/daily/mad_gurobi_{WINDOW_NAME}.xlsx')

# Solver settings
TIME_LIMIT = 180  # 3 minutes max per period
TOLERANCE = 1e-4
THREADS = 10  # Use 10 threads

# ============================================================================
# Initialize
# ============================================================================
print("=" * 80)
print(f"Mean Absolute Deviation Portfolio Optimization (Gurobi) - Window: {WINDOW_NAME} ({PERIOD} days)")
print("=" * 80)
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# ============================================================================
# Load Data
# ============================================================================
print(f"📥 Loading data from {DATA_FILE}...")
if not os.path.exists(DATA_FILE):
    print(f"❌ Error: {DATA_FILE} not found!")
    sys.exit(1)

df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape} ({df.shape[0]} days × {df.shape[1]} stocks)")

stock_names = df.columns.tolist()
N = len(stock_names)  # Number of stocks
M = len(df)  # Total data points

# Calculate number of rolling periods
num_periods = (M - PERIOD) // STEP + 1
print(f"\n📊 Configuration:")
print(f"   - Training window: {PERIOD} days")
print(f"   - Rebalancing: Every {STEP} days")
print(f"   - Number of rebalancing periods: {num_periods}")
print(f"   - Buy-in range: [{L_MIN}, {U_MAX}]")
print(f"   - Min return: {REQUIRED_RETURN}")
print(f"   - Threads: {THREADS}")
print(f"   - Cardinality: No limit (K_MAX removed)")
print(f"   - Output: {OUTPUT_FILE}\n")

# ============================================================================
# MAD Optimization Function
# ============================================================================
def solve_mad_period_gurobi(period_idx, returns_window, actual_return):
    """
    Solve MAD optimization for a single period using Gurobi

    Args:
        period_idx: Current period index (0-based)
        returns_window: DataFrame of returns for training window (PERIOD x N)
        actual_return: Actual return in next period (1 x N)

    Returns:
        Dictionary with optimization results
    """
    start_time = time.time()

    # Calculate mean returns
    mu = returns_window.mean().values  # (N,)
    T = len(returns_window)  # Should equal PERIOD
    returns_matrix = returns_window.values  # (T, N)

    # Create model
    model_start = time.time()
    model = gp.Model(f"mad_period_{period_idx}")
    model.setParam('OutputFlag', 0)  # Suppress output for speed
    model.setParam('TimeLimit', TIME_LIMIT)
    model.setParam('OptimalityTol', TOLERANCE)
    model.setParam('FeasibilityTol', TOLERANCE)
    model.setParam('Threads', THREADS)
    model.setParam('Method', -1)  # Automatic method selection

    # ========================================================================
    # Decision Variables
    # ========================================================================
    # Portfolio weights
    w = model.addVars(N, lb=0, ub=U_MAX, vtype=GRB.CONTINUOUS, name='w')

    # Binary selection variables
    z = model.addVars(N, vtype=GRB.BINARY, name='z')

    # Deviation variables - split into positive and negative parts
    d_plus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d_plus')
    d_minus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='d_minus')

    model.update()
    model_build_time = time.time() - model_start

    # ========================================================================
    # Objective: Minimize MAD = (1/T) * Σ(d⁺ + d⁻)
    # ========================================================================
    model.setObjective(
        gp.quicksum(d_plus[t] + d_minus[t] for t in range(T)) / T,
        GRB.MINIMIZE
    )

    # ========================================================================
    # Constraints
    # ========================================================================
    # 1. Budget constraint
    model.addConstr(
        gp.quicksum(w[i] for i in range(N)) == 1,
        name='budget'
    )

    # 2. Minimum return constraint
    model.addConstr(
        gp.quicksum(mu[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name='min_return'
    )

    # 3. Buy-in thresholds: L * z_i <= w_i <= U * z_i (removed cardinality constraint)
    for i in range(N):
        model.addConstr(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
        model.addConstr(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

    # 4. Absolute deviation constraints (EQUALITY version - LP standard form)
    for t in range(T):
        portfolio_deviation = gp.quicksum(
            (returns_matrix[t, i] - mu[i]) * w[i]
            for i in range(N)
        )
        # Single equality constraint: d⁺[t] - d⁻[t] = portfolio_deviation
        model.addConstr(
            d_plus[t] - d_minus[t] == portfolio_deviation,
            name=f'dev_{t}'
        )

    # ========================================================================
    # Solve
    # ========================================================================
    solve_start = time.time()
    model.optimize()
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    # ========================================================================
    # Extract Results
    # ========================================================================
    # Check if we have a solution (optimal or time limit with feasible solution)
    if model.status == GRB.OPTIMAL or (model.status == GRB.TIME_LIMIT and model.SolCount > 0):
        weights = np.array([w[i].X for i in range(N)])
        selections = np.array([z[i].X for i in range(N)])
        num_assets = int(selections.sum())

        # Portfolio metrics
        portfolio_return = np.sum(mu * weights)
        mad_value = model.objVal

        # Calculate actual period return
        period_return = np.sum(actual_return * weights) if actual_return is not None else 0.0

        # Market value (starting from $1M, compounded)
        # This will be calculated cumulatively in main loop

        # Determine status
        if model.status == GRB.OPTIMAL:
            status = 'optimal'
            gap = 0.0
        else:  # TIME_LIMIT with solution
            status = 'time_limit'
            gap = model.MIPGap if hasattr(model, 'MIPGap') else 100.0

        results = {
            'period': period_idx,
            'status': status,
            'objective': mad_value,
            'expected_return': portfolio_return,
            'period_return': period_return,
            'num_assets': num_assets,
            'solve_time': solve_time,
            'total_time': total_time,
            'weights': weights,
            'selections': selections,
            'gap': gap
        }
    else:
        # No solution found
        status_map = {
            GRB.INFEASIBLE: 'infeasible',
            GRB.INF_OR_UNBD: 'inf_or_unbd',
            GRB.UNBOUNDED: 'unbounded',
            GRB.TIME_LIMIT: 'time_limit_no_sol'
        }
        results = {
            'period': period_idx,
            'status': status_map.get(model.status, f'status_{model.status}'),
            'solve_time': solve_time,
            'total_time': total_time
        }

    return results

# ============================================================================
# Main Optimization Loop
# ============================================================================
print("🚀 Starting optimization...\n")
print(f"{'Period':<8} {'Status':<12} {'MAD':<12} {'Return':<12} {'Assets':<8} {'Time':<10} {'Market Value':<15}")
print("-" * 95)

results = []
overall_start = time.time()
initial_capital = 1_000_000  # $1M
cumulative_value = initial_capital

for period_idx in range(num_periods):
    # Define window
    start_idx = period_idx * STEP
    end_idx = start_idx + PERIOD

    if end_idx > M:
        break

    # Get training window
    returns_window = df.iloc[start_idx:end_idx]

    # Get actual next period return (for out-of-sample evaluation)
    next_idx = end_idx
    if next_idx < M:
        actual_return = df.iloc[next_idx].values
    else:
        actual_return = None

    # Solve optimization
    result = solve_mad_period_gurobi(period_idx, returns_window, actual_return)

    # Update cumulative value
    if result['status'] in ['optimal', 'time_limit'] and actual_return is not None:
        cumulative_value *= (1 + result['period_return'])
        result['market_value'] = cumulative_value
        result['cumulative_return'] = cumulative_value / initial_capital
    else:
        result['market_value'] = cumulative_value
        result['cumulative_return'] = cumulative_value / initial_capital

    results.append(result)

    # Print progress
    if result['status'] in ['optimal', 'time_limit']:
        status_display = result['status'] if result['status'] == 'optimal' else f"time_limit({result.get('gap', 100):.1f}%)"
        print(f"{period_idx:<8} {status_display:<12} {result['objective']:<12.6f} "
              f"{result['expected_return']:<12.6f} {result['num_assets']:<8} "
              f"{result['solve_time']:<10.3f} ${result['market_value']:>13,.2f}")
    else:
        print(f"{period_idx:<8} {result['status']:<12} {'N/A':<12} {'N/A':<12} {'N/A':<8} "
              f"{result['solve_time']:<10.3f} ${result.get('market_value', cumulative_value):>13,.2f}")

    # ETA estimate
    if (period_idx + 1) % 10 == 0:
        elapsed = time.time() - overall_start
        avg_time = elapsed / (period_idx + 1)
        eta = avg_time * (num_periods - period_idx - 1)
        print(f"   ⏱️  已完成 {period_idx + 1}/{num_periods} | 預計剩餘時間: {eta/60:.1f} 分鐘")

total_time = time.time() - overall_start

# ============================================================================
# Summary
# ============================================================================
print()
print("=" * 80)
print("  Optimization Summary")
print("=" * 80)

optimal_count = sum(1 for r in results if r['status'] in ['optimal', 'time_limit'])
time_limit_count = sum(1 for r in results if r['status'] == 'time_limit')
success_rate = optimal_count / len(results) * 100 if len(results) > 0 else 0

print(f"Total periods: {len(results)}")
print(f"Solutions found: {optimal_count} ({success_rate:.1f}%)")
if time_limit_count > 0:
    print(f"  - Optimal: {optimal_count - time_limit_count}")
    print(f"  - Time limit (with solution): {time_limit_count}")
print(f"Total time: {total_time:.2f}s ({total_time/60:.2f} minutes)")
if len(results) > 0:
    solve_times = [r['solve_time'] for r in results if r['status'] in ['optimal', 'time_limit']]
    if solve_times:
        print(f"Average solve time: {np.mean(solve_times):.3f}s")
        print(f"Median solve time: {np.median(solve_times):.3f}s")

# Portfolio statistics
if optimal_count > 0:
    good_results = [r for r in results if r['status'] in ['optimal', 'time_limit']]
    avg_mad = np.mean([r['objective'] for r in good_results])
    avg_return = np.mean([r['expected_return'] for r in good_results])
    avg_assets = np.mean([r['num_assets'] for r in good_results])

    print(f"\nPortfolio Statistics:")
    print(f"  Average MAD: {avg_mad:.6f}")
    print(f"  Average expected return: {avg_return:.6f}")
    print(f"  Average number of assets: {avg_assets:.1f}")

    # Market value
    final_value = results[-1]['market_value']
    total_return = (final_value - initial_capital) / initial_capital * 100
    print(f"\nMarket Value:")
    print(f"  Initial: ${initial_capital:,.2f}")
    print(f"  Final: ${final_value:,.2f}")
    print(f"  Total return: {total_return:+.2f}%")

# ============================================================================
# Save Results to Excel
# ============================================================================
if optimal_count > 0:
    # Create output directory
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    # Summary DataFrame
    summary_data = []
    for r in results:
        if r['status'] in ['optimal', 'time_limit']:
            summary_data.append({
                'Period': r['period'],
                'Status': r['status'],
                'SolveTime': r['solve_time'],
                'Objective': r['objective'],
                'ExpectedReturn': r['expected_return'],
                'PeriodReturn': r['period_return'],
                'NumAssets': r['num_assets'],
                'MarketValue': r['market_value'],
                'CumulativeReturn': r['cumulative_return'],
                'Gap': r.get('gap', 0.0)
            })
        else:
            summary_data.append({
                'Period': r['period'],
                'Status': r['status'],
                'SolveTime': r['solve_time'],
                'Objective': np.nan,
                'ExpectedReturn': np.nan,
                'PeriodReturn': np.nan,
                'NumAssets': 0,
                'MarketValue': r.get('market_value', cumulative_value),
                'CumulativeReturn': r.get('cumulative_return', 1.0),
                'Gap': np.nan
            })

    summary_df = pd.DataFrame(summary_data)

    # Weights DataFrame
    weights_data = []
    for r in results:
        if r['status'] in ['optimal', 'time_limit']:
            row_dict = {'Period': r['period']}
            for i, stock in enumerate(stock_names):
                if r['weights'][i] > 1e-6:
                    row_dict[stock] = r['weights'][i]
            weights_data.append(row_dict)

    weights_df = pd.DataFrame(weights_data).fillna(0)

    # Parameters DataFrame
    params_df = pd.DataFrame({
        'Parameter': ['Window', 'Period', 'Step', 'L_MIN', 'U_MAX',
                      'REQUIRED_RETURN', 'TIME_LIMIT', 'THREADS', 'K_MAX'],
        'Value': [WINDOW_NAME, PERIOD, STEP, L_MIN, U_MAX,
                  REQUIRED_RETURN, TIME_LIMIT, THREADS, 'removed']
    })

    # Write to Excel
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        weights_df.to_excel(writer, sheet_name='Weights', index=False)
        params_df.to_excel(writer, sheet_name='Params', index=False)

    print(f"\n✅ Results saved to: {OUTPUT_FILE}")
else:
    print("\n⚠️ No optimal solutions found! Results not saved.")

print()
print(f"結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
