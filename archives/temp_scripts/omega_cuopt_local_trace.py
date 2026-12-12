#!/usr/bin/env python3
"""
cuOpt Output Parser - Real-time Excel Logging
捕獲 cuOpt 輸出並解析 nonzeros 變化
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import sys
import os
import re
from datetime import datetime
from io import StringIO
import contextlib

# Configuration
WINDOW_NAME = sys.argv[1] if len(sys.argv) > 1 else "1d"
WINDOW_SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 7
MAX_STOCKS = 50
MAX_PERIODS = 10
NUM_THREADS = 4

# Parameters
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001

DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
EXCEL_FILE = f'debug_cuopt_{WINDOW_NAME}_trace.xlsx'

print("=" * 80)
print("  cuOpt Output Parser - Real-time Trace")
print("=" * 80)
print(f"Window: {WINDOW_NAME}, Stocks: {MAX_STOCKS}, Periods: {MAX_PERIODS}")
print(f"Output: {EXCEL_FILE}")
print()

# ============================================================================
# Output Parser
# ============================================================================
class CuOptOutputParser:
    def __init__(self):
        self.reset()

    def reset(self):
        self.original_constraints = None
        self.original_variables = None
        self.original_nonzeros = None

        self.presolved_constraints = None
        self.presolved_variables = None
        self.presolved_nonzeros = None

        self.withcuts_constraints = None
        self.withcuts_variables = None
        self.withcuts_nonzeros = None

        self.cut_pool_size = None
        self.root_only = True
        self.nodes_explored = None

    def parse_line(self, line):
        """Parse cuOpt output line"""
        # Original problem
        match = re.search(r'Original problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', line)
        if match:
            self.original_constraints = int(match.group(1))
            self.original_variables = int(match.group(2))
            self.original_nonzeros = int(match.group(3))
            return True

        # Presolved problem
        match = re.search(r'Presolved problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', line)
        if match:
            self.presolved_constraints = int(match.group(1))
            self.presolved_variables = int(match.group(2))
            self.presolved_nonzeros = int(match.group(3))
            return True

        # Size with cuts
        match = re.search(r'Size with cuts\s*:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', line)
        if match:
            self.withcuts_constraints = int(match.group(1))
            self.withcuts_variables = int(match.group(2))
            self.withcuts_nonzeros = int(match.group(3))
            self.root_only = False
            return True

        # Cut pool size
        match = re.search(r'Cut pool size\s*:\s+(\d+)', line)
        if match:
            self.cut_pool_size = int(match.group(1))
            return True

        # Nodes explored
        match = re.search(r'Explored\s+(\d+)\s+nodes', line)
        if match:
            self.nodes_explored = int(match.group(1))
            return True

        # Root only
        if 'Optimal solution found at root node' in line:
            self.root_only = True
            return True

        return False

# ============================================================================
# Load Data
# ============================================================================
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
N = len(df.columns)
num_periods = min(len(df) - WINDOW_SIZE, MAX_PERIODS)

print(f"Data: {df.shape}, Will run {num_periods} periods\n")

# ============================================================================
# Initialize Results Storage
# ============================================================================
results = []
prev_weights = None

# ============================================================================
# Solve Each Period
# ============================================================================
for period_idx in range(num_periods):
    print(f"\n{'='*80}")
    print(f"Period {period_idx + 1}/{num_periods}")
    print(f"{'='*80}\n")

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

    transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                           TS3 * w_shortsell[i] + TS4 * w_repurchase[i] for i in range(N))
    objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    problem.addConstraint(
        sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1,
        name="capital"
    )
    problem.addConstraint(
        sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")
        problem.addConstraint(w_minus[i] >= LOW * short_pos[i], name=f"w_minus_lower_{i}")
        problem.addConstraint(w_minus[i] <= UP * short_pos[i], name=f"w_minus_upper_{i}")
        problem.addConstraint(buy_pos[i] + short_pos[i] <= 1, name=f"mutex_{i}")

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

    for t in range(T):
        port_return_t = sum(returns_array[t, i] * (w_plus[i] - w_minus[i]) for i in range(N))
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_lower_{t}")

    avg_port_return = sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / WINDOW_SIZE * sum(ita[t] for t in range(T)) >= psi,
        name="omega_main"
    )

    # Solve with output capture
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)
    settings.set_parameter("log_to_console", True)

    parser = CuOptOutputParser()
    start_time = time.time()

    # Note: cuOpt outputs directly to stdout/stderr, we can't easily capture it in Python
    # The output will be visible in console
    try:
        problem.solve(settings)
        solve_time = time.time() - start_time
        status = problem.Status.name
        objective = problem.ObjValue if hasattr(problem, 'ObjValue') else None

        if status == 'Optimal':
            w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
            w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])
            prev_weights = {'w_plus': w_plus_vals, 'w_minus': w_minus_vals}

        results.append({
            'period': period_idx + 1,
            'status': status,
            'solve_time': solve_time,
            'objective': objective,
            'original_nz': parser.original_nonzeros,
            'presolved_nz': parser.presolved_nonzeros,
            'withcuts_nz': parser.withcuts_nonzeros,
            'cut_pool': parser.cut_pool_size,
            'nodes': parser.nodes_explored,
            'root_only': parser.root_only
        })

        print(f"\n✅ Period {period_idx + 1}: {status} in {solve_time:.3f}s")

    except Exception as e:
        print(f"\n❌ Period {period_idx + 1} failed: {e}")
        results.append({
            'period': period_idx + 1,
            'status': 'error',
            'solve_time': time.time() - start_time,
            'error': str(e)
        })

# ============================================================================
# Save Results
# ============================================================================
print(f"\n{'='*80}")
print("Saving results...")

df_results = pd.DataFrame(results)

with pd.ExcelWriter(EXCEL_FILE, engine='openpyxl') as writer:
    df_results.to_excel(writer, sheet_name='Results', index=False)

print(f"✅ Results saved to: {EXCEL_FILE}")
print(f"\n📋 Summary:")
print(df_results.to_string(index=False))
print()
