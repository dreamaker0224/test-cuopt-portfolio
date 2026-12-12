#!/usr/bin/env python3
"""
Mean-CVaR Portfolio Optimization (Gurobi)
滑動窗口測試 - 參照 Russell 3000 數據

Model (從 Mean-CVaR.png):
    Minimize: Σ μ_i w_i - λ(ζ + 1/((1-α)T) Σ u_t)

    Subject to:
    (1.2) u_t + Σ r_ti w_i + ζ >= 0, ∀t = 1,2,...,T
    (1.3) Σ μ_i w_i >= r_min
    (1.4) Σ w_i = 1
    (1.5) 0.01 <= w_i <= 0.4, i = 1,2,...,N
    (1.6) w_i >= 0, u_t >= 0

Parameters:
    λ (lambda): 風險厭惡係數 = 0.5
    α (alpha): CVaR 置信水平 = 0.95
    r_min: 最低回報要求 = 0.0001 (0.01%)
    U: 最大權重 = 0.4
    w_i: 權重範圍 = [0, 0.4] (允許 0 持倉)
"""

import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import numpy as np
import time
import sys
import os
from datetime import datetime
from pathlib import Path

# Window sizes
WINDOW_SIZES = {
    '60d': 60,
    '120d': 120,
    '240d': 240,
    '600d': 600,
    '1200d': 1200,
}

# Model parameters
LAMBDA = 0.5          # 風險厭惡係數
ALPHA = 0.95          # CVaR 置信水平
LOW = 0.01            # 最小權重
UP = 0.4              # 最大權重
REQUIRED_RETURN = 0.0001  # 0.01% minimum return
TIME_LIMIT = 1800     # 30 minutes
NUM_THREADS = 19

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

def load_data():
    """Load Russell 3000 daily returns data"""
    print(f"載入數據: {DATA_FILE}")
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
    print(f"數據形狀: {df.shape} ({df.shape[0]} 期 × {df.shape[1]} 股票)")
    return df

def solve_mean_cvar_period(period_idx, returns_window, stock_names):
    """
    Solve Mean-CVaR optimization for a single period

    Args:
        period_idx: Period index
        returns_window: DataFrame of returns for the window
        stock_names: List of stock names

    Returns:
        dict: Results including weights, objective value, solve time
    """
    start_time = time.time()

    # Data preparation
    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T, N = returns_array.shape

    # Create model
    model_build_start = time.time()
    model = gp.Model(f"MeanCVaR_period_{period_idx}")
    model.setParam('OutputFlag', 1)
    model.setParam('TimeLimit', TIME_LIMIT)
    model.setParam('Threads', NUM_THREADS)
    model.setParam('DualReductions', 0)  # Disable dual reductions for diagnosis

    # Decision variables
    w = model.addVars(N, lb=0, ub=UP, vtype=GRB.CONTINUOUS, name='w')
    u = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='u')
    zeta = model.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='zeta')

    build_time = time.time() - model_build_start

    # Objective: Maximize E[R] - λ·CVaR
    # CVaR = ζ + 1/((1-α)T) Σu_t
    expected_return = gp.quicksum(avg_returns[i] * w[i] for i in range(N))
    cvar = zeta + (1.0 / ((1 - ALPHA) * T)) * gp.quicksum(u[t] for t in range(T))

    model.setObjective(expected_return - LAMBDA * cvar, GRB.MAXIMIZE)

    # Constraints
    # (1.2) u_t + Σ r_ti w_i + ζ >= 0, ∀t
    for t in range(T):
        portfolio_loss_t = gp.quicksum(returns_array[t, i] * w[i] for i in range(N))
        model.addConstr(u[t] + portfolio_loss_t + zeta >= 0, name=f'cvar_{t}')

    # (1.3) Minimum return constraint
    model.addConstr(
        gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name='min_return'
    )

    # (1.4) Budget constraint
    model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name='budget')

    # Solve
    model_update_start = time.time()
    model.update()
    model_update_time = time.time() - model_update_start

    solve_start = time.time()
    model.optimize()
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    # Extract results
    status_map = {
        GRB.OPTIMAL: 'Optimal',
        GRB.TIME_LIMIT: 'TimeLimit',
        GRB.INFEASIBLE: 'Infeasible',
        GRB.UNBOUNDED: 'Unbounded'
    }
    status = status_map.get(model.status, f'Status_{model.status}')

    result = {
        'period': period_idx,
        'status': status,
        'solve_time': solve_time,
        'build_time': build_time,
        'total_time': total_time,
        'variables': model.NumVars,
        'constraints': model.NumConstrs,
        'periods': T,
        'stocks': N
    }

    if model.status in [GRB.OPTIMAL, GRB.TIME_LIMIT] and model.SolCount > 0:
        try:
            w_vals = np.array([w[i].X for i in range(N)])

            # Check if we have a valid feasible solution
            has_solution = not np.any(np.isnan(w_vals)) and np.sum(w_vals) > 0.9

            if not has_solution:
                result['status'] = 'TimeLimit_NoFeasible' if status == 'TimeLimit' else status
                result['has_solution'] = False
                return result

            objective_value = model.objVal
            num_assets = int(np.sum(w_vals > 1e-6))
            max_weight = float(np.max(w_vals)) if N > 0 else 0
            portfolio_return = np.sum(avg_returns * w_vals)

            # Calculate CVaR
            zeta_val = zeta.X
            u_vals = np.array([u[t].X for t in range(T)])
            cvar_val = zeta_val + np.sum(u_vals) / ((1 - ALPHA) * T)

            result.update({
                'objective': float(objective_value),
                'expected_return': float(portfolio_return),
                'cvar': float(cvar_val),
                'var': float(zeta_val),
                'num_assets': num_assets,
                'max_weight': max_weight,
                'weights': w_vals,
                'has_solution': True
            })
        except Exception as e:
            result['error'] = str(e)
            result['has_solution'] = False

    return result

