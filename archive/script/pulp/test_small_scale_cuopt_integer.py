#!/usr/bin/env python3
"""
MAD Portfolio Optimization - Small Scale Test for cuOpt with Integer Variables
Testing with Integer(0,1) variables to trigger GPU usage

Original: 473 stocks with Integer variables → CRASHED (72% GPU but segfault)
Test: 50, 100, 150 stocks with Integer variables → Find GPU-stable range
"""

import pulp as pl
import pandas as pd
import numpy as np
import time
import sys
import os
from datetime import datetime

# Test configurations
TEST_CONFIGS = {
    'small': {'stocks': 50, 'k_max': 20},
    'medium': {'stocks': 100, 'k_max': 30},
    'large': {'stocks': 150, 'k_max': 40},
}

# Model parameters
WINDOW_SIZE = 7  # 1d window
L_MIN = 0.01
U_MAX = 0.15
REQUIRED_RETURN = 0.0001

def load_and_select_data(n_stocks=50):
    """Load data and select top N stocks by trading volume"""
    possible_paths = [
        'datasets/sp500_2y_hourly_returns.csv',
        '../../../datasets/sp500_2y_hourly_returns.csv',
    ]

    data_path = None
    for path in possible_paths:
        if os.path.exists(path):
            data_path = path
            break

    if data_path is None:
        raise FileNotFoundError(f"Could not find data file")

    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path, index_col=0, parse_dates=True)

    # Select first N stocks
    selected_stocks = df.columns[:n_stocks].tolist()
    df_selected = df[selected_stocks]

    print(f"Selected {len(selected_stocks)} stocks from {len(df.columns)} total")
    print(f"Data shape: {df_selected.shape}")

    return df_selected, selected_stocks

def solve_mad_cuopt_integer(returns_window, k_max):
    """Solve MAD optimization with cuOpt using Integer(0,1) variables"""
    start_time = time.time()

    try:
        avg_returns = returns_window.mean(axis=0).values
        returns_array = returns_window.values
        T, N = returns_array.shape

        # Create model
        model = pl.LpProblem("MAD_integer", pl.LpMinimize)

        # Variables - Integer(0,1) to trigger GPU usage
        w = pl.LpVariable.dicts('w', range(N), lowBound=0, upBound=U_MAX, cat='Continuous')
        z = pl.LpVariable.dicts('z', range(N), lowBound=0, upBound=1, cat='Integer')  # Integer not Binary
        d = pl.LpVariable.dicts('d', range(T), lowBound=0, cat='Continuous')

        # Objective
        model += pl.lpSum([d[t] for t in range(T)]) / T

        # Constraints
        model += pl.lpSum([w[i] for i in range(N)]) == 1
        model += pl.lpSum([avg_returns[i] * w[i] for i in range(N)]) >= REQUIRED_RETURN
        model += pl.lpSum([z[i] for i in range(N)]) <= k_max

        for i in range(N):
            model += w[i] >= L_MIN * z[i]
            model += w[i] <= U_MAX * z[i]

        for t in range(T):
            portfolio_deviation = pl.lpSum([
                (returns_array[t, i] - avg_returns[i]) * w[i]
                for i in range(N)
            ])
            model += d[t] >= portfolio_deviation
            model += d[t] >= -portfolio_deviation

        # Solve with cuOpt
        solver = pl.CUOPT(msg=0)
        status = model.solve(solver)

        solve_time = time.time() - start_time

        if status == pl.LpStatusOptimal:
            weights = np.array([w[i].varValue or 0.0 for i in range(N)])
            selected = np.array([z[i].varValue or 0.0 for i in range(N)])

            return {
                'status': 'Optimal',
                'solve_time': solve_time,
                'objective': pl.value(model.objective),
                'return': np.sum(avg_returns * weights),
                'num_assets': int(np.sum(selected > 0.5)),
                'success': True
            }
        else:
            return {
                'status': pl.LpStatus[status],
                'solve_time': solve_time,
                'success': False
            }

    except Exception as e:
        return {
            'status': f'Error: {str(e)}',
            'solve_time': time.time() - start_time,
            'success': False,
            'error': str(e)
        }

