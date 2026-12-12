#!/usr/bin/env python3
"""
Export Omega Portfolio Optimization to MPS format
With binary variables (z) ordered FIRST
"""

import os
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
import pandas as pd
import numpy as np

# Model parameters
DELTA = 0.5
TAU = 0.001
LOW = 0.01
UP = 0.4
REQUIRED_RETURN = 0.0001
p_1 = p_2 = 0.0025

def create_omega_problem_z_first(returns_df, window_size=1200):
    """
    Create Omega problem with z variables FIRST

    Variable order:
    1. z[0..N-1]      (binary)
    2. w[0..N-1]      (continuous)
    3. l_p[0..N-1]    (continuous)
    4. l_m[0..N-1]    (continuous)
    5. ita[0..T-1]    (continuous)
    6. psi            (continuous)
    """
    print(f"Creating Omega problem with Z variables FIRST...")

    # Extract window data
    returns_window = returns_df.iloc[:window_size]
    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T, N = returns_array.shape

    print(f"  Stocks (N): {N}")
    print(f"  Periods (T): {T}")

    # Create model
    problem = Problem(f"Omega_Z_First")

    # STEP 1: Add binary variables FIRST (z)
    print("  Adding z variables (binary) first...")
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}')
         for i in range(N)]

    # STEP 2: Add continuous variables (w, l_p, l_m, ita, psi)
    print("  Adding continuous variables...")
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'w_{i}')
         for i in range(N)]
    l_p = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'l_p_{i}')
         for i in range(N)]
    l_m = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f'l_m_{i}')
         for i in range(N)]
    ita = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'ita_{t}')
           for t in range(T)]
    psi = problem.addVariable(vtype=CONTINUOUS, name='psi')

    print("  Setting objective...")
    # Objective
    problem.setObjective(
        psi - sum((p_1 * l_p[i] + p_2 * l_m[i]) for i in range(N)),
        sense=MAXIMIZE
    )

    print("  Adding constraints...")
    # Constraints
    # 1. Budget
    problem.addConstraint(
        sum((w[i] + p_1 * l_p[i] - p_2 * l_m[i]) for i in range(N)) == 1,
        name='budget'
    )

    # 2. Minimum return
    problem.addConstraint(
        sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name='min_return'
    )

    # 3. Buy-in thresholds
    for i in range(N):
        problem.addConstraint(w[i] >= LOW * z[i], name=f'buy_in_lower_{i}')
        problem.addConstraint(w[i] <= UP * z[i], name=f'buy_in_upper_{i}')

    # 4. Downside constraints
    for t in range(T):
        port_return_t = sum(returns_array[t, i] * w[i] for i in range(N))
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f'downside_{t}')

    # 5. Omega constraint
    avg_port_return = sum(avg_returns[i] * w[i] for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / T * sum(ita[t] for t in range(T)) >= psi,
        name='omega'
    )

    print("✓ Problem created")
    print(f"  Total variables: {N*4 + T + 1}")
    print(f"    - Binary (z): {N}")
    print(f"    - Continuous: {N*3 + T + 1}")
    print(f"  Total constraints: {2 + N*2 + T + 1}")

    return problem

def export_to_mps(problem, output_file):
    """Export problem to MPS format"""
    print(f"\nExporting to MPS: {output_file}")

    try:
        # cuOpt's MPS export method
        problem.writeMPS(output_file)
        print(f"✓ MPS file exported successfully")

        # Verify file
        import os
        size = os.path.getsize(output_file)
        print(f"  File size: {size:,} bytes ({size/1024/1024:.2f} MB)")

        # Check variable order in MPS
        print("\n  Checking variable order in MPS...")
        with open(output_file, 'r') as f:
            in_columns = False
            var_count = 0
            first_vars = []

            for line in f:
                if line.startswith('COLUMNS'):
                    in_columns = True
                    continue
                elif line.startswith('RHS'):
                    break

                if in_columns and line.strip() and not line.startswith(' '):
                    parts = line.split()
                    if len(parts) >= 2:
                        var_name = parts[0]
                        if var_count < 10:  # Show first 10 variables
                            first_vars.append(var_name)
                        var_count += 1

            print(f"  Total variables in MPS: {var_count}")
            print(f"  First 10 variables: {first_vars[:10]}")

            # Check if z variables are first
            z_first = all(v.startswith('z_') for v in first_vars[:5]) if len(first_vars) >= 5 else False
            if z_first:
                print("  ✓ Binary variables (z) are FIRST in MPS file!")
            else:
                print("  ⚠ Warning: Binary variables may not be first")

        return True

    except Exception as e:
        print(f"✗ Error exporting MPS: {e}")
        return False

def main():
    import sys

    # Load data
    data_file = sys.argv[1] if len(sys.argv) > 1 else 'nvidia_issue_mre/synthetic_russell3000_30y_daily.csv'
    window_size = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
    output_file = sys.argv[3] if len(sys.argv) > 3 else f'omega_z_first_{window_size}d.mps'

    print("="*80)
    print("Export Omega Portfolio to MPS (Z variables FIRST)")
    print("="*80)
    print(f"Data file: {data_file}")
    print(f"Window size: {window_size} periods")
    print(f"Output MPS: {output_file}")
    print()

    # Load data
    print(f"Loading data...")
    df = pd.read_csv(data_file, index_col=0, parse_dates=True)
    print(f"  Data shape: {df.shape[0]} periods × {df.shape[1]} stocks\n")

    # Create problem with z first
    problem = create_omega_problem_z_first(df, window_size)

    # Export to MPS
    success = export_to_mps(problem, output_file)

    print()
    print("="*80)
    if success:
        print("✓ Export completed successfully!")
        print(f"\nMPS file: {output_file}")
        print("\nYou can now solve with:")
        print(f"  cuopt_cli {output_file}")
    else:
        print("✗ Export failed")
    print("="*80)

    return 0 if success else 1

if __name__ == "__main__":
    main()
