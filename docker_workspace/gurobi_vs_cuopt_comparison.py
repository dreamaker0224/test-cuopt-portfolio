#!/usr/bin/env python3
"""
Gurobi vs cuOpt Comparison - Fair Performance Test
Using PuLP as common modeling language

Requirements:
1. Same problem (MAD portfolio optimization)
2. Same modeling language (PuLP)
3. Same problem size
4. cuOpt must use GPU (Integer variables)
"""

import pulp as pl
import pandas as pd
import numpy as np
import time
import os
from datetime import datetime

# Configuration (will be set based on stable GPU config found)
N_STOCKS = 100  # Adjust based on test results
K_MAX = 30
WINDOW_SIZE = 7  # 1d window
L_MIN = 0.01
U_MAX = 0.15
REQUIRED_RETURN = 0.0001
N_PERIODS = 100  # Test on 100 periods for statistical significance

def load_data(n_stocks):
    """Load and prepare data"""
    possible_paths = [
        'datasets/sp500_2y_hourly_returns.csv',
        '../../../datasets/sp500_2y_hourly_returns.csv',
    ]

    for path in possible_paths:
        if os.path.exists(path):
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            return df.iloc[:, :n_stocks]

    raise FileNotFoundError("Data file not found")

def build_mad_model(returns_window, k_max, variable_type='Binary'):
    """Build MAD model with specified variable type"""
    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T, N = returns_array.shape

    model = pl.LpProblem("MAD", pl.LpMinimize)

    # Variables
    w = pl.LpVariable.dicts('w', range(N), lowBound=0, upBound=U_MAX, cat='Continuous')

    if variable_type == 'Binary':
        z = pl.LpVariable.dicts('z', range(N), cat='Binary')
    else:  # Integer(0,1)
        z = pl.LpVariable.dicts('z', range(N), lowBound=0, upBound=1, cat='Integer')

    d = pl.LpVariable.dicts('d', range(T), lowBound=0, cat='Continuous')

    # Objective: Minimize MAD
    model += pl.lpSum([d[t] for t in range(T)]) / T

    # Constraints
    model += pl.lpSum([w[i] for i in range(N)]) == 1  # Budget
    model += pl.lpSum([avg_returns[i] * w[i] for i in range(N)]) >= REQUIRED_RETURN  # Return
    model += pl.lpSum([z[i] for i in range(N)]) <= k_max  # Cardinality

    for i in range(N):
        model += w[i] >= L_MIN * z[i]  # Min buy-in
        model += w[i] <= U_MAX * z[i]  # Upper bound

    for t in range(T):
        portfolio_deviation = pl.lpSum([
            (returns_array[t, i] - avg_returns[i]) * w[i]
            for i in range(N)
        ])
        model += d[t] >= portfolio_deviation
        model += d[t] >= -portfolio_deviation

    return model, w, z

def solve_with_gurobi(returns_window, k_max):
    """Solve using Gurobi through PuLP"""
    start_time = time.time()

    try:
        model, w, z = build_mad_model(returns_window, k_max, variable_type='Binary')
        solver = pl.GUROBI(msg=0)
        status = model.solve(solver)
        solve_time = time.time() - start_time

        N = len(w)
        if status == pl.LpStatusOptimal:
            weights = np.array([w[i].varValue or 0.0 for i in range(N)])
            selected = np.array([z[i].varValue or 0.0 for i in range(N)])

            return {
                'success': True,
                'solve_time': solve_time,
                'objective': pl.value(model.objective),
                'num_assets': int(np.sum(selected > 0.5))
            }
        else:
            return {'success': False, 'solve_time': solve_time, 'status': pl.LpStatus[status]}
    except Exception as e:
        return {'success': False, 'solve_time': time.time() - start_time, 'error': str(e)}

def solve_with_cuopt(returns_window, k_max):
    """Solve using cuOpt through PuLP with Integer variables for GPU"""
    start_time = time.time()

    try:
        model, w, z = build_mad_model(returns_window, k_max, variable_type='Integer')
        solver = pl.CUOPT(msg=0)
        status = model.solve(solver)
        solve_time = time.time() - start_time

        N = len(w)
        if status == pl.LpStatusOptimal:
            weights = np.array([w[i].varValue or 0.0 for i in range(N)])
            selected = np.array([z[i].varValue or 0.0 for i in range(N)])

            return {
                'success': True,
                'solve_time': solve_time,
                'objective': pl.value(model.objective),
                'num_assets': int(np.sum(selected > 0.5))
            }
        else:
            return {'success': False, 'solve_time': solve_time, 'status': pl.LpStatus[status]}
    except Exception as e:
        return {'success': False, 'solve_time': time.time() - start_time, 'error': str(e)}

