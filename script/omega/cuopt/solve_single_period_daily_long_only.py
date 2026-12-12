#!/usr/bin/env python3
"""
單 period 求解器 - 30年日資料專用（Long-Only 版本）
使用 subprocess 隔離執行，避免 GPU 記憶體累積
支援 prev_weights，使用嚴格等式約束

Long-Only 修改:
  - 移除 w_minus (short positions)
  - 移除 short_pos, w_shortsell, w_repurchase 變數
  - 簡化為純多頭策略
  - 使用原始等式約束: w_plus[i] == prev_w_plus[i] + w_buying[i] - w_selling[i]
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import json
import sys

# ============================================================================
# Parse Command Line Arguments
# ============================================================================
if len(sys.argv) < 3:
    print("Usage: python solve_single_period_daily_long_only.py <period_idx> <window_size> [prev_weights_json]")
    sys.exit(1)

PERIOD_IDX = int(sys.argv[1])  # 0-based period index
WINDOW_SIZE = int(sys.argv[2])  # Window size in days
PREV_WEIGHTS_JSON = sys.argv[3] if len(sys.argv) > 3 else None

# Parse prev_weights if provided
prev_weights = None
if PREV_WEIGHTS_JSON:
    try:
        prev_weights = json.loads(PREV_WEIGHTS_JSON)
    except Exception as e:
        # 如果解析失敗，繼續但不使用 prev_weights
        pass

# ============================================================================
# Parameters
# ============================================================================
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = 0.0025  # Only buying and selling transaction costs (no short sell costs)
LOW = 0.01
UP = 0.4  # Changed from 1.0 to 0.4 (maximum 40% position size)
REQUIRED_RETURN = 0.00001
STEP = 20  # Rebalancing every 20 days
NUM_THREADS = 10

# Data file
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

# ============================================================================
# Load Data
# ============================================================================
try:
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)

    stock_names = df.columns.tolist()
    N = len(stock_names)
    M = len(df)

    # Calculate window indices
    start_idx = PERIOD_IDX * STEP
    end_idx = start_idx + WINDOW_SIZE

    if end_idx >= M:
        result = {
            'period': PERIOD_IDX,
            'window_size': WINDOW_SIZE,
            'status': 'OutOfBounds',
            'success': False,
            'error': f'Window end {end_idx} exceeds data length {M}'
        }
        print(json.dumps(result))
        sys.exit(0)

    # Extract training window
    returns_window = df.iloc[start_idx:end_idx]
    avg_returns = returns_window.mean(axis=0).values
    T = len(returns_window)

except Exception as e:
    result = {
        'period': PERIOD_IDX,
        'window_size': WINDOW_SIZE,
        'status': 'DataLoadError',
        'success': False,
        'error': str(e),
        'error_type': type(e).__name__
    }
    print(json.dumps(result))
    sys.exit(1)

# ============================================================================
# Build and Solve Model
# ============================================================================
start_time = time.time()

try:
    # Create model
    model_start = time.time()
    problem = Problem(f"omega_daily_long_only_p{PERIOD_IDX}")

    # Decision Variables (Long-Only)
    buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1,
                                    name=f"buy_pos_{i}") for i in range(N)]

    w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                   name=f"w_plus_{i}") for i in range(N)]

    w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                     name=f"w_buying_{i}") for i in range(N)]
    w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                      name=f"w_selling_{i}") for i in range(N)]

    ita = [problem.addVariable(vtype=CONTINUOUS, lb=0,
                               name=f"ita_{t}") for t in range(T)]
    psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

    model_build_time = time.time() - model_start

    # Objective Function (Long-Only)
    transaction_costs = sum(
        TS1 * w_buying[i] + TS2 * w_selling[i]
        for i in range(N)
    )

    objective = psi - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    # Constraints
    # 1. Capital constraint (Long-Only)
    problem.addConstraint(
        sum(w_plus[i] for i in range(N)) + transaction_costs == 1,
        name="capital"
    )

    # 2. Minimum return (Long-Only)
    problem.addConstraint(
        sum(avg_returns[i] * w_plus[i] for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    # 3. Position bounds (Long-Only)
    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")

    # 4. Period linkage (if prev_weights provided) - 不等式約束版本 (Long-Only)
    if prev_weights is not None:
        try:
            prev_w_plus = np.array(prev_weights['w_plus'])

            # 清理極小值，避免數值不穩定
            prev_w_plus[prev_w_plus < 1e-8] = 0

            # 使用不等式約束（>= 和 <=）代替等式
            for i in range(N):
                # w_plus[i] >= prev_w_plus[i] + w_buying[i] - w_selling[i]
                problem.addConstraint(
                    w_plus[i] >= prev_w_plus[i] + w_buying[i] - w_selling[i],
                    name=f"link_plus_lower_{i}"
                )
                # w_plus[i] <= prev_w_plus[i] + w_buying[i] - w_selling[i]
                problem.addConstraint(
                    w_plus[i] <= prev_w_plus[i] + w_buying[i] - w_selling[i],
                    name=f"link_plus_upper_{i}"
                )
        except Exception as e:
            # 如果 prev_weights 格式錯誤，忽略並繼續
            pass

    # 5. Omega constraints for each time point (Long-Only)
    returns_array = returns_window.values
    for t in range(T):
        port_return_t = sum(
            returns_array[t, i] * w_plus[i]
            for i in range(N)
        )
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_lower_{t}")

    # 6. Main Omega constraint (Long-Only)
    avg_port_return = sum(
        avg_returns[i] * w_plus[i]
        for i in range(N)
    )

    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / WINDOW_SIZE * sum(ita[t] for t in range(T)) >= psi,
        name="omega_main"
    )

    # Solve
    solve_start = time.time()
    settings = SolverSettings()
    settings.set_parameter("time_limit", 180)  # 3 minutes
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    problem.solve(settings)
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    # Extract results
    status = problem.Status.name

    if status in ["Optimal", "TimeLimit", "FeasibleFound"]:
        w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])

        portfolio_return = np.sum(avg_returns * w_plus_vals)
        market_value = np.sum(w_plus_vals)
        num_long = int(np.sum(w_plus_vals > 1e-6))

        result = {
            'period': PERIOD_IDX,
            'window_size': WINDOW_SIZE,
            'status': status,
            'success': True,
            'time': round(solve_time, 3),
            'total_time': round(total_time, 3),
            'model_build_time': round(model_build_time, 3),
            'objective': float(problem.ObjValue),
            'return': float(portfolio_return),
            'market_value': float(market_value),
            'num_long': num_long,
            'num_short': 0,  # Always 0 for long-only
            'w_plus': w_plus_vals.tolist(),
            'w_minus': [0.0] * N  # All zeros for compatibility
        }
    else:
        result = {
            'period': PERIOD_IDX,
            'window_size': WINDOW_SIZE,
            'status': status,
            'success': False,
            'time': round(solve_time, 3),
            'total_time': round(total_time, 3),
            'error': f'Solver returned status: {status}'
        }

    print(json.dumps(result))

except Exception as e:
    result = {
        'period': PERIOD_IDX,
        'window_size': WINDOW_SIZE,
        'status': 'Error',
        'success': False,
        'error': str(e),
        'error_type': type(e).__name__
    }
    print(json.dumps(result))
    sys.exit(1)
