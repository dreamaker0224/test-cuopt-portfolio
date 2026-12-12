#!/usr/bin/env python3
"""
Simple test script for cuOpt portfolio optimization
Tests a small subset to verify GPU acceleration works
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time

print("=" * 80)
print("cuOpt Portfolio Optimization - Test Run")
print("=" * 80)

# Test parameters
TEST_STOCKS = 50  # Use 50 stocks for quick test
TEST_PERIODS = 10  # Optimize 10 periods
WINDOW = 7  # 7-hour window

# Load data
print(f"\nLoading data...")
df = pd.read_csv('datasets/sp500_2y_hourly_returns.csv', index_col=0, parse_dates=True)

# Reduce to test size
df = df.iloc[:, :TEST_STOCKS]
print(f"Using {df.shape[1]} stocks, {df.shape[0]} periods")

# Run test optimization
print(f"\nRunning {TEST_PERIODS} test optimizations with {WINDOW}-period window...")
print("-" * 80)

total_start = time.time()
success_count = 0

for period_idx in range(TEST_PERIODS):
    try:
        # Get window
        returns_window = df.iloc[period_idx:period_idx+WINDOW]
        avg_returns = returns_window.mean(axis=0).values
        N = len(avg_returns)
        T = len(returns_window)

        # Create problem
        problem = Problem(f"test_{period_idx}")

        # Variables
        w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=1, name=f"w_{i}")
                  for i in range(N)]

        # Simple objective: maximize expected return
        problem.setObjective(sum(avg_returns[i] * w_plus[i] for i in range(N)),
                           sense=MAXIMIZE)

        # Constraint: weights sum to 1
        problem.addConstraint(sum(w_plus) == 1, name="budget")

        # Solve
        iter_start = time.time()
        settings = SolverSettings()
        settings.set_parameter("time_limit", 30)

        problem.solve(settings)
        solve_time = time.time() - iter_start

        if problem.Status.name == "Optimal":
            success_count += 1
            obj_val = problem.ObjValue
            print(f"Period {period_idx+1:2d}: ✓ Optimal, Obj={obj_val:.6f}, Time={solve_time:.3f}s")
        else:
            print(f"Period {period_idx+1:2d}: ✗ Status={problem.Status.name}")

    except Exception as e:
        print(f"Period {period_idx+1:2d}: ✗ Error: {e}")

total_time = time.time() - total_start

print("-" * 80)
print(f"\nTest Summary:")
print(f"  Success: {success_count}/{TEST_PERIODS}")
print(f"  Total time: {total_time:.2f}s")
print(f"  Avg time/period: {total_time/TEST_PERIODS:.3f}s")

if success_count == TEST_PERIODS:
    print(f"\n✓ All tests passed! cuOpt GPU is working correctly.")
    print(f"  You can now run full optimizations with batch_run_parallel.sh")
else:
    print(f"\n⚠ Some tests failed. Check error messages above.")

print("=" * 80)
