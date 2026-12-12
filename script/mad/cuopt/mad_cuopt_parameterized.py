#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization with Buy-in Thresholds
NVIDIA cuOpt Implementation

Model (Paper Formulation - Konno & Yamazaki, 1991):
    Minimize: MAD = (1/T) * Σ_t d_t

    Subject to:
    - d_t + Σ_i (r_it - R_i)w_i >= 0,  ∀t  [lower bound]
    - d_t - Σ_i (r_it - R_i)w_i >= 0,  ∀t  [upper bound]
    - Σ_i R_i * w_i >= R_min (minimum return)
    - Σ_i w_i = 1 (budget)
    - L * z_i <= w_i <= U * z_i,  ∀i (buy-in thresholds)
    - z_i ∈ {0,1}, w_i >= 0, d_t >= 0

Note: Using two inequality constraints for absolute value linearization
      as per the original paper, instead of equality constraint d+ - d- = deviation.

Configuration: No cardinality constraint (K_MAX removed), U_MAX = 0.4
"""

import os
os.environ['CUDA_VISIBLE_DEVICES'] = '1'

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings, SolverMethod, PDLPSolverMode
from cuopt.linear_programming.solver.solver_parameters import CUOPT_METHOD, CUOPT_PDLP_SOLVER_MODE
import pandas as pd
import numpy as np
import time
import sys
import os
from datetime import datetime
from pathlib import Path

# Parameters
WINDOW_SIZES = {
    '60d': 60,
    '120d': 120,
    '240d': 240,
    '480d': 480,
    '1200d': 1200,
}

# Model parameters
# K_MAX = 50            # Maximum number of assets in portfolio (cardinality) - REMOVED
L_MIN = 0.01           # Minimum position size (buy-in threshold)
U_MAX = 0.4            # Maximum position size (increased from 0.15)
REQUIRED_RETURN = 0.0001  # Minimum required return
TIME_LIMIT = 1800      # 30 minutes
NUM_THREADS = 19

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

def load_data():
    """Load Russell 3000 daily returns data"""
    print(f"Loading data from {DATA_FILE}...")
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
    print(f"Data loaded: {df.shape} ({df.shape[0]} periods × {df.shape[1]} stocks)")
    return df

def calculate_avg_returns(returns_window):
    """Calculate average returns for the window"""
    return returns_window.mean(axis=0).values

def solve_mad_period(period_idx, returns_window, stock_names):
    """
    Solve MAD portfolio optimization for a single period

    Args:
        period_idx: Period index
        returns_window: DataFrame of returns for the window
        stock_names: List of stock names

    Returns:
        dict: Results including weights, objective value, solve time
    """
    start_time = time.time()

    # Data preparation
    avg_returns = calculate_avg_returns(returns_window)
    returns_array = returns_window.values
    T, N = returns_array.shape

    # Create model
    problem = Problem(f"MAD_period_{period_idx}")

    # Decision variables (add individually for cuOpt)
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f'w_{i}')
         for i in range(N)]
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}')
         for i in range(N)]

    # Deviation variables - single variable for absolute value
    # Paper formulation: d_t = |Σ_i (r_it - R_i)w_i|
    d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}')
         for t in range(T)]

    # Objective: Minimize MAD = (1/T) * Σ d_t
    objective = sum(d[t] for t in range(T)) / T
    problem.setObjective(objective, sense=MINIMIZE)

    # Constraints
    # 1. Budget constraint
    problem.addConstraint(
        sum(w[i] for i in range(N)) == 1,
        name='budget'
    )

    # 2. Minimum return constraint
    problem.addConstraint(
        sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name='min_return'
    )

    # 3. Buy-in thresholds (removed cardinality constraint)
    for i in range(N):
        problem.addConstraint(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
        problem.addConstraint(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

    # 4. Absolute deviation constraints (PAPER FORMULATION - Two inequalities)
    # d_t + Σ_i (r_it - R_i)w_i ≥ 0  [lower bound]
    # d_t - Σ_i (r_it - R_i)w_i ≥ 0  [upper bound]
    # At optimum: d_t = |Σ_i (r_it - R_i)w_i|
    for t in range(T):
        portfolio_deviation = sum(
            (returns_array[t, i] - avg_returns[i]) * w[i]
            for i in range(N)
        )
        # Lower bound: d_t ≥ -portfolio_deviation
        problem.addConstraint(
            d[t] + portfolio_deviation >= 0,
            name=f'dev_lower_{t}'
        )
        # Upper bound: d_t ≥ portfolio_deviation
        problem.addConstraint(
            d[t] - portfolio_deviation >= 0,
            name=f'dev_upper_{t}'
        )

    # Solver settings (PDLP algorithm)
    settings = SolverSettings()
    settings.set_parameter(CUOPT_METHOD, SolverMethod.PDLP)
    settings.set_parameter(CUOPT_PDLP_SOLVER_MODE, PDLPSolverMode.Stable2)
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    # Solve
    problem.solve(settings)

    solve_time = time.time() - start_time

    # Extract results
    status = problem.Status.name

    result = {
        'period': period_idx,
        'status': status,
        'solve_time': solve_time,
    }

    if status in ["Optimal", "FeasibleFound", "TimeLimit"]:
        try:
            weights = np.array([w[i].getValue() for i in range(N)])

            # Check if we have a valid feasible solution
            has_solution = not np.any(np.isnan(weights)) and np.sum(weights) > 1e-6

            if not has_solution:
                result['has_solution'] = False
                return result

            selections = np.array([z[i].getValue() for i in range(N)])
            num_assets = int(np.sum(selections > 0.5))
            portfolio_return = np.sum(avg_returns * weights)
            mad_value = problem.ObjValue

            result.update({
                'objective': mad_value,
                'portfolio_return': portfolio_return,
                'num_assets': num_assets,
                'weights': weights,
                'selections': selections,
                'has_solution': True
            })
        except Exception as e:
            result['error'] = str(e)
            result['has_solution'] = False
    else:
        result['has_solution'] = False

def run_optimization(window_name, window_size, output_dir=None):
    """Run MAD optimization for single period test (period 0)"""

    # Create output directory (use absolute path based on script location)
    if output_dir is None:
        script_dir = Path(__file__).resolve().parent
        output_dir = script_dir.parent.parent.parent / 'results' / 'mad' / 'cuopt'

    os.makedirs(output_dir, exist_ok=True)

    # Open output file for logging all output
    output_file = Path(output_dir) / f"mad_cuopt_{window_name}.txt"

    with open(output_file, 'w', encoding='utf-8') as f:
        # Tee-like class to write to both file and stdout/stderr
        class Tee:
            def __init__(self, file, console):
                self.file = file
                self.console = console

            def write(self, message):
                self.file.write(message)
                self.file.flush()
                self.console.write(message)
                self.console.flush()

            def flush(self):
                self.file.flush()
                self.console.flush()

        # Redirect stdout and stderr to both file and console
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        sys.stdout = Tee(f, original_stdout)
        sys.stderr = Tee(f, original_stderr)

        try:
            print("=" * 80)
            print(f"  Mean Absolute Deviation Portfolio Optimization - cuOpt (PDLP)")
            print(f"  Window: {window_name} ({window_size} periods)")
            print("=" * 80)
            print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()

            # Load data
            print(f"Loading data from {DATA_FILE}...")
            df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
            stock_names = df.columns.tolist()
            N = len(stock_names)
            M = len(df)
            print(f"Data loaded: {df.shape} ({df.shape[0]} periods × {df.shape[1]} stocks)")

            print(f"\nModel parameters:")
            print(f"  Stocks: {N}")
            print(f"  Buy-in range: [{L_MIN}, {U_MAX}]")
            print(f"  Min return: {REQUIRED_RETURN}")
            print(f"  Algorithm: PDLP (Stable2)")
            print(f"  Time limit: {TIME_LIMIT}s")
            print(f"  Threads: {NUM_THREADS}")
            print()

            # Test single period (period 0)
            print(f"Testing single period (period 0)...")
            print()

            start_idx = 0
            end_idx = start_idx + window_size

            if end_idx > M:
                print(f"✗ Error: Window size {window_size} exceeds data length {M}")
                return {
                    'status': 'Error',
                    'error': f'Window size exceeds data length'
                }

            returns_window = df.iloc[start_idx:end_idx]

            try:
                result = solve_mad_period(0, returns_window, stock_names)

                # Print results
                print("=" * 80)
                print("Results")
                print("=" * 80)

                status = result['status']
                solve_time = result['solve_time']

                print(f"Status: {status}")
                print(f"Solve time: {solve_time:.2f}s")

                # Check if solution found
                has_solution = result.get('has_solution', 'objective' in result)
                if not has_solution:
                    print(f"\n⚠️ No feasible solution found")
                elif 'objective' in result:
                    print(f"\n✓ Feasible solution found")
                    print(f"MAD: {result['objective']:.8f}")
                    print(f"Return: {result['portfolio_return']:.6f}")
                    print(f"Num Assets: {result['num_assets']}")

                if 'error' in result:
                    print(f"\n⚠️ Error: {result['error']}")

            except Exception as e:
                print(f"✗ Test failed: {e}")
                result = {
                    'status': 'Error',
                    'error': str(e)
                }

            print()
            print(f"完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 80)

        finally:
            # Restore stdout and stderr
            sys.stdout = original_stdout
            sys.stderr = original_stderr

    return result

def main():
    if len(sys.argv) < 2:
        print("Usage: python mad_cuopt_parameterized.py <window_name>")
        print("  window_name: 1d, 1w, 1m, 3m, 1y")
        sys.exit(1)

    window_name = sys.argv[1]

    if window_name not in WINDOW_SIZES:
        print(f"Invalid window name: {window_name}")
        print(f"Valid options: {list(WINDOW_SIZES.keys())}")
        sys.exit(1)

    window_size = WINDOW_SIZES[window_name]

    results = run_optimization(window_name, window_size)

    return results

if __name__ == "__main__":
    main()
