# main.py — Entry point: runs GA, handles CLI args, prints summary

import sys
import os
import time
import statistics

import config
from graph import Graph
from ga import run_independent
from logger import (ensure_results_dir, write_generation_csv,
                    write_run_summary, write_aggregate_summary)
from plotter import plot_convergence, plot_boxplot


# =====================================================================
# Pretty-print helpers
# =====================================================================
def print_route_details(result, E_bat=None):
    """Print the detailed route information requested in the spec."""
    if E_bat is None:
        E_bat = config.BATTERY_CAPACITY

    # Route Sequence
    print(f"\nRoute Sequence: {' -> '.join(result.route)}")

    # SoC Trail
    soc_parts = []
    for node, batt in zip(result.route, result.battery_levels):
        pct = batt / E_bat * 100.0 if E_bat > 0 else 0.0
        soc_parts.append(f"{node}({pct:.1f}%)")
    print(f"\nSoC Trail: {' -> '.join(soc_parts)}")

    # Energy Consumption Trail
    if result.energy_per_edge:
        parts = [result.route[0]]
        for i, ec in enumerate(result.energy_per_edge):
            parts.append(f" - {ec:.1f} kWh > {result.route[i + 1]}")
        print(f"\nEnergy Consumption Trail: {''.join(parts)}")

    # Travel Time Trail
    if result.time_per_edge:
        parts = [result.route[0]]
        for i, tt in enumerate(result.time_per_edge):
            parts.append(f" - {tt * 60:.2f} min > {result.route[i + 1]}")
        print(f"\nTravel Time Trail: {''.join(parts)}")


def print_summary(result, E_bat=None):
    """Print the key metrics summary."""
    if E_bat is None:
        E_bat = config.BATTERY_CAPACITY

    print("\n" + "=" * 60)
    print("  BEST SOLUTION SUMMARY")
    print("=" * 60)
    
    # FOUR-VALUE REPORTING as requested
    raw_obj = result.raw_objective if result.raw_objective is not None else result.objective_value
    penalty = result.penalty_amount if result.penalty_amount is not None else 0.0
    fitness = result.fitness
    
    print(f"  RAW Objective (OPL-compatible):  {raw_obj:.6f}")
    print(f"  Penalty Amount:                   {penalty:.6f}")
    print(f"  Fitness (GA selection):           {fitness:.6f}")
    
    # Feasibility summary
    if result.constraint_violations:
        violations = result.constraint_violations
        max_viol = violations.get("max_battery_violation", 0.0)
        num_viol = violations.get("battery_violations", 0)
        all_visited = violations.get("all_customers_visited", True)
        returns_depot = violations.get("returns_to_depot", False)
        
        print(f"  Feasibility Summary:")
        print(f"    - Feasible:                    {result.is_feasible}")
        print(f"    - Max battery violation:       {max_viol:.6f} kWh")
        print(f"    - Battery violations count:     {num_viol}")
        print(f"    - All customers visited:        {all_visited}")
        print(f"    - Returns to depot:             {returns_depot}")
    else:
        print(f"  Feasible:                       {result.is_feasible}")
    
    # Legacy field for backward compatibility
    print(f"  Objective Value (legacy):         {result.objective_value:.6f}")
    print(f"  Total Travel Time:          {result.total_travel_time:.4f} hours "
          f"({result.total_travel_time * 60:.2f} min)")
    print(f"  Total Distance:             {result.total_distance:.4f} km")
    print(f"  Total Energy Depletion:     {result.total_energy_consumed:.4f} kWh")
    print(f"  Total Energy Charged (SC):  {result.total_energy_charged_static:.4f} kWh")
    print(f"  Total Energy Charged (DWC): {result.total_energy_charged_dynamic:.4f} kWh")
    print(f"  Final Battery Level:        {result.final_battery_kwh:.4f} kWh "
          f"({result.final_battery_pct:.1f}%)")
    print(f"  Boxes Delivered:            {result.packages_delivered}")

    if result.charging_stops:
        print("\n  Charging Stops:")
        for cs in result.charging_stops:
            print(f"    Station {cs['station']}: "
                  f"{cs['time_hours'] * 60:.2f} min, "
                  f"{cs['energy_kwh']:.4f} kWh added")
    else:
        print("\n  Charging Stops:             None")

    print_route_details(result, E_bat)


