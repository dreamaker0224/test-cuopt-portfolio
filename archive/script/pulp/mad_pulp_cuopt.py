#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization with Cardinality and Buy-in Thresholds
Using PuLP for modeling and cuOpt as solver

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
        z = pl.LpVariable.dicts('z', range(N), cat='Binary')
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

        # Write to MPS file for cuOpt
        mps_file = f"/tmp/mad_period_{period_idx}.mps"
        model.writeMPS(mps_file)

        # Try to solve with cuOpt through command line
        # Since PuLP doesn't have native cuOpt interface, we need to use cuOpt directly
        # This is a workaround - ideally we'd use cuOpt's Python API

        # For now, return error indicating PuLP + cuOpt integration is not straightforward
        solve_time = time.time() - start_time

        results = {
            'period': period_idx,
            'status': 'error: PuLP + cuOpt integration not directly supported',
            'solve_time': solve_time,
            'note': 'cuOpt requires native API, not compatible with PuLP standard interface'
        }

        # Clean up
        if os.path.exists(mps_file):
            os.remove(mps_file)

        return results

    except Exception as e:
        solve_time = time.time() - start_time
        return {
            'period': period_idx,
            'status': f'error: {str(e)}',
            'solve_time': solve_time
        }

def run_optimization(window_name, window_size, output_dir='../../../results/pulp/MAD'):
    """Run MAD optimization for all periods with sliding window"""

    print("=" * 80)
    print(f"  Mean Absolute Deviation Portfolio Optimization - PuLP + cuOpt")
    print(f"  Window: {window_name} ({window_size} periods)")
    print("=" * 80)
    print()

    print("⚠️  WARNING: PuLP + cuOpt Integration Issue")
    print("=" * 80)
    print()
    print("cuOpt 不支持通過 PuLP 標準接口調用。原因：")
    print()
    print("1. cuOpt 需要使用其原生 Python API")
    print("   - 必須使用 cuopt.linear_programming.Problem")
    print("   - 無法通過 PuLP 的標準求解器接口")
    print()
    print("2. PuLP 支持的求解器：")
    print("   ✓ Gurobi (通過 GUROBI_CMD)")
    print("   ✓ CPLEX (通過 CPLEX_CMD)")
    print("   ✓ CBC (通過 PULP_CBC_CMD)")
    print("   ✓ GLPK (通過 GLPK_CMD)")
    print("   ✗ cuOpt (無標準接口)")
    print()
    print("3. 可行的方案：")
    print("   - 方案 A: 使用 Native cuOpt API (已測試，失敗)")
    print("   - 方案 B: 使用 PuLP + Gurobi (已測試，成功)")
    print("   - 方案 C: 將 PuLP 模型轉為 MPS，手動用 cuOpt 讀取")
    print("            (複雜且不實用)")
    print()
    print("結論: PuLP + cuOpt 不是可行的組合")
    print("      建議使用 PuLP + Gurobi 或 Native cuOpt API")
    print()
    print("=" * 80)

    # Return empty results
    return []

def main():
    if len(sys.argv) < 2:
        print("Usage: python mad_pulp_cuopt.py <window_name>")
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
