# Gurobi Omega Portfolio Optimization - Multi-Window Analysis Report

## Executive Summary

This report analyzes portfolio optimization results across 5 different training window sizes:
**7h, 1d, 1w, 1m, 3m**, using Gurobi's MIP solver on 473 S&P 500 stocks.

**Dataset**: sp500_2y_hourly_returns.csv (5073 periods × 473 stocks)
**Total Execution Time**: 437 minutes (7.3 hours)
**Success Rate**: 100% across all windows

## 1. Window Size Comparison

| Window | Training Periods | Opt Periods | Total Time | Avg Solve Time | Avg Positions | Avg Objective |
|--------|-----------------|-------------|------------|---------------|---------------|---------------|
| 7h     |               7 |        5066 |       5.7 min |        0.020 s |           2.4 |      0.004087 |
| 1d     |              24 |        5049 |       9.0 min |        0.039 s |           7.7 |      0.000016 |
| 1w     |             168 |        4905 |      42.3 min |        0.275 s |          17.1 |     -0.001199 |
| 1m     |             720 |        4353 |     124.3 min |        0.803 s |          21.1 |     -0.001275 |
| 3m     |            2160 |        2913 |     255.2 min |        2.602 s |          23.1 |     -0.001095 |

## 2. Performance Scaling Analysis

### 2.1 Solve Time vs Window Size

| Window | Periods | Avg Solve Time | vs 7h | Constraint Count |
|--------|---------|----------------|-------|------------------|
| 7h     |       7 |          0.020 s |    1x |             3321 |
| 1d     |      24 |          0.039 s |    2x |             3338 |
| 1w     |     168 |          0.275 s |   14x |             3482 |
| 1m     |     720 |          0.803 s |   40x |             4034 |
| 3m     |    2160 |          2.602 s |  128x |             5474 |

**Key Observation**: Solve time grows super-linearly with window size.
- 7h → 1d: 1.9x slower (3.4x more periods)
- 7h → 1w: 13.6x slower (24x more periods)
- 7h → 1m: 39.6x slower (103x more periods)
- 7h → 3m: 128.2x slower (309x more periods)

## 3. Portfolio Characteristics

### 3.1 Position Concentration

| Window | Avg Long | Avg Short | Total Positions | Concentration |
|--------|----------|-----------|-----------------|---------------|
| 7h     |      2.4 |       0.0 |             2.4 |          0.51% |
| 1d     |      7.7 |       0.0 |             7.7 |          1.64% |
| 1w     |     17.1 |       0.0 |            17.1 |          3.61% |
| 1m     |     21.1 |       0.0 |            21.1 |          4.46% |
| 3m     |     23.1 |       0.0 |            23.1 |          4.88% |

**Trend**: Longer windows → More diversification
- 7h window: 2.4 positions (0.5% of universe)
- 3m window: 23.1 positions (4.9% of universe)

### 3.2 Objective Value Distribution

| Window | Mean Obj | Std Dev | Min | Max | Q1 | Median | Q3 |
|--------|----------|---------|-----|-----|-------|--------|-----|
| 7h     | 0.004087 | 0.004371 |  -0.006013 |   0.029401 |  0.000863 |   0.003161 |  0.006377 |
| 1d     | 0.000016 | 0.001608 |  -0.004276 |   0.009499 | -0.001000 |  -0.000384 |  0.000554 |
| 1w     | -0.001199 | 0.000202 |  -0.002559 |  -0.000351 | -0.001333 |  -0.001191 | -0.001079 |
| 1m     | -0.001275 | 0.000183 |  -0.001813 |  -0.000816 | -0.001342 |  -0.001248 | -0.001181 |
| 3m     | -0.001095 | 0.000130 |  -0.001464 |  -0.000946 | -0.001152 |  -0.001107 | -0.000970 |

**Observation**: Short windows have positive objectives (aggressive), 
long windows have negative objectives (conservative with Omega constraints).

### 3.3 Capital Utilization

| Window | Avg Market Value | Long Sum | Short Sum | Margin Used |
|--------|------------------|----------|-----------|-------------|
| 7h     |           0.9993 |   0.9993 |    0.0000 |      0.0000 |
| 1d     |           0.9999 |   0.9999 |    0.0000 |      0.0000 |
| 1w     |           1.0000 |   1.0000 |    0.0000 |      0.0000 |
| 1m     |           1.0000 |   1.0000 |    0.0000 |      0.0000 |
| 3m     |           1.0000 |   1.0000 |    0.0000 |      0.0000 |

**Note**: All configurations achieve ~100% capital utilization (~0.9993 market value).

## 4. Optimization Quality

### 4.1 Solution Quality Metrics

| Window | Success Rate | Optimal | Time Limit | Failed | Avg MIP Gap |
|--------|--------------|---------|------------|--------|-------------|
| 7h     |        100.0% |    5066 |          0 |      0 |    9.90e-07 |
| 1d     |        100.0% |    5049 |          0 |      0 |    1.21e-06 |
| 1w     |        100.0% |    4905 |          0 |      0 |    2.66e-07 |
| 1m     |        100.0% |    4353 |          0 |      0 |    7.61e-08 |
| 3m     |        100.0% |    2913 |          0 |      0 |    7.87e-07 |

