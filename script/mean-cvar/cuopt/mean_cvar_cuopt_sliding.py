#!/usr/bin/env python3
"""
Mean-CVaR Portfolio Sliding Window - cuOpt
每 20 天 rebalancing 一次

Model: Max E[R] - λ·CVaR
"""

import os
os.environ.setdefault('CUDA_VISIBLE_DEVICES', '1')  # lab 機器預設 GPU 1；Colab 等環境可先設 0

import sys
import argparse
import pandas as pd
import numpy as np
import time
from datetime import datetime
from pathlib import Path
from cuopt.linear_programming.problem import Problem, CONTINUOUS, MAXIMIZE, LinearExpression
from cuopt.linear_programming.solver_settings import SolverSettings, SolverMethod, PDLPSolverMode
from cuopt.linear_programming.solver.solver_parameters import CUOPT_METHOD, CUOPT_PDLP_SOLVER_MODE

def solve_mean_cvar(returns_df, time_limit=1800):
    """
    Mean-CVaR 優化 - cuOpt

    Args:
        returns_df: DataFrame (T × N)
        time_limit: 求解時間限制（秒）

    Returns:
        dict: 求解結果
    """
    LAMBDA = 0.5
    ALPHA = 0.95
    W_MIN, W_MAX = 0.0, 0.4
    MIN_RETURN = 0.0001
    NUM_THREADS = 19

    non_zero_mask = (returns_df != 0).any(axis=0)
    returns_clean = returns_df.loc[:, non_zero_mask]

    if len(returns_clean.columns) == 0:
        return {'status': 'NoData', 'solve_time': 0, 'build_time': 0}

    stock_names = returns_clean.columns.tolist()
    N, T = len(stock_names), len(returns_clean)
    avg_returns = returns_clean.mean(axis=0).values
    returns_matrix = returns_clean.values

    model_start = time.time()
    try:
        problem = Problem("mean_cvar")
        w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX, name=f'w_{i}') for i in range(N)]
        # ζ (VaR) 是自由變數：cuOpt 預設 lb=0 會把 ζ 截在 0 以上，導致 CVaR 偏高
        zeta = problem.addVariable(vtype=CONTINUOUS, lb=-np.inf, name='zeta')
        u = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'u_{t}') for t in range(T)]

        # 目標函數：Max E[R] - λ·CVaR
        # CVaR = ζ + 1/((1-α)T) Σu_t
        expected_return = LinearExpression(w, avg_returns.tolist(), constant=0.0)
        cvar_expr = LinearExpression([zeta] + u, [1.0] + [1.0 / ((1 - ALPHA) * T)] * T, constant=0.0)
        
        # Combine: E[R] - λ·CVaR
        obj_vars = w + [zeta] + u
        obj_coeffs = avg_returns.tolist() + [-LAMBDA] + [-LAMBDA / ((1 - ALPHA) * T)] * T
        objective = LinearExpression(obj_vars, obj_coeffs, constant=0.0)
        
        problem.setObjective(objective, sense=MAXIMIZE)

        # 約束
        budget_expr = LinearExpression(w, [1.0] * N, constant=0.0)
        problem.addConstraint(budget_expr == 1, name='budget')

        return_expr = LinearExpression(w, avg_returns.tolist(), constant=0.0)
        problem.addConstraint(return_expr >= MIN_RETURN, name='min_return')

        for t in range(T):
            vars_list = [u[t], zeta] + w
            coeffs_list = [1.0, 1.0] + [returns_matrix[t, i] for i in range(N)]
            expr = LinearExpression(vars_list, coeffs_list, constant=0.0)
            problem.addConstraint(expr >= 0, name=f'cvar_{t}')

        build_time = time.time() - model_start

        settings = SolverSettings()
        settings.set_parameter(CUOPT_METHOD, SolverMethod.PDLP)
        settings.set_parameter(CUOPT_PDLP_SOLVER_MODE, PDLPSolverMode.Stable2)
        settings.set_parameter("time_limit", time_limit)
        settings.set_parameter("num_cpu_threads", NUM_THREADS)
        settings.set_parameter("log_to_console", 0)

        solve_start = time.time()
        problem.solve(settings)
        solve_time = time.time() - solve_start

        status = problem.Status.name

        if status in ["Optimal", "FeasibleFound", "PrimalFeasible"]:
            weights = np.array([w[i].getValue() for i in range(N)])
            zeta_value = zeta.getValue()
            full_weights = pd.Series(0.0, index=returns_df.columns)
            full_weights[stock_names] = weights

            portfolio_return = np.sum(avg_returns * weights)
            
            # 計算 CVaR
            u_vals = np.array([u[t].getValue() for t in range(T)])
            cvar_value = zeta_value + np.sum(u_vals) / ((1 - ALPHA) * T)

            try:
                obj_value = problem.ObjValue
            except:
                obj_value = portfolio_return - LAMBDA * cvar_value

            result = {
                'status': status,
                'solve_time': solve_time,
                'build_time': build_time,
                'objective': obj_value,
                'var': zeta_value,
                'cvar': cvar_value,
                'expected_return': portfolio_return,
                'num_assets': int(np.sum(weights > 1e-6)),
                'max_weight': float(np.max(weights)),
                'weights': full_weights.to_dict(),
            }

            return result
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


