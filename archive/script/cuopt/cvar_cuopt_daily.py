#!/usr/bin/env python3
"""
Mean-CVaR Portfolio Optimization using NVIDIA cuOpt (Pure cuOpt API)
版本：30年日資料專用
支援窗口：60d, 120d, 240d, 600d, 1200d
每 20 天 rebalancing 一次

Model:
    Minimize: -μ^T w + λ * CVaR_α(w)

    CVaR formulation (Rockafellar & Uryasev):
    CVaR_α(w) = VaR_α + (1/(1-α)) * (1/T) * Σ_t u_t

    Subject to:
    - u_t >= -Σ_i r_it * w_i - VaR_α, ∀t (CVaR auxiliary)
    - u_t >= 0, ∀t
    - Σ w_i = 1 (budget constraint)
    - w_min <= w_i <= w_max (position limits)
    - w_i >= 0 (long only version)
"""

from cuopt.linear_programming.problem import Problem, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import pandas as pd
import numpy as np
import time
import os
import sys
from datetime import datetime

# ============================================================================
# Parse Command Line Arguments
# ============================================================================
if len(sys.argv) < 2:
    print("Usage: python cvar_cuopt_daily.py <window_name> [window_size]")
    print("Examples:")
    print("  python cvar_cuopt_daily.py 60d 60")
    print("  python cvar_cuopt_daily.py 120d 120")
    print("  python cvar_cuopt_daily.py 240d 240")
    print("  python cvar_cuopt_daily.py 600d 600")
    print("  python cvar_cuopt_daily.py 1200d 1200")
    sys.exit(1)

WINDOW_NAME = sys.argv[1]
PERIOD = int(sys.argv[2]) if len(sys.argv) > 2 else 60

# ============================================================================
# Parameters
# ============================================================================
# CVaR parameters
ALPHA = 0.95  # CVaR confidence level (α = 95%)
LAMBDA_RISK = 1.0  # Risk aversion coefficient

# Position limits
W_MIN = 0.0   # Minimum weight (long only for stability)
W_MAX = 0.4   # Maximum weight per asset
REQUIRED_RETURN = 0.0001  # Minimum required return

# Rebalancing
STEP = 20  # Rebalance every 20 days

# File paths (使用絕對路徑)
DATA_FILE = os.path.expanduser('~/lab/lingo-to-cuopt-parser/datasets/russell3000/us_stocks_30y_daily_returns_clean.csv')
OUTPUT_FILE = os.path.expanduser(f'~/lab/lingo-to-cuopt-parser/results/cuopt/daily/cvar_cuopt_{WINDOW_NAME}.xlsx')

# Solver settings
TIME_LIMIT = 300  # 5 minutes max per period
TOLERANCE = 1e-4

# Set GPU device
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

# ============================================================================
# Initialize
# ============================================================================
print("=" * 80)
print(f"Mean-CVaR Portfolio Optimization (cuOpt GPU) - Window: {WINDOW_NAME} ({PERIOD} days)")
print("=" * 80)
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# ============================================================================
# Load Data
# ============================================================================
print(f"📥 Loading data from {DATA_FILE}...")
if not os.path.exists(DATA_FILE):
    print(f"❌ Error: {DATA_FILE} not found!")
    sys.exit(1)

df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
print(f"✅ Data loaded: {df.shape} ({df.shape[0]} days × {df.shape[1]} stocks)")

stock_names = df.columns.tolist()
N = len(stock_names)  # Number of stocks
M = len(df)  # Total data points

# Calculate number of rolling periods
num_periods = (M - PERIOD) // STEP + 1
print(f"\n📊 Configuration:")
print(f"   - Training window: {PERIOD} days")
print(f"   - Rebalancing: Every {STEP} days")
print(f"   - Number of rebalancing periods: {num_periods}")
print(f"   - CVaR confidence: {ALPHA*100}%")
print(f"   - Risk aversion: {LAMBDA_RISK}")
print(f"   - Position range: [{W_MIN}, {W_MAX}]")
print(f"   - GPU device: GPU0")
print(f"   - Output: {OUTPUT_FILE}\n")

