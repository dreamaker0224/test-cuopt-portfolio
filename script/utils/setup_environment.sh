#!/bin/bash
# Setup script for Omega Gurobi environment

echo "Setting up Gurobi environment for Omega optimization..."

# Check if python3-venv is installed
if ! dpkg -l | grep -q python3-venv; then
    echo "python3-venv not found. Installing..."
    sudo apt-get update
    sudo apt-get install -y python3-venv python3-full
fi

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Setup complete!"
echo ""
echo "To activate the environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "Then run the script with:"
echo "  python omega_gurobi.py"
echo ""
echo "Note: You still need to install a Gurobi license."
echo "Visit: https://www.gurobi.com/downloads/"
