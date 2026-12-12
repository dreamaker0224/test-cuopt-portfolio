# Portfolio Optimization: GPU vs CPU MILP Solvers — A Comparative Study

> **Portfolio optimization: comparing GPU (NVIDIA cuOpt) and CPU (Gurobi) MILP solvers**

[中文](README.md) | **English**

[![Status](https://img.shields.io/badge/Status-Completed-success)]()
[![Gurobi](https://img.shields.io/badge/Gurobi-100%25_Success-brightgreen)]()
[![Models](https://img.shields.io/badge/Models-4-blue)]()

---

## 📊 Project Overview

This project implements four portfolio optimization models and compares their MILP solve performance on **CPU (Gurobi)** and **GPU (NVIDIA cuOpt)**.

### Implemented Models

1. **Omega Ratio** (primary model)
   - Maximizes risk-adjusted return
   - Variables: ~3,792 per period (946 integer decision variables)
   - Constraints: ~3,321 per period

2. **MAD (Mean Absolute Deviation)**
   - Minimizes downside risk
   - Equality-constraint formulation (U_MAX=0.4, no K_MAX)

3. **Mean-CVaR**
   - Conditional Value-at-Risk optimization
   - Supports warm start

4. **CVaR**
   - Value-at-Risk optimization
   - Sliding-window strategy

### Data Scale

- **Stocks**: 473 (S&P 500 subset)
- **Periods**: 5,066 (hourly data, 2 years)
- **Window sizes**: 1d, 1w, 1m, 3m, 1y
- **Total optimizations**: 23,083+ (across all models)

---

## 🔬 Key Findings

### ✅ Gurobi (CPU-based): recommended for production

| Metric | Result |
|------|------|
| **Success rate** | 100% (23,083/23,083 optimizations) |
| **Solve time** | 0.021s - 1.869s per period |
| **MIP gap** | Provides verifiable optimality guarantees |
| **Stability** | Excellent, no failures |
| **Use case** | All problem sizes |

### ⚠️ cuOpt (GPU-based): experimental

| Metric | Result |
|------|------|
| **Success rate** | 97.5% (Omega), 84.2% (1y window) |
| **Solve time** | 27-67% faster on large problems, 3-8× slower on small ones |
| **MIP gap** | Not provided |
| **Main issues** | GPU memory leak, segmentation faults |
| **Use case** | Large problems with windows ≥140h |

### 📈 Omega Ratio Performance Comparison

| Window | Problems | Gurobi avg | cuOpt avg | cuOpt wins? | cuOpt success rate |
|------|--------|-------------|------------|--------------|--------------|
| **1d** (7h) | 5,066 | 0.021s | 0.170s | ❌ (8× slower) | 100% |
| **1w** (35h) | 4,619 | 0.053s | 0.159s | ❌ (3× slower) | 100% |
| **1m** (140h) | 4,144 | 0.234s | 0.170s | ✅ (27% faster) | 100% |
| **3m** (420h) | 3,429 | 0.560s | 0.230s | ✅ (59% faster) | 99.2% |
| **1y** (1680h) | 2,654 | 1.869s | 0.619s | ✅ (67% faster) | 84.2% |

**Crossover point**: ~100-140h window size

---

## 🚀 Quick Start

### Requirements

**Gurobi**:
- Python 3.10+
- Gurobi 11.0+ (license required)
- pandas, numpy, openpyxl

**cuOpt**:
- NVIDIA GPU (CUDA 12.6+ or 13.0+)
- cuOpt 26.02.00
- Compute capability 7.0+

### Examples

#### 1. Omega Ratio Model

```bash
# Gurobi (recommended)
python script/omega/gurobi/omega_gurobi_parameterized.py 1d 7
bash script/utils/batch_run_trading_time.sh  # run all windows

# cuOpt (requires a GPU)
python script/omega/cuopt/omega_cuopt_parameterized.py 1d 7
bash script/utils/run_omega_longonly_cuopt_all.sh
```

#### 2. MAD Model

```bash
# Gurobi
bash script/utils/run_mad_gurobi_all.sh

# cuOpt
bash script/utils/run_mad_cuopt_all.sh
```

#### 3. Mean-CVaR Model

```bash
# Gurobi
bash script/utils/run_mean_cvar_gurobi_all.sh

# cuOpt
bash script/utils/run_mean_cvar_cuopt_all.sh
```

#### 4. CVaR Model

```bash
# Sliding-window tests
bash script/utils/cvar_run_all_sliding_windows.sh
```

---

## 📁 Project Structure

```
lingo-to-cuopt-parser/
├── script/                      # All code
│   ├── omega/                  # Omega Ratio model
│   │   ├── cuopt/             # cuOpt implementation
│   │   └── gurobi/            # Gurobi implementation
│   ├── mad/                    # MAD model
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── mean-cvar/              # Mean-CVaR model
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── cvar/                   # CVaR model (shared modules)
│   ├── vrp/                    # VRP model
│   ├── get_data/               # Data download scripts
│   └── utils/                  # Utility and shell scripts
├── results/                     # All results and documents
│   ├── omega/                  # Omega results
│   │   ├── cuopt/
│   │   ├── gurobi/
│   │   ├── docs/              # Omega documents
│   │   └── mps/               # MPS test files
│   ├── mad/                    # MAD results
│   │   ├── cuopt/
│   │   ├── gurobi/
│   │   └── docs/              # MAD documents
│   ├── mean-cvar/              # Mean-CVaR results
│   ├── cvar/                   # CVaR results
│   │   └── docs/
│   └── docs/                   # General documents
├── docs/                        # Project-level documents
│   ├── CUOPT_SUBPROCESS_STRATEGY.md
│   ├── GPU_MEMORY_SOLUTION.md
│   └── CUOPT_FAILURE_ANALYSIS.md
├── datasets/                    # Datasets
│   └── sp500_2y_hourly_returns.csv
├── logs/                        # Run logs
└── CLAUDE.md                    # Claude Code guide
```

Detailed structure: [`CLAUDE.md`](CLAUDE.md)

---

## 📚 Key Documents

Some reports are written in Chinese; their file names are kept as-is.

### Omega Ratio Reports

In `results/omega/docs/`:

1. **cuOpt_vs_Gurobi_詳細比較報告.md** (detailed comparison report)
   - Full performance comparison
   - MIP gap analysis
   - Success rate and quality metrics

2. **OMEGA_HEURISTIC_TEST_REPORT.md**
   - Long-only heuristic tests

### MAD Model Reports

In `results/mad/docs/`:

1. **MAD_cuOpt_vs_Gurobi_詳細比較報告.md** (detailed comparison report)
2. **MAD_三方比較報告.md** (three-way comparison report)
3. **MAD_EQUALITY_CONSTRAINT_UPDATE.md**: equality-constraint formulation update
4. **MAD_GUROBI_VS_CUOPT_TEST_REPORT.md**

### CVaR Model Reports

In `results/cvar/docs/`:

1. **CVaR_cuOpt_vs_Gurobi_詳細比較報告.md** (detailed comparison report)
2. **CVaR_三方比較報告.md** (three-way comparison report)

### General Documents

In `results/docs/`:

1. **FOLDER_REORGANIZATION_REPORT_20260414.md**: folder reorganization report
2. **DATA_CLEANING_REPORT.md**: data cleaning report
3. **PROJECT_ORGANIZATION_SUMMARY.md**: project organization summary

### cuOpt Technical Documents

In `docs/`:

1. **CUOPT_SUBPROCESS_STRATEGY.md**: subprocess isolation strategy
2. **GPU_MEMORY_SOLUTION.md**: GPU memory leak solution
3. **CUOPT_FAILURE_ANALYSIS.md**: root-cause analysis of failures
4. **NVIDIA_CUOPT_ISSUE_INFEASIBLE.md**: infeasible-solution issue

---

## 🔍 Technical Details

### Omega Ratio Mathematical Model

```
Maximize: Ω = E[R - τ]⁺ / E[τ - R]⁺

Subject to:
- Capital constraint: Σ(w⁺ + margin·w⁻) + TC = 1
- Long/Short constraints: 0.01 ≤ w⁺,w⁻ ≤ 1.0
- Minimum return: E[R] ≥ 0.00001
- Integer positions: buy, short ∈ {0,1}
```

### MILP Problem Size

```
Problem size (473 stocks):
- Integer variables: 946 (buy/short decisions)
- Continuous variables: 2,846 (weights, transactions)
- Constraints: 2,375
- Search space: 2^946 ≈ 10^285

Gurobi strengths: advanced branch-and-bound, pruning strategies, MIP gap guarantees
cuOpt challenges: GPU parallelization, memory management, numerical stability
```

### Main cuOpt Issues

1. **GPU memory leak**
   - Symptom: crashes after 4,000+ periods
   - Fix: subprocess isolation strategy

2. **Segmentation fault**
   - About 0.28% of runs in the MAD model
   - Requires the equality-constraint formulation

3. **No MIP gap output**
   - Optimality cannot be verified
   - Relies on cuOpt's internal criteria

---

## 🎯 Conclusions and Recommendations

### Recommended for production: Gurobi

**Reasons**:
1. ✅ 100% success rate, stable and reliable
2. ✅ Provides MIP gap, so optimality can be verified
3. ✅ Mature commercial software with solid support
4. ✅ Suitable for all problem sizes

**Cost considerations**:
- Requires a commercial license
- Total run time: ~6 hours (all windows)

### Experimental use: cuOpt

**Suitable when**:
- Problems are large, with windows ≥140h
- A 2-16% failure rate is acceptable
- GPU resources are available

**Limitations**:
- Requires subprocess isolation
- No MIP gap guarantee
- Still under active development

---

## 💡 Core Insights

### Is the GPU a poor fit for MILP?

```
MILP branch-and-bound traits:         GPUs excel at:
• Highly sequential tree search       • Massively parallel computation
• Complex pruning logic               • Simple repeated operations
• Frequent memory reads/writes        • High-throughput arithmetic

Conclusion: modest speedup + stability issues = CPU still recommended for production
```

**Key findings**:
- ✅ GPU acceleration: LP, QP, large-scale linear algebra
- ❌ GPU challenges: MILP, combinatorial optimization, branch-and-bound algorithms

---

## 📝 Citation

```
Portfolio Optimization: GPU vs CPU MILP Solver Performance Comparison
Project Repository: lingo-to-cuopt-parser
Date: 2026-04-14
Key Finding: For MILP portfolio optimization with current GPU technology,
             CPU-based Gurobi is still recommended for production
```

---

## 🔗 Related Resources

- [Gurobi Optimizer](https://www.gurobi.com/)
- [NVIDIA cuOpt](https://www.nvidia.com/en-us/ai-data-science/products/cuopt/)
- [Project documents](docs/)
- [Run scripts](script/utils/)

---

## 👥 Contributors

- Implementation: Claude Code + User
- Last updated: 2026-04-14
- Status: Completed ✅

---

## 📄 License

This project uses different licenses:
- **Gurobi**: requires a commercial license (not included)
- **NVIDIA cuOpt**: subject to NVIDIA's license terms
- **Project code**: MIT License (project structure and scripts)

---

**Conclusion**: For Omega Ratio portfolio MILP optimization, **CPU-based Gurobi is strongly recommended**; cuOpt is not yet ready for production use.
