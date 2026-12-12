#!/usr/bin/env python3
"""CVaR Sliding Window - cuOpt with Warm Start"""

import os
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

import sys
import pandas as pd
import numpy as np
import time
from datetime import datetime
from pathlib import Path
from cuopt.linear_programming.problem import Problem, CONTINUOUS, MINIMIZE, LinearExpression
from cuopt.linear_programming.solver_settings import SolverSettings

def solve_cvar(returns_df, time_limit=600, warm_start_data=None):
    ALPHA = 0.95
    W_MIN, W_MAX = 0.0, 0.4
    MIN_RETURN = 0.0001
    NUM_THREADS = 10

    non_zero_mask = (returns_df != 0).any(axis=0)
    returns_clean = returns_df.loc[:, non_zero_mask]

    if len(returns_clean.columns) == 0:
        return {'status': 'NoData', 'solve_time': 0, 'build_time': 0, 'warm_start_data': None}

    stock_names = returns_clean.columns.tolist()
    N, T = len(stock_names), len(returns_clean)
    avg_returns = returns_clean.mean(axis=0).values
    returns_matrix = returns_clean.values

    model_start = time.time()
    try:
        problem = Problem("cvar")
        w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX, name=f'w_{i}') for i in range(N)]
        VaR = problem.addVariable(vtype=CONTINUOUS, name='VaR')
        u = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'u_{t}') for t in range(T)]

        obj_vars = [VaR] + u
        obj_coeffs = [1.0] + [1.0 / ((1 - ALPHA) * T)] * T
        objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
        problem.setObjective(objective, sense=MINIMIZE)

        budget_expr = LinearExpression(w, [1.0] * N, constant=0.0)
        problem.addConstraint(budget_expr == 1, name='budget')

        return_expr = LinearExpression(w, avg_returns.tolist(), constant=0.0)
        problem.addConstraint(return_expr >= MIN_RETURN, name='min_return')

        for t in range(T):
            vars_list = [u[t], VaR] + w
            coeffs_list = [1.0, 1.0] + [returns_matrix[t, i] for i in range(N)]
            expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
            problem.addConstraint(expr >= 0, name=f'cvar_{t}')

        build_time = time.time() - model_start

        # 設置 warm start
        if warm_start_data is not None:
            try:
                problem.warmstart_data = warm_start_data
            except Exception as e:
                pass  # 如果 warm start 失敗，繼續 cold start

        settings = SolverSettings()
        settings.set_parameter("time_limit", time_limit)
        settings.set_parameter("num_cpu_threads", NUM_THREADS)
        settings.set_parameter("log_to_console", 0)

        solve_start = time.time()
        problem.solve(settings)
        solve_time = time.time() - solve_start

        status = problem.Status.name

        # 獲取 warm start 數據供下次使用
        new_warm_start_data = None
        try:
            new_warm_start_data = problem.get_pdlp_warm_start_data()
        except:
            try:
                new_warm_start_data = problem.getWarmstartData()
            except:
                pass

        if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
            weights = np.array([w[i].getValue() for i in range(N)])
            var_value = VaR.getValue()
            full_weights = pd.Series(0.0, index=returns_df.columns)
            full_weights[stock_names] = weights

            portfolio_return = np.sum(avg_returns * weights)
            portfolio_losses = -returns_matrix @ weights
            var_empirical = np.quantile(portfolio_losses, ALPHA)
            cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= var_empirical])

            try:
                obj_value = problem.ObjValue
            except:
                u_values = np.array([u[t].getValue() for t in range(T)])
                obj_value = var_value + np.mean(u_values) / (1 - ALPHA)

            return {
                'status': status,
                'solve_time': solve_time,
                'build_time': build_time,
                'objective': obj_value,
                'var': var_value,
                'cvar': cvar_empirical,
                'expected_return': portfolio_return,
                'num_assets': int(np.sum(weights > 1e-6)),
                'max_weight': float(np.max(weights)),
                'weights': full_weights.to_dict(),
                'warm_start_data': new_warm_start_data,
                'used_warm_start': warm_start_data is not None,
            }
        else:
            return {
                'status': status,
                'solve_time': solve_time,
                'build_time': build_time,
                'warm_start_data': new_warm_start_data,
                'used_warm_start': warm_start_data is not None,
            }

    except Exception as e:
        return {
            'status': 'Error',
            'solve_time': time.time() - model_start,
            'build_time': 0.0,
            'error': str(e),
            'warm_start_data': None,
            'used_warm_start': False,
        }


