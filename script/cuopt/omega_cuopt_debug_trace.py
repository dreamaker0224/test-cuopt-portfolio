#!/usr/bin/env python3
"""
Omega cuOpt Debug Version - Dynamic Excel Logging
實時記錄每個求解階段，追蹤 nonzeros 爆炸問題
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import sys
import os
from datetime import datetime
import openpyxl
from openpyxl.utils.dataframe import dataframe_to_rows

# ============================================================================
# Configuration
# ============================================================================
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

# Files
DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
DEBUG_LOG = f'debug_cuopt_{WINDOW_NAME}_trace.xlsx'

print("=" * 80)
print("  cuOpt Debug Tracer - Dynamic Excel Logging")
print("=" * 80)
print(f"Window: {WINDOW_NAME} ({WINDOW_SIZE} periods)")
print(f"Stocks: {MAX_STOCKS}, Periods: {MAX_PERIODS}, Threads: {NUM_THREADS}")
print(f"Debug log: {DEBUG_LOG}")
print()

# ============================================================================
# Excel Writer Class
# ============================================================================
class DynamicExcelWriter:
    def __init__(self, filename):
        self.filename = filename
        self.wb = openpyxl.Workbook()

        # Create sheets
        self.summary_sheet = self.wb.active
        self.summary_sheet.title = "Summary"
        self.detail_sheet = self.wb.create_sheet("Detail_Trace")
        self.nonzeros_sheet = self.wb.create_sheet("Nonzeros_Timeline")
        self.cuts_sheet = self.wb.create_sheet("Cutting_Planes")

        # Write headers
        self._init_headers()
        self.summary_row = 2
        self.detail_row = 2
        self.nonzeros_row = 2
        self.cuts_row = 2

        self._save()

    def _init_headers(self):
        # Summary sheet
        headers = ["Period", "Status", "Solve_Time", "Original_Nonzeros",
                   "Presolved_Nonzeros", "WithCuts_Nonzeros", "Explosion_Ratio",
                   "Cuts_Added", "Nodes_Explored", "Root_Only", "Objective"]
        for col, header in enumerate(headers, 1):
            self.summary_sheet.cell(1, col, header)

        # Detail trace sheet
        headers = ["Period", "Stage", "Timestamp", "Constraints", "Variables",
                   "Nonzeros", "Integers", "Notes"]
        for col, header in enumerate(headers, 1):
            self.detail_sheet.cell(1, col, header)

        # Nonzeros timeline
        headers = ["Period", "Stage_Name", "Stage_Order", "Nonzeros",
                   "Delta_From_Previous", "Delta_Ratio"]
        for col, header in enumerate(headers, 1):
            self.nonzeros_sheet.cell(1, col, header)

        # Cuts sheet
        headers = ["Period", "Cut_Type", "Cut_Pool_Size", "Variables_Before",
                   "Variables_After", "Nonzeros_Before", "Nonzeros_After",
                   "Explosion_Ratio"]
        for col, header in enumerate(headers, 1):
            self.cuts_sheet.cell(1, col, header)

    def log_summary(self, data):
        """Write summary row"""
        row = self.summary_row
        for col, value in enumerate(data, 1):
            self.summary_sheet.cell(row, col, value)
        self.summary_row += 1
        self._save()

    def log_detail(self, period, stage, constraints, variables, nonzeros, integers, notes=""):
        """Write detail trace row"""
        row = self.detail_row
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        data = [period, stage, timestamp, constraints, variables, nonzeros, integers, notes]
        for col, value in enumerate(data, 1):
            self.detail_sheet.cell(row, col, value)
        self.detail_row += 1
        self._save()

    def log_nonzeros_stage(self, period, stage_name, stage_order, nonzeros, prev_nonzeros):
        """Track nonzeros changes"""
        row = self.nonzeros_row
        delta = nonzeros - prev_nonzeros if prev_nonzeros > 0 else 0
        ratio = nonzeros / prev_nonzeros if prev_nonzeros > 0 else 1
        data = [period, stage_name, stage_order, nonzeros, delta, f"{ratio:.2f}x"]
        for col, value in enumerate(data, 1):
            self.nonzeros_sheet.cell(row, col, value)
        self.nonzeros_row += 1
        self._save()

    def log_cuts(self, period, cut_type, pool_size, vars_before, vars_after,
                 nz_before, nz_after):
        """Log cutting plane details"""
        row = self.cuts_row
        ratio = nz_after / nz_before if nz_before > 0 else 0
        data = [period, cut_type, pool_size, vars_before, vars_after,
                nz_before, nz_after, f"{ratio:.0f}x"]
        for col, value in enumerate(data, 1):
            self.cuts_sheet.cell(row, col, value)
        self.cuts_row += 1
        self._save()

    def _save(self):
        """Save to disk"""
        self.wb.save(self.filename)

# Global writer
excel_writer = None

# ============================================================================
# Custom Solver with Logging
# ============================================================================
def solve_with_logging(problem, period_idx, settings):
    """Solve with detailed logging at each stage"""
    global excel_writer

    print(f"\n{'='*80}")
    print(f"  Period {period_idx + 1} - Detailed Trace")
    print(f"{'='*80}\n")

    # Get initial problem size
    # Note: cuOpt doesn't expose problem size directly before solve
    # We'll log what we can during solve

    start_time = time.time()

    # Solve
    try:
        problem.solve(settings)
        solve_time = time.time() - start_time

        status = problem.Status.name
        objective = problem.ObjValue if hasattr(problem, 'ObjValue') else None

        print(f"✅ Solved in {solve_time:.3f}s - Status: {status}")

        return {
            'success': True,
            'status': status,
            'solve_time': solve_time,
            'objective': objective
        }

    except Exception as e:
        solve_time = time.time() - start_time
        print(f"❌ Failed: {e}")
        return {
            'success': False,
            'status': 'error',
            'solve_time': solve_time,
            'error': str(e)
        }

# ============================================================================
# Load Data
# ============================================================================
print("Loading data...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
df = df.iloc[:, :MAX_STOCKS]
print(f"Data shape: {df.shape}")

N = len(df.columns)
M = len(df)
num_periods = min(M - WINDOW_SIZE, MAX_PERIODS)

print(f"Will optimize {num_periods} periods")
print()

# ============================================================================
# Initialize Excel Writer
# ============================================================================
excel_writer = DynamicExcelWriter(DEBUG_LOG)
print(f"📊 Excel debug log initialized: {DEBUG_LOG}")
print(f"   Real-time updates will be written to disk")
print()

# ============================================================================
# Main Loop
# ============================================================================
prev_weights = None

for period_idx in range(num_periods):
    period_start = time.time()

    # Get data window
    start_idx = period_idx
    end_idx = start_idx + WINDOW_SIZE
    returns_window = df.iloc[start_idx:end_idx]

    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T = len(returns_window)

    print(f"\n{'='*60}")
    print(f"Period {period_idx + 1}/{num_periods}")
    print(f"{'='*60}")

    # Build problem
    problem = Problem(f"omega_period_{period_idx}")

    # Variables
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

    total_vars = N*2 + N*6 + T + 1
    integer_vars = N*2

    # Objective
    transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                           TS3 * w_shortsell[i] + TS4 * w_repurchase[i] for i in range(N))
    objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    # Constraints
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

    total_constraints = 3 + 5*N + T + 1
    if prev_weights:
        total_constraints += 2*N

    # Estimate nonzeros (rough)
    estimated_nz = total_constraints * 5  # Rough estimate

    # Log to Excel
    excel_writer.log_detail(period_idx + 1, "Build", total_constraints, total_vars,
                           estimated_nz, integer_vars, "Problem built")

    print(f"Problem built: {total_constraints} constraints, {total_vars} variables ({integer_vars} integers)")

    # Solve
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    result = solve_with_logging(problem, period_idx, settings)

    # Extract solution
    if result['success'] and result['status'] == 'Optimal':
        w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
        w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])

        prev_weights = {'w_plus': w_plus_vals, 'w_minus': w_minus_vals}

        # Log summary
        excel_writer.log_summary([
            period_idx + 1,
            result['status'],
            result['solve_time'],
            estimated_nz,
            "N/A",  # Can't get actual nonzeros from cuOpt API
            "N/A",
            "N/A",
            "N/A",
            "N/A",
            "Unknown",
            result['objective']
        ])
    else:
        excel_writer.log_summary([
            period_idx + 1,
            result['status'],
            result['solve_time'],
            estimated_nz,
            "N/A", "N/A", "N/A", "N/A", "N/A", "N/A",
            None
        ])

    period_time = time.time() - period_start
    print(f"Period {period_idx + 1} completed in {period_time:.2f}s")

print("\n" + "="*80)
print("  All periods completed")
print("="*80)
print(f"\n📊 Debug trace saved to: {DEBUG_LOG}")
print("   Open in Excel to analyze nonzeros explosion")
print()
