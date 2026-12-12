#!/usr/bin/env python3
"""
cuOpt 失敗診斷腳本 - 添加詳細的錯誤追蹤和日誌
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import os
import sys
import traceback
import gc
import resource

# 配置
WINDOW_NAME = "1d_debug"
PERIOD = 7
MAX_PERIODS = 200  # 只測試 200 期來診斷問題

# 參數
DELTA = 0.5
TAU = 0.001
TS1 = TS2 = TS3 = TS4 = 0.0025
LOW = 0.01
UP = 1.0
MARGIN = 1.0
REQUIRED_RETURN = 0.00001

DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
OUTPUT_FILE = f'results/cuopt/testing/omega_cuopt_{WINDOW_NAME}.xlsx'
DEBUG_LOG = f'results/cuopt/testing/{WINDOW_NAME}_debug.log'

# 創建輸出目錄
os.makedirs('results/cuopt/testing', exist_ok=True)

# 設置詳細日誌
def log(message):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_line = f"[{timestamp}] {message}"
    print(log_line)
    with open(DEBUG_LOG, 'a') as f:
        f.write(log_line + '\n')

# 記憶體監控
def log_memory():
    try:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        mem_mb = usage.ru_maxrss / 1024  # KB to MB on Linux
        log(f"Memory: Process MaxRSS={mem_mb:.1f}MB")
    except Exception as e:
        log(f"Memory monitoring error: {e}")

# 開始
log("=" * 80)
log("cuOpt 失敗診斷 - 詳細追蹤模式")
log("=" * 80)

# 加載數據
log(f"Loading data from {DATA_FILE}...")
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
log(f"Data loaded: {df.shape} ({df.shape[0]} periods × {df.shape[1]} stocks)")

stock_names = df.columns.tolist()
N = len(stock_names)
M = len(df)

num_periods = min(MAX_PERIODS, M - PERIOD)
log(f"Will optimize {num_periods} periods for diagnosis")
log_memory()

# Helper function
def calculate_avg_returns(returns_window):
    return returns_window.mean(axis=0).values

# 優化函數（添加詳細錯誤處理）
def solve_omega_period_debug(period_idx, returns_window, prev_weights=None):
    """帶詳細診斷的優化函數"""

    log(f"\n{'='*60}")
    log(f"Period {period_idx + 1}/{num_periods}")
    log(f"{'='*60}")

    start_time = time.time()

    try:
        # 計算平均收益
        avg_returns = calculate_avg_returns(returns_window)
        T = len(returns_window)

        log(f"Window size: {T} periods, {N} stocks")
        log(f"Avg returns range: [{avg_returns.min():.6f}, {avg_returns.max():.6f}]")

        # 創建模型
        model_start = time.time()
        log("Creating optimization problem...")
        problem = Problem(f"omega_period_{period_idx}")

        # 添加變數
        log("Adding variables...")
        buy_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"buy_pos_{i}")
                   for i in range(N)]
        short_pos = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"short_pos_{i}")
                     for i in range(N)]
        w_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_plus_{i}")
                  for i in range(N)]
        w_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_minus_{i}")
                   for i in range(N)]
        w_buying = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_buying_{i}")
                    for i in range(N)]
        w_selling = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_selling_{i}")
                     for i in range(N)]
        w_shortsell = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_shortsell_{i}")
                       for i in range(N)]
        w_repurchase = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=UP, name=f"w_repurchase_{i}")
                        for i in range(N)]
        ita = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"ita_{t}")
               for t in range(T)]
        psi = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, name="psi")

        total_vars = len(buy_pos) + len(short_pos) + len(w_plus) + len(w_minus) + \
                     len(w_buying) + len(w_selling) + len(w_shortsell) + len(w_repurchase) + \
                     len(ita) + 1
        log(f"Variables created: {total_vars}")
        log_memory()

        model_build_time = time.time() - model_start

        # 設置目標函數
        log("Setting objective function...")
        transaction_costs = sum(
            TS1 * w_buying[i] + TS2 * w_selling[i] +
            TS3 * w_shortsell[i] + TS4 * w_repurchase[i]
            for i in range(N)
        )
        objective = psi - sum(w_minus[i] for i in range(N)) - transaction_costs
        problem.setObjective(objective, sense=MAXIMIZE)

        # 添加約束
        log("Adding constraints...")
        constraint_count = 0

        # Capital constraint
        problem.addConstraint(
            sum(w_plus[i] + MARGIN * w_minus[i] for i in range(N)) + transaction_costs == 1,
            name="capital"
        )
        constraint_count += 1

        # Minimum return
        problem.addConstraint(
            sum(avg_returns[i] * (w_plus[i] - w_minus[i]) for i in range(N)) >= REQUIRED_RETURN,
            name="min_return"
        )
        constraint_count += 1

        # Position bounds
        for i in range(N):
            problem.addConstraint(w_plus[i] >= LOW * buy_pos[i], name=f"w_plus_lower_{i}")
            problem.addConstraint(w_plus[i] <= UP * buy_pos[i], name=f"w_plus_upper_{i}")
            problem.addConstraint(w_minus[i] >= LOW * short_pos[i], name=f"w_minus_lower_{i}")
            problem.addConstraint(w_minus[i] <= UP * short_pos[i], name=f"w_minus_upper_{i}")
            constraint_count += 4

        # Mutual exclusion
        for i in range(N):
            problem.addConstraint(buy_pos[i] + short_pos[i] <= 1, name=f"mutex_{i}")
            constraint_count += 1

        # Period linkage
        if prev_weights is not None:
            for i in range(N):
                problem.addConstraint(
                    w_plus[i] == prev_weights['w_plus'][i] + w_buying[i] - w_selling[i],
                    name=f"link_plus_{i}"
                )
                problem.addConstraint(
                    w_minus[i] == prev_weights['w_minus'][i] + w_shortsell[i] - w_repurchase[i],
                    name=f"link_minus_{i}"
                )
                constraint_count += 2

        # Omega constraints
        returns_array = returns_window.values
        for t in range(T):
            port_return_t = sum(
                returns_array[t, i] * (w_plus[i] - w_minus[i])
                for i in range(N)
            )
            problem.addConstraint(ita[t] + port_return_t >= TAU, name=f"ita_lower_{t}")
            constraint_count += 1

        # Main Omega constraint
        avg_port_return = sum(
            avg_returns[i] * (w_plus[i] - w_minus[i])
            for i in range(N)
        )
        problem.addConstraint(
            DELTA * (avg_port_return - TAU) - (1 - DELTA) / PERIOD * sum(ita[t] for t in range(T)) >= psi,
            name="omega_main"
        )
        constraint_count += 1

        log(f"Constraints added: {constraint_count}")
        log_memory()

        # 求解
        log("Starting solve...")
        solve_start = time.time()

        settings = SolverSettings()
        settings.set_parameter("time_limit", 300)

        try:
            problem.solve(settings)
            solve_time = time.time() - solve_start

            status = problem.Status.name
            log(f"Solve completed: Status={status}, Time={solve_time:.2f}s")

            if status == "Optimal":
                # 提取結果
                w_plus_vals = np.array([w_plus[i].getValue() for i in range(N)])
                w_minus_vals = np.array([w_minus[i].getValue() for i in range(N)])
                net_weights = w_plus_vals - w_minus_vals

                portfolio_return = np.sum(avg_returns * net_weights)

                log(f"Solution: Obj={problem.ObjValue:.6f}, Return={portfolio_return:.6f}")
                log(f"Positions: Long={np.sum(w_plus_vals > 1e-6)}, Short={np.sum(w_minus_vals > 1e-6)}")

                results = {
                    'status': 'optimal',
                    'objective': problem.ObjValue,
                    'solve_time': solve_time,
                    'total_time': time.time() - start_time
                }
            else:
                log(f"WARNING: Non-optimal status: {status}")
                results = {'status': status, 'solve_time': solve_time}

        except Exception as e:
            log(f"ERROR during solve: {type(e).__name__}: {str(e)}")
            log(f"Traceback:\n{traceback.format_exc()}")
            results = {'status': 'error', 'error': str(e)}

        # 清理記憶體
        del problem
        gc.collect()
        log_memory()

        return results

    except Exception as e:
        log(f"FATAL ERROR in solve_omega_period_debug: {type(e).__name__}: {str(e)}")
        log(f"Traceback:\n{traceback.format_exc()}")
        log_memory()
        return {'status': 'fatal_error', 'error': str(e)}

# 主循環
log("\n" + "=" * 80)
log("Starting optimization loop with detailed diagnostics")
log("=" * 80)

results = []
prev_weights = None
overall_start = time.time()
failure_count = 0

try:
    for period_idx in range(num_periods):
        start_idx = period_idx
        end_idx = start_idx + PERIOD

        if end_idx >= M:
            break

        returns_window = df.iloc[start_idx:end_idx]

        # 執行優化
        result = solve_omega_period_debug(period_idx, returns_window, prev_weights)
        results.append(result)

        # 檢查是否失敗
        if result['status'] not in ['optimal', 'Optimal']:
            failure_count += 1
            log(f"⚠️  Failure #{failure_count}: Status={result['status']}")

            if failure_count >= 3:
                log(f"❌ Stopping after {failure_count} consecutive failures")
                break
        else:
            failure_count = 0  # 重置失敗計數
            # 更新前期權重
            # Note: 簡化版，實際需要提取完整權重
            prev_weights = None  # 暫時不用期間連結

        # 每 10 期強制垃圾回收
        if (period_idx + 1) % 10 == 0:
            log("Forcing garbage collection...")
            gc.collect()
            log_memory()

except KeyboardInterrupt:
    log("\n⚠️  Interrupted by user")
except Exception as e:
    log(f"\n❌ FATAL ERROR in main loop: {type(e).__name__}: {str(e)}")
    log(f"Traceback:\n{traceback.format_exc()}")

total_time = time.time() - overall_start

# 總結
log("\n" + "=" * 80)
log("DIAGNOSIS SUMMARY")
log("=" * 80)
log(f"Total periods attempted: {len(results)}")
log(f"Successful: {sum(1 for r in results if r.get('status') == 'optimal')}")
log(f"Failed: {sum(1 for r in results if r.get('status') != 'optimal')}")
log(f"Total time: {total_time:.2f}s ({total_time/60:.2f} minutes)")
log_memory()

# 錯誤統計
error_types = {}
for r in results:
    status = r.get('status', 'unknown')
    if status != 'optimal':
        error_types[status] = error_types.get(status, 0) + 1

if error_types:
    log("\nError breakdown:")
    for error_type, count in error_types.items():
        log(f"  {error_type}: {count}")

log("\n" + "=" * 80)
log(f"Detailed log saved to: {DEBUG_LOG}")
log("=" * 80)