def run_sliding_window(data_file, window_size, rebalance_days=20, time_limit=600):
    print("=" * 80)
    print(f"CVaR Sliding Window - cuOpt (WARM START) | Window: {window_size}d")
    print("=" * 80)
    print(f"開始: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    df = pd.read_csv(data_file, index_col=0, parse_dates=True)
    print(f"數據: {df.shape[0]}天 × {df.shape[1]}股")

    num_periods = (len(df) - window_size) // rebalance_days
    print(f"期數: {num_periods}")
    print(f"🔥 Warm Start: 啟用\n")

    results = []
    warm_start_data = None
    warm_start_hits = 0

    for period in range(num_periods):
        start_idx = period * rebalance_days
        end_idx = start_idx + window_size
        if end_idx > len(df):
            break

        returns_window = df.iloc[start_idx:end_idx]
        print(f"[{period+1}/{num_periods}] P{period}: {returns_window.index[0].date()}~{returns_window.index[-1].date()}", end=" ")

        result = solve_cvar(returns_window, time_limit, warm_start_data)
        result['period'] = period
        results.append(result)

        # 更新 warm start 數據供下次使用
        if result.get('warm_start_data') is not None:
            warm_start_data = result['warm_start_data']

        if result.get('used_warm_start'):
            warm_start_hits += 1

        if result['status'] in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
            ws_marker = "🔥" if result.get('used_warm_start') else "❄️"
            print(f"✓ {result['status']} ({result.get('solve_time',0):.2f}s, {result.get('num_assets',0)}資產) {ws_marker}")
        else:
            print(f"✗ {result['status']} ({result.get('solve_time',0):.2f}s)")

    # 保存
    output_dir = Path('results/cvar/sliding_window')
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"cvar_cuopt_warmstart_{window_size}d.xlsx"

    summary_data, weights_data = [], []
    for r in results:
        summary_data.append({
            'period': r['period'],
            'status': r['status'],
            'solve_time': r.get('solve_time', 0),
            'build_time': r.get('build_time', 0),
            'objective': r.get('objective', np.nan),
            'var': r.get('var', np.nan),
            'cvar': r.get('cvar', np.nan),
            'expected_return': r.get('expected_return', np.nan),
            'num_assets': r.get('num_assets', 0),
            'max_weight': r.get('max_weight', np.nan),
            'used_warm_start': r.get('used_warm_start', False),
        })
        if 'weights' in r:
            weight_row = {'period': r['period']}
            weight_row.update(r['weights'])
            weights_data.append(weight_row)

    summary_df = pd.DataFrame(summary_data)
    weights_df = pd.DataFrame(weights_data).fillna(0)

    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        weights_df.to_excel(writer, sheet_name='Weights', index=False)

    print(f"\n{'='*80}\n摘要\n{'='*80}")
    success_count = summary_df['status'].isin(['Optimal', 'FeasibleFound', 'PrimalFeasible']).sum()
    print(f"成功: {success_count}/{num_periods} ({success_count/num_periods*100:.1f}%)")
    print(f"Warm Start 使用: {warm_start_hits}/{num_periods} ({warm_start_hits/num_periods*100:.1f}%)")
    print(f"平均時間: {summary_df['solve_time'].mean():.3f}s")
    
    if warm_start_hits > 0:
        ws_df = summary_df[summary_df['used_warm_start'] == True]
        cold_df = summary_df[summary_df['used_warm_start'] == False]
        if len(ws_df) > 0 and len(cold_df) > 0:
            speedup = cold_df['solve_time'].mean() / ws_df['solve_time'].mean()
            print(f"Warm Start 加速: {speedup:.2f}x")
    
    print(f"結果: {output_file}")
    print(f"完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{'='*80}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cvar_cuopt_warmstart.py <window_size>")
        sys.exit(1)
    run_sliding_window('datasets/russell3000/us_stocks_30y_daily_returns.csv', int(sys.argv[1]), 20, 600)
