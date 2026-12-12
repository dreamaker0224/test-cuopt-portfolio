#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization with Cardinality and Buy-in Thresholds
Using PuLP for modeling and cuOpt as solver (NVIDIA GPU-accelerated)

Based on NVIDIA cuOpt official PuLP integration examples:
https://github.com/NVIDIA/cuopt-examples/tree/main/PuLP_integration_example

Model:
    Minimize: MAD = (1/T) * Σ_t d_t

    Subject to:
    - d_t >= Σ_i (r_it - μ_i) * w_i,  ∀t
    - d_t >= -Σ_i (r_it - μ_i) * w_i,  ∀t
    - Σ_i μ_i * w_i >= R_min (minimum return)
    - Σ_i w_i = 1 (budget)
    - Σ_i z_i <= K (cardinality)
    - L * z_i <= w_i <= U * z_i,  ∀i (buy-in thresholds)
    - z_i ∈ {0,1}, w_i >= 0
"""

import pulp as pl
import pandas as pd
import numpy as np
import time
import sys
import os
from datetime import datetime

# Parameters
WINDOW_SIZES = {
    '1d': 7,
    '1w': 35,
    '1m': 147,
    '3m': 441,
    '1y': 1764
}

# Model parameters
K_MAX = 50              # Maximum number of assets in portfolio (cardinality)
L_MIN = 0.01           # Minimum position size (buy-in threshold)
U_MAX = 0.15           # Maximum position size
REQUIRED_RETURN = 0.0001  # Minimum required return

DATA_FILE = '../../../datasets/sp500_2y_hourly_returns.csv'

def load_data():
    """Load S&P 500 hourly returns data"""
    # Try multiple possible paths
    possible_paths = [
        DATA_FILE,
        'datasets/sp500_2y_hourly_returns.csv',  # Docker workspace
        '../datasets/sp500_2y_hourly_returns.csv',
    ]

    data_path = None
    for path in possible_paths:
        if os.path.exists(path):
            data_path = path
            break

    if data_path is None:
        raise FileNotFoundError(f"Could not find data file. Tried: {possible_paths}")

    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path, index_col=0, parse_dates=True)
    print(f"Data loaded: {df.shape} ({df.shape[0]} periods × {df.shape[1]} stocks)")
    return df

def calculate_avg_returns(returns_window):
    """Calculate average returns for the window"""
    return returns_window.mean(axis=0).values

def solve_mad_period_pulp_cuopt(period_idx, returns_window, stock_names):
    """
    Solve MAD portfolio optimization for a single period using PuLP + cuOpt

    Args:
        period_idx: Period index
        returns_window: DataFrame of returns for the window
        stock_names: List of stock names

    Returns:
        dict: Results including weights, objective value, solve time
    """
    start_time = time.time()

    try:
        # Data preparation
        avg_returns = calculate_avg_returns(returns_window)
        returns_array = returns_window.values
        T, N = returns_array.shape

        # Create model
        model = pl.LpProblem(f"MAD_period_{period_idx}", pl.LpMinimize)

        # Decision variables
        w = pl.LpVariable.dicts('w', range(N), lowBound=0, upBound=U_MAX, cat='Continuous')
        z = pl.LpVariable.dicts('z', range(N), lowBound=0, upBound=1, cat='Integer')  # Changed from Binary to Integer
        d = pl.LpVariable.dicts('d', range(T), lowBound=0, cat='Continuous')

        # Objective: Minimize MAD
        model += pl.lpSum([d[t] for t in range(T)]) / T, "MAD_objective"

        # Constraints
        # 1. Budget constraint
        model += pl.lpSum([w[i] for i in range(N)]) == 1, "budget"

        # 2. Minimum return constraint
        model += pl.lpSum([avg_returns[i] * w[i] for i in range(N)]) >= REQUIRED_RETURN, "min_return"

        # 3. Cardinality constraint
        model += pl.lpSum([z[i] for i in range(N)]) <= K_MAX, "cardinality"

        # 4. Buy-in thresholds: L * z_i <= w_i <= U * z_i
        for i in range(N):
            model += w[i] >= L_MIN * z[i], f"buy_in_lower_{i}"
            model += w[i] <= U_MAX * z[i], f"buy_in_upper_{i}"

        # 5. Absolute deviation constraints
        for t in range(T):
            portfolio_deviation = pl.lpSum([
                (returns_array[t, i] - avg_returns[i]) * w[i]
                for i in range(N)
            ])
            model += d[t] >= portfolio_deviation, f"dev_pos_{t}"
            model += d[t] >= -portfolio_deviation, f"dev_neg_{t}"

        # Solve using cuOpt (NVIDIA GPU-accelerated solver)
        # Based on official NVIDIA cuOpt PuLP integration examples
        solver = pl.CUOPT(msg=0)
        status = model.solve(solver)

        solve_time = time.time() - start_time

        # Check solution status
        if status != pl.LpStatusOptimal:
            return {
                'period': period_idx,
                'status': pl.LpStatus[status],
                'solve_time': solve_time,
                'error': f'Non-optimal status: {pl.LpStatus[status]}'
            }

        # Extract solution
        weights = np.array([w[i].varValue if w[i].varValue is not None else 0.0 for i in range(N)])
        selected = np.array([z[i].varValue if z[i].varValue is not None else 0.0 for i in range(N)])

        # Calculate portfolio metrics
        portfolio_return = np.sum(avg_returns * weights)
        mad_value = pl.value(model.objective)
        num_assets = int(np.sum(selected > 0.5))

        results = {
            'period': period_idx,
            'status': 'Optimal',
            'solve_time': solve_time,
            'objective': mad_value,
            'return': portfolio_return,
            'num_assets': num_assets,
            'weights': weights,
            'selected': selected
        }

        return results

    except Exception as e:
        solve_time = time.time() - start_time
        return {
            'period': period_idx,
            'status': 'error',
            'solve_time': solve_time,
            'error': str(e)
        }

def run_optimization(window_name, window_size, output_dir=None):
    """Run MAD optimization for all periods with sliding window"""

    # Determine output directory
    if output_dir is None:
        # Try multiple possible paths
        if os.path.exists('/workspace/results'):
            output_dir = '/workspace/results'  # Docker workspace
        elif os.path.exists('results'):
            output_dir = 'results'
        else:
            output_dir = '../../../results/pulp/MAD'
    """Run MAD optimization for all periods with sliding window"""

    print("=" * 80)
    print(f"  Mean Absolute Deviation Portfolio Optimization - PuLP + cuOpt")
    print(f"  Window: {window_name} ({window_size} periods)")
    print(f"  Using NVIDIA cuOpt GPU-accelerated solver")
    print("=" * 80)
    print()

    # Load data
    returns_df = load_data()
    stock_names = returns_df.columns.tolist()
    total_periods = len(returns_df)

    print(f"Total periods available: {total_periods}")
    print(f"Window size: {window_size}")
    print(f"Number of optimization periods: {total_periods - window_size + 1}")
    print()

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Storage for results
    all_results = []
    successful_periods = 0
    failed_periods = 0

    print("Starting optimization...")
    print()

    overall_start = time.time()

    # Sliding window optimization
    for period_idx in range(window_size - 1, total_periods):
        window_start = period_idx - window_size + 1
        window_end = period_idx + 1
        returns_window = returns_df.iloc[window_start:window_end]

        result = solve_mad_period_pulp_cuopt(period_idx, returns_window, stock_names)
        all_results.append(result)

        if result['status'] == 'Optimal':
            successful_periods += 1
            if successful_periods % 100 == 0:
                elapsed = time.time() - overall_start
                avg_time = elapsed / successful_periods
                remaining = (total_periods - window_size + 1) - successful_periods
                eta = remaining * avg_time
                print(f"Period {period_idx}: {successful_periods} solved, "
                      f"avg={avg_time:.3f}s, ETA={eta:.1f}s")
        else:
            failed_periods += 1
            print(f"Period {period_idx}: FAILED - {result.get('error', 'Unknown error')}")

    overall_time = time.time() - overall_start

    # Print summary
    print()
    print("=" * 80)
    print("  Optimization Complete")
    print("=" * 80)
    print(f"Total periods solved: {successful_periods} / {total_periods - window_size + 1}")
    print(f"Failed periods: {failed_periods}")
    print(f"Success rate: {100.0 * successful_periods / (total_periods - window_size + 1):.2f}%")
    print(f"Total time: {overall_time:.2f} seconds ({overall_time/60:.2f} minutes)")
    if successful_periods > 0:
        print(f"Average time per period: {overall_time/successful_periods:.4f} seconds")
    print()

    # Save results to Excel
    if successful_periods > 0:
        # Prepare data for Excel
        result_data = []
        for result in all_results:
            if result['status'] == 'Optimal':
                row = {
                    'period': result['period'],
                    'solve_time': result['solve_time'],
                    'MAD': result['objective'],
                    'return': result['return'],
                    'num_assets': result['num_assets']
                }
                # Add weights for each stock
                for i, stock in enumerate(stock_names):
                    row[f'w_{stock}'] = result['weights'][i]
                result_data.append(row)

        results_df = pd.DataFrame(result_data)

        # Generate output filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(output_dir, f'mad_pulp_cuopt_{window_name}_{timestamp}.xlsx')

        results_df.to_excel(output_file, index=False)
        print(f"Results saved to: {output_file}")

        # Print statistics
        print()
        print("Portfolio Statistics:")
        print(f"  Average MAD: {results_df['MAD'].mean():.6f}")
        print(f"  Average Return: {results_df['return'].mean():.6f}")
        print(f"  Average # Assets: {results_df['num_assets'].mean():.1f}")
        print(f"  # Assets Range: {results_df['num_assets'].min():.0f} - {results_df['num_assets'].max():.0f}")

    return all_results

def main():
    if len(sys.argv) < 2:
        print("Usage: python mad_pulp_cuopt_correct.py <window_name>")
        print("  window_name: 1d, 1w, 1m, 3m, 1y")
        sys.exit(1)

    window_name = sys.argv[1]

    if window_name not in WINDOW_SIZES:
        print(f"Invalid window name: {window_name}")
        print(f"Valid options: {list(WINDOW_SIZES.keys())}")
        sys.exit(1)

    window_size = WINDOW_SIZES[window_name]

    print("=" * 80)
    print("  PuLP + cuOpt Integration")
    print("  Based on: https://github.com/NVIDIA/cuopt-examples")
    print("=" * 80)
    print()

    results = run_optimization(window_name, window_size)

    return results

if __name__ == "__main__":
    main()
