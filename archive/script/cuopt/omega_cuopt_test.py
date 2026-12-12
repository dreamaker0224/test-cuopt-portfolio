#!/usr/bin/env python3
"""
Omega Ratio Portfolio Optimization using NVIDIA cuOpt (GPU)
Converts Gurobi model to cuOpt for GPU acceleration
"""

import cuopt
from cuopt.linear_programming.problem import Problem, VType, CType
import pandas as pd
import numpy as np
import time
import os
import sys
from datetime import datetime

# ============================================================================
# Parse Command Line Arguments
# ============================================================================
if len(sys.argv) < 2:
    print("Usage: python omega_cuopt_parameterized.py <window_name> [window_size]")
    print("Examples:")
    print("  python omega_cuopt_parameterized.py 1d 7")
    sys.exit(1)

WINDOW_NAME = sys.argv[1]
PERIOD = int(sys.argv[2]) if len(sys.argv) > 2 else 7

# ============================================================================
# Parameters
# ============================================================================
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001
STEP = 1

# File paths
DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
OUTPUT_FILE = f'results/cuopt/trading_time/omega_cuopt_{WINDOW_NAME}.xlsx'

MAX_STOCKS = None
MAX_PERIODS = 10

# ============================================================================
# Load Data
# ============================================================================
print("=" * 80)
print(f"Omega Ratio Portfolio Optimization (cuOpt GPU) - Window: {WINDOW_NAME} ({PERIOD} periods)")
print("=" * 80)
print(f"\nLoading data from {DATA_FILE}...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)

if MAX_STOCKS and MAX_STOCKS < df.shape[1]:
    df = df.iloc[:, :MAX_STOCKS]

print(f"Data shape: {df.shape} ({df.shape[0]} periods x {df.shape[1]} stocks)")

stock_names = df.columns.tolist()
N = len(stock_names)
M = len(df)

num_periods = M - PERIOD
if MAX_PERIODS and MAX_PERIODS < num_periods:
    num_periods = MAX_PERIODS

print(f"Number of optimization periods: {num_periods}")
print(f"Logic: Use periods [i, i+{PERIOD-1}] to optimize for period i+{PERIOD}")
print(f"Output: {OUTPUT_FILE}\n")

# ============================================================================
# Helper Functions
# ============================================================================
def calculate_avg_returns(returns_window):
    return returns_window.mean(axis=0).values

# ============================================================================
# cuOpt Optimization Function
# ============================================================================
def solve_omega_period_cuopt(period_idx, returns_window, prev_weights=None):
    """
    Solve Omega ratio optimization for a single period using cuOpt GPU
    """
    start_time = time.time()

    avg_returns = calculate_avg_returns(returns_window)
    T = len(returns_window)

    model_start = time.time()
    problem = Problem(f"omega_period_{period_idx}")

    # ========================================================================
    # Decision Variables
    # ========================================================================
    # Binary variables (implemented as INTEGER with bounds [0,1])
    buy_pos = [problem.addVariable(vtype=VType.INTEGER, lb=0, ub=1,
                                   name=f"buy_pos_{i}") for i in range(N)]
    short_pos = [problem.addVariable(vtype=VType.INTEGER, lb=0, ub=1,
                                     name=f"short_pos_{i}") for i in range(N)]

    # Continuous weight variables
    w_plus = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                  name=f"w_plus_{i}") for i in range(N)]
    w_minus = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                   name=f"w_minus_{i}") for i in range(N)]

    # Trading action variables
    w_buying = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                    name=f"w_buying_{i}") for i in range(N)]
    w_selling = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                     name=f"w_selling_{i}") for i in range(N)]
    w_shortsell = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                       name=f"w_shortsell_{i}") for i in range(N)]
    w_repurchase = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0, ub=UP,
                                        name=f"w_repurchase_{i}") for i in range(N)]

    # Omega auxiliary variables
    ita = [problem.addVariable(vtype=VType.CONTINUOUS, lb=0,
                              name=f"ita_{t}") for t in range(T)]
    psi = problem.addVariable(vtype=VType.CONTINUOUS, lb=-1e10,
                             name="psi")

    model_build_time = time.time() - model_start

    # ========================================================================
    # Objective Function
    # ========================================================================
    transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                           TS3 * w_shortsell[i] + TS4 * w_repurchase[i]
                           for i in range(N))

    objective = psi - sum(w_minus) - transaction_costs
    problem.setObjective(objective, sense="MAXIMIZE")

    # ========================================================================
    # Constraints
    # ========================================================================

    # 1. Capital constraint
    problem.addConstraint(
        sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1,
        name="capital"
    )

    # 2. Minimum return constraint
    problem.addConstraint(
        sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    # 3. Position bounds with binary variables
    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")
        problem.addConstraint(w_minus[i] >= LOW * short_pos[i], name=f"w_minus_lower_{i}")
        problem.addConstraint(w_minus[i] <= UP * short_pos[i], name=f"w_minus_upper_{i}")

    # 4. Mutual exclusion
    for i in range(N):
        problem.addConstraint(buy_pos[i] + short_pos[i] <= 1, name=f"mutex_{i}")

    # 5. Period linkage (if not first period)
    if prev_weights is not None:
        for i in range(N):
            problem.addConstraint(
                w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i],
                name=f"link_plus_{i}"
            )
            problem.addConstraint(
                w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i],
                name=f"link_minus_{i}"
            )

    # 6. Omega constraints
    returns_array = returns_window.values
    for t in range(T):
        port_return_t = sum(returns_array[t, i] * (w_plus[i] - w_minus[i])
                           for i in range(N))
        # cuOpt doesn't support unary minus on LinearExpression
        # Rewrite: ita[t] >= -port_return_t + TAU  =>  ita[t] + port_return_t >= TAU
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_lower_{t}")

    # 7. Main Omega constraint
    avg_port_return = sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / PERIOD * sum(ita) >= psi,
        name="omega_main"
    )

    # ========================================================================
    # Solve using cuOpt GPU
    # ========================================================================
    solve_start = time.time()

    # cuOpt solve settings
    settings = {
        "time_limit": 300,  # 5 minutes
        "verbose": 0
    }

    solution = problem.solve(settings)
    solve_time = time.time() - solve_start

    # ========================================================================
    # Extract Results
    # ========================================================================
    if solution["status"] == "optimal":
        # Get variable values
        w_plus_vals = np.array([problem.getVariable(w_plus[i]) for i in range(N)])
        w_minus_vals = np.array([problem.getVariable(w_minus[i]) for i in range(N)])
        net_weights = w_plus_vals - w_minus_vals

        portfolio_return = np.sum(avg_returns * net_weights)
        market_value = np.sum(w_plus_vals) + np.sum(w_minus_vals)

        results = {
            'status': 'optimal',
            'objective': problem.ObjValue(),
            'psi': problem.getVariable(psi),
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
            'gap': None,  # cuOpt doesn't expose MIP gap directly
            'num_vars': problem.NumVariables(),
            'num_constrs': problem.NumConstraints(),
            'num_long': np.sum(w_plus_vals > 1e-6),
            'num_short': np.sum(w_minus_vals > 1e-6)
        }
    else:
        print(f"Period {period_idx}: Optimization failed with status {solution['status']}")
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
            'num_vars': problem.NumVariables(),
            'num_constrs': problem.NumConstraints(),
            'num_long': 0,
            'num_short': 0
        }

    return results