# =====================================================================
# Main
# =====================================================================
def main():
    # --- CLI ---
    if len(sys.argv) < 2:
        print("Usage: python main.py <instance.json> [num_runs]")
        print("Example: python main.py instances/instance_1.json 10")
        sys.exit(1)

    instance_path = sys.argv[1]
    n_runs = int(sys.argv[2]) if len(sys.argv) > 2 else config.INDEPENDENT_RUNS

    if not os.path.isfile(instance_path):
        print(f"Error: file not found — {instance_path}")
        sys.exit(1)

    # --- Load ---
    print(f"\nLoading instance: {instance_path}")
    graph = Graph.from_json(instance_path)

    depot = graph.get_depot()
    customers = graph.get_customers()
    stations = graph.get_charging_stations()
    E_bat = graph.get_param("battery_capacity")

    print(f"  Depot:              {depot}")
    print(f"  Customers ({len(customers)}):     {customers}")
    print(f"  Charging stations:  {stations}")
    print(f"  Total nodes:        {len(graph.nodes)}")
    print(f"  Battery capacity:   {E_bat} kWh")
    
    # DATA VALIDATION LOGGING - confirm same instance as OPL
    print("\n" + "=" * 60)
    print("  DATA VALIDATION (OPL Compatibility Check)")
    print("=" * 60)
    print(f"  Instance file:              {instance_path}")
    print(f"  Customer count:              {len(customers)}")
    print(f"  Charging station count:      {len(stations)}")
    print(f"  Total nodes:                 {len(graph.nodes)}")
    
    # Compute total demand (sum of package weights)
    pkg_wt = graph.get_param("package_weight")
    total_demand = len(customers) * pkg_wt
    print(f"  Package weight per customer: {pkg_wt} kg")
    print(f"  Total demand (all packages): {total_demand} kg")
    
    # Sum of distances (for validation)
    total_edge_distance = 0.0
    for from_node in graph.adj:
        for to_node, edge_info in graph.adj[from_node].items():
            total_edge_distance += edge_info["distance"]
    print(f"  Total edge distance (sum):    {total_edge_distance:.4f} km")
    
    print("=" * 60)

    # --- Results directory ---
    instance_name = os.path.splitext(os.path.basename(instance_path))[0]
    results_dir = os.path.join("results", instance_name)
    ensure_results_dir(results_dir)

    # --- Run GA ---
    start_time = time.time()
    all_results = run_independent(graph, n_runs=n_runs, verbose=True)
    elapsed = time.time() - start_time
    per_run_runtimes = [run_elapsed for _, _, run_elapsed in all_results]
    mean_per_run_runtime = statistics.mean(per_run_runtimes) if per_run_runtimes else 0.0

    # --- Save per-run outputs ---
    for i, (best, log, _) in enumerate(all_results):
        csv_path = os.path.join(results_dir, f"generations_run_{i + 1}.csv")
        write_generation_csv(log, csv_path)
        summary_path = os.path.join(results_dir, f"summary_run_{i + 1}.txt")
        write_run_summary(best, i + 1, summary_path)
        plot_convergence(log, i + 1, output_dir=results_dir)

    # --- Aggregate ---
    agg_path = os.path.join(results_dir, "aggregate_summary.txt")
    write_aggregate_summary(all_results, agg_path)

    best_fits = [r.fitness for r, _, _ in all_results]
    plot_boxplot(best_fits, output_dir=results_dir)

    # --- Console summary ---
    best_fit = min(best_fits)
    worst_fit = max(best_fits)
    mean_fit = statistics.mean(best_fits)
    std_fit = (sum((x - mean_fit) ** 2 for x in best_fits) / len(best_fits)) ** 0.5

    print("\n" + "=" * 60)
    print("  AGGREGATE RESULTS ACROSS ALL RUNS")
    print("=" * 60)
    print(f"  Runs:           {n_runs}")
    print(f"  Best fitness:   {best_fit:.6f}")
    print(f"  Worst fitness:  {worst_fit:.6f}")
    print(f"  Mean fitness:   {mean_fit:.6f}")
    print(f"  Std fitness:    {std_fit:.6f}")

    # Best overall solution
    overall_best_idx = best_fits.index(best_fit)
    overall_best = all_results[overall_best_idx][0]
    print_summary(overall_best, E_bat)

    print("\n" + "=" * 60)
    print("  PER-RUN RUNTIMES")
    print("=" * 60)
    for i, run_elapsed in enumerate(per_run_runtimes, start=1):
        print(f"  Run {i}:  {run_elapsed:.2f} seconds")
    print(f"  Mean Per-Run Runtime:  {mean_per_run_runtime:.2f} seconds")

    print(f"\n  Total Runtime: {elapsed:.2f} seconds")
    print(f"  Results saved to: {os.path.abspath(results_dir)}")
    print()


if __name__ == "__main__":
    main()
