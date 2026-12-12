#!/usr/bin/env python3
"""
Mean Absolute Deviation (MAD) Portfolio Optimization using cuOpt
版本：S&P 500 30年日資料專用，TIME_LIMIT=180秒
"""

from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings, SolverMethod
import pandas as pd
import numpy as np
import time
import os
import sys
from datetime import datetime

# Set GPU device
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

if len(sys.argv) < 2:
    print("Usage: python mad_cuopt_daily.py <window_name> [window_size]")
    sys.exit(1)

WINDOW_NAME = sys.argv[1]
PERIOD = int(sys.argv[2]) if len(sys.argv) > 2 else 60

# Parameters
K_MAX = 50
L_MIN = 0.01
U_MAX = 0.15
REQUIRED_RETURN = 0.0001
STEP = 20
TIME_LIMIT = 180  # 3 minutes (same as Gurobi)

DATA_FILE = os.path.expanduser('~/lab/lingo-to-cuopt-parser/datasets/sp500/sp500_30y_daily_returns_clean.csv')
OUTPUT_FILE = os.path.expanduser(f'~/lab/lingo-to-cuopt-parser/results/cuopt/daily/mad_cuopt_sp500_{WINDOW_NAME}.xlsx')

print("=" * 80)
print(f"MAD Portfolio Optimization (cuOpt) - Window: {WINDOW_NAME} ({PERIOD} days)")
print("=" * 80)
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape}")

stock_names = df.columns.tolist()
N = len(stock_names)
M = len(df)
num_periods = (M - PERIOD) // STEP + 1

print(f"\n📊 Configuration:")
print(f"   - Training window: {PERIOD} days")
print(f"   - Rebalancing: Every {STEP} days")
print(f"   - Periods: {num_periods}")
print(f"   - TIME_LIMIT: {TIME_LIMIT} seconds\n")

