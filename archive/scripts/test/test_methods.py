#!/usr/bin/env python3
from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MAXIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings
import sys

# Simple test problem
problem = Problem("test")
x = problem.addVariable(vtype=CONTINUOUS, lb=0, ub=10, name="x")
y = problem.addVariable(vtype=CONTINUOUS, lb=0, ub=10, name="y")

problem.setObjective(x + y, sense=MAXIMIZE)
problem.addConstraint(x + 2*y <= 14, name="c1")
problem.addConstraint(3*x + y <= 18, name="c2")

# Test different method values
method = sys.argv[1] if len(sys.argv) > 1 else "0"

settings = SolverSettings()
settings.set_parameter("method", method)
settings.set_parameter("time_limit", 10)

print(f"\n{'='*60}")
print(f"Testing method = {method}")
print(f"{'='*60}\n")

problem.solve(settings)

print(f"\nStatus: {problem.Status.name}")
print(f"Objective: {problem.ObjValue}")

