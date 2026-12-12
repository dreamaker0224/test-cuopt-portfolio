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
MAX_PERIODS = 999999  # Run until crash or end of data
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
        self.portfolio_sheet = self.wb.create_sheet("Portfolio_Weights")
        self.metrics_sheet = self.wb.create_sheet("Portfolio_Metrics")

        # Write headers
        self._init_headers()
        self.summary_row = 2
        self.detail_row = 2
        self.nonzeros_row = 2
        self.cuts_row = 2
        self.portfolio_row = 2
        self.metrics_row = 2

        self._save()

    def _init_headers(self):
        # Summary sheet
        headers = ["Period", "Status", "Solve_Time", "Original_Nonzeros",
                   "Presolved_Nonzeros", "WithCuts_Nonzeros", "Explosion_Ratio",
                   "Cuts_Added", "Nodes_Explored", "Root_Only", "Objective",
                   "Omega_Ratio", "Portfolio_Return", "Num_Long", "Num_Short"]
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

        # Portfolio weights sheet (will add stock symbols dynamically)
        headers = ["Period", "Num_Stocks", "Num_Long", "Num_Short"]
        for col, header in enumerate(headers, 1):
            self.portfolio_sheet.cell(1, col, header)

        # Portfolio metrics sheet
        headers = ["Period", "Objective", "Omega_Ratio", "Expected_Return",
                   "Portfolio_Return", "Total_Long_Weight", "Total_Short_Weight",
                   "Net_Exposure", "Gross_Exposure", "Transaction_Cost"]
        for col, header in enumerate(headers, 1):
            self.metrics_sheet.cell(1, col, header)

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

    def log_portfolio_weights(self, period, w_plus, w_minus, stock_names=None):
        """Log portfolio weights for each stock"""
        row = self.portfolio_row

        # Basic info
        num_stocks = len(w_plus)
        num_long = np.sum(w_plus > 1e-6)
        num_short = np.sum(w_minus > 1e-6)

        self.portfolio_sheet.cell(row, 1, period)
        self.portfolio_sheet.cell(row, 2, num_stocks)
        self.portfolio_sheet.cell(row, 3, int(num_long))
        self.portfolio_sheet.cell(row, 4, int(num_short))

        # Add stock weights (starting from column 5)
        col = 5
        for i, (wp, wm) in enumerate(zip(w_plus, w_minus)):
            if row == 2:  # First row, add stock header
                stock_name = stock_names[i] if stock_names else f"Stock_{i}"
                self.portfolio_sheet.cell(1, col, f"{stock_name}_Long")
                self.portfolio_sheet.cell(1, col+1, f"{stock_name}_Short")

            self.portfolio_sheet.cell(row, col, float(wp))
            self.portfolio_sheet.cell(row, col+1, float(wm))
            col += 2

        self.portfolio_row += 1
        self._save()

    def log_portfolio_metrics(self, period, objective, omega_ratio, expected_return,
                               portfolio_return, total_long, total_short,
                               net_exposure, gross_exposure, transaction_cost):
        """Log portfolio metrics"""
        row = self.metrics_row
        data = [period, objective, omega_ratio, expected_return, portfolio_return,
                total_long, total_short, net_exposure, gross_exposure, transaction_cost]
        for col, value in enumerate(data, 1):
            self.metrics_sheet.cell(row, col, value)
        self.metrics_row += 1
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
stock_names = df.columns.tolist()

print(f"Will optimize {num_periods} periods (until crash or end of data)")
print()

# ============================================================================
# Initialize Excel Writer
# ============================================================================
excel_writer = DynamicExcelWriter(DEBUG_LOG)
print(f"📊 Excel debug log initialized: {DEBUG_LOG}")
print(f"   Real-time updates will be written to disk")
print(f"⚠️  Running until segfault/crash or end of data")
print()

# ============================================================================
# Main Loop - Run until crash
# ============================================================================
prev_weights = None
crash_info = None

