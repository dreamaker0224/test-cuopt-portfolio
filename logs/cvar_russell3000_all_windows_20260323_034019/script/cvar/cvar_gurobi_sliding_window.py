#!/usr/bin/env python3
"""CVaR Sliding Window - Gurobi"""

import sys
import pandas as pd
import numpy as np
import time
import gurobipy as gp
from gurobipy import GRB
from datetime import datetime
from pathlib import Path

def solve_cvar(returns_df, time_limit=600):
    ALPHA = 0.95
    W_MIN, W_MAX = 0.0, 0.4
    MIN_RETURN = 0.0001
    NUM_THREADS = 10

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
        model = gp.Model("cvar")
        model.setParam('OutputFlag', 0)
        model.setParam('TimeLimit', time_limit)
        model.setParam('Threads', NUM_THREADS)

        w = model.addVars(N, lb=W_MIN, ub=W_MAX, vtype=GRB.CONTINUOUS, name='w')
        VaR = model.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='VaR')
        u = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name='u')
        model.update()

        model.setObjective(VaR + (1.0 / ((1 - ALPHA) * T)) * gp.quicksum(u[t] for t in range(T)), GRB.MINIMIZE)
        model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name='budget')
        model.addConstr(gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= MIN_RETURN, name='min_return')

        for t in range(T):
            portfolio_loss = -gp.quicksum(returns_matrix[t, i] * w[i] for i in range(N))
            model.addConstr(u[t] >= portfolio_loss - VaR, name=f'cvar_{t}')

        build_time = time.time() - model_start

        solve_start = time.time()
        model.optimize()
        solve_time = time.time() - solve_start

        status = model.status

        if status == GRB.OPTIMAL or (status == GRB.TIME_LIMIT and model.SolCount > 0):
            weights = np.array([w[i].X for i in range(N)])
            var_value = VaR.X
            full_weights = pd.Series(0.0, index=returns_df.columns)
            full_weights[stock_names] = weights

            portfolio_return = np.sum(avg_returns * weights)
            portfolio_losses = -returns_matrix @ weights
            var_empirical = np.quantile(portfolio_losses, ALPHA)
            cvar_empirical = np.mean(portfolio_losses[portfolio_losses >= var_empirical])

            obj_value = model.objVal
            status_name = "Optimal" if status == GRB.OPTIMAL else "TimeLimit"

            return {
                'status': status_name,
                'solve_time': solve_time,
                'build_time': build_time,
                'objective': obj_value,
                'var': var_value,
                'cvar': cvar_empirical,
                'expected_return': portfolio_return,
                'num_assets': int(np.sum(weights > 1e-6)),
                'max_weight': float(np.max(weights)),
                'weights': full_weights.to_dict(),
                'iterations': int(model.IterCount) if hasattr(model, 'IterCount') else 0,
            }
        else:
            status_name = {GRB.INFEASIBLE: 'Infeasible', GRB.UNBOUNDED: 'Unbounded', GRB.TIME_LIMIT: 'TimeLimit'}.get(status, f'Status{status}')
            return {'status': status_name, 'solve_time': solve_time, 'build_time': build_time}

    except Exception as e:
        return {'status': 'Error', 'solve_time': time.time() - model_start, 'build_time': 0.0, 'error': str(e)}


def run_sliding_window(data_file, window_size, rebalance_days=20, time_limit=600):
    print("=" * 80)
    print(f"CVaR Sliding Window - Gurobi | Window: {window_size}d | Rebalance: {rebalance_days}d")
    print("=" * 80)
    print(f"開始: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    df = pd.read_csv(data_file, index_col=0, parse_dates=True)
    print(f"數據: {df.shape[0]}天 × {df.shape[1]}股")

    num_periods = (len(df) - window_size) // rebalance_days
    print(f"期數: {num_periods}\n")

    results = []
    for period in range(num_periods):
        start_idx = period * rebalance_days
        end_idx = start_idx + window_size
        if end_idx > len(df):
            break

        returns_window = df.iloc[start_idx:end_idx]
        print(f"[{period+1}/{num_periods}] P{period}: {returns_window.index[0].date()}~{returns_window.index[-1].date()}", end=" ")

        result = solve_cvar(returns_window, time_limit)
        result['period'] = period
        results.append(result)

        if result['status'] in ["Optimal", "TimeLimit"]:
            print(f"✓ {result['status']} ({result.get('solve_time',0):.2f}s, {result.get('num_assets',0)}資產)")
        else:
            print(f"✗ {result['status']} ({result.get('solve_time',0):.2f}s)")

    # 保存
    output_dir = Path('results/cvar/sliding_window')
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"cvar_gurobi_{window_size}d.xlsx"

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
            'iterations': r.get('iterations', 0),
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
    success_count = summary_df['status'].isin(['Optimal', 'TimeLimit']).sum()
    print(f"成功: {success_count}/{num_periods} ({success_count/num_periods*100:.1f}%)")
    print(f"平均時間: {summary_df['solve_time'].mean():.3f}s")
    print(f"結果: {output_file}")
    print(f"完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{'='*80}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cvar_gurobi_sliding_window.py <window_size>")
        sys.exit(1)
    run_sliding_window('datasets/russell3000/us_stocks_30y_daily_returns.csv', int(sys.argv[1]), 20, 600)
