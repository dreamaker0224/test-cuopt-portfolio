#!/usr/bin/env python3
"""
Vehicle Routing Problem (CVRP) - Gurobi Implementation
使用 MTZ (Miller-Tucker-Zemlin) formulation
"""

import gurobipy as gp
from gurobipy import GRB
import numpy as np
import pandas as pd
import time
import sys
import os
from datetime import datetime
import math

class VRPParser:
    """Parse VRPLIB format files"""

    def __init__(self, filename):
        self.filename = filename
        self.name = None
        self.dimension = None
        self.capacity = None
        self.edge_weight_type = None
        self.coordinates = {}
        self.demands = {}
        self.depot = None

    def parse(self):
        """Parse VRP file"""
        with open(self.filename, 'r') as f:
            lines = f.readlines()

        section = None
        for line in lines:
            line = line.strip()

            if not line or line == 'EOF':
                continue

            # Header information
            if line.startswith('NAME'):
                self.name = line.split(':')[1].strip()
            elif line.startswith('DIMENSION'):
                self.dimension = int(line.split(':')[1].strip())
            elif line.startswith('CAPACITY'):
                self.capacity = int(line.split(':')[1].strip())
            elif line.startswith('EDGE_WEIGHT_TYPE'):
                self.edge_weight_type = line.split(':')[1].strip()

            # Section markers
            elif line == 'NODE_COORD_SECTION':
                section = 'COORD'
            elif line == 'DEMAND_SECTION':
                section = 'DEMAND'
            elif line == 'DEPOT_SECTION':
                section = 'DEPOT'

            # Section data
            elif section == 'COORD':
                parts = line.split()
                if len(parts) == 3:
                    node_id = int(parts[0])
                    x = float(parts[1])
                    y = float(parts[2])
                    self.coordinates[node_id] = (x, y)

            elif section == 'DEMAND':
                parts = line.split()
                if len(parts) == 2:
                    node_id = int(parts[0])
                    demand = int(parts[1])
                    self.demands[node_id] = demand

            elif section == 'DEPOT':
                if line != '-1':
                    self.depot = int(line)

        return self

    def calculate_distances(self):
        """Calculate Euclidean distance matrix"""
        n = self.dimension
        distances = np.zeros((n+1, n+1))  # 1-indexed

        for i in range(1, n+1):
            for j in range(1, n+1):
                if i != j:
                    x1, y1 = self.coordinates[i]
                    x2, y2 = self.coordinates[j]
                    dist = math.sqrt((x2-x1)**2 + (y2-y1)**2)
                    distances[i][j] = dist

        return distances