def run_comparison(n_stocks, k_max, n_periods):
    """Run full comparison test"""
    print("="*80)
    print("  Gurobi vs cuOpt Performance Comparison")
    print("  Using PuLP for Fair Comparison")
    print("="*80)
    print()
    print(f"Configuration:")
    print(f"  Problem: MAD Portfolio Optimization")
    print(f"  Stocks: {n_stocks}")
    print(f"  Max assets (K): {k_max}")
    print(f"  Window size: {WINDOW_SIZE} periods")
    print(f"  Test periods: {n_periods}")
    print()
    print(f"Solvers:")
    print(f"  Gurobi: CPU-based, Binary variables")
    print(f"  cuOpt:  GPU-based, Integer(0,1) variables")
    print()
    print("="*80)
    print()

    # Load data
    print("Loading data...")
    df = load_data(n_stocks)
    print(f"Data shape: {df.shape}")
    print()

    # Problem size
    N = n_stocks
    T = WINDOW_SIZE
    n_constraints = 3 + 2*N + 2*T
    n_variables = 2*N + T
    n_integers = N

    print(f"Problem size:")
    print(f"  Constraints: {n_constraints:,}")
    print(f"  Variables: {n_variables:,} ({n_integers} integers)")
    print()
    print("="*80)
    print()

    # Run tests
    gurobi_results = []
    cuopt_results = []

    print("Running Gurobi test...")
    gurobi_success = 0
    gurobi_times = []

    for i in range(WINDOW_SIZE - 1, WINDOW_SIZE - 1 + n_periods):
        window = df.iloc[i - WINDOW_SIZE + 1:i + 1]
        result = solve_with_gurobi(window, k_max)
        gurobi_results.append(result)

        if result['success']:
            gurobi_success += 1
            gurobi_times.append(result['solve_time'])
            if i < WINDOW_SIZE + 9:  # Show first 10
                print(f"  Period {i}: ✅ {result['solve_time']:.3f}s")
        else:
            if i < WINDOW_SIZE + 9:
                print(f"  Period {i}: ❌ Failed")

        if (i + 1) % 10 == 0:
            avg_time = np.mean(gurobi_times) if gurobi_times else 0
            print(f"  ... {i - WINDOW_SIZE + 2}/{n_periods} periods (avg: {avg_time:.3f}s)")

    print()
    print("Running cuOpt test...")
    print("⚠️  Monitor GPU usage: nvidia-smi -l 1")
    print()

    cuopt_success = 0
    cuopt_times = []

    for i in range(WINDOW_SIZE - 1, WINDOW_SIZE - 1 + n_periods):
        window = df.iloc[i - WINDOW_SIZE + 1:i + 1]
        result = solve_with_cuopt(window, k_max)
        cuopt_results.append(result)

        if result['success']:
            cuopt_success += 1
            cuopt_times.append(result['solve_time'])
            if i < WINDOW_SIZE + 9:
                print(f"  Period {i}: ✅ {result['solve_time']:.3f}s")
        else:
            if i < WINDOW_SIZE + 9:
                error_msg = result.get('error', result.get('status', 'Unknown'))
                print(f"  Period {i}: ❌ {error_msg}")

        if (i + 1) % 10 == 0:
            avg_time = np.mean(cuopt_times) if cuopt_times else 0
            print(f"  ... {i - WINDOW_SIZE + 2}/{n_periods} periods (avg: {avg_time:.3f}s)")

    print()
    print("="*80)
    print("  RESULTS")
    print("="*80)
    print()

    # Gurobi stats
    print("Gurobi (CPU-based):")
    print(f"  Success rate: {gurobi_success}/{n_periods} ({100*gurobi_success/n_periods:.1f}%)")
    if gurobi_times:
        print(f"  Average time: {np.mean(gurobi_times):.4f}s")
        print(f"  Median time:  {np.median(gurobi_times):.4f}s")
        print(f"  Std dev:      {np.std(gurobi_times):.4f}s")
        print(f"  Min/Max:      {np.min(gurobi_times):.4f}s / {np.max(gurobi_times):.4f}s")
    print()

    # cuOpt stats
    print("cuOpt (GPU-based):")
    print(f"  Success rate: {cuopt_success}/{n_periods} ({100*cuopt_success/n_periods:.1f}%)")
    if cuopt_times:
        print(f"  Average time: {np.mean(cuopt_times):.4f}s")
        print(f"  Median time:  {np.median(cuopt_times):.4f}s")
        print(f"  Std dev:      {np.std(cuopt_times):.4f}s")
        print(f"  Min/Max:      {np.min(cuopt_times):.4f}s / {np.max(cuopt_times):.4f}s")
    print()

    # Comparison
    if gurobi_times and cuopt_times:
        speedup = np.mean(gurobi_times) / np.mean(cuopt_times)
        print("="*80)
        print("  COMPARISON")
        print("="*80)
        print()
        if speedup > 1:
            print(f"  cuOpt is {speedup:.2f}x FASTER than Gurobi")
        else:
            print(f"  Gurobi is {1/speedup:.2f}x FASTER than cuOpt")
        print()

        print(f"  Time difference: {abs(np.mean(gurobi_times) - np.mean(cuopt_times)):.4f}s per period")
        print(f"  Total time saved over {n_periods} periods: {abs(np.sum(gurobi_times) - np.sum(cuopt_times)):.2f}s")
        print()

    # Reliability comparison
    print("="*80)
    print("  RELIABILITY")
    print("="*80)
    print()
    print(f"  Gurobi: {100*gurobi_success/n_periods:.1f}% success rate")
    print(f"  cuOpt:  {100*cuopt_success/n_periods:.1f}% success rate")
    print()

    if gurobi_success == n_periods and cuopt_success == n_periods:
        print("  ✅ Both solvers are 100% reliable")
    elif gurobi_success > cuopt_success:
        print(f"  ⚠️  Gurobi is more reliable (+{gurobi_success - cuopt_success} successful solves)")
    elif cuopt_success > gurobi_success:
        print(f"  ⚠️  cuOpt is more reliable (+{cuopt_success - gurobi_success} successful solves)")

    print()
    print("="*80)

    return {
        'gurobi': {'success': gurobi_success, 'times': gurobi_times, 'results': gurobi_results},
        'cuopt': {'success': cuopt_success, 'times': cuopt_times, 'results': cuopt_results}
    }

if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 2:
        N_STOCKS = int(sys.argv[1])
    if len(sys.argv) >= 3:
        K_MAX = int(sys.argv[2])
    if len(sys.argv) >= 4:
        N_PERIODS = int(sys.argv[3])

    results = run_comparison(N_STOCKS, K_MAX, N_PERIODS)
