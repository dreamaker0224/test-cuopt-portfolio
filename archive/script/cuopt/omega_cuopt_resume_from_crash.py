#!/usr/bin/env python3
"""
Omega cuOpt - Resume from crash with periodic GPU cleanup
從崩潰點繼續執行，每 N 個 periods 重啟以清理 GPU 資源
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
import gc

# Configuration
MAX_STOCKS = 50
NUM_THREADS = 4
WINDOW_SIZE = 7
RESTART_INTERVAL = 500  # 每 500 periods 重啟一次進程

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
EXISTING_EXCEL = 'debug_cuopt_combined.xlsx'
OUTPUT_EXCEL = 'debug_cuopt_resumed.xlsx'

# Get start period from command line or auto-detect
if len(sys.argv) > 1:
    START_PERIOD = int(sys.argv[1])
else:
    # Auto-detect from existing file
    df_existing = pd.read_excel(EXISTING_EXCEL, sheet_name='Summary')
    START_PERIOD = df_existing[df_existing['Status'] == 'Optimal']['Period'].max() + 1

# Get max periods to run (0 = run all remaining)
MAX_PERIODS_TO_RUN = int(sys.argv[2]) if len(sys.argv) > 2 else RESTART_INTERVAL

print("=" * 80)
print("  cuOpt - Resume from Crash with GPU Cleanup")
print("=" * 80)
print(f"Start from Period: {START_PERIOD}")
print(f"Max periods to run: {MAX_PERIODS_TO_RUN} (then restart)")
print(f"Stocks: {MAX_STOCKS}, Window: {WINDOW_SIZE}, Threads: {NUM_THREADS}")
print(f"Existing data: {EXISTING_EXCEL}")
print(f"Output: {OUTPUT_EXCEL}")
print()

# Load data
print("Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
N = len(df.columns)
M = len(df)
total_periods = M - WINDOW_SIZE
stock_names = df.columns.tolist()

END_PERIOD = min(START_PERIOD + MAX_PERIODS_TO_RUN - 1, total_periods)

print(f"Data: {df.shape}")
print(f"Will run: Period {START_PERIOD} ~ {END_PERIOD} ({END_PERIOD - START_PERIOD + 1} periods)")
print()

# Load previous portfolio weights
prev_weights = None
try:
    df_weights = pd.read_excel(EXISTING_EXCEL, sheet_name='Portfolio_Weights')
    last_period = df_weights['Period'].max()
    if last_period >= START_PERIOD - 1:
        # Get weights from the period before START_PERIOD
        prev_period = START_PERIOD - 1
        row = df_weights[df_weights['Period'] == prev_period].iloc[0]

        w_plus = []
        w_minus = []
        for i in range(N):
            w_plus.append(row[f'{stock_names[i]}_Long'])
            w_minus.append(row[f'{stock_names[i]}_Short'])

        prev_weights = {
            'w_plus': np.array(w_plus),
            'w_minus': np.array(w_minus)
        }
        print(f"✅ Loaded previous weights from Period {prev_period}")
        print()
except Exception as e:
    print(f"⚠️  Could not load previous weights: {e}")
    print("   Starting fresh without previous weights")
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

wb.save(OUTPUT_EXCEL)
print(f"📊 Excel initialized: {OUTPUT_EXCEL}\n")

# Main loop
crash_info = None
summary_row = 2
portfolio_row = 2
metrics_row = 2

try:
    for period_idx in range(START_PERIOD - 1, END_PERIOD):
        actual_period = period_idx + 1

        print(f"\n{'='*60}")
        print(f"Period {actual_period}/{total_periods}")
        print(f"{'='*60}")

        # Get data
        start_idx = period_idx
        end_idx = start_idx + WINDOW_SIZE
        returns_window = df.iloc[start_idx:end_idx]
        avg_returns = returns_window.mean(axis=0).values
        returns_array = returns_window.values
        T = len(returns_window)

        # Build problem
        problem = Problem(f"omega_period_{actual_period}")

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

            if prev_weights and period_idx > START_PERIOD - 1:
                w_buying_vals = np.array([w_buying[i].getValue() for i in range(N)])
                w_selling_vals = np.array([w_selling[i].getValue() for i in range(N)])
                w_shortsell_vals = np.array([w_shortsell[i].getValue() for i in range(N)])
                w_repurchase_vals = np.array([w_repurchase[i].getValue() for i in range(N)])
                trans_cost = np.sum(TS1 * w_buying_vals + TS2 * w_selling_vals +
                                   TS3 * w_shortsell_vals + TS4 * w_repurchase_vals)
            else:
                trans_cost = np.sum(TS1 * w_plus_vals + TS3 * w_minus_vals)

            # Log to Excel
            summary_sheet.cell(summary_row, 1, actual_period)
            summary_sheet.cell(summary_row, 2, status)
            summary_sheet.cell(summary_row, 3, solve_time)
            summary_sheet.cell(summary_row, 4, obj_val)
            summary_sheet.cell(summary_row, 5, psi_val)
            summary_sheet.cell(summary_row, 6, port_return)
            summary_sheet.cell(summary_row, 7, int(num_long))
            summary_sheet.cell(summary_row, 8, int(num_short))
            summary_row += 1

            # Portfolio weights
            portfolio_sheet.cell(portfolio_row, 1, actual_period)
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

            # Metrics
            metrics_sheet.cell(metrics_row, 1, actual_period)
            metrics_sheet.cell(metrics_row, 2, obj_val)
            metrics_sheet.cell(metrics_row, 3, port_return)
            metrics_sheet.cell(metrics_row, 4, net_exp)
            metrics_sheet.cell(metrics_row, 5, gross_exp)
            metrics_sheet.cell(metrics_row, 6, trans_cost)
            metrics_row += 1

            # Save Excel every 10 periods
            if summary_row % 10 == 0:
                wb.save(OUTPUT_EXCEL)

            print(f"✅ Optimal: {solve_time:.3f}s, Obj={obj_val:.6f}, Return={port_return:.6f}")
            print(f"   Portfolio: {num_long} long, {num_short} short")
        else:
            print(f"⚠️  Status: {status}, Time: {solve_time:.3f}s")
            summary_sheet.cell(summary_row, 1, actual_period)
            summary_sheet.cell(summary_row, 2, status)
            summary_sheet.cell(summary_row, 3, solve_time)
            summary_row += 1
            wb.save(OUTPUT_EXCEL)

        # Force garbage collection every 50 periods
        if (actual_period - START_PERIOD + 1) % 50 == 0:
            gc.collect()
            print(f"🧹 Garbage collected at Period {actual_period}")

    # Completed successfully
    print("\n" + "="*80)
    print(f"  ✅ Completed Period {START_PERIOD} ~ {END_PERIOD} successfully")
    print("="*80)

except KeyboardInterrupt:
    print("\n" + "="*80)
    print(f"  ⚠️  Interrupted at Period {actual_period}")
    print("="*80)
    crash_info = {'period': actual_period, 'type': 'KeyboardInterrupt'}

except Exception as e:
    print("\n" + "="*80)
    print(f"  ❌ CRASH at Period {actual_period}")
    print(f"  Error: {type(e).__name__}: {e}")
    print("="*80)
    print(traceback.format_exc())
    crash_info = {'period': actual_period, 'type': type(e).__name__, 'message': str(e)}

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

finally:
    wb.save(OUTPUT_EXCEL)
    print(f"\n📊 Results saved to: {OUTPUT_EXCEL}")
    if crash_info:
        print(f"❌ Crashed at Period {crash_info['period']}: {crash_info['type']}")
        print(f"💡 To resume: python3 {__file__} {crash_info['period']} 500")
    else:
        next_period = END_PERIOD + 1
        if next_period <= total_periods:
            print(f"💡 To continue: python3 {__file__} {next_period} 500")
    print()
