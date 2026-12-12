#!/usr/bin/env python3
"""
單 period 求解器 - 30年日資料專用（軟約束版本）
使用 subprocess 隔離執行，避免 GPU 記憶體累積
支援 prev_weights，但使用軟約束（不等式 + epsilon）避免 ParseError

策略：將嚴格等式約束改為軟約束
  原版: w_plus[i] == prev_w_plus[i] + w_buying[i] - w_selling[i]
  軟約束: prev - epsilon <= w_plus[i] <= prev + epsilon
  允許 0.1% 的偏差，避免數值不穩定導致的 SIGSEGV 崩潰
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
    print("Usage: python solve_single_period_daily.py <period_idx> <window_size> [prev_weights_json]")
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
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001
STEP = 20  # Rebalancing every 20 days
NUM_THREADS = 10

# 軟約束參數：允許 0.1% 的偏差
EPSILON = 0.001  # 允許 prev_weights 有 0.1% 的調整空間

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
    problem = Problem(f"omega_daily_p{PERIOD_IDX}")

    # Decision Variables
    buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1,
                                    name=f"buy_pos_{i}") for i in range(N)]
    short_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1,
                                      name=f"short_pos_{i}") for i in range(N)]

    w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                   name=f"w_plus_{i}") for i in range(N)]
    w_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                    name=f"w_minus_{i}") for i in range(N)]

    w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                     name=f"w_buying_{i}") for i in range(N)]
    w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                      name=f"w_selling_{i}") for i in range(N)]
    w_shortsell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                        name=f"w_shortsell_{i}") for i in range(N)]
    w_repurchase = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP,
                                         name=f"w_repurchase_{i}") for i in range(N)]

    ita = [problem.addVariable(vtype=CONTINUOUS, lb=0,
                               name=f"ita_{t}") for t in range(T)]
    psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

    model_build_time = time.time() - model_start

    # Objective Function
    transaction_costs = sum(
        TS1 * w_buying[i] + TS2 * w_selling[i] +
        TS3 * w_shortsell[i] + TS4 * w_repurchase[i]
        for i in range(N)
    )

    objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
    problem.setObjective(objective, sense=MAXIMIZE)

    # Constraints
    # 1. Capital constraint
    problem.addConstraint(
        sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1,
        name="capital"
    )

    # 2. Minimum return
    problem.addConstraint(
        sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    # 3. Position bounds
    for i in range(N):
        problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
        problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")
        problem.addConstraint(w_minus[i] >= LOW * short_pos[i], name=f"w_minus_lower_{i}")
        problem.addConstraint(w_minus[i] <= UP * short_pos[i], name=f"w_minus_upper_{i}")

    # 4. Mutual exclusion
    for i in range(N):
        problem.addConstraint(buy_pos[i] + short_pos[i] <= 1, name=f"mutex_{i}")

    # 5. Period linkage (if prev_weights provided) - 軟約束版本
    if prev_weights is not None:
        try:
            prev_w_plus = np.array(prev_weights['w_plus'])
            prev_w_minus = np.array(prev_weights['w_minus'])

            # 清理極小值，避免數值不穩定
            prev_w_plus[prev_w_plus < 1e-8] = 0
            prev_w_minus[prev_w_minus < 1e-8] = 0

            # 使用軟約束（不等式 + epsilon）代替嚴格等式
            # 允許 +/- epsilon 的偏差，避免數值不穩定導致 ParseError
            for i in range(N):
                # w_plus[i] 應該接近 prev_w_plus[i] + w_buying[i] - w_selling[i]
                # 但允許 +/- EPSILON 的偏差
                problem.addConstraint(
                    w_plus[i] >= prev_w_plus[i] + w_buying[i] - w_selling[i] - EPSILON,
                    name=f"link_plus_lower_{i}"
                )
                problem.addConstraint(
                    w_plus[i] <= prev_w_plus[i] + w_buying[i] - w_selling[i] + EPSILON,
                    name=f"link_plus_upper_{i}"
                )

                # w_minus[i] 同樣處理
                problem.addConstraint(
                    w_minus[i] >= prev_w_minus[i] + w_shortsell[i] - w_repurchase[i] - EPSILON,
                    name=f"link_minus_lower_{i}"
                )
                problem.addConstraint(
                    w_minus[i] <= prev_w_minus[i] + w_shortsell[i] - w_repurchase[i] + EPSILON,
                    name=f"link_minus_upper_{i}"
                )
        except Exception as e:
            # 如果 prev_weights 格式錯誤，忽略並繼續
            pass

    # 6. Omega constraints for each time point
    returns_array = returns_window.values
    for t in range(T):
        port_return_t = sum(
            returns_array[t, i] * (w_plus[i] - w_minus[i])
            for i in range(N)
        )
        problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_lower_{t}")

    # 7. Main Omega constraint
    avg_port_return = sum(
        avg_returns[i] * (w_plus[i] - w_minus[i])
        for i in range(N)
    )

    problem.addConstraint(
        DELTA * (avg_port_return - TAU) - (1 - DELTA) / WINDOW_SIZE * sum(ita[t] for t in range(T)) >= psi,
        name="omega_main"
    )

    # Solve
    solve_start = time.time()
    settings = SolverSettings()
    settings.set_parameter("time_limit", 300)  # 5 minutes
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    problem.solve(settings)
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    # Extract results
    status = problem.Status.name

    if status in ["Optimal", "TimeLimit", "FeasibleFound"]:
        w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
        w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])
        net_weights = w_plus_vals - w_minus_vals

        portfolio_return = np.sum(avg_returns * net_weights)
        market_value = np.sum(w_plus_vals) + np.sum(w_minus_vals)
        num_long = int(np.sum(w_plus_vals > 1e-6))
        num_short = int(np.sum(w_minus_vals > 1e-6))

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
            'num_short': num_short,
            'w_plus': w_plus_vals.tolist(),
            'w_minus': w_minus_vals.tolist()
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
