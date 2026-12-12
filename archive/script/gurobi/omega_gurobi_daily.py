#!/usr/bin/env python3
"""
Omega Ratio Portfolio Optimization using Gurobi
版本：30年日資料專用
支援窗口：60d, 120d, 240d, 600d, 1200d
每 20 天 rebalancing 一次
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
os.environ['GRB_LICENSE_FILE'] = './gurobi.lic'

# ============================================================================
# Parse Command Line Arguments
# ============================================================================
if len(sys.argv) < 2:
    print("Usage: python omega_gurobi_daily.py <window_name> [window_size]")
    print("Examples:")
    print("  python omega_gurobi_daily.py 60d 60")
    print("  python omega_gurobi_daily.py 120d 120")
    print("  python omega_gurobi_daily.py 240d 240")
    print("  python omega_gurobi_daily.py 600d 600")
    print("  python omega_gurobi_daily.py 1200d 1200")
    sys.exit(1)

WINDOW_NAME = sys.argv[1]
PERIOD = int(sys.argv[2]) if len(sys.argv) > 2 else 60

# ============================================================================
# Parameters
# ============================================================================
DELTA = 0.5  # Omega ratio parameter
TAU = 0.001  # Threshold return
TS1 = TS2 = TS3 = TS4 = 0.0025  # Transaction costs
LOW = 0.01  # Minimum position size
UP = 1.0  # Maximum position size
MARGIN = 1.0  # Margin requirement for short positions
REQUIRED_RETURN = 0.00001  # Minimum required return
STEP = 20  # Rolling window step size (每20天rebalancing一次)

# File paths (使用30年日資料)
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'
OUTPUT_FILE = f'results/gurobi/daily/omega_gurobi_{WINDOW_NAME}.xlsx'

# Model size control
MAX_STOCKS = None  # None = use all stocks (2,009)
MAX_PERIODS = None  # None = use all periods

# ============================================================================
# Load Data
# ============================================================================
print("=" * 80)
print(f"Omega Ratio Portfolio Optimization (日資料) - Window: {WINDOW_NAME} ({PERIOD} days)")
print("=" * 80)
print(f"\nLoading data from {DATA_FILE}...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)

# Select subset of stocks if needed
if MAX_STOCKS and MAX_STOCKS < df.shape[1]:
    print(f"Reducing stocks from {df.shape[1]} to {MAX_STOCKS}...")
    df = df.iloc[:, :MAX_STOCKS]

print(f"Data shape: {df.shape} ({df.shape[0]} periods x {df.shape[1]} stocks)")

# Get stock names and number of stocks
stock_names = df.columns.tolist()
N = len(stock_names)  # Number of stocks
M = len(df)  # Total data points

# Calculate number of rolling periods (每20天一次)
num_periods = (M - PERIOD) // STEP
if MAX_PERIODS and MAX_PERIODS < num_periods:
    print(f"Limiting periods from {num_periods} to {MAX_PERIODS} for testing...")
    num_periods = MAX_PERIODS

print(f"Number of optimization periods: {num_periods}")
print(f"Logic: Use {PERIOD} days to optimize, rebalance every {STEP} days")
print(f"Output: {OUTPUT_FILE}\n")

# ============================================================================
# Helper Function: Calculate Average Returns
# ============================================================================
def calculate_avg_returns(returns_window):
    """Calculate average returns for each stock over the window"""
    return returns_window.mean(axis=0).values

# ============================================================================
# Optimization Function
# ============================================================================
def solve_omega_period(period_idx, returns_window, prev_weights=None):
    """
    Solve Omega ratio optimization for a single period

    Args:
        period_idx: Current period index (0-based)
        returns_window: DataFrame of returns for training window (PERIOD x N)
        prev_weights: Dict with 'w_plus' and 'w_minus' from previous period

    Returns:
        Dictionary with optimization results and metrics
    """
    start_time = time.time()

    # Calculate average returns
    avg_returns = calculate_avg_returns(returns_window)
    T = len(returns_window)  # Should equal PERIOD

    # Create model
    model_start = time.time()
    model = gp.Model(f"omega_period_{period_idx}")
    model.setParam('OutputFlag', 0)  # Suppress output
    model.setParam('TimeLimit', 300)  # 5 minute time limit per period
    model.setParam('Threads', 10)  # Use 10 threads

    # ========================================================================
    # Decision Variables
    # ========================================================================
    # Binary variables for buy/short decisions
    buy_pos = model.addVars(N, vtype=GRB.BINARY, name="buy_pos")
    short_pos = model.addVars(N, vtype=GRB.BINARY, name="short_pos")

    # Continuous weight variables
    w_plus = model.addVars(N, lb=0, ub=UP, name="w_plus")
    w_minus = model.addVars(N, lb=0, ub=UP, name="w_minus")

    # Trading action variables
    w_buying = model.addVars(N, lb=0, ub=UP, name="w_buying")
    w_selling = model.addVars(N, lb=0, ub=UP, name="w_selling")
    w_shortsell = model.addVars(N, lb=0, ub=UP, name="w_shortsell")
    w_repurchase = model.addVars(N, lb=0, ub=UP, name="w_repurchase")

    # Omega auxiliary variables
    ita = model.addVars(T, lb=0, name="ita")
    psi = model.addVar(lb=-GRB.INFINITY, name="psi")

    model.update()
    model_build_time = time.time() - model_start

    # ========================================================================
    # Objective Function: Maximize Omega measure minus transaction costs
    # ========================================================================
    transaction_costs = gp.quicksum(
        TS1 * w_buying[i] + TS2 * w_selling[i] +
        TS3 * w_shortsell[i] + TS4 * w_repurchase[i]
        for i in range(N)
    )

    model.setObjective(
        psi - gp.quicksum(w_minus[i] for i in range(N)) - transaction_costs,
        GRB.MAXIMIZE
    )

    # ========================================================================
    # Constraints
    # ========================================================================

    # 1. Capital constraint: total investment = 1
    model.addConstr(
        gp.quicksum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) +
        transaction_costs == 1,
        name="capital"
    )

    # 2. Minimum return constraint
    model.addConstr(
        gp.quicksum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    # 3. Position bounds with binary variables
    for i in range(N):
        model.addConstr(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
        model.addConstr(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")
        model.addConstr(w_minus[i] >= LOW * short_pos[i], name=f"w_minus_lower_{i}")
        model.addConstr(w_minus[i] <= UP * short_pos[i], name=f"w_minus_upper_{i}")

    # 4. Mutual exclusion: cannot buy and short same stock
    for i in range(N):
        model.addConstr(buy_pos[i] + short_pos[i] <= 1, name=f"mutex_{i}")

    # 5. Period linkage (if not first period)
    if prev_weights is not None:
        for i in range(N):
            model.addConstr(
                w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i],
                name=f"link_plus_{i}"
            )
            model.addConstr(
                w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i],
                name=f"link_minus_{i}"
            )

    # 6. Omega constraints for each time point in window
    returns_array = returns_window.values  # T x N array
    for t in range(T):
        # Portfolio return at time t
        port_return_t = gp.quicksum(
            returns_array[t, i] * (w_plus[i] - w_minus[i])
            for i in range(N)
        )

        # ita[t] >= -port_return_t + TAU
        model.addConstr(ita[t] >= -port_return_t + TAU, name=f"ita_lower_{t}")

        # ita[t] >= 0 (already in variable bounds)

    # 7. Main Omega constraint
    avg_port_return = gp.quicksum(
        avg_returns[i] * (w_plus[i] - w_minus[i])
        for i in range(N)
    )

    model.addConstr(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / PERIOD * gp.quicksum(ita[t] for t in range(T)) >= psi,
        name="omega_main"
    )

    # ========================================================================
    # Solve
    # ========================================================================
    solve_start = time.time()
    model.optimize()
    solve_time = model.Runtime

    # ========================================================================
    # Extract Results
    # ========================================================================
    if model.status == GRB.OPTIMAL or model.status == GRB.TIME_LIMIT:
        # Extract weights
        w_plus_vals = np.array([w_plus[i].X for i in range(N)])
        w_minus_vals = np.array([w_minus[i].X for i in range(N)])
        net_weights = w_plus_vals - w_minus_vals

        # Calculate portfolio return using average returns
        portfolio_return = np.sum(avg_returns * net_weights)

        # Calculate market value (long + short)
        market_value = np.sum(w_plus_vals) + np.sum(w_minus_vals)

        results = {
            'status': 'optimal' if model.status == GRB.OPTIMAL else 'time_limit',
            'objective': model.ObjVal,
            'psi': psi.X,
            'w_plus': w_plus_vals,
            'w_minus': w_minus_vals,
            'net_weights': net_weights,
            'long_sum': np.sum(w_plus_vals),
            'short_sum': np.sum(w_minus_vals),
            'market_value': market_value,
            'portfolio_return': portfolio_return,
            'solve_time': solve_time,
            'model_build_time': model_build_time,
            'total_time': time.time() - start_time,
            'gap': model.MIPGap if model.status == GRB.OPTIMAL else None,
            'num_vars': model.NumVars,
            'num_constrs': model.NumConstrs,
            'num_long': np.sum(w_plus_vals > 1e-6),
            'num_short': np.sum(w_minus_vals > 1e-6)
        }
    else:
        print(f"Period {period_idx}: Optimization failed with status {model.status}")
        results = {
            'status': 'failed',
            'objective': None,
            'psi': None,
            'w_plus': np.zeros(N),
            'w_minus': np.zeros(N),
            'net_weights': np.zeros(N),
            'long_sum': 0,
            'short_sum': 0,
            'market_value': 0,
            'portfolio_return': 0,
            'solve_time': solve_time,
            'model_build_time': model_build_time,
            'total_time': time.time() - start_time,
            'gap': None,
            'num_vars': model.NumVars,
            'num_constrs': model.NumConstrs,
            'num_long': 0,
            'num_short': 0
        }

    return results

# ============================================================================
# Main Rolling Window Loop
# ============================================================================
print("Starting rolling window optimization...\n")

# Storage for results
all_weights = []
summary_data = []
performance_data = []

prev_weights = None
overall_start = time.time()

for period_idx in range(num_periods):
    # Define window: use periods [start_idx : end_idx] for optimization
    # Then rebalance at end_idx
    start_idx = period_idx * STEP
    end_idx = start_idx + PERIOD

    if end_idx >= M:
        break

    # Training window: periods [start_idx : end_idx]
    returns_window = df.iloc[start_idx:end_idx]
    window_start_date = returns_window.index[0]
    window_end_date = returns_window.index[-1]
    rebalance_period = end_idx + 1  # Human-readable period number (1-indexed)

    # Solve optimization
    if (period_idx + 1) % 10 == 0 or period_idx == 0 or period_idx == num_periods - 1:
        print(f"Period {period_idx + 1}/{num_periods}: Training on {window_start_date} to {window_end_date}, " +
              f"rebalance at period {rebalance_period}", end=" ... ")

        results = solve_omega_period(period_idx, returns_window, prev_weights)

        print(f"Status: {results['status']}, Obj: {results['objective']:.6f}, " +
              f"Long: {results['num_long']}, Short: {results['num_short']}, " +
              f"Time: {results['solve_time']:.2f}s")
    else:
        results = solve_omega_period(period_idx, returns_window, prev_weights)

    # Store weights
    weight_row = {stock_names[i]: results['net_weights'][i] for i in range(N)}
    weight_row['period'] = period_idx + 1
    weight_row['rebalance_period'] = rebalance_period
    weight_row['train_start'] = window_start_date
    weight_row['train_end'] = window_end_date
    all_weights.append(weight_row)

    # Store summary
    summary_data.append({
        'period': period_idx + 1,
        'rebalance_period': rebalance_period,
        'train_start': window_start_date,
        'train_end': window_end_date,
        'status': results['status'],
        'objective': results['objective'],
        'psi': results['psi'],
        'market_value': results['market_value'],
        'long_sum': results['long_sum'],
        'short_sum': results['short_sum'],
        'num_long': results['num_long'],
        'num_short': results['num_short'],
        'portfolio_return': results['portfolio_return']
    })

    # Store performance metrics
    performance_data.append({
        'period': period_idx + 1,
        'model_build_time': results['model_build_time'],
        'solve_time': results['solve_time'],
        'total_period_time': results['total_time'],
        'gap': results['gap'],
        'num_vars': results['num_vars'],
        'num_constrs': results['num_constrs']
    })

    # Update previous weights for next period
    if results['status'] in ['optimal', 'time_limit']:
        prev_weights = {
            'w_plus': results['w_plus'],
            'w_minus': results['w_minus']
        }

total_elapsed = time.time() - overall_start
print(f"\n{'=' * 80}")
print(f"Total optimization time: {total_elapsed:.2f}s ({total_elapsed/60:.2f} minutes)")
print(f"Average time per period: {total_elapsed/num_periods:.2f}s")

# ============================================================================
# Save Results to Excel
# ============================================================================
print(f"\nSaving results to {OUTPUT_FILE}...")

# Create output directory
os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

# Create DataFrames
df_weights = pd.DataFrame(all_weights)
df_summary = pd.DataFrame(summary_data)
df_performance = pd.DataFrame(performance_data)

# Remove timezone from datetime columns for Excel compatibility
for col in ['train_start', 'train_end']:
    if col in df_weights.columns:
        df_weights[col] = df_weights[col].dt.tz_localize(None)
    if col in df_summary.columns:
        df_summary[col] = df_summary[col].dt.tz_localize(None)

# Parameters sheet
params_data = {
    'Parameter': ['WINDOW_NAME', 'PERIOD', 'DELTA', 'TAU', 'TS1', 'TS2', 'TS3', 'TS4',
                  'LOW', 'UP', 'MARGIN', 'REQUIRED_RETURN', 'STEP',
                  'NUM_STOCKS', 'NUM_PERIODS', 'TOTAL_TIME_SECONDS',
                  'DATA_TYPE', 'LOGIC'],
    'Value': [WINDOW_NAME, PERIOD, DELTA, TAU, TS1, TS2, TS3, TS4,
              LOW, UP, MARGIN, REQUIRED_RETURN, STEP,
              N, num_periods, total_elapsed,
              '30年日資料 (2,009 stocks)',
              f'Use {PERIOD} days to optimize, rebalance every {STEP} days']
}
df_params = pd.DataFrame(params_data)

# Write to Excel
with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
    df_summary.to_excel(writer, sheet_name='Summary', index=False)
    df_weights.to_excel(writer, sheet_name='Weights', index=False)
    df_performance.to_excel(writer, sheet_name='Performance', index=False)
    df_params.to_excel(writer, sheet_name='Params', index=False)

print(f"Results saved successfully!")
print(f"\nSummary Statistics:")
print(f"  Successful optimizations: {sum(1 for s in summary_data if s['status'] == 'optimal')}/{num_periods}")
print(f"  Average objective value: {np.mean([s['objective'] for s in summary_data if s['objective'] is not None]):.6f}")
print(f"  Average portfolio return: {np.mean([s['portfolio_return'] for s in summary_data]):.6f}")
print(f"  Average long positions: {np.mean([s['num_long'] for s in summary_data]):.1f}")
print(f"  Average short positions: {np.mean([s['num_short'] for s in summary_data]):.1f}")
print(f"  Average solve time: {np.mean([p['solve_time'] for p in performance_data]):.2f}s")

print(f"\n{'=' * 80}")
print(f"Window {WINDOW_NAME} completed!")
print(f"{'=' * 80}\n")