try:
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
        psi_val = psi.getValue()

        prev_weights = {'w_plus': w_plus_vals, 'w_minus': w_minus_vals}

        # Calculate portfolio metrics
        total_long = np.sum(w_plus_vals)
        total_short = np.sum(w_minus_vals)
        net_exposure = total_long - total_short
        gross_exposure = total_long + total_short

        # Portfolio return
        portfolio_return = np.sum(avg_returns * (w_plus_vals - w_minus_vals))

        # Transaction costs
        if period_idx == 0:
            trans_cost = np.sum(TS1 * w_plus_vals + TS3 * w_minus_vals)
        else:
            w_buying_vals = np.array([w_buying[i].getValue() for i in range(N)])
            w_selling_vals = np.array([w_selling[i].getValue() for i in range(N)])
            w_shortsell_vals = np.array([w_shortsell[i].getValue() for i in range(N)])
            w_repurchase_vals = np.array([w_repurchase[i].getValue() for i in range(N)])
            trans_cost = np.sum(TS1 * w_buying_vals + TS2 * w_selling_vals +
                               TS3 * w_shortsell_vals + TS4 * w_repurchase_vals)

        # Omega ratio (approximation from objective)
        omega_ratio = psi_val if psi_val is not None else None

        # Count positions
        num_long = np.sum(w_plus_vals > 1e-6)
        num_short = np.sum(w_minus_vals > 1e-6)

        # Log to Excel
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
            result['objective'],
            omega_ratio,
            portfolio_return,
            int(num_long),
            int(num_short)
        ])

        # Log portfolio weights
        excel_writer.log_portfolio_weights(period_idx + 1, w_plus_vals, w_minus_vals, stock_names)

        # Log portfolio metrics
        excel_writer.log_portfolio_metrics(
            period_idx + 1,
            result['objective'],
            omega_ratio,
            portfolio_return,
            portfolio_return,  # Same as expected return
            total_long,
            total_short,
            net_exposure,
            gross_exposure,
            trans_cost
        )

        print(f"Portfolio: {num_long} long, {num_short} short")
        print(f"Returns: {portfolio_return:.6f}, Omega: {omega_ratio:.6f}")
        print(f"Exposure - Net: {net_exposure:.3f}, Gross: {gross_exposure:.3f}")

        else:
        excel_writer.log_summary([
            period_idx + 1,
            result['status'],
            result['solve_time'],
            estimated_nz,
            "N/A", "N/A", "N/A", "N/A", "N/A", "N/A",
            None, None, None, 0, 0
        ])

        period_time = time.time() - period_start
        print(f"Period {period_idx + 1} completed in {period_time:.2f}s")

    # Completed all periods without crash
        print("\n" + "="*80)
        print("  ✅ All periods completed successfully (no crash)")
        print("="*80)

except KeyboardInterrupt:
    crash_info = {
        'type': 'KeyboardInterrupt',
        'period': period_idx + 1,
        'message': 'User interrupted'
    }
    print("\n" + "="*80)
    print(f"  ⚠️  Interrupted by user at Period {period_idx + 1}")
    print("="*80)

except Exception as e:
    crash_info = {
        'type': type(e).__name__,
        'period': period_idx + 1,
        'message': str(e)
    }
    print("\n" + "="*80)
    print(f"  ❌ CRASH at Period {period_idx + 1}")
    print(f"  Error: {type(e).__name__}: {e}")
    print("="*80)

    # Log crash to Excel
    import traceback
    crash_sheet = excel_writer.wb.create_sheet("CRASH_INFO")
    crash_sheet.cell(1, 1, "Crash_Period")
    crash_sheet.cell(1, 2, "Error_Type")
    crash_sheet.cell(1, 3, "Error_Message")
    crash_sheet.cell(1, 4, "Traceback")
    crash_sheet.cell(2, 1, period_idx + 1)
    crash_sheet.cell(2, 2, type(e).__name__)
    crash_sheet.cell(2, 3, str(e))
    crash_sheet.cell(2, 4, traceback.format_exc())
    excel_writer._save()

finally:
    print(f"\n📊 Debug trace saved to: {DEBUG_LOG}")
    if crash_info:
        print(f"❌ Crashed at Period {crash_info['period']}: {crash_info['type']}")
    print("   Open in Excel to analyze results")
    print()