# ============================================================================
# CVaR Optimization Function
# ============================================================================
def solve_cvar_period_cuopt(period_idx, returns_window):
    """
    Solve CVaR optimization for a single period using cuOpt GPU

    Args:
        period_idx: Current period index (0-based)
        returns_window: DataFrame of returns for training window (PERIOD x N)

    Returns:
        Dictionary with optimization results
    """
    start_time = time.time()

    # Calculate mean returns
    mu = returns_window.mean().values  # (N,)
    T = len(returns_window)  # Should equal PERIOD
    returns_matrix = returns_window.values  # (T, N)

    # Create model
    model_start = time.time()
    problem = Problem(f"cvar_period_{period_idx}")

    # ========================================================================
    # Decision Variables
    # ========================================================================
    # Portfolio weights
    w = [problem.addVariable(vtype=CONTINUOUS, lb=W_MIN, ub=W_MAX,
                             name=f"w_{i}") for i in range(N)]

    # CVaR auxiliary variables
    VaR = problem.addVariable(vtype=CONTINUOUS, lb=-1e10, ub=1e10,
                             name="VaR")
    u = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=1e10,
                             name=f"u_{t}") for t in range(T)]

    model_build_time = time.time() - model_start

    # ========================================================================
    # Objective Function: Minimize -μ^T w + λ * CVaR
    # CVaR = VaR + (1/(1-α)) * (1/T) * Σ u_t
    # ========================================================================
    # Expected return (to maximize, so negate)
    expected_return_expr = sum(-mu[i] * w[i] for i in range(N))

    # CVaR term: λ * (VaR + (1/(1-α)) * (1/T) * Σ u_t)
    cvar_coeff = LAMBDA_RISK / ((1 - ALPHA) * T)
    cvar_expr = LAMBDA_RISK * VaR + cvar_coeff * sum(u[t] for t in range(T))

    # Total objective: minimize -expected_return + CVaR
    objective = expected_return_expr + cvar_expr

    problem.setObjective(objective, sense=MINIMIZE)

    # ========================================================================
    # Constraints
    # ========================================================================
    constraints_start = time.time()

    # 1. Budget constraint: Σ w_i = 1
    problem.addConstraint(
        sum(w[i] for i in range(N)) == 1.0,
        name="budget"
    )

    # 2. CVaR auxiliary constraints: u_t >= -R_t^T w - VaR, ∀t
    for t in range(T):
        # u_t >= -Σ_i r_it * w_i - VaR
        # Rearrange: u_t + Σ_i r_it * w_i + VaR >= 0
        problem.addConstraint(
            u[t] + sum(returns_matrix[t, i] * w[i] for i in range(N)) + VaR >= 0.0,
            name=f"cvar_aux_{t}"
        )

    # 3. Minimum return constraint (optional)
    if REQUIRED_RETURN > 0:
        problem.addConstraint(
            sum(mu[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
            name="min_return"
        )

    constraints_time = time.time() - constraints_start

    # ========================================================================
    # Solve
    # ========================================================================
    solver_settings = SolverSettings()
    solver_settings.log_to_console = False
    solver_settings.time_limit = TIME_LIMIT
    solver_settings.absolute_dual_tolerance = TOLERANCE
    solver_settings.relative_dual_tolerance = TOLERANCE
    solver_settings.absolute_primal_tolerance = TOLERANCE
    solver_settings.relative_primal_tolerance = TOLERANCE

    print(f"  🔧 Solving problem: {N} assets, {T} scenarios, {T+3} constraints...")

    solve_start = time.time()
    try:
        # Solve problem (no return value, updates problem object)
        problem.solve(solver_settings)
        solve_time = time.time() - solve_start

        # Check solution status
        status = problem.Status.name
        if status == "Optimal" or status == "TimeLimit" or status == "FeasibleFound":
            status_str = "Optimal" if status == "Optimal" else "TimeLimit"
        else:
            status_str = "Failed"

        if status_str in ["Optimal", "TimeLimit"]:
            # Extract solution using getValue()
            weights = np.array([w[i].getValue() for i in range(N)])
            var_value = VaR.getValue()
            u_values = np.array([u[t].getValue() for t in range(T)])

            # Calculate CVaR
            cvar_value = var_value + np.mean(u_values) / (1 - ALPHA)

            # Calculate expected return
            expected_return = np.dot(mu, weights)

            # Get objective value
            objective = problem.ObjValue

            # Build weights dict
            weights_dict = {stock_names[i]: weights[i]
                          for i in range(N) if abs(weights[i]) > 1e-6}

            # Calculate positions
            num_long = np.sum(weights > 1e-6)
            num_short = np.sum(weights < -1e-6)
            long_sum = np.sum(weights[weights > 0])
            short_sum = np.sum(np.abs(weights[weights < 0]))

            result = {
                'status': status_str,
                'solve_time': solve_time,
                'total_time': time.time() - start_time,
                'model_build_time': model_build_time,
                'constraints_time': constraints_time,
                'objective': objective,
                'expected_return': expected_return,
                'cvar': cvar_value,
                'var': var_value,
                'weights': weights_dict,
                'weights_array': weights,
                'num_long': int(num_long),
                'num_short': int(num_short),
                'long_sum': float(long_sum),
                'short_sum': float(short_sum)
            }

            print(f"  ✅ {status_str} solution found")
            print(f"     Solve time: {solve_time:.2f}s")
            print(f"     Expected Return: {expected_return:.6f}")
            print(f"     CVaR: {cvar_value:.6f}")
            print(f"     Positions: {num_long} long, {num_short} short")

            return result

        else:
            print(f"  ❌ Solution status: {status_str}")
            return {
                'status': 'Failed',
                'solve_time': solve_time,
                'total_time': time.time() - start_time,
                'error': status_str
            }

    except Exception as e:
        solve_time = time.time() - solve_start
        print(f"  ❌ Solver error: {str(e)}")
        return {
            'status': 'Error',
            'solve_time': solve_time,
            'total_time': time.time() - start_time,
            'error': str(e)
        }


# ============================================================================
# Main Optimization Loop
# ============================================================================
results = []
all_weights = []
failed_periods = []

print("=" * 80)
print("開始滾動優化...")
print("=" * 80)

for period_idx in range(num_periods):
    # Calculate window indices
    start_idx = period_idx * STEP
    end_idx = start_idx + PERIOD

    if end_idx >= M:
        print(f"\n⚠️  Period {period_idx + 1}: Window exceeds data, stopping.")
        break

    # Get training window
    train_window = df.iloc[start_idx:end_idx]
    train_start_date = train_window.index[0]
    train_end_date = train_window.index[-1]

    # Get next period for evaluation
    next_idx = end_idx
    if next_idx >= M:
        print(f"\n⚠️  Period {period_idx + 1}: No next period for evaluation, stopping.")
        break

    next_period_return = df.iloc[next_idx]

    print(f"\nPeriod {period_idx + 1}/{num_periods}")
    print(f"  Training: {train_start_date} to {train_end_date} ({PERIOD} days)")
    print(f"  Predict:  {df.index[next_idx]}")

    # Solve optimization
    result = solve_cvar_period_cuopt(period_idx, train_window)

    if result['status'] == 'Optimal':
        # Calculate actual portfolio return
        weights_dict = result['weights']
        portfolio_return = sum(weights_dict.get(ticker, 0) * next_period_return[ticker]
                             for ticker in stock_names if ticker in weights_dict)

        # Market value (simplified)
        market_value = 1.0 + portfolio_return

        print(f"     Actual Return: {portfolio_return:.6f}")

        # Store results
        results.append({
            'Period': period_idx + 1,
            'TrainStart': train_start_date,
            'TrainEnd': train_end_date,
            'PredictDate': df.index[next_idx],
            'Status': result['status'],
            'SolveTime': result['solve_time'],
            'TotalTime': result['total_time'],
            'Objective': result['objective'],
            'CVaR': result['cvar'],
            'VaR': result['var'],
            'ExpectedReturn': result['expected_return'],
            'ActualReturn': portfolio_return,
            'MarketValue': market_value,
            'NumLong': result['num_long'],
            'NumShort': result['num_short'],
            'LongSum': result['long_sum'],
            'ShortSum': result['short_sum']
        })

        # Store weights
        weights_row = {'Period': period_idx + 1}
        weights_row.update(weights_dict)
        all_weights.append(weights_row)

    else:
        # Failed optimization
        failed_periods.append({
            'Period': period_idx + 1,
            'Error': result.get('error', 'Unknown')
        })

        results.append({
            'Period': period_idx + 1,
            'TrainStart': train_start_date,
            'TrainEnd': train_end_date,
            'PredictDate': df.index[next_idx],
            'Status': result['status'],
            'SolveTime': result.get('solve_time', np.nan),
            'TotalTime': result.get('total_time', np.nan),
            'Objective': np.nan,
            'CVaR': np.nan,
            'VaR': np.nan,
            'ExpectedReturn': np.nan,
            'ActualReturn': np.nan,
            'MarketValue': np.nan,
            'NumLong': 0,
            'NumShort': 0,
            'LongSum': 0,
            'ShortSum': 0
        })

# ============================================================================
# Save Results
# ============================================================================
print("\n" + "=" * 80)
print("💾 Saving results...")
print("=" * 80)

# Create DataFrames
results_df = pd.DataFrame(results)
weights_df = pd.DataFrame(all_weights)

# Calculate cumulative metrics
if len(results_df) > 0:
    results_df['CumulativeReturn'] = (1 + results_df['ActualReturn'].fillna(0)).cumprod()
    results_df['CumulativeMarketValue'] = results_df['CumulativeReturn']

    # Calculate Sharpe Ratio
    returns_series = results_df['ActualReturn'].dropna()
    if len(returns_series) > 1 and returns_series.std() > 0:
        sharpe_ratio = returns_series.mean() / returns_series.std()
    else:
        sharpe_ratio = 0

    # Maximum Drawdown
    cumulative = results_df['CumulativeReturn'].fillna(1)
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max
    max_drawdown = drawdown.min()
else:
    sharpe_ratio = 0
    max_drawdown = 0

# Performance sheet
performance_df = results_df[['Period', 'ActualReturn', 'CumulativeReturn',
                             'CumulativeMarketValue']].copy()
performance_df['Sharpe'] = sharpe_ratio
performance_df['MaxDrawdown'] = max_drawdown

# Save to Excel
with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
    results_df.to_excel(writer, sheet_name='Summary', index=False)
    weights_df.to_excel(writer, sheet_name='Weights', index=False)
    performance_df.to_excel(writer, sheet_name='Performance', index=False)

print(f"✅ Results saved to: {OUTPUT_FILE}")

# ============================================================================
# Summary Statistics
# ============================================================================
print("\n" + "=" * 80)
print("📊 Summary Statistics")
print("=" * 80)

total_periods = len(results_df)
successful = results_df[results_df['Status'] == 'Optimal'].shape[0]
failed = total_periods - successful
success_rate = successful / total_periods * 100 if total_periods > 0 else 0

avg_solve_time = results_df[results_df['Status'] == 'Optimal']['SolveTime'].mean()
total_time = results_df['TotalTime'].sum()

final_return = results_df['CumulativeReturn'].iloc[-1] if len(results_df) > 0 else 1.0
total_return = (final_return - 1) * 100

print(f"Window: {WINDOW_NAME} ({PERIOD} days)")
print(f"Total periods: {total_periods}")
print(f"Successful: {successful} ({success_rate:.1f}%)")
print(f"Failed: {failed}")
print(f"\nTiming:")
print(f"  Average solve time: {avg_solve_time:.2f}s")
print(f"  Total execution time: {total_time/60:.2f} minutes")
print(f"\nPerformance:")
print(f"  Final cumulative return: {total_return:.2f}%")
print(f"  Sharpe Ratio: {sharpe_ratio:.3f}")
print(f"  Maximum Drawdown: {max_drawdown:.2%}")

if len(failed_periods) > 0:
    print(f"\n⚠️  {len(failed_periods)} periods failed")

print("\n" + "=" * 80)
print(f"✅ CVaR optimization completed!")
print(f"結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
