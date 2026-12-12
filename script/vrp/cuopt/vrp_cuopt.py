#!/usr/bin/env python3
"""
Vehicle Routing Problem (CVRP) - cuOpt Implementation
使用 NVIDIA cuOpt GPU-accelerated routing solver
"""

from cuopt import routing
import cudf
import numpy as np
import pandas as pd
import time
import sys
import os
from datetime import datetime
import math

# Import VRP parser from Gurobi implementation
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'gurobi', 'vrp'))
from vrp_gurobi import VRPParser


class CuOptVRPSolver:
    """CVRP Solver using cuOpt GPU-accelerated routing"""

    def __init__(self, vrp_data, num_vehicles=None, time_limit=3600):
        self.vrp = vrp_data
        self.distances = vrp_data.calculate_distances()
        self.num_vehicles = num_vehicles if num_vehicles else self.estimate_vehicles()
        self.time_limit = time_limit
        self.data_model = None
        self.solver_settings = None
        self.solution = None
        self.routing_solution = None

    def estimate_vehicles(self):
        """Estimate number of vehicles needed based on total demand"""
        total_demand = sum(self.vrp.demands.values())
        min_vehicles = math.ceil(total_demand / self.vrp.capacity)
        # Add buffer
        return min(min_vehicles + 2, self.vrp.dimension - 1)

    def build_model(self):
        """Build cuOpt routing model"""
        print(f"\n{'='*80}")
        print(f"  Building cuOpt CVRP Model")
        print(f"{'='*80}")
        print(f"Instance: {self.vrp.name}")
        print(f"Nodes: {self.vrp.dimension} (1 depot + {self.vrp.dimension-1} customers)")
        print(f"Vehicles: {self.num_vehicles}")
        print(f"Capacity: {self.vrp.capacity}")
        print(f"Depot: Node {self.vrp.depot}")
        print()

        n = self.vrp.dimension
        depot = self.vrp.depot

        # Create cuOpt DataModel
        # Note: cuOpt uses 0-indexed locations
        self.data_model = routing.DataModel(n, self.num_vehicles)

        # ====================================================================
        # Cost Matrix (Distance Matrix)
        # ====================================================================
        print("Adding cost matrix...")

        # Convert numpy distance matrix to cudf DataFrame
        # cuOpt expects float32 for better GPU performance
        cost_matrix = cudf.DataFrame(self.distances.astype(np.float32))
        self.data_model.add_cost_matrix(cost_matrix)

        # ====================================================================
        # Capacity Dimension (Demands and Vehicle Capacity)
        # ====================================================================
        print("Adding capacity dimension...")

        # Prepare demand array (1-indexed to 0-indexed)
        # Depot has 0 demand
        demands = [self.vrp.demands.get(i, 0) for i in range(1, n+1)]
        demand_series = cudf.Series(demands, dtype=np.int32)

        # All vehicles have the same capacity
        capacity_series = cudf.Series([self.vrp.capacity] * self.num_vehicles, dtype=np.int32)

        self.data_model.add_capacity_dimension(
            "demand",
            demand_series,
            capacity_series
        )

        # ====================================================================
        # Vehicle Locations (Optional, defaults to node 0)
        # ====================================================================
        # cuOpt默認使用索引 0 作為 depot
        # 如果 depot 不是節點 1（在我們的系統中索引 0），需要調整
        if depot != 1:
            print(f"⚠️  Warning: Depot is node {depot}, but cuOpt defaults to index 0")
            print(f"   Adjusting vehicle start/end locations...")

            # Set vehicle start and end locations to depot index (depot-1 in 0-indexed)
            depot_idx = depot - 1
            vehicle_starts = cudf.Series([depot_idx] * self.num_vehicles, dtype=np.int32)
            vehicle_ends = cudf.Series([depot_idx] * self.num_vehicles, dtype=np.int32)

            self.data_model.set_vehicle_locations(vehicle_starts, vehicle_ends)

        # ====================================================================
        # Solver Settings
        # ====================================================================
        print("Configuring solver...")
        self.solver_settings = routing.SolverSettings()

        # Time limit (in seconds)
        self.solver_settings.time_limit = self.time_limit

        # Set solution quality/speed tradeoff
        # Higher climber_time_limit for better solutions but slower
        if n < 100:
            # Small instances: focus on quality
            self.solver_settings.climber_time_limit = 2.0
        elif n < 500:
            # Medium instances: balanced
            self.solver_settings.climber_time_limit = 5.0
        else:
            # Large instances: focus on speed
            self.solver_settings.climber_time_limit = 10.0

        print(f"\n{'='*80}")
        print(f"  Model Statistics")
        print(f"{'='*80}")
        print(f"Locations: {n:,}")
        print(f"Vehicles: {self.num_vehicles:,}")
        print(f"Total Demand: {sum(self.vrp.demands.values()):,}")
        print(f"Vehicle Capacity: {self.vrp.capacity}")
        print(f"Time Limit: {self.time_limit}s")
        print(f"Climber Time Limit: {self.solver_settings.climber_time_limit}s")
        print(f"{'='*80}\n")

        return self

    def solve(self):
        """Solve the CVRP using cuOpt"""
        print(f"\n{'='*80}")
        print(f"  Solving CVRP with cuOpt")
        print(f"{'='*80}\n")

        start_time = time.time()

        try:
            # Solve using cuOpt routing solver
            self.routing_solution = routing.Solve(self.data_model, self.solver_settings)

            solve_time = time.time() - start_time

            # Get solution status
            status = self.routing_solution.get_status()

            print(f"\n{'='*80}")
            print(f"  Solution Summary")
            print(f"{'='*80}")

            if status == 0:  # SUCCESS
                print(f"✅ Solution found!")
                print(f"Solve time: {solve_time:.2f}s")

                # Get solution details
                total_cost = self.routing_solution.get_total_objective()
                vehicle_count = self.routing_solution.get_vehicle_count()

                print(f"Objective (total distance): {total_cost:.2f}")
                print(f"Vehicles used: {vehicle_count}/{self.num_vehicles}")

                self.extract_solution()
                self.print_routes()

            else:
                print(f"⚠️  Solution status: {status}")
                print(f"Solve time: {solve_time:.2f}s")

                # Try to extract partial solution
                try:
                    total_cost = self.routing_solution.get_total_objective()
                    vehicle_count = self.routing_solution.get_vehicle_count()
                    print(f"Partial solution - Distance: {total_cost:.2f}, Vehicles: {vehicle_count}")

                    self.extract_solution()
                    self.print_routes()
                except:
                    print("Could not extract solution")

            print(f"{'='*80}\n")

        except Exception as e:
            solve_time = time.time() - start_time
            print(f"\n❌ Error during solve: {e}")
            import traceback
            traceback.print_exc()
            print(f"Time elapsed: {solve_time:.2f}s\n")

        return self.get_results(solve_time)

    def extract_solution(self):
        """Extract solution routes from cuOpt routing solution"""
        try:
            # Get route DataFrame from cuOpt
            # Returns: truck_id, route (location sequence)
            route_df = self.routing_solution.get_route()

            # Convert to pandas for easier manipulation
            route_pdf = route_df.to_pandas()

            # Group by truck_id to get individual routes
            routes = []
            for truck_id, group in route_pdf.groupby('truck_id'):
                # Get route sequence (locations are 0-indexed)
                route_locations = group['route'].tolist()

                # Convert back to 1-indexed for display
                route_1indexed = [loc + 1 for loc in route_locations]

                # Calculate route demand and distance
                route_demand = 0
                route_distance = 0

                for i in range(len(route_locations)):
                    loc = route_locations[i]
                    # Skip depot
                    if loc + 1 != self.vrp.depot:
                        route_demand += self.vrp.demands.get(loc + 1, 0)

                    # Calculate distance
                    if i < len(route_locations) - 1:
                        loc_from = route_locations[i] + 1
                        loc_to = route_locations[i + 1] + 1
                        route_distance += self.distances[loc_from][loc_to]

                # Count customers (exclude depot visits)
                customers = len([loc for loc in route_1indexed if loc != self.vrp.depot])

                if customers > 0:  # Only add routes that serve customers
                    routes.append({
                        'vehicle': int(truck_id) + 1,  # 1-indexed vehicle ID
                        'route': route_1indexed,
                        'demand': route_demand,
                        'distance': route_distance,
                        'customers': customers
                    })

            total_cost = self.routing_solution.get_total_objective()

            self.solution = {
                'routes': routes,
                'num_routes': len(routes),
                'total_distance': total_cost,
                'total_demand': sum(r['demand'] for r in routes)
            }

        except Exception as e:
            print(f"Error extracting solution: {e}")
            import traceback
            traceback.print_exc()
            self.solution = None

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
            'solver': 'cuOpt',
            'dimension': self.vrp.dimension,
            'capacity': self.vrp.capacity,
            'num_vehicles_available': self.num_vehicles,
            'solve_time': solve_time,
        }

        if self.routing_solution:
            try:
                status = self.routing_solution.get_status()
                results['status'] = status

                if status == 0:  # SUCCESS
                    results['status_name'] = 'SUCCESS'
                    results['objective'] = self.routing_solution.get_total_objective()
                    results['num_routes_used'] = self.solution['num_routes'] if self.solution else 0
                    results['total_demand'] = self.solution['total_demand'] if self.solution else 0
                else:
                    results['status_name'] = f'STATUS_{status}'

            except Exception as e:
                results['error'] = str(e)

        return results

    def save_solution(self, output_file):
        """Save solution to Excel"""
        if not self.solution:
            print("No solution to save")
            return

        # Summary sheet
        summary_data = {
            'Instance': [self.vrp.name],
            'Solver': ['cuOpt GPU'],
            'Dimension': [self.vrp.dimension],
            'Capacity': [self.vrp.capacity],
            'Vehicles_Available': [self.num_vehicles],
            'Vehicles_Used': [self.solution['num_routes']],
            'Total_Distance': [self.solution['total_distance']],
            'Total_Demand': [self.solution['total_demand']],
            'Status': ['SUCCESS'],
            'Solve_Time': [self.get_results(0)['solve_time']],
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
        print("Usage: python vrp_cuopt.py <vrp_file> [num_vehicles] [time_limit]")
        print("\nExamples:")
        print("  python vrp_cuopt.py datasets/vrp/A-n32-k5.vrp")
        print("  python vrp_cuopt.py datasets/vrp/A-n32-k5.vrp 5 600")
        sys.exit(1)

    vrp_file = sys.argv[1]
    num_vehicles = int(sys.argv[2]) if len(sys.argv) > 2 else None
    time_limit = int(sys.argv[3]) if len(sys.argv) > 3 else 3600

    print(f"\n{'='*80}")
    print(f"  Vehicle Routing Problem - cuOpt GPU Solver")
    print(f"{'='*80}")
    print(f"VRP file: {vrp_file}")
    print(f"Time limit: {time_limit}s")
    print(f"{'='*80}\n")

    # Parse VRP file
    print("Parsing VRP file...")
    vrp_data = VRPParser(vrp_file).parse()

    # Build and solve
    solver = CuOptVRPSolver(vrp_data, num_vehicles=num_vehicles, time_limit=time_limit)
    solver.build_model()
    results = solver.solve()

    # Save solution
    output_dir = '../../../results/cuopt/VRP'
    os.makedirs(output_dir, exist_ok=True)
    output_file = f"{output_dir}/vrp_cuopt_{vrp_data.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    solver.save_solution(output_file)

    print(f"\n{'='*80}")
    print(f"  Execution Complete")
    print(f"{'='*80}\n")

    return results


if __name__ == "__main__":
    main()
