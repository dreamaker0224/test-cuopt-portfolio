#!/usr/bin/env python3
"""
Omega cuOpt - Run until crash with Excel logging
持續執行直到 segfault 或錯誤，記錄完整 portfolio 數據
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import sys
import traceback
import openpyxl
from datetime import datetime

# Configuration
MAX_STOCKS = 50
NUM_THREADS = 4
WINDOW_SIZE = 7

# Parameters
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001

# Files
DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
DEBUG_LOG = 'debug_cuopt_run_until_crash.xlsx'

print("=" * 80)
print("  cuOpt - Run Until Crash")
print("=" * 80)
print(f"Stocks: {MAX_STOCKS}, Window: {WINDOW_SIZE}, Threads: {NUM_THREADS}")
print(f"Debug log: {DEBUG_LOG}")
print(f"⚠️  Will run until crash or end of data")
print()

# Initialize Excel
wb = openpyxl.Workbook()
summary_sheet = wb.active
summary_sheet.title = "Summary"
portfolio_sheet = wb.create_sheet("Portfolio_Weights")
metrics_sheet = wb.create_sheet("Portfolio_Metrics")

# Headers
headers = ["Period", "Status", "Time", "Objective", "Omega", "Return", "Long", "Short"]
for col, h in enumerate(headers, 1):
    summary_sheet.cell(1, col, h)

headers = ["Period", "Objective", "Return", "Net_Exp", "Gross_Exp", "Trans_Cost"]
for col, h in enumerate(headers, 1):
    metrics_sheet.cell(1, col, h)

headers = ["Period", "Num_Long", "Num_Short"]
for col, h in enumerate(headers, 1):
    portfolio_sheet.cell(1, col, h)

wb.save(DEBUG_LOG)

# Load data
print("Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
N = len(df.columns)
M = len(df)
num_periods = M - WINDOW_SIZE
stock_names = df.columns.tolist()

print(f"Data: {df.shape}, Will run {num_periods} periods\n")

# Main loop
prev_weights = None
crash_info = None
summary_row = 2
portfolio_row = 2
metrics_row = 2

try:
    for period_idx in range(num_periods):
        print(f"\n{'='*60}")
        print(f"Period {period_idx + 1}/{num_periods}")
        print(f"{'='*60}")

        # Get data
        start_idx = period_idx
        end_idx = start_idx + WINDOW_SIZE
        returns_window = df.iloc[start_idx:end_idx]
        avg_returns = returns_window.mean(axis=0).values
        returns_array = returns_window.values
        T = len(returns_window)

        # Build problem
        problem = Problem(f"omega_period_{period_idx}")

        buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"buy_{i}") for i in range(N)]
        short_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"short_{i}") for i in range(N)]
        w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_plus_{i}") for i in range(N)]
        w_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_minus_{i}") for i in range(N)]
        w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_buying_{i}") for i in range(N)]
        w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_selling_{i}") for i in range(N)]
        w_shortsell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_shortsell_{i}") for i in range(N)]
        w_repurchase = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_repurchase_{i}") for i in range(N)]
        ita = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"ita_{t}") for t in range(T)]
        psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

        # Objective
        transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                               TS3 * w_shortsell[i] + TS4 * w_repurchase[i] for i in range(N))
        objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
        problem.setObjective(objective, sense=MAXIMIZE)

        # Constraints
        problem.addConstraint(
            sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1
        )
        problem.addConstraint(
            sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN
        )

        for i in range(N):
            problem.addConstraint(w_plus[i] >= LOW * buy_pos[i])
            problem.addConstraint(w_plus[i] <= UP * buy_pos[i])
            problem.addConstraint(w_minus[i] >= LOW * short_pos[i])
            problem.addConstraint(w_minus[i] <= UP * short_pos[i])
            problem.addConstraint(buy_pos[i] + short_pos[i] <= 1)

        if prev_weights is not None:
            for i in range(N):
                problem.addConstraint(
                    w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i]
                )
                problem.addConstraint(
                    w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i]
                )

        for t in range(T):
            port_return_t = sum(returns_array[t, i] * (w_plus[i] - w_minus[i]) for i in range(N))
            problem.addConstraint(ita[t] + port_return_t >= TAU)

        avg_port_return = sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N))
        problem.addConstraint(
            DELTA * (avg_port_return - TAU) - (1 - DELTA) / WINDOW_SIZE * sum(ita[t] for t in range(T)) >= psi
        )

        # Solve
        settings = SolverSettings()
        settings.set_parameter("time_limit", 300)
        settings.set_parameter("num_cpu_threads", NUM_THREADS)

        start_time = time.time()
        problem.solve(settings)
        solve_time = time.time() - start_time

        status = problem.Status.name

        if status == 'Optimal':
            w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
            w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])
            psi_val = psi.getValue()
            obj_val = problem.ObjValue

            prev_weights = {'w_plus': w_plus_vals, 'w_minus': w_minus_vals}

            # Metrics
            total_long = np.sum(w_plus_vals)
            total_short = np.sum(w_minus_vals)
            net_exp = total_long - total_short
            gross_exp = total_long + total_short
            port_return = np.sum(avg_returns * (w_plus_vals - w_minus_vals))
            num_long = np.sum(w_plus_vals > 1e-6)
            num_short = np.sum(w_minus_vals > 1e-6)

            if period_idx == 0:
                trans_cost = np.sum(TS1 * w_plus_vals + TS3 * w_minus_vals)
            else:
                w_buying_vals = np.array([w_buying[i].getValue() for i in range(N)])
                w_selling_vals = np.array([w_selling[i].getValue() for i in range(N)])
                w_shortsell_vals = np.array([w_shortsell[i].getValue() for i in range(N)])
                w_repurchase_vals = np.array([w_repurchase[i].getValue() for i in range(N)])
                trans_cost = np.sum(TS1 * w_buying_vals + TS2 * w_selling_vals +
                                   TS3 * w_shortsell_vals + TS4 * w_repurchase_vals)

            # Log to Excel - Summary
            summary_sheet.cell(summary_row, 1, period_idx + 1)
            summary_sheet.cell(summary_row, 2, status)
            summary_sheet.cell(summary_row, 3, solve_time)
            summary_sheet.cell(summary_row, 4, obj_val)
            summary_sheet.cell(summary_row, 5, psi_val)
            summary_sheet.cell(summary_row, 6, port_return)
            summary_sheet.cell(summary_row, 7, int(num_long))
            summary_sheet.cell(summary_row, 8, int(num_short))
            summary_row += 1

            # Log to Excel - Portfolio weights
            portfolio_sheet.cell(portfolio_row, 1, period_idx + 1)
            portfolio_sheet.cell(portfolio_row, 2, int(num_long))
            portfolio_sheet.cell(portfolio_row, 3, int(num_short))
            col = 4
            for i, (wp, wm) in enumerate(zip(w_plus_vals, w_minus_vals)):
                if portfolio_row == 2:
                    portfolio_sheet.cell(1, col, f"{stock_names[i]}_Long")
                    portfolio_sheet.cell(1, col+1, f"{stock_names[i]}_Short")
                portfolio_sheet.cell(portfolio_row, col, float(wp))
                portfolio_sheet.cell(portfolio_row, col+1, float(wm))
                col += 2
            portfolio_row += 1

            # Log to Excel - Metrics
            metrics_sheet.cell(metrics_row, 1, period_idx + 1)
            metrics_sheet.cell(metrics_row, 2, obj_val)
            metrics_sheet.cell(metrics_row, 3, port_return)
            metrics_sheet.cell(metrics_row, 4, net_exp)
            metrics_sheet.cell(metrics_row, 5, gross_exp)
            metrics_sheet.cell(metrics_row, 6, trans_cost)
            metrics_row += 1

            # Save Excel every period
            wb.save(DEBUG_LOG)

            print(f"✅ Optimal: {solve_time:.3f}s, Obj={obj_val:.6f}, Return={port_return:.6f}")
            print(f"   Portfolio: {num_long} long, {num_short} short, Net={net_exp:.3f}")
        else:
            print(f"⚠️  Status: {status}, Time: {solve_time:.3f}s")
            summary_sheet.cell(summary_row, 1, period_idx + 1)
            summary_sheet.cell(summary_row, 2, status)
            summary_sheet.cell(summary_row, 3, solve_time)
            summary_row += 1
            wb.save(DEBUG_LOG)

    # Completed all periods
    print("\n" + "="*80)
    print(f"  ✅ Completed all {num_periods} periods successfully (no crash)")
    print("="*80)

except KeyboardInterrupt:
    print("\n" + "="*80)
    print(f"  ⚠️  Interrupted by user at Period {period_idx + 1}")
    print("="*80)
    crash_info = {'period': period_idx + 1, 'type': 'KeyboardInterrupt'}

except Exception as e:
    print("\n" + "="*80)
    print(f"  ❌ CRASH at Period {period_idx + 1}")
    print(f"  Error: {type(e).__name__}: {e}")
    print("="*80)
    print(traceback.format_exc())
    crash_info = {'period': period_idx + 1, 'type': type(e).__name__, 'message': str(e)}

    # Log crash
    crash_sheet = wb.create_sheet("CRASH_INFO")
    crash_sheet.cell(1, 1, "Period")
    crash_sheet.cell(1, 2, "Error_Type")
    crash_sheet.cell(1, 3, "Error_Message")
    crash_sheet.cell(1, 4, "Traceback")
    crash_sheet.cell(2, 1, crash_info['period'])
    crash_sheet.cell(2, 2, crash_info['type'])
    crash_sheet.cell(2, 3, crash_info.get('message', ''))
    crash_sheet.cell(2, 4, traceback.format_exc())
    wb.save(DEBUG_LOG)

finally:
    wb.save(DEBUG_LOG)
    print(f"\n📊 Results saved to: {DEBUG_LOG}")
    if crash_info:
        print(f"❌ Crashed at Period {crash_info['period']}: {crash_info['type']}")
    print()
