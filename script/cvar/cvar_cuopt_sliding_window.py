#!/usr/bin/env python3
"""
CVaR Portfolio Sliding Window - cuOpt
每 20 天 rebalancing 一次
"""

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

def solve_cvar(returns_df, time_limit=600):
    """
    CVaR 優化

    Args:
        returns_df: DataFrame (T × N)，每一列是一個股票的回報序列
        time_limit: 求解時間限制（秒）

    Returns:
        dict: 求解結果
    """
    ALPHA = 0.95
    W_MIN = 0.0
    W_MAX = 0.4
    MIN_RETURN = 0.0001
    NUM_THREADS = 10

    # 過濾零回報股票
    non_zero_mask = (returns_df != 0).any(axis=0)
    returns_clean = returns_df.loc[:, non_zero_mask]

    if len(returns_clean.columns) == 0:
        return {'status': 'NoData', 'solve_time': 0, 'build_time': 0}

    stock_names = returns_clean.columns.tolist()
    N = len(stock_names)
    T = len(returns_clean)

    avg_returns = returns_clean.mean(axis=0).values
    returns_matrix = returns_clean.values

    # 建模
    model_start = time.time()
    try:
        problem = Problem("cvar")

        # 變數：w (權重), VaR, u (scenario losses)
        w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX, name=f'w_{i}') for i in range(N)]
        VaR = problem.addVariable(vtype=CONTINUOUS, name='VaR')
        u = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'u_{t}') for t in range(T)]

        # 目標函數：minimize CVaR = VaR + (1/(1-α)·T) · Σu[t]
        obj_vars = [VaR] + u
        obj_coeffs = [1.0] + [1.0 / ((1 - ALPHA) * T)] * T
        objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
        problem.setObjective(objective, sense=MINIMIZE)

        # 約束
        # 1. Budget: Σw = 1
        budget_expr = LinearExpression(w, [1.0] * N, constant=0.0)
        problem.addConstraint(budget_expr == 1, name='budget')

        # 2. Minimum return: Σμ·w >= MIN_RETURN
        return_expr = LinearExpression(w, avg_returns.tolist(), constant=0.0)
        problem.addConstraint(return_expr >= MIN_RETURN, name='min_return')

        # 3. CVaR constraints: u[t] + VaR + Σr[t,i]·w[i] >= 0
        for t in range(T):
            vars_list = [u[t], VaR] + w
            coeffs_list = [1.0, 1.0] + [returns_matrix[t, i] for i in range(N)]
            expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
            problem.addConstraint(expr >= 0, name=f'cvar_{t}')

        build_time = time.time() - model_start

        # 求解
        settings = SolverSettings()
        settings.set_parameter("time_limit", time_limit)
        settings.set_parameter("num_cpu_threads", NUM_THREADS)
        settings.set_parameter("log_to_console", 0)

        solve_start = time.time()
        problem.solve(settings)
        solve_time = time.time() - solve_start

        status = problem.Status.name

        if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
            weights = np.array([w[i].getValue() for i in range(N)])
            var_value = VaR.getValue()

            # 創建完整權重向量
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
            }
        else:
            return {
                'status': status,
                'solve_time': solve_time,
                'build_time': build_time,
            }

    except Exception as e:
        return {
            'status': 'Error',
            'solve_time': time.time() - model_start,
            'build_time': 0.0,
            'error': str(e),
        }


def run_sliding_window(data_file, window_size, rebalance_days=20, time_limit=600):
    """執行滑動窗口優化"""
    print("=" * 80)
    print(f"CVaR Sliding Window - cuOpt")
    print("=" * 80)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"窗口大小: {window_size} 天")
    print(f"Rebalancing: 每 {rebalance_days} 天")
    print(f"時間限制: {time_limit} 秒")
    print()

    # 載入數據
    df = pd.read_csv(data_file, index_col=0, parse_dates=True)
    print(f"數據: {df.shape[0]} 天 × {df.shape[1]} 股票")

    # 計算期數
    total_days = len(df)
    num_periods = (total_days - window_size) // rebalance_days

    print(f"可執行期數: {num_periods}")
    print()

    # 執行所有期數
    results = []

    for period in range(num_periods):
        start_idx = period * rebalance_days
        end_idx = start_idx + window_size

        if end_idx > total_days:
            break

        returns_window = df.iloc[start_idx:end_idx]

        print(f"[{period+1}/{num_periods}] Period {period}: {returns_window.index[0].date()} ~ {returns_window.index[-1].date()}", end=" ")

        result = solve_cvar(returns_window, time_limit)
        result['period'] = period
        results.append(result)

        status = result['status']
        solve_time = result.get('solve_time', 0)

        if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
            obj = result.get('objective', 0)
            assets = result.get('num_assets', 0)
            print(f"✓ {status} ({solve_time:.2f}s, Obj={obj:.6f}, Assets={assets})")
        else:
            print(f"✗ {status} ({solve_time:.2f}s)")

    # 保存結果
    output_dir = Path('results/cvar/sliding_window')
    output_dir.mkdir(parents=True, exist_ok=True)

    window_name = f"{window_size}d"
    output_file = output_dir / f"cvar_cuopt_{window_name}.xlsx"

    # 整理成 DataFrame
    summary_data = []
    weights_data = []

    for r in results:
        summary_row = {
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
        }
        summary_data.append(summary_row)

        if 'weights' in r:
            weight_row = {'period': r['period']}
            weight_row.update(r['weights'])
            weights_data.append(weight_row)

    summary_df = pd.DataFrame(summary_data)
    weights_df = pd.DataFrame(weights_data).fillna(0)

    # 寫入 Excel
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        weights_df.to_excel(writer, sheet_name='Weights', index=False)

    print()
    print("=" * 80)
    print("執行摘要")
    print("=" * 80)

    success_count = summary_df['status'].isin(['Optimal', 'FeasibleFound', 'PrimalFeasible']).sum()
    avg_solve_time = summary_df['solve_time'].mean()
    avg_build_time = summary_df['build_time'].mean()

    print(f"成功率: {success_count}/{num_periods} ({success_count/num_periods*100:.1f}%)")
    print(f"平均求解時間: {avg_solve_time:.3f}s")
    print(f"平均構建時間: {avg_build_time:.3f}s")

    if success_count > 0:
        success_df = summary_df[summary_df['status'].isin(['Optimal', 'FeasibleFound', 'PrimalFeasible'])]
        print(f"\n解的質量:")
        print(f"  平均 CVaR: {success_df['cvar'].mean():.6f}")
        print(f"  平均回報: {success_df['expected_return'].mean():.6f} ({success_df['expected_return'].mean()*100:.4f}%)")
        print(f"  平均資產數: {success_df['num_assets'].mean():.1f}")

    print(f"\n結果: {output_file}")
    print(f"完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cvar_cuopt_sliding_window.py <window_size>")
        sys.exit(1)

    window_size = int(sys.argv[1])
    data_file = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

    run_sliding_window(data_file, window_size, rebalance_days=20, time_limit=600)
