# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Purpose**: Compare GPU-based (NVIDIA cuOpt) vs CPU-based (Gurobi) MILP solvers for Omega Ratio portfolio optimization.

**Core Finding**: cuOpt achieves 27-67% faster solve times on large problems (≥140h windows) but is 3-8× slower on small problems due to process startup overhead. Overall success rate: 97.5% (23,083 optimizations).

**Key Trade-off**:
- Gurobi: 100% success rate, provides MIP gap guarantees, better for small problems
- cuOpt: Faster on large problems, requires process isolation to avoid GPU memory leaks, no MIP gap output

## Architecture

### Problem Structure: Omega Ratio Portfolio Optimization

**Mathematical Model**:
- Maximize: Ω = E[R - τ]⁺ / E[τ - R]⁺
- Variables: ~3,792 per period (946 integer binary decisions, 2,846 continuous)
- Constraints: ~3,321 per period
- Objective: Risk-adjusted returns with transaction costs

**Rolling Window Strategy**:
- Use periods [i, i+window-1] to predict period i+window
- Window sizes: 1d (7h), 1w (35h), 1m (140h), 3m (420h), 1y (1680h)
- Total periods: 5,073 (2 years hourly data)
- Optimizations per window: 5,066 (1d) down to 3,393 (1y)

### Critical: cuOpt Process Isolation

**Problem**: GPU memory accumulates when running cuOpt in a loop, causing crashes after ~4,000 periods.

**Solution**: Each period runs in an isolated subprocess that terminates after completion, releasing GPU memory.

**Implementation**:
```
Orchestrator (run_all_periods_isolated.py)
  ├─ For each period:
  │   ├─ subprocess.run(['solve_single_period.py', period, prev_weights_json], timeout=600)
  │   ├─ Parse JSON result
  │   ├─ Save to Excel
  │   └─ Update prev_weights for next period
  └─ GPU memory: 0 MB accumulation ✓
```

**Dual Timeout Protection**:
1. Inner (cuOpt solver): 300s → returns "TimeLimit" with best feasible solution
2. Outer (subprocess): 600s → kills process, returns "Timeout"

**State Transfer**: Previous period weights passed via JSON serialization in command-line args.

### Directory Structure

```
script/
  ├── gurobi/           # Gurobi optimization scripts
  │   ├── omega_gurobi_parameterized.py  # Main script, accepts window_name + window_size
  │   └── batch_run_trading_time.sh      # Run all 5 windows sequentially
  └── cuopt/            # cuOpt optimization scripts
      ├── omega_cuopt_parameterized.py   # cuOpt optimization (similar interface)
      └── omega_cuopt_4threads.py        # 4-thread version

run_all_periods_isolated.py       # Orchestrator for process-isolated execution
solve_single_period.py             # Single period solver (7h window)
solve_single_period_flexible.py   # Flexible window size solver

results/
  ├── gurobi/trading_time/          # Gurobi Excel results (.xlsx)
  ├── cuopt/trading_time/           # cuOpt Excel results + comparison reports (.md)
  └── README.md                     # Results organization guide

docs/
  ├── CUOPT_SUBPROCESS_STRATEGY.md  # Complete subprocess isolation documentation
  ├── GPU_MEMORY_SOLUTION.md        # GPU memory leak solution
  └── CUOPT_FAILURE_ANALYSIS.md     # Failure root cause analysis

datasets/
  └── sp500_2y_hourly_returns.csv   # 5,073 periods × 473 stocks
```

## Running Optimizations

### Gurobi (CPU-based)

**Single window**:
```bash
python script/gurobi/omega_gurobi_parameterized.py 1d 7
python script/gurobi/omega_gurobi_parameterized.py 1m 140
```

**All windows** (sequential, ~6 hours):
```bash
cd script/gurobi
bash batch_run_trading_time.sh
```

**Output**: `results/gurobi/trading_time/omega_gurobi_{window}.xlsx`

### cuOpt (GPU-based)

**Important**: Must use process isolation strategy to avoid GPU memory leaks.

**Process-isolated execution** (recommended):
```bash
# Run all 5,066 periods for 1d window with subprocess isolation
python run_all_periods_isolated.py

# Or use the flexible solver for different windows
python solve_single_period_flexible.py <period> <window_size> [prev_weights_json]
```

**Direct execution** (single window, use with caution):
```bash
python script/cuopt/omega_cuopt_parameterized.py 1d 7
# Warning: May encounter GPU memory accumulation on large runs
```

**Shell wrapper scripts**:
```bash
./run_omega_cuopt_safe.sh        # Safe execution with monitoring
./run_omega_cuopt_4threads.sh    # 4-thread version
```

**Output**: `results/cuopt/trading_time/omega_cuopt_{window}.xlsx`

## Key Configuration Parameters

All optimization scripts use these common parameters:

```python
DELTA = 0.5           # Omega ratio parameter
TAU = 0.001           # Threshold return
TS1 = TS2 = TS3 = TS4 = 0.0025  # Transaction costs (0.25%)
LOW = 0.01            # Minimum position size (1%)
UP = 1.0              # Maximum position size (100%)
MARGIN = 1.0          # Margin requirement for short positions
REQUIRED_RETURN = 0.00001  # Minimum required return
```