def solve_mad_period_cuopt(period_idx, returns_window, actual_return):
    start_time = time.time()
    mu = returns_window.mean().values
    T = len(returns_window)
    returns_matrix = returns_window.values
    
    problem = Problem(f"mad_{period_idx}")
    
    # Variables
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f'w_{i}') for i in range(N)]
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}') for i in range(N)]
    d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]
    
    # Objective
    problem.setObjective(sum(d[t] for t in range(T)) / T, sense=MINIMIZE)
    
    # Constraints
    problem.addConstraint(sum(w[i] for i in range(N)) == 1, name='budget')
    problem.addConstraint(sum(mu[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='min_return')
    problem.addConstraint(sum(z[i] for i in range(N)) <= K_MAX, name='cardinality')
    
    for i in range(N):
        problem.addConstraint(w[i] >= L_MIN * z[i], name=f'buy_in_lower_{i}')
        problem.addConstraint(w[i] <= U_MAX * z[i], name=f'buy_in_upper_{i}')
    
    for t in range(T):
        portfolio_dev = sum((returns_matrix[t, i] - mu[i]) * w[i] for i in range(N))
        problem.addConstraint(d[t] >= portfolio_dev, name=f'dev_pos_{t}')
        problem.addConstraint(d[t] + portfolio_dev >= 0, name=f'dev_neg_{t}')
    
    # Solve
    settings = SolverSettings()
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("method", 1)  # Force PDLP method (1=PDLP, 0=Concurrent, 2=DualSimplex, 3=Barrier)
    settings.set_parameter("mip_heuristics_only", True)  # GPU-only mode: use only GPU primal heuristics, skip CPU branch-and-bound
    
    try:
        problem.solve(settings)
        solve_time = time.time() - start_time
        status = problem.Status.name
        
        if status in ["Optimal", "TimeLimit", "FeasibleFound"]:  # Accept heuristic solutions
            weights = np.array([w[i].getValue() for i in range(N)])
            selections = np.array([z[i].getValue() for i in range(N)])
            num_assets = int(np.sum(selections > 0.5))
            portfolio_return = np.sum(mu * weights)
            
            try:
                mad_value = problem.ObjValue
            except:
                mad_value = np.mean([max(0, np.sum((returns_matrix[t] - mu) * weights)) for t in range(T)])
            
            period_return = np.sum(actual_return * weights) if actual_return is not None else 0.0
            
            if status == "Optimal":
                status_str = 'optimal'
                gap = 0.0
            elif status == "FeasibleFound":
                status_str = 'feasible'
                gap = getattr(problem, 'MIPGap', 100.0) * 100  # Convert to percentage
            else:  # TimeLimit
                status_str = 'time_limit'
                gap = 100.0
            
            return {
                'period': period_idx,
                'status': status_str,
                'objective': mad_value,
                'expected_return': portfolio_return,
                'period_return': period_return,
                'num_assets': num_assets,
                'solve_time': solve_time,
                'weights': weights,
                'gap': gap
            }
        else:
            return {'period': period_idx, 'status': f'no_solution ({status})', 'solve_time': solve_time}
    except Exception as e:
        return {'period': period_idx, 'status': f'error: {str(e)}', 'solve_time': time.time() - start_time}

# Main loop
print("🚀 Starting optimization...\n")
print(f"{'Period':<8} {'Status':<15} {'MAD':<12} {'Return':<12} {'Assets':<8} {'Time':<10} {'Market Value':<15}")
print("-" * 95)

results = []
initial_capital = 1_000_000
cumulative_value = initial_capital
overall_start = time.time()

for period_idx in range(num_periods):
    start_idx = period_idx * STEP
    end_idx = start_idx + PERIOD
    
    if end_idx > M:
        break
    
    returns_window = df.iloc[start_idx:end_idx]
    next_idx = end_idx
    actual_return = df.iloc[next_idx].values if next_idx < M else None
    
    result = solve_mad_period_cuopt(period_idx, returns_window, actual_return)
    
    if result['status'] in ['optimal', 'time_limit'] and actual_return is not None:
        cumulative_value *= (1 + result['period_return'])
        result['market_value'] = cumulative_value
        result['cumulative_return'] = cumulative_value / initial_capital
    else:
        result['market_value'] = cumulative_value
        result['cumulative_return'] = cumulative_value / initial_capital
    
    results.append(result)
    
    if result['status'] in ['optimal', 'time_limit']:
        status_disp = result['status'] if result['status'] == 'optimal' else f"time_limit({result.get('gap', 100):.1f}%)"
        print(f"{period_idx:<8} {status_disp:<15} {result['objective']:<12.6f} "
              f"{result['expected_return']:<12.6f} {result['num_assets']:<8} "
              f"{result['solve_time']:<10.3f} ${result['market_value']:>13,.2f}")
    else:
        print(f"{period_idx:<8} {result['status']:<15} {'N/A':<12} {'N/A':<12} {'N/A':<8} "
              f"{result['solve_time']:<10.3f} ${result.get('market_value', cumulative_value):>13,.2f}")
    
    if (period_idx + 1) % 10 == 0:
        elapsed = time.time() - overall_start
        eta = (elapsed / (period_idx + 1)) * (num_periods - period_idx - 1)
        print(f"   ⏱️  已完成 {period_idx + 1}/{num_periods} | 預計剩餘: {eta/60:.1f} 分鐘")

total_time = time.time() - overall_start

# Summary
print("\n" + "=" * 80)
print("  Summary")
print("=" * 80)

optimal_count = sum(1 for r in results if r['status'] in ['optimal', 'time_limit'])
print(f"Total periods: {len(results)}")
print(f"Solutions found: {optimal_count} ({optimal_count/len(results)*100:.1f}%)")
print(f"Total time: {total_time/60:.2f} minutes")

if optimal_count > 0:
    solve_times = [r['solve_time'] for r in results if r['status'] in ['optimal', 'time_limit']]
    print(f"Average solve time: {np.mean(solve_times):.3f}s")
    
    final_value = results[-1]['market_value']
    total_return = (final_value - initial_capital) / initial_capital * 100
    print(f"\nMarket Value: ${initial_capital:,.0f} → ${final_value:,.2f} ({total_return:+.2f}%)")
    
    # Save to Excel
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    summary_data = []
    for r in results:
        if r['status'] in ['optimal', 'time_limit']:
            summary_data.append({
                'Period': r['period'], 'Status': r['status'], 'SolveTime': r['solve_time'],
                'Objective': r['objective'], 'ExpectedReturn': r['expected_return'],
                'PeriodReturn': r['period_return'], 'NumAssets': r['num_assets'],
                'MarketValue': r['market_value'], 'CumulativeReturn': r['cumulative_return'],
                'Gap': r.get('gap', 0.0)
            })
    
    summary_df = pd.DataFrame(summary_data)
    
    weights_data = []
    for r in results:
        if r['status'] in ['optimal', 'time_limit']:
            row_dict = {'Period': r['period']}
            for i, stock in enumerate(stock_names):
                if r['weights'][i] > 1e-6:
                    row_dict[stock] = r['weights'][i]
            weights_data.append(row_dict)
    
    weights_df = pd.DataFrame(weights_data).fillna(0)
    
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        weights_df.to_excel(writer, sheet_name='Weights', index=False)
    
    print(f"\n✅ Results saved to: {OUTPUT_FILE}")

print(f"\n結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
