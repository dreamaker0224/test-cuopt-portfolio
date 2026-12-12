#!/usr/bin/env python3
"""
單一 Period 求解器 - 可配置 Window Size 版本
支持不同的時間窗口大小測試
"""

import sys
import json
from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time

def solve_period(period, window_size, prev_weights_json=None):
    """
    求解單一 period

    Args:
        period: period 編號 (1-based)
        window_size: 時間窗口大小（periods 數量）
        prev_weights_json: 前一個 period 的權重 (JSON string)

    Returns:
        dict: 包含求解結果的字典
    """
    # Configuration
    MAX_STOCKS = 50
    NUM_THREADS = 4

    # Parameters
    DELTA = 0.5
    TAU = 0.001
    TS1 = TS2 = TS3 = TS4 = 0.0025
    LOW = 0.01
    UP = 1.0
    MARGIN = 1.0
    REQUIRED_RETURN = 0.00001

    # Load data
    DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
    df = df.iloc[:, :MAX_STOCKS]
    N = len(df.columns)
    stock_names = df.columns.tolist()

    period_idx = period - 1

    # Get data with specified window size
    start_idx = period_idx
    end_idx = start_idx + window_size

    # Check if we have enough data
    if end_idx > len(df):
        return {
            'period': period,
            'window_size': window_size,
            'status': 'InsufficientData',
            'time': 0,
            'success': False,
            'error': f'Not enough data: need {end_idx}, have {len(df)}'
        }

    returns_window = df.iloc[start_idx:end_idx]
    avg_returns = returns_window.mean(axis=0).values
    returns_array = returns_window.values
    T = len(returns_window)

    # Parse previous weights
    prev_weights = None
    if prev_weights_json:
        try:
            prev_data = json.loads(prev_weights_json)
            prev_weights = {
                'w_plus': np.array(prev_data['w_plus']),
                'w_minus': np.array(prev_data['w_minus'])
            }
        except:
            pass

    # Build problem
    problem = Problem(f"period_{period}_w{window_size}")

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

    # Objective
    transaction_costs = sum(TS1 * w_buying[i] + TS2 * w_selling[i] +
                           TS3 * w_shortsell[i] + TS4 * w_repurchase[i] for i in range(N))
    objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    # Constraints
    problem.addConstraint(
        sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1
    )
    problem.addConstraint(
        sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN
    )

    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i])
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i])
        problem.addConstraint(w_minus[i] >= LOW * short_pos[i])
        problem.addConstraint(w_minus[i] <= UP * short_pos[i])
        problem.addConstraint(buy_pos[i] + short_pos[i] <= 1)

    if prev_weights is not None:
        for i in range(N):
            problem.addConstraint(
                w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i]
            )
            problem.addConstraint(
                w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i]
            )

    for t in range(T):
        port_return_t = sum(returns_array[t, i] * (w_plus[i] - w_minus[i]) for i in range(N))
        problem.addConstraint(ita[t] + port_return_t >= TAU)

    avg_port_return = sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N))
    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / window_size * sum(ita[t] for t in range(T)) >= psi
    )

    # Solve
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    # Suppress cuOpt verbose output (both stdout and stderr)
    import os
    import io
    old_stdout = sys.stdout
    old_stderr = sys.stderr

    try:
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()

        start_time = time.time()
        problem.solve(settings)
        solve_time = time.time() - start_time

        # Restore stdout and stderr
        sys.stdout = old_stdout
        sys.stderr = old_stderr

        status = problem.Status.name

        result = {
            'period': period,
            'window_size': window_size,
            'status': status,
            'time': solve_time,
            'success': True
        }

        if status in ['Optimal', 'FeasibleFound']:
            w_plus_vals = [w_plus[i].getValue() for i in range(N)]
            w_minus_vals = [w_minus[i].getValue() for i in range(N)]

            result.update({
                'objective': problem.ObjValue,
                'w_plus': w_plus_vals,
                'w_minus': w_minus_vals,
                'return': float(np.sum(avg_returns * (np.array(w_plus_vals) - np.array(w_minus_vals)))),
                'num_long': int(np.sum(np.array(w_plus_vals) > 1e-6)),
                'num_short': int(np.sum(np.array(w_minus_vals) > 1e-6))
            })

        return result

    except Exception as e:
        # Restore stdout and stderr if redirected
        sys.stdout = old_stdout
        sys.stderr = old_stderr

        return {
            'period': period,
            'window_size': window_size,
            'status': 'Error',
            'time': 0,
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__
        }


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(json.dumps({'error': 'Usage: solve_single_period_flexible.py <period> <window_size> [prev_weights_json]'}))
        sys.exit(1)

    period = int(sys.argv[1])
    window_size = int(sys.argv[2])
    prev_weights_json = sys.argv[3] if len(sys.argv) > 3 else None

    result = solve_period(period, window_size, prev_weights_json)

    # Output as JSON
    print(json.dumps(result))