def run_sliding_window(data_file, window_size, dataset_name='russell3000', rebalance_days=20, time_limit=1800):
    print("=" * 80)
    print(f"Mean-CVaR Sliding Window - cuOpt (PDLP)")
    print("=" * 80)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"數據集: {dataset_name}")
    print(f"窗口大小: {window_size} 天")
    print(f"Rebalancing: 每 {rebalance_days} 天")
    print(f"時間限制: {time_limit} 秒")
    print(f"風險厭惡係數 λ: 0.5")
    print(f"CVaR 置信水平 α: 0.95")
    print()

    df = pd.read_csv(data_file, index_col=0, parse_dates=True)
    print(f"數據: {df.shape[0]} 天 × {df.shape[1]} 股票")

    total_days = len(df)
    num_periods = (total_days - window_size) // rebalance_days
    print(f"可執行期數: {num_periods}")
    print()

    results = []

    for period in range(num_periods):
        start_idx = period * rebalance_days
        end_idx = start_idx + window_size

        if end_idx > total_days:
            break

        returns_window = df.iloc[start_idx:end_idx]

        print(f"[{period+1}/{num_periods}] Period {period}: {returns_window.index[0].date()} ~ {returns_window.index[-1].date()}", end=" ")

        result = solve_mean_cvar(returns_window, time_limit)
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

    output_dir = Path(f'results/mean-cvar/{dataset_name}/cuopt')
    output_dir.mkdir(parents=True, exist_ok=True)

    window_name = f"{window_size}d"
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = output_dir / f"mean_cvar_cuopt_{window_name}_{timestamp}.xlsx"

    summary_data, weights_data = [], []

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
        print(f"  平均目標值: {success_df['objective'].mean():.6f}")
        print(f"  平均 CVaR: {success_df['cvar'].mean():.6f}")
        print(f"  平均回報: {success_df['expected_return'].mean():.6f} ({success_df['expected_return'].mean()*100:.4f}%)")
        print(f"  平均資產數: {success_df['num_assets'].mean():.1f}")

    print(f"\n結果: {output_file}")
    print(f"完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Mean-CVaR Sliding Window - cuOpt')
    parser.add_argument('window_size', type=int, help='窗口大小（天）')
    parser.add_argument('--dataset', choices=['sp500', 'russell3000'],
                       default='russell3000', help='數據集選擇')
    parser.add_argument('--rebalance_days', type=int, default=20,
                       help='Rebalancing 週期（天）')
    parser.add_argument('--time_limit', type=int, default=1800,
                       help='求解時間限制（秒）')
    
    args = parser.parse_args()

    DATASETS = {
        'sp500': 'datasets/sp500/sp500_30y_daily_returns.csv',
        'russell3000': 'datasets/russell3000/us_stocks_30y_daily_returns.csv',
    }

    data_file = DATASETS[args.dataset]

    run_sliding_window(
        data_file,
        args.window_size,
        dataset_name=args.dataset,
        rebalance_days=args.rebalance_days,
        time_limit=args.time_limit
    )