def run_optimization(window_name, window_size, output_dir=None):
    """Run Mean-CVaR optimization for single period test"""

    # Create output directory
    if output_dir is None:
        script_dir = Path(__file__).resolve().parent
        output_dir = script_dir.parent.parent.parent / 'results' / 'mean-cvar' / 'gurobi'

    os.makedirs(output_dir, exist_ok=True)

    # Open output file for logging
    output_file = Path(output_dir) / f"mean_cvar_gurobi_{window_name}.txt"

    with open(output_file, 'w', encoding='utf-8') as f:
        # Tee-like class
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

        # Redirect stdout and stderr
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        sys.stdout = Tee(f, original_stdout)
        sys.stderr = Tee(f, original_stderr)

        try:
            print("=" * 80)
            print(f"  Mean-CVaR Portfolio Optimization - Gurobi")
            print(f"  Window: {window_name} ({window_size} periods)")
            print("=" * 80)
            print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()

            # Load data
            df = load_data()
            stock_names = df.columns.tolist()
            N = len(stock_names)
            M = len(df)

            print(f"\n模型參數:")
            print(f"  股票數: {N}")
            print(f"  權重範圍: [0, {UP}]")
            print(f"  最低回報: {REQUIRED_RETURN}")
            print(f"  風險厭惡係數 λ: {LAMBDA}")
            print(f"  CVaR 置信水平 α: {ALPHA}")
            print(f"  時間限制: {TIME_LIMIT}s")
            print(f"  執行緒: {NUM_THREADS}")
            print()

            # Test single period (period 0)
            print(f"測試單期 (period 0)...")
            print()

            returns_window = df.iloc[0:window_size]

            try:
                result = solve_mean_cvar_period(0, returns_window, stock_names)

                # Print results
                print("=" * 80)
                print("結果")
                print("=" * 80)

                status = result['status']
                solve_time = result['solve_time']

                print(f"狀態: {status}")
                print(f"求解時間: {solve_time:.2f}s")
                print(f"建模時間: {result['build_time']:.2f}s")
                print(f"變數: {result['variables']}")
                print(f"約束: {result['constraints']}")

                # Check if solution found
                has_solution = result.get('has_solution', 'expected_return' in result)
                if not has_solution:
                    print(f"\n⚠️ 未找到可行解")
                elif 'expected_return' in result:
                    print(f"\n✓ 找到可行解")
                    print(f"目標值: {result['objective']:.8f}")
                    print(f"期望回報: {result['expected_return']:.6f}")
                    print(f"CVaR: {result['cvar']:.6f}")
                    print(f"VaR (ζ): {result['var']:.6f}")
                    print(f"資產數: {result['num_assets']}")
                    print(f"最大權重: {result['max_weight']:.4f}")

                if 'error' in result:
                    print(f"\n⚠️ 錯誤: {result['error']}")

            except Exception as e:
                print(f"✗ 測試失敗: {e}")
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
        print("Usage: python mean_cvar_gurobi.py <window_name>")
        print(f"  window_name: {list(WINDOW_SIZES.keys())}")
        sys.exit(1)

    window_name = sys.argv[1]

    if window_name not in WINDOW_SIZES:
        print(f"Invalid window name: {window_name}")
        print(f"Valid options: {list(WINDOW_SIZES.keys())}")
        sys.exit(1)

    window_size = WINDOW_SIZES[window_name]

    result = run_optimization(window_name, window_size)

    return result

if __name__ == "__main__":
    main()