def test_config(config_name, config):
    """Test a specific configuration"""
    print(f"\n{'='*80}")
    print(f"  Testing: {config_name.upper()} with INTEGER(0,1) variables")
    print(f"  Stocks: {config['stocks']}, K_MAX: {config['k_max']}")
    print(f"  Variable type: Integer(lowBound=0, upBound=1) → Should trigger GPU")
    print(f"{'='*80}\n")

    # Load data
    df, stock_names = load_and_select_data(config['stocks'])
    N = len(stock_names)

    # Problem size
    n_constraints = 3 + 2*N + 2*WINDOW_SIZE
    n_variables = 2*N + WINDOW_SIZE
    n_integers = N

    print(f"Problem size:")
    print(f"  Constraints: {n_constraints}")
    print(f"  Variables: {n_variables} ({n_integers} integers)")
    print(f"  Window size: {WINDOW_SIZE} periods")
    print()

    # Test 10 periods
    test_periods = 10
    results = []
    successful = 0
    crashed = 0

    print(f"Running {test_periods} test periods...")
    print(f"⚠️  Monitor GPU usage with: nvidia-smi -l 1\n")

    for period_idx in range(WINDOW_SIZE - 1, WINDOW_SIZE - 1 + test_periods):
        window_start = period_idx - WINDOW_SIZE + 1
        window_end = period_idx + 1
        returns_window = df.iloc[window_start:window_end]

        result = solve_mad_cuopt_integer(returns_window, config['k_max'])
        results.append(result)

        if result['success']:
            successful += 1
            print(f"  Period {period_idx}: ✅ {result['solve_time']:.3f}s "
                  f"(MAD={result['objective']:.6f}, Assets={result['num_assets']})")
        else:
            crashed += 1
            if 'error' in result:
                print(f"  Period {period_idx}: ❌ {result['status']}")
            else:
                print(f"  Period {period_idx}: ❌ {result['status']}")

    # Summary
    print(f"\n{'='*80}")
    print(f"  Summary for {config_name.upper()} (INTEGER VARIABLES)")
    print(f"{'='*80}")
    print(f"  Success rate: {successful}/{test_periods} ({100*successful/test_periods:.1f}%)")
    print(f"  Crashes: {crashed}")

    if successful > 0:
        avg_time = np.mean([r['solve_time'] for r in results if r['success']])
        print(f"  Average time: {avg_time:.3f}s per period")

        if successful == test_periods:
            print(f"  ✅ STABLE WITH GPU - Perfect for comparison!")
        elif successful >= test_periods * 0.8:
            print(f"  ⚠️  MOSTLY STABLE - Some GPU crashes")
        else:
            print(f"  ❌ UNSTABLE - Many GPU crashes")
    else:
        print(f"  ❌ FAILED - All GPU attempts crashed")

    return successful, crashed, results

def main():
    if len(sys.argv) < 2:
        print("Usage: python test_small_scale_cuopt_integer.py <config>")
        print(f"  config: {', '.join(TEST_CONFIGS.keys())}, or 'all'")
        sys.exit(1)

    config_name = sys.argv[1]

    print("="*80)
    print("  MAD Portfolio - cuOpt Integer Variables Test")
    print("  Finding GPU-stable problem size")
    print("="*80)
    print()
    print("Goal: Find size where Integer(0,1) triggers GPU AND is stable")
    print()
    print("Known results:")
    print("  • Binary variables + any size = 0% GPU ❌ (not acceptable)")
    print("  • Integer variables + 473 stocks = 72% GPU but crashed ❌")
    print("  • Integer variables + smaller size = ??? (testing now)")
    print()

    results_summary = {}

    if config_name == 'all':
        # Test all configurations
        for name, config in TEST_CONFIGS.items():
            success_count, crash_count, results = test_config(name, config)
            results_summary[name] = {
                'success_count': success_count,
                'crash_count': crash_count,
                'config': config
            }
            time.sleep(2)  # Brief pause between tests

        # Final summary
        print("\n" + "="*80)
        print("  FINAL SUMMARY - INTEGER VARIABLE TEST")
        print("="*80)
        print()
        print(f"  Config    Stocks  K_MAX  Success  Crashes  GPU Status")
        print(f"  {'─'*70}")

        best_config = None
        for name, summary in results_summary.items():
            config = summary['config']
            success = summary['success_count']
            crashes = summary['crash_count']
            rate = success / 10

            if rate == 1.0:
                status = "✅ STABLE + GPU"
                if best_config is None:
                    best_config = (name, config)
            elif rate >= 0.8:
                status = "⚠️  MOSTLY OK"
            else:
                status = "❌ UNSTABLE"

            print(f"  {name:8s}  {config['stocks']:3d}     {config['k_max']:2d}     {success:2d}/10    {crashes:2d}      {status}")

        print()
        if best_config:
            print("🎯 Recommendation for Gurobi vs cuOpt comparison:")
            print(f"  ✅ Use '{best_config[0]}' config ({best_config[1]['stocks']} stocks)")
            print(f"  ✅ Integer(0,1) variables ensure GPU usage")
            print(f"  ✅ 100% success rate ensures fair comparison")
            print()
            print("Next step: Run full comparison test with this configuration")
        else:
            print("⚠️  No fully stable configuration found")
            print("   May need to reduce problem size further or accept some instability")

    else:
        if config_name not in TEST_CONFIGS:
            print(f"Unknown config: {config_name}")
            print(f"Available: {', '.join(TEST_CONFIGS.keys())}, all")
            sys.exit(1)

        test_config(config_name, TEST_CONFIGS[config_name])

if __name__ == "__main__":
    main()
