#!/bin/bash
# Quick Start Script for Omega Gurobi Optimization

echo "======================================================================"
echo "Omega Ratio Portfolio Optimization - Quick Start"
echo "======================================================================"
echo ""

# Check if we're in the right directory
if [ ! -f "datasets/sp500_2y_hourly_returns.csv" ]; then
    echo "❌ Error: Please run this script from project root directory"
    echo "   Expected: /home/justin/lab/lingo-to-cuopt-parser"
    exit 1
fi

echo "✓ Found dataset: datasets/sp500_2y_hourly_returns.csv"
echo ""

# Step 1: Setup environment
echo "Step 1: Setting up Python environment..."
if [ ! -d "script/gurobi/venv" ]; then
    echo "  Creating virtual environment..."
    cd script/gurobi
    python3 -m venv venv 2>&1
    if [ $? -ne 0 ]; then
        echo "  ❌ Failed to create virtual environment"
        echo "  Please install python3-venv first:"
        echo "    sudo apt-get install python3-venv python3-full"
        exit 1
    fi
    cd ../..
    echo "  ✓ Virtual environment created"
else
    echo "  ✓ Virtual environment already exists"
fi

echo ""
echo "Step 2: Installing dependencies..."
source script/gurobi/venv/bin/activate

# Upgrade pip
pip install --upgrade pip > /dev/null 2>&1

# Install dependencies
pip install -r script/gurobi/requirements.txt
if [ $? -ne 0 ]; then
    echo "  ❌ Failed to install dependencies"
    echo "  Please check your internet connection and try again"
    exit 1
fi

echo "  ✓ Dependencies installed"
echo ""

# Step 3: Check Gurobi license
echo "Step 3: Checking Gurobi license..."
python -c "import gurobipy; gp=gurobipy; m=gp.Model(); print('  ✓ Gurobi license valid')" 2>&1
if [ $? -ne 0 ]; then
    echo ""
    echo "  ⚠️  Gurobi license not found or invalid"
    echo ""
    echo "  Please install a Gurobi license:"
    echo "    - Academic (free): https://www.gurobi.com/academia/"
    echo "    - Trial: https://www.gurobi.com/downloads/"
    echo ""
    echo "  After obtaining the license, place gurobi.lic in:"
    echo "    - /opt/gurobi/gurobi.lic"
    echo "    - OR $HOME/gurobi.lic"
    echo "    - OR set: export GRB_LICENSE_FILE=/path/to/gurobi.lic"
    echo ""
    read -p "  Press Enter to continue anyway or Ctrl+C to exit..."
fi

echo ""
echo "======================================================================"
echo "Setup Complete!"
echo "======================================================================"
echo ""
echo "To run the optimization:"
echo "  cd /home/justin/lab/lingo-to-cuopt-parser"
echo "  source script/gurobi/venv/bin/activate"
echo "  python script/gurobi/omega_gurobi.py"
echo ""
echo "Results will be saved to: results/omega_gurobi_results.xlsx"
echo ""
echo "Expected runtime: 30-60 minutes for 717 optimization periods"
echo "======================================================================"
