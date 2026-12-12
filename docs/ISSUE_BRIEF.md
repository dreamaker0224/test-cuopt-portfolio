# cuOpt PDLP False Infeasibility Bug

## Summary

cuOpt 26.2.0 PDLP solver incorrectly reports "MIP Infeasible" for a portfolio optimization problem that **has a proven feasible solution** (verified with Gurobi on identical problem instance).

## Environment

- **cuOpt**: 26.2.0 (git hash: f73da24d)
- **CUDA**: 13.0
- **GPU**: NVIDIA GeForce RTX 5060 Ti (16GB)
- **Solver**: PDLP (Stable2 mode)

## Problem Instance

- **Type**: Omega Ratio Portfolio Optimization (MILP)
- **Size**: 4,557 constraints, 7,909 variables (1,677 binary)
- **Data**: 1200 periods × 1677 stocks

## Bug Evidence

### cuOpt Result: ❌ Infeasible

```
Root relaxation returned: INFEASIBLE
Dual infeasibility: 0.0 (dual feasible)
Primal infeasibility: 3.83e+08 (numerical issue)
Status: Infeasible
Solve Time: 63s
```

### Gurobi Result: ✅ Feasible

```
Status: TimeLimit (with feasible solution)
Objective: -0.00051630
Portfolio Return: 0.001539
MIP Gap: 1.21%
Solve Time: 1800s
```

**Conclusion**: Gurobi proves the problem is feasible. cuOpt's "Infeasible" verdict is incorrect.

## Root Cause

**Numerical instability** due to wide coefficient range:

```
Constraint matrix coefficients: [1e-08, 1e+00] (8 orders of magnitude)
```

cuOpt warning: *"input problem contains a large range of coefficients: consider reformulating to avoid numerical difficulties"*

## Secondary Issue: Wasteful Execution

After declaring root LP infeasible, cuOpt continues executing silently:

- Root LP fails at: ~9 seconds
- Total solve time: 63 seconds
- **Wasted time: ~54 seconds (86%)**

This wastes GPU/CPU resources on problems already determined infeasible.

## Minimal Reproducible Example

Complete MRE with synthetic data available at:
**GitHub**: https://github.com/[username]/cuopt-pdlp-infeasibility-bug

**Quick reproduction**:
```bash
pip install --extra-index-url=https://pypi.nvidia.com 'cuopt-cu13==26.2.*'
git clone https://github.com/[username]/cuopt-pdlp-infeasibility-bug.git
cd cuopt-pdlp-infeasibility-bug
python generate_synthetic_data.py
python omega_cuopt_bug_mre.py
# Expected: Reports "Infeasible" (bug)
```

## Request

1. **Bug confirmation**: Is this a known PDLP numerical stability issue?
2. **Workaround**: Recommended settings or reformulation to avoid false infeasibility?
3. **Fix timeline**: When can we expect a patch?
4. **Alternative**: Should we avoid PDLP for portfolio optimization?

## Impact

This bug prevents using cuOpt on large-scale portfolio optimization (1200+ periods), significantly limiting cuOpt's applicability in financial optimization.

---

**Full details**: See GitHub repo for complete logs, Gurobi comparison, and technical analysis.

**Report Date**: 2026-03-29
