#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization with Cardinality and Buy-in Thresholds
NVIDIA cuOpt Implementation

Model:
    Minimize: MAD = (1/T) * Σ_t (d⁺_t + d⁻_t)

    Subject to:
    - d⁺_t - d⁻_t = Σ_i (r_it - μ_i) * w_i,  ∀t  [EQUALITY constraint for numerical stability]
    - Σ_i μ_i * w_i >= R_min (minimum return)
    - Σ_i w_i = 1 (budget)
    - Σ_i z_i <= K (cardinality)
    - L * z_i <= w_i <= U * z_i,  ∀i (buy-in thresholds)
    - z_i ∈ {0,1}, w_i >= 0, d⁺_t >= 0, d⁻_t >= 0

Note: Using equality constraint (d⁺ - d⁻ = deviation) instead of inequality pair
      (d >= deviation, d >= -deviation) for numerical stability in cuOpt.
      See docs/MAD_CONSTRAINT_EQUIVALENCE_PROOF.md for mathematical proof.
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import sys
import os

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

    # Deviation variables - split into positive and negative parts for equality constraint
    d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_plus_{t}')
              for t in range(T)]
    d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_minus_{t}')
               for t in range(T)]

    # Objective: Minimize MAD = (1/T) * Σ(d⁺ + d⁻)
    objective = sum(d_plus[t] + d_minus[t] for t in range(T)) / T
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

    # 3. Cardinality constraint
    problem.addConstraint(
        sum(z[i] for i in range(N)) <= K_MAX,
        name='cardinality'
    )

    # 4. Buy-in thresholds
    for i in range(N):
        problem.addConstraint(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
        problem.addConstraint(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')

    # 5. Absolute deviation constraints (EQUALITY version for numerical stability)
    # Using d⁺ - d⁻ = deviation instead of d >= deviation, d >= -deviation
    # This avoids the numerical instability that causes segfault in cuOpt
    for t in range(T):
        portfolio_deviation = sum(
            (returns_array[t, i] - avg_returns[i]) * w[i]
            for i in range(N)
        )
        # Single equality constraint: d⁺[t] - d⁻[t] = portfolio_deviation
        # At optimum: d⁺ + d⁻ = |portfolio_deviation|
        problem.addConstraint(
            d_plus[t] - d_minus[t] == portfolio_deviation,
            name=f'dev_{t}'
        )

    # Solver settings
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)  # 5 minutes

    # Solve
    problem.solve(settings)

    solve_time = time.time() - start_time

    # Extract results
    status = problem.Status.name

    if status == "Optimal":
        weights = np.array([w[i].getValue() for i in range(N)])
        selections = np.array([z[i].getValue() for i in range(N)])
        num_assets = int(np.sum(selections > 0.5))
        portfolio_return = np.sum(avg_returns * weights)
        mad_value = problem.ObjValue

        results = {
            'period': period_idx,
            'status': 'optimal',
            'objective': mad_value,
            'portfolio_return': portfolio_return,
            'num_assets': num_assets,
            'solve_time': solve_time,
            'weights': weights,
            'selections': selections
        }
    else:
        results = {
            'period': period_idx,
            'status': f'non-optimal ({status})',
            'solve_time': solve_time
        }

    return results

def run_optimization(window_name, window_size, output_dir='../../../results/cuopt/MAD'):
    """Run MAD optimization for all periods with sliding window"""

    print("=" * 80)
    print(f"  Mean Absolute Deviation Portfolio Optimization - cuOpt")
    print(f"  Window: {window_name} ({window_size} periods)")
    print("=" * 80)
    print()

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Load data
    df = load_data()
    stock_names = df.columns.tolist()
    N = len(stock_names)
    M = len(df)

    print(f"\nModel parameters:")
    print(f"  Stocks: {N}")
    print(f"  Max assets (K): {K_MAX}")
    print(f"  Buy-in range: [{L_MIN}, {U_MAX}]")
    print(f"  Min return: {REQUIRED_RETURN}")
    print()

    num_periods = M - window_size
    print(f"Optimizing {num_periods} periods...")
    print()

    # Run optimization
    results = []
    overall_start = time.time()

    for period_idx in range(num_periods):
        start_idx = period_idx
        end_idx = start_idx + window_size

        if end_idx > M:
            break

        returns_window = df.iloc[start_idx:end_idx]

        try:
            # Solve for this period
            result = solve_mad_period(period_idx, returns_window, stock_names)
            results.append(result)

            # Progress update
            if (period_idx + 1) % 100 == 0 or period_idx == 0:
                elapsed = time.time() - overall_start
                avg_time = elapsed / (period_idx + 1)
                eta = avg_time * (num_periods - period_idx - 1)

                print(f"Period {period_idx + 1}/{num_periods} | "
                      f"Status: {result['status']} | "
                      f"Time: {result['solve_time']:.3f}s | "
                      f"ETA: {eta/60:.1f}min")

        except Exception as e:
            print(f"Period {period_idx + 1}: ERROR - {str(e)}")
            results.append({
                'period': period_idx,
                'status': f'error: {str(e)}',
                'solve_time': 0
            })
            # Continue to next period instead of stopping
            continue

    total_time = time.time() - overall_start

    # Summary
    print()
    print("=" * 80)
    print("  Optimization Summary")
    print("=" * 80)

    optimal_count = sum(1 for r in results if r['status'] == 'optimal')
    success_rate = optimal_count / len(results) * 100 if len(results) > 0 else 0

    print(f"Total periods: {len(results)}")
    print(f"Optimal solutions: {optimal_count} ({success_rate:.1f}%)")
    print(f"Total time: {total_time:.2f}s ({total_time/60:.2f} minutes)")
    if len(results) > 0:
        print(f"Average time per period: {total_time/len(results):.3f}s")

    # Save results to Excel
    output_file = f"{output_dir}/mad_cuopt_{window_name}.xlsx"

    if optimal_count > 0:
        # Create summary DataFrame
        summary_data = []
        for r in results:
            if r['status'] == 'optimal':
                summary_data.append({
                    'Period': r['period'],
                    'MAD': r['objective'],
                    'Return': r['portfolio_return'],
                    'Num_Assets': r['num_assets'],
                    'Solve_Time': r['solve_time']
                })

        summary_df = pd.DataFrame(summary_data)

        # Create weights DataFrame
        weights_data = []
        for r in results:
            if r['status'] == 'optimal':
                row_dict = {'Period': r['period']}
                for i, stock in enumerate(stock_names):
                    if r['weights'][i] > 1e-6:
                        row_dict[stock] = r['weights'][i]
                weights_data.append(row_dict)

        weights_df = pd.DataFrame(weights_data).fillna(0)

        # Write to Excel
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            weights_df.to_excel(writer, sheet_name='Weights', index=False)

        print(f"\nResults saved to: {output_file}")

        # Statistics
        print()
        print("Portfolio statistics:")
        print(f"  Average MAD: {summary_df['MAD'].mean():.6f}")
        print(f"  Average return: {summary_df['Return'].mean():.6f}")
        print(f"  Average number of assets: {summary_df['Num_Assets'].mean():.1f}")
        print(f"  Min/Max assets: {summary_df['Num_Assets'].min()}/{summary_df['Num_Assets'].max()}")
    else:
        print("\n⚠️ No optimal solutions found!")

    print()
    print("=" * 80)

    return results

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
