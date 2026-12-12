# Omega Ratio Portfolio Optimization with Gurobi

## Overview
This script converts the LINGO Omega ratio model to Gurobi Python implementation with rolling window optimization.

## Prerequisites

### 1. Install Python packages
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Install Gurobi License
Gurobi requires a license. You can get:
- **Free academic license**: https://www.gurobi.com/academia/academic-program-and-licenses/
- **Free trial license**: https://www.gurobi.com/downloads/
- **Commercial license**: Contact Gurobi sales

After obtaining the license:
```bash
# Download license file (gurobi.lic) and place it in:
# - Linux: /opt/gurobi/gurobi.lic or $HOME/gurobi.lic
# - Or set environment variable: export GRB_LICENSE_FILE=/path/to/gurobi.lic
```

## Running the Script

```bash
# From project root directory
python3 script/gurobi/omega_gurobi.py
```

## Output

The script generates `results/omega_gurobi_results.xlsx` with 4 sheets:

1. **Summary**: Optimization results per period
   - Objective value, psi, market value
   - Long/short sums, portfolio returns
   - Number of positions

2. **Weights**: Portfolio weights for each stock per period
   - Columns: period, date_start, date_end, then each stock

3. **Performance**: Timing metrics for cuOpt comparison
   - Model build time
   - Solve time
   - MIP gap
   - Number of variables/constraints

4. **Params**: All parameter settings used

## Model Parameters

- `PERIOD = 60`: Training window size (hours)
- `DELTA = 0.5`: Omega ratio parameter
- `TAU = 0.001`: Threshold return
- `TS1-TS4 = 0.0025`: Transaction costs
- `LOW = 0.01`: Minimum position size
- `UP = 1.0`: Maximum position size
- `MARGIN = 1.0`: Short position margin
- `REQUIRED_RETURN = 0.00001`: Minimum portfolio return
- `STEP = 7`: Rolling window step (hours)

## Expected Runtime

- Dataset: 5073 periods × 473 stocks
- Number of optimization periods: ~717
- Expected time: 30-60 minutes (depends on hardware and Gurobi settings)

## Troubleshooting

### Import Error: No module named 'gurobipy'
```bash
pip install gurobipy
```

### License Error
Check that your Gurobi license is properly installed:
```bash
gurobi_cl --license
```

### Memory Issues
If you encounter memory issues with large datasets:
- Reduce the number of stocks
- Reduce the training window size (PERIOD)
- Increase the step size (STEP)