# ============================================================================
# Main Rolling Window Loop
# ============================================================================
print("Starting rolling window optimization with cuOpt GPU...\n")

all_weights = []
summary_data = []
performance_data = []

prev_weights = None
overall_start = time.time()

for period_idx in range(num_periods):
    start_idx = period_idx
    end_idx = start_idx + PERIOD

    if end_idx >= M:
        break

    returns_window = df.iloc[start_idx:end_idx]
    window_start_date = returns_window.index[0]
    window_end_date = returns_window.index[-1]
    predict_period = end_idx + 1

    if (period_idx + 1) % 100 == 0 or period_idx == 0 or period_idx == num_periods - 1:
        print(f"Period {period_idx + 1}/{num_periods}: Training on {window_start_date} to {window_end_date}, " +
              f"predict period {predict_period}", end=" ... ")

        results = solve_omega_period_cuopt(period_idx, returns_window, prev_weights)

        print(f"Status: {results['status']}, Obj: {results['objective']:.6f}, " +
              f"Long: {results['num_long']}, Short: {results['num_short']}, " +
              f"Time: {results['solve_time']:.2f}s")
    else:
        results = solve_omega_period_cuopt(period_idx, returns_window, prev_weights)

    # Store results (same as Gurobi version)
    weight_row = {stock_names[i]: results['net_weights'][i] for i in range(N)}
    weight_row['period'] = period_idx + 1
    weight_row['predict_period'] = predict_period
    weight_row['train_start'] = window_start_date
    weight_row['train_end'] = window_end_date
    all_weights.append(weight_row)

    summary_data.append({
        'period': period_idx + 1,
        'predict_period': predict_period,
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

    performance_data.append({
        'period': period_idx + 1,
        'model_build_time': results['model_build_time'],
        'solve_time': results['solve_time'],
        'total_period_time': results['total_time'],
        'gap': results['gap'],
        'num_vars': results['num_vars'],
        'num_constrs': results['num_constrs']
    })

    if results['status'] == 'optimal':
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

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

df_weights = pd.DataFrame(all_weights)
df_summary = pd.DataFrame(summary_data)
df_performance = pd.DataFrame(performance_data)

for col in ['train_start', 'train_end']:
    if col in df_weights.columns:
        df_weights[col] = df_weights[col].dt.tz_localize(None)
    if col in df_summary.columns:
        df_summary[col] = df_summary[col].dt.tz_localize(None)

params_data = {
    'Parameter': ['WINDOW_NAME', 'PERIOD', 'DELTA', 'TAU', 'TS1', 'TS2', 'TS3', 'TS4',
                  'LOW', 'UP', 'MARGIN', 'REQUIRED_RETURN', 'STEP',
                  'NUM_STOCKS', 'NUM_PERIODS', 'TOTAL_TIME_SECONDS',
                  'SOLVER', 'LOGIC'],
    'Value': [WINDOW_NAME, PERIOD, DELTA, TAU, TS1, TS2, TS3, TS4,
              LOW, UP, MARGIN, REQUIRED_RETURN, STEP,
              N, num_periods, total_elapsed,
              'cuOpt GPU (NVIDIA)',
              f'Use {PERIOD} periods to predict next period']
}
df_params = pd.DataFrame(params_data)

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
print(f"Window {WINDOW_NAME} completed with cuOpt GPU!")
print(f"{'=' * 80}\n")