class VRPSolver:
    """CVRP Solver using Gurobi with MTZ formulation"""

    def __init__(self, vrp_data, num_vehicles=None, time_limit=3600):
        self.vrp = vrp_data
        self.distances = vrp_data.calculate_distances()
        self.num_vehicles = num_vehicles if num_vehicles else self.estimate_vehicles()
        self.time_limit = time_limit
        self.model = None
        self.x = {}
        self.u = {}
        self.solution = None

    def estimate_vehicles(self):
        """Estimate number of vehicles needed based on total demand"""
        total_demand = sum(self.vrp.demands.values())
        min_vehicles = math.ceil(total_demand / self.vrp.capacity)
        # Add some buffer
        return min(min_vehicles + 2, self.vrp.dimension - 1)

    def build_model(self):
        """Build Gurobi MILP model for CVRP"""
        print(f"\n{'='*80}")
        print(f"  Building CVRP Model")
        print(f"{'='*80}")
        print(f"Instance: {self.vrp.name}")
        print(f"Nodes: {self.vrp.dimension} (1 depot + {self.vrp.dimension-1} customers)")
        print(f"Vehicles: {self.num_vehicles}")
        print(f"Capacity: {self.vrp.capacity}")
        print(f"Depot: Node {self.vrp.depot}")
        print()

        # Create model
        self.model = gp.Model(f"CVRP_{self.vrp.name}")
        self.model.setParam('OutputFlag', 1)
        self.model.setParam('TimeLimit', self.time_limit)
        self.model.setParam('MIPGap', 0.01)  # 1% optimality gap
        self.model.setParam('Threads', 4)

        n = self.vrp.dimension
        depot = self.vrp.depot
        K = self.num_vehicles

        # ====================================================================
        # Decision Variables
        # ====================================================================

        # x[i,j,k] = 1 if vehicle k travels from node i to node j
        print("Creating routing variables...")
        for k in range(K):
            for i in range(1, n+1):
                for j in range(1, n+1):
                    if i != j:
                        self.x[i,j,k] = self.model.addVar(
                            vtype=GRB.BINARY,
                            name=f'x_{i}_{j}_{k}'
                        )

        # u[i,k] = cumulative load of vehicle k when leaving node i
        # Used for MTZ subtour elimination
        print("Creating load variables...")
        for k in range(K):
            for i in range(1, n+1):
                if i != depot:
                    self.u[i,k] = self.model.addVar(
                        vtype=GRB.CONTINUOUS,
                        lb=0,
                        ub=self.vrp.capacity,
                        name=f'u_{i}_{k}'
                    )

        # ====================================================================
        # Objective Function: Minimize total distance
        # ====================================================================

        print("Setting objective...")
        obj = gp.quicksum(
            self.distances[i][j] * self.x[i,j,k]
            for k in range(K)
            for i in range(1, n+1)
            for j in range(1, n+1)
            if i != j
        )
        self.model.setObjective(obj, GRB.MINIMIZE)

        # ====================================================================
        # Constraints
        # ====================================================================

        print("Adding constraints...")

        # 1. Each customer must be visited exactly once by exactly one vehicle
        print("  - Visit constraints...")
        for i in range(1, n+1):
            if i != depot:
                self.model.addConstr(
                    gp.quicksum(
                        self.x[i,j,k]
                        for k in range(K)
                        for j in range(1, n+1)
                        if j != i
                    ) == 1,
                    name=f'visit_{i}'
                )

        # 2. Flow conservation: if vehicle enters a node, it must leave
        print("  - Flow conservation...")
        for k in range(K):
            for j in range(1, n+1):
                self.model.addConstr(
                    gp.quicksum(self.x[i,j,k] for i in range(1, n+1) if i != j) ==
                    gp.quicksum(self.x[j,i,k] for i in range(1, n+1) if i != j),
                    name=f'flow_{j}_{k}'
                )

        # 3. Each vehicle starts from depot
        print("  - Depot start constraints...")
        for k in range(K):
            self.model.addConstr(
                gp.quicksum(self.x[depot,j,k] for j in range(1, n+1) if j != depot) <= 1,
                name=f'depot_start_{k}'
            )

        # 4. Each vehicle returns to depot
        print("  - Depot return constraints...")
        for k in range(K):
            self.model.addConstr(
                gp.quicksum(self.x[i,depot,k] for i in range(1, n+1) if i != depot) <= 1,
                name=f'depot_return_{k}'
            )

        # 5. MTZ subtour elimination and capacity constraints
        print("  - MTZ subtour elimination and capacity...")
        M = self.vrp.capacity  # Big-M
        for k in range(K):
            for i in range(1, n+1):
                if i == depot:
                    continue
                for j in range(1, n+1):
                    if j == depot or i == j:
                        continue

                    # MTZ: u[i,k] + demand[j] <= u[j,k] + M(1 - x[i,j,k])
                    self.model.addConstr(
                        self.u[i,k] + self.vrp.demands[j] <=
                        self.u[j,k] + M * (1 - self.x[i,j,k]),
                        name=f'mtz_{i}_{j}_{k}'
                    )

        # 6. Load constraints: u[i,k] >= demand[i] for visited nodes
        print("  - Load lower bounds...")
        for k in range(K):
            for i in range(1, n+1):
                if i != depot:
                    self.model.addConstr(
                        self.u[i,k] >= self.vrp.demands[i] * gp.quicksum(
                            self.x[j,i,k] for j in range(1, n+1) if j != i
                        ),
                        name=f'load_lb_{i}_{k}'
                    )

        # 7. Capacity constraints: total load <= capacity
        print("  - Vehicle capacity...")
        for k in range(K):
            for i in range(1, n+1):
                if i != depot:
                    self.model.addConstr(
                        self.u[i,k] <= self.vrp.capacity,
                        name=f'capacity_{i}_{k}'
                    )

        self.model.update()

        print(f"\n{'='*80}")
        print(f"  Model Statistics")
        print(f"{'='*80}")
        print(f"Variables: {self.model.NumVars:,}")
        print(f"  - Binary: {self.model.NumBinVars:,}")
        print(f"  - Continuous: {self.model.NumVars - self.model.NumBinVars:,}")
        print(f"Constraints: {self.model.NumConstrs:,}")
        print(f"Nonzeros: {self.model.NumNZs:,}")
        print(f"{'='*80}\n")

        return self

    def solve(self):
        """Solve the CVRP model"""
        print(f"\n{'='*80}")
        print(f"  Solving CVRP")
        print(f"{'='*80}\n")

        start_time = time.time()
        self.model.optimize()
        solve_time = time.time() - start_time

        print(f"\n{'='*80}")
        print(f"  Solution Summary")
        print(f"{'='*80}")

        if self.model.status == GRB.OPTIMAL:
            print(f"✅ Optimal solution found!")
            print(f"Solve time: {solve_time:.2f}s")
            print(f"Objective (total distance): {self.model.ObjVal:.2f}")
            print(f"MIP Gap: {self.model.MIPGap*100:.2f}%")

            self.extract_solution()
            self.print_routes()

        elif self.model.status == GRB.TIME_LIMIT:
            print(f"⏱️  Time limit reached")
            print(f"Best objective: {self.model.ObjVal:.2f}")
            print(f"Best bound: {self.model.ObjBound:.2f}")
            print(f"MIP Gap: {self.model.MIPGap*100:.2f}%")

            if self.model.SolCount > 0:
                self.extract_solution()
                self.print_routes()

        else:
            print(f"❌ No solution found")
            print(f"Status: {self.model.status}")

        print(f"{'='*80}\n")

        return self.get_results(solve_time)

    def extract_solution(self):
        """Extract solution routes from decision variables"""
        routes = []
        n = self.vrp.dimension
        depot = self.vrp.depot

        for k in range(self.num_vehicles):
            route = [depot]
            current = depot
            route_demand = 0
            route_distance = 0

            # Follow the route
            while True:
                next_node = None
                for j in range(1, n+1):
                    if j != current and (current,j,k) in self.x:
                        if self.x[current,j,k].X > 0.5:  # Binary variable is 1
                            next_node = j
                            route_distance += self.distances[current][j]
                            break

                if next_node is None or next_node == depot:
                    if next_node == depot:
                        route.append(depot)
                        route_distance += self.distances[current][depot]
                    break

                route.append(next_node)
                route_demand += self.vrp.demands[next_node]
                current = next_node

            # Only include routes that visit customers
            if len(route) > 2:
                routes.append({
                    'vehicle': k + 1,
                    'route': route,
                    'demand': route_demand,
                    'distance': route_distance,
                    'customers': len(route) - 2
                })

        self.solution = {
            'routes': routes,
            'num_routes': len(routes),
            'total_distance': self.model.ObjVal,
            'total_demand': sum(r['demand'] for r in routes)
        }

    def print_routes(self):
        """Print solution routes"""
        if not self.solution:
            return

        print(f"\n{'='*80}")
        print(f"  Routes")
        print(f"{'='*80}")
        print(f"Active vehicles: {self.solution['num_routes']}")
        print(f"Total distance: {self.solution['total_distance']:.2f}")
        print(f"Total demand: {self.solution['total_demand']}")
        print()

        for route_info in self.solution['routes']:
            route = route_info['route']
            route_str = ' -> '.join(map(str, route))
            print(f"Vehicle {route_info['vehicle']:2d}: {route_str}")
            print(f"            Customers: {route_info['customers']:2d}, "
                  f"Demand: {route_info['demand']:4d}/{self.vrp.capacity}, "
                  f"Distance: {route_info['distance']:.2f}")
            print()

    def get_results(self, solve_time):
        """Get results dictionary"""
        results = {
            'instance': self.vrp.name,
            'dimension': self.vrp.dimension,
            'capacity': self.vrp.capacity,
            'num_vehicles_available': self.num_vehicles,
            'solve_time': solve_time,
            'status': self.model.status,
        }

        if self.model.status in [GRB.OPTIMAL, GRB.TIME_LIMIT] and self.model.SolCount > 0:
            results.update({
                'objective': self.model.ObjVal,
                'best_bound': self.model.ObjBound,
                'mip_gap': self.model.MIPGap,
                'num_routes_used': self.solution['num_routes'] if self.solution else 0,
                'total_demand': self.solution['total_demand'] if self.solution else 0,
            })

        return results

    def save_solution(self, output_file):
        """Save solution to Excel"""
        if not self.solution:
            print("No solution to save")
            return

        # Summary sheet
        summary_data = {
            'Instance': [self.vrp.name],
            'Dimension': [self.vrp.dimension],
            'Capacity': [self.vrp.capacity],
            'Vehicles_Available': [self.num_vehicles],
            'Vehicles_Used': [self.solution['num_routes']],
            'Total_Distance': [self.solution['total_distance']],
            'Total_Demand': [self.solution['total_demand']],
            'Status': ['Optimal' if self.model.status == GRB.OPTIMAL else 'Feasible'],
            'MIP_Gap': [self.model.MIPGap],
            'Solve_Time': [self.model.Runtime],
            'Timestamp': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        }
        df_summary = pd.DataFrame(summary_data)

        # Routes sheet
        routes_data = []
        for route_info in self.solution['routes']:
            routes_data.append({
                'Vehicle': route_info['vehicle'],
                'Route': ' -> '.join(map(str, route_info['route'])),
                'Customers': route_info['customers'],
                'Demand': route_info['demand'],
                'Capacity_Used_%': route_info['demand'] / self.vrp.capacity * 100,
                'Distance': route_info['distance']
            })
        df_routes = pd.DataFrame(routes_data)

        # Save to Excel
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df_summary.to_excel(writer, sheet_name='Summary', index=False)
            df_routes.to_excel(writer, sheet_name='Routes', index=False)

        print(f"✅ Solution saved to: {output_file}")


