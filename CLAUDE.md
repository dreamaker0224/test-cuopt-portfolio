# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Purpose**: Compare GPU-based (NVIDIA cuOpt) vs CPU-based (Gurobi) MILP solvers for portfolio optimization problems.

**Models Implemented**:
1. **Omega Ratio**: Risk-adjusted returns optimization (主要模型)
2. **MAD (Mean Absolute Deviation)**: Downside risk minimization
3. **Mean-CVaR**: Conditional Value-at-Risk optimization
4. **CVaR**: Value-at-Risk with sliding windows

**Core Finding** (Omega Ratio model):
- cuOpt achieves 27-67% faster solve times on large problems (≥140h windows)
- cuOpt is 3-8× slower on small problems due to process startup overhead
- Overall success rate: 97.5% (23,083 optimizations)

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
  ├── omega/                        # Omega Ratio 模型
  │   ├── cuopt/                   # cuOpt 實現
  │   │   ├── omega_cuopt_parameterized.py
  │   │   ├── omega_cuopt_4threads.py
  │   │   └── omega_longonly_cuopt.py
  │   └── gurobi/                  # Gurobi 實現
  │       ├── omega_gurobi_parameterized.py
  │       └── omega_longonly_gurobi.py
  ├── mad/                         # MAD 模型
  │   ├── cuopt/
  │   │   └── mad_cuopt_parameterized.py
  │   └── gurobi/
  │       └── mad_gurobi_parameterized.py
  ├── mean-cvar/                   # Mean-CVaR 模型
  │   ├── cuopt/
  │   └── gurobi/
  ├── cvar/                        # CVaR 模型（共用模組）
  ├── vrp/                         # VRP 模型
  │   ├── cuopt/
  │   └── gurobi/
  ├── get_data/                    # 資料下載腳本
  └── utils/                       # 工具腳本和 Shell 檔案
      ├── batch_run_trading_time.sh
      ├── run_omega_longonly_cuopt_all.sh
      ├── run_mad_cuopt_all.sh
      └── ... (所有執行腳本)

results/
  ├── omega/                       # Omega 結果
  │   ├── cuopt/
  │   ├── gurobi/
  │   ├── docs/                    # Omega 文檔
  │   └── mps/                     # MPS 測試檔案
  ├── mad/                         # MAD 結果
  │   ├── cuopt/
  │   ├── gurobi/
  │   └── docs/                    # MAD 文檔
  ├── mean-cvar/                   # Mean-CVaR 結果
  ├── cvar/                        # CVaR 結果
  │   ├── cuopt/
  │   ├── gurobi/
  │   └── docs/
  └── docs/                        # 通用文檔

docs/
  ├── CUOPT_SUBPROCESS_STRATEGY.md  # cuOpt 子程序隔離策略
  ├── GPU_MEMORY_SOLUTION.md        # GPU 記憶體洩漏解決方案
  └── CUOPT_FAILURE_ANALYSIS.md     # cuOpt 失敗原因分析

datasets/
  └── sp500_2y_hourly_returns.csv   # 5,073 periods × 473 stocks
```

## Running Optimizations

### Omega Ratio Model

#### Gurobi (CPU-based)

**Single window**:
```bash
python script/omega/gurobi/omega_gurobi_parameterized.py 1d 7
python script/omega/gurobi/omega_gurobi_parameterized.py 1m 140
```

**All windows** (sequential, ~6 hours):
```bash
bash script/utils/batch_run_trading_time.sh
```

**Output**: `results/omega/gurobi/omega_gurobi_{window}.xlsx`

#### cuOpt (GPU-based)

**Important**: Must use process isolation strategy to avoid GPU memory leaks.

**Process-isolated execution** (recommended):
```bash
# Run all 5,066 periods for 1d window with subprocess isolation
python script/omega/cuopt/run_all_periods_isolated.py

# Or use the flexible solver for different windows
python script/omega/cuopt/solve_single_period_flexible.py <period> <window_size> [prev_weights_json]
```

**Direct execution** (single window, use with caution):
```bash
python script/omega/cuopt/omega_cuopt_parameterized.py 1d 7
# Warning: May encounter GPU memory accumulation on large runs
```

**Shell wrapper scripts**:
```bash
bash script/utils/run_omega_longonly_cuopt_all.sh  # Long-only version
bash script/utils/run_omega_cuopt_all.sh           # Full version
```

**Output**: `results/omega/cuopt/omega_cuopt_{window}.xlsx`

### MAD Model

**Gurobi**:
```bash
python script/mad/gurobi/mad_gurobi_parameterized.py <window_name> <window_size>
# Or run all windows:
bash script/utils/run_mad_gurobi_all.sh
```

**cuOpt**:
```bash
python script/mad/cuopt/mad_cuopt_parameterized.py <window_name> <window_size>
# Or run all windows:
bash script/utils/run_mad_cuopt_all.sh
```

**Output**: `results/mad/{solver}/mad_{solver}_{window}.txt`

### Mean-CVaR Model

**Gurobi**:
```bash
python script/mean-cvar/gurobi/mean_cvar_gurobi_sliding.py
# Or run all:
bash script/utils/run_mean_cvar_gurobi_all.sh
```

**cuOpt**:
```bash
python script/mean-cvar/cuopt/mean_cvar_cuopt_sliding.py
# Or run all:
bash script/utils/run_mean_cvar_cuopt_all.sh
```

**Output**: `results/mean-cvar/{solver}/mean_cvar_{solver}_{window}.xlsx`

### CVaR Model

**Sliding window tests**:
```bash
# cuOpt with different window sizes
bash script/utils/cvar_run_all_sliding_windows.sh

# Gurobi sliding windows
python script/cvar/cvar_gurobi_sliding_window.py
```

**Output**: `results/cvar/{solver}/cvar_{solver}_{window}.xlsx`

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

**Omega Ratio 比較報告** (位於 `results/omega/docs/`):
1. **cuOpt_vs_Gurobi_詳細比較報告.md**: 完整性能比較
   - 不同視窗大小的求解時間比較
   - MIP gap 分析 (Gurobi 提供 gap，cuOpt 不提供)
   - 成功率、品質指標、成本分析

2. **cuopt_性能與質量分析報告.md**: cuOpt 專門分析
   - 跨視窗大小的性能表現
   - 子程序隔離開銷分析
   - 1y 視窗失敗分析 (15.8% 失敗率)

**MAD 模型報告** (位於 `results/mad/docs/`):
- MAD_cuOpt_vs_Gurobi_詳細比較報告.md
- MAD_三方比較報告.md
- MAD_性能比較報告.md

**CVaR 模型報告** (位於 `results/cvar/docs/`):
- CVaR_cuOpt_vs_Gurobi_詳細比較報告.md
- CVaR_三方比較報告.md

**通用文檔** (位於 `results/docs/`):
- FOLDER_REORGANIZATION_REPORT_20260414.md (資料夾整理報告)
- DATA_CLEANING_REPORT.md
- PROJECT_ORGANIZATION_SUMMARY.md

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