**cuOpt-specific settings**:
```python
settings.set_parameter("time_limit", 300)  # 5 minutes
settings.set_parameter("num_cpu_threads", 4)
```

**Gurobi-specific settings**:
```python
model.setParam('Threads', 4)
model.setParam('TimeLimit', 300)
model.setParam('MIPGap', 1e-4)
```

## Results Analysis

### Excel Output Structure

Each optimization produces an Excel file with sheets:
- **Summary**: Period-level results (status, objective, returns, positions)
- **Portfolio_Weights** or **Weights**: Portfolio composition per period
- **Portfolio_Metrics** or **Performance**: Solve times, gaps, variable counts
- **Params**: Configuration parameters used

### Comparison Reports

Located in `results/cuopt/trading_time/`:

1. **cuOpt_vs_Gurobi_詳細比較報告.md**: Full performance comparison
   - Solve time comparison by window size
   - MIP gap analysis (Gurobi provides gap, cuOpt doesn't)
   - Success rate, quality metrics, cost analysis

2. **cuopt_性能與質量分析報告.md**: cuOpt-specific analysis
   - Performance across window sizes
   - Subprocess isolation overhead breakdown
   - Failure analysis for 1y window (15.8% failure rate)

## Understanding cuOpt Solve Status

cuOpt returns these status codes:
- **Optimal**: Found proven optimal solution → Success ✓
- **FeasibleFound**: Found feasible solution (no optimality proof) → Success ✓
- **TimeLimit**: Hit 300s timeout but has feasible solution → Success ✓
- **NoTermination**: Failed to find feasible solution within timeout → Failure ✗
- **Timeout**: Process killed at 600s (subprocess level) → Failure ✗
- **Error**: Exception during solve → Failure ✗

**Important**: Unlike Gurobi, cuOpt does NOT provide MIP gap. Status "Optimal" means optimality according to cuOpt's internal criteria, but cannot be verified by gap.

## Performance Characteristics

### Solve Time Scaling

| Window | cuOpt Avg | Gurobi Avg | Gurobi/cuOpt | Winner |
|--------|-----------|------------|--------------|---------|
| 1d (7h) | 0.170s | 0.021s | 0.12× | Gurobi (8× faster) |
| 1w (35h) | 0.159s | 0.053s | 0.33× | Gurobi (3× faster) |
| 1m (140h) | 0.170s | 0.234s | 1.38× | cuOpt (27% faster) |
| 3m (420h) | 0.230s | 0.560s | 2.43× | cuOpt (59% faster) |
| 1y (1680h) | 0.619s | 1.869s | 3.02× | cuOpt (67% faster) |

**Crossover point**: ~100-140h window size

**cuOpt overhead**: 82% of solve time on small problems is process startup + initialization (0.14s fixed + 0.03s solve)

### Success Rates

| Window | cuOpt | Gurobi |
|--------|-------|--------|
| 1d-1m | 100% | 100% |
| 3m | 99.2% | 100% |
| 1y | 84.2% | 100% |

**1y window failures** (536/3,393):
- NoTermination: ~400 (11.8%) - couldn't find feasible solution in 300s
- Timeout: ~100 (2.9%) - subprocess killed at 600s
- Error: ~36 (1.1%) - numerical issues

## Troubleshooting

### cuOpt GPU Memory Issues

**Symptom**: Crashes after running many periods (typically around 4,000+)

**Diagnosis**: Check GPU memory with `nvidia-smi`

**Solution**: Always use process isolation (`run_all_periods_isolated.py`). Never run cuOpt in a long loop within a single process.

### cuOpt Module Import Errors

**Symptom**: `ModuleNotFoundError: No module named 'cuopt'`

**Solution**: Ensure NVIDIA cuOpt is installed:
```bash
# Check if cuOpt is available
python -c "from cuopt.linear_programming.problem import Problem; print('cuOpt OK')"

# Environment requirements
# - CUDA 12.6+ or 13.0+
# - NVIDIA GPU with compute capability 7.0+
# - cuOpt 26.02.00
```

### Gurobi License Issues

**Symptom**: `GurobiError: No license found`

**Solution**:
```bash
# Set license file path
export GRB_LICENSE_FILE=/path/to/gurobi.lic

# Or place gurobi.lic in project root (already configured in scripts)
```

## Data Format

**Input CSV** (`datasets/sp500_2y_hourly_returns.csv`):
- Index: Datetime (hourly timestamps)
- Columns: Stock ticker symbols (473 stocks from S&P 500)
- Values: Hourly returns (decimal, e.g., 0.001 = 0.1% return)
- Shape: 5,073 periods × 473 stocks

**Important**: Missing values are handled differently:
- Gurobi: Fills with 0 or mean
- cuOpt: Same approach for consistency

## Model Size Reduction

Default uses 50 stocks (not full 473) for faster testing. To change:

```python
# In omega_*_parameterized.py scripts
MAX_STOCKS = 50  # Set to None to use all 473 stocks
```

Using all stocks significantly increases problem size:
- Variables: ~3,792 → ~15,000+
- Solve time: 10-50× longer depending on window size