def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("Usage: python vrp_gurobi.py <vrp_file> [num_vehicles] [time_limit]")
        print("\nExamples:")
        print("  python vrp_gurobi.py datasets/vrp/A-n32-k5.vrp")
        print("  python vrp_gurobi.py datasets/vrp/A-n32-k5.vrp 5 600")
        sys.exit(1)

    vrp_file = sys.argv[1]
    num_vehicles = int(sys.argv[2]) if len(sys.argv) > 2 else None
    time_limit = int(sys.argv[3]) if len(sys.argv) > 3 else 3600

    print(f"\n{'='*80}")
    print(f"  Vehicle Routing Problem - Gurobi Solver")
    print(f"{'='*80}")
    print(f"VRP file: {vrp_file}")
    print(f"Time limit: {time_limit}s")
    print(f"{'='*80}\n")

    # Parse VRP file
    print("Parsing VRP file...")
    vrp_data = VRPParser(vrp_file).parse()

    # Build and solve
    solver = VRPSolver(vrp_data, num_vehicles=num_vehicles, time_limit=time_limit)
    solver.build_model()
    results = solver.solve()

    # Save solution
    output_dir = '../../../results/gurobi/VRP'
    os.makedirs(output_dir, exist_ok=True)
    output_file = f"{output_dir}/vrp_{vrp_data.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    solver.save_solution(output_file)

    print(f"\n{'='*80}")
    print(f"  Execution Complete")
    print(f"{'='*80}\n")

    return results


if __name__ == "__main__":
    main()