**Result**: 100% optimal solutions across all windows - no timeouts or failures.

## 5. Model Complexity

| Window | Avg Variables | Avg Constraints | Variables/Period Ratio |
|--------|---------------|-----------------|------------------------|
| 7h     |          3792 |            3321 |                  541.7 |
| 1d     |          3809 |            3338 |                  158.7 |
| 1w     |          3953 |            3482 |                   23.5 |
| 1m     |          4505 |            4034 |                    6.3 |
| 3m     |          5945 |            5474 |                    2.8 |

**Analysis**:
- Base variables (independent of period): ~3786 (binary + weights + trading)
- Period-dependent variables: ~1 per period (ita[t] variables)
- Total variables = 3786 + T (where T = training periods)

## 6. Time Breakdown

| Window | Build Time | Solve Time | Build % | Solve % |
|--------|------------|------------|---------|---------|
| 7h     |     0.0056 s |     0.0203 s |    21.6% |    78.4% |
| 1d     |     0.0055 s |     0.0386 s |    12.6% |    87.4% |
| 1w     |     0.0060 s |     0.2751 s |     2.1% |    97.9% |
| 1m     |     0.0064 s |     0.8027 s |     0.8% |    99.2% |
| 3m     |     0.0073 s |     2.6016 s |     0.3% |    99.7% |

**Bottleneck**: Solve time dominates (85-98%), especially for larger windows.

## 7. Recommendations

### 7.1 Window Selection Guide

| Use Case | Recommended Window | Rationale |
|----------|-------------------|-----------|
| High-frequency trading | 7h | Fast rebalancing, 2-3 positions |
| Day trading | 1d | Daily rebalancing, 7-8 positions |
| Swing trading | 1w | Weekly rebalancing, 17 positions |
| Position trading | 1m | Monthly rebalancing, 21 positions |
| Long-term investing | 3m | Quarterly rebalancing, 23 positions |

### 7.2 GPU Acceleration Opportunity

**Current Performance**: 437 minutes total on CPU (Gurobi)

**cuOpt GPU Target**:
- Expected speedup: 10-100x
- Estimated total time: 4-44 minutes
- Most beneficial for 1w/1m/3m windows (slower solve times)

### 7.3 Future Work

1. **Implement cuOpt version** for GPU acceleration
2. **Backtest analysis** using actual returns data
3. **Transaction cost analysis** - impact on portfolio turnover
4. **Out-of-sample validation** - compare predicted vs actual performance
5. **Risk metrics** - Sharpe ratio, max drawdown, VaR

## 8. Statistical Summary

### Window: 7h
```
Optimization Statistics:
  Total periods optimized: 5066
  Success rate: 100.0%

Performance:
  Total time: 329.43s (5.49 min)
  Avg solve time: 0.0203s
  Min solve time: 0.0123s
  Max solve time: 0.2952s

Portfolio:
  Avg objective: 0.004087
  Avg positions: 2.4 long, 0.0 short
  Avg market value: 0.9993
  Avg portfolio return: 0.012389
```

### Window: 1d
```
Optimization Statistics:
  Total periods optimized: 5049
  Success rate: 100.0%

Performance:
  Total time: 526.34s (8.77 min)
  Avg solve time: 0.0386s
  Min solve time: 0.0251s
  Max solve time: 0.4184s

Portfolio:
  Avg objective: 0.000016
  Avg positions: 7.7 long, 0.0 short
  Avg market value: 0.9999
  Avg portfolio return: 0.003062
```

### Window: 1w
```
Optimization Statistics:
  Total periods optimized: 4905
  Success rate: 100.0%

Performance:
  Total time: 2523.78s (42.06 min)
  Avg solve time: 0.2751s
  Min solve time: 0.1159s
  Max solve time: 1.2093s

Portfolio:
  Avg objective: -0.001199
  Avg positions: 17.1 long, 0.0 short
  Avg market value: 1.0000
  Avg portfolio return: 0.000237
```

### Window: 1m
```
Optimization Statistics:
  Total periods optimized: 4353
  Success rate: 100.0%

Performance:
  Total time: 7443.04s (124.05 min)
  Avg solve time: 0.8027s
  Min solve time: 0.5375s
  Max solve time: 2.0911s

Portfolio:
  Avg objective: -0.001275
  Avg positions: 21.1 long, 0.0 short
  Avg market value: 1.0000
  Avg portfolio return: 0.000197
```

### Window: 3m
```
Optimization Statistics:
  Total periods optimized: 2913
  Success rate: 100.0%

Performance:
  Total time: 15302.65s (255.04 min)
  Avg solve time: 2.6016s
  Min solve time: 2.0908s
  Max solve time: 8.3148s

Portfolio:
  Avg objective: -0.001095
  Avg positions: 23.1 long, 0.0 short
  Avg market value: 1.0000
  Avg portfolio return: 0.000116
```
