
import pandas as pd
import numpy as np
import time
import json
import sys

# Parameters
L_MIN = 0.01
U_MAX = 0.4
REQUIRED_RETURN = 0.0001
TIME_LIMIT = 1800
NUM_THREADS = 10
DATA_FILE = "datasets/russell3000/us_stocks_30y_daily_returns.csv"

# Load data
df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True)
returns_window = df.iloc[0:4800]
avg_returns = returns_window.mean(axis=0).values
returns_array = returns_window.values
T, N = returns_array.shape

start_time = time.time()

if "gurobi" == "cuopt":
    from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
    from cuopt.linear_programming.solver_settings import SolverSettings

    model_start = time.time()
    problem = Problem("MAD_4800d")

    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f"w_{i}")
         for i in range(N)]
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f"z_{i}")
         for i in range(N)]
    d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"d_plus_{t}")
              for t in range(T)]
    d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f"d_minus_{t}")
               for t in range(T)]

    model_build_time = time.time() - model_start

    mad = (1.0 / T) * sum(d_plus[t] + d_minus[t] for t in range(T))
    problem.setObjective(mad, sense=MINIMIZE)

    problem.addConstraint(sum(w[i] for i in range(N)) == 1, name="budget")
    problem.addConstraint(
        sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    for i in range(N):
        problem.addConstraint(w[i] >= L_MIN * z[i], name=f"w_lower_{i}")
        problem.addConstraint(w[i] <= U_MAX * z[i], name=f"w_upper_{i}")

    for t in range(T):
        deviation_t = sum((returns_array[t, i] - avg_returns[i]) * w[i]
                         for i in range(N))
        problem.addConstraint(
            d_plus[t] - d_minus[t] == deviation_t,
            name=f"deviation_eq_{t}"
        )

    settings = SolverSettings()
    settings.set_parameter("time_limit", TIME_LIMIT)
    settings.set_parameter("num_cpu_threads", NUM_THREADS)

    solve_start = time.time()
    problem.solve(settings)
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    status = problem.Status.name

    result = {
        "solver": "cuOpt",
        "window_size": 4800,
        "status": status,
        "solve_time": round(solve_time, 2),
        "build_time": round(model_build_time, 3),
        "total_time": round(total_time, 2),
        "variables": N * 2 + T * 2,
        "constraints": 2 + N * 2 + T,
        "periods": T,
        "stocks": N
    }

    if status in ["Optimal", "FeasibleFound", "TimeLimit"]:
        w_vals = np.array([w[i].getValue() for i in range(N)])
        mad_value = problem.ObjValue
        num_assets = int(np.sum(w_vals > 1e-6))
        max_weight = float(np.max(w_vals))

        result.update({
            "objective": float(mad_value),
            "mad": float(mad_value),
            "num_assets": num_assets,
            "max_weight": max_weight,
            "mip_gap": None
        })

else:  # Gurobi
    import gurobipy as gp
    from gurobipy import GRB

    model_start = time.time()
    model = gp.Model("MAD_4800d")
    model.setParam("OutputFlag", 1)
    model.setParam("TimeLimit", TIME_LIMIT)
    model.setParam("Threads", NUM_THREADS)
    model.setParam("MIPGap", 1e-4)

    w = model.addVars(N, lb=0, ub=U_MAX, vtype=GRB.CONTINUOUS, name="w")
    z = model.addVars(N, vtype=GRB.BINARY, name="z")
    d_plus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name="d_plus")
    d_minus = model.addVars(T, lb=0, vtype=GRB.CONTINUOUS, name="d_minus")

    model.update()
    model_build_time = time.time() - model_start

    mad = (1.0 / T) * gp.quicksum(d_plus[t] + d_minus[t] for t in range(T))
    model.setObjective(mad, GRB.MINIMIZE)

    model.addConstr(gp.quicksum(w[i] for i in range(N)) == 1, name="budget")
    model.addConstr(
        gp.quicksum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN,
        name="min_return"
    )

    for i in range(N):
        model.addConstr(w[i] >= L_MIN * z[i], name=f"w_lower_{i}")
        model.addConstr(w[i] <= U_MAX * z[i], name=f"w_upper_{i}")

    for t in range(T):
        deviation_t = gp.quicksum(
            (returns_array[t, i] - avg_returns[i]) * w[i] for i in range(N)
        )
        model.addConstr(
            d_plus[t] - d_minus[t] == deviation_t,
            name=f"deviation_eq_{t}"
        )

    solve_start = time.time()
    model.optimize()
    solve_time = time.time() - solve_start
    total_time = time.time() - start_time

    status_code = model.status
    status_map = {
        GRB.OPTIMAL: "Optimal",
        GRB.TIME_LIMIT: "TimeLimit",
        GRB.INFEASIBLE: "Infeasible",
        GRB.UNBOUNDED: "Unbounded"
    }
    status = status_map.get(status_code, f"Status_{status_code}")

    result = {
        "solver": "Gurobi",
        "window_size": 4800,
        "status": status,
        "solve_time": round(solve_time, 2),
        "build_time": round(model_build_time, 3),
        "total_time": round(total_time, 2),
        "variables": N * 2 + T * 2,
        "constraints": 2 + N * 2 + T,
        "periods": T,
        "stocks": N
    }

    if status_code in [GRB.OPTIMAL, GRB.TIME_LIMIT] and model.SolCount > 0:
        w_vals = np.array([w[i].X for i in range(N)])
        mad_value = model.ObjVal
        num_assets = int(np.sum(w_vals > 1e-6))
        max_weight = float(np.max(w_vals))

        mip_gap = model.MIPGap if hasattr(model, "MIPGap") else None
        node_count = model.NodeCount if hasattr(model, "NodeCount") else None

        result.update({
            "objective": float(mad_value),
            "mad": float(mad_value),
            "num_assets": num_assets,
            "max_weight": max_weight,
            "mip_gap": float(mip_gap) if mip_gap is not None else None,
            "node_count": int(node_count) if node_count is not None else None
        })

print(json.dumps(result))
