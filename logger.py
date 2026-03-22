# logger.py — CSV logging and run summaries

import csv
import os
from typing import List

from simulator import RouteResult


def ensure_results_dir(base="results"):
    """Create the results directory if it doesn't exist."""
    os.makedirs(base, exist_ok=True)
    return base


# =====================================================================
# Per-generation CSV
# =====================================================================
def write_generation_csv(gen_log: List[dict],
                         filepath: str):
    """
    Write per-generation stats to a CSV file.

    Columns: generation, best_fitness, worst_fitness, avg_fitness, best_chromosome
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
    with open(filepath, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["generation", "best_fitness", "worst_fitness",
                          "avg_fitness", "best_chromosome"])
        for entry in gen_log:
            writer.writerow([
                entry["generation"],
                f"{entry['best_fitness']:.6f}",
                f"{entry['worst_fitness']:.6f}",
                f"{entry['avg_fitness']:.6f}",
                " -> ".join(entry["best_chromosome"]),
            ])


# =====================================================================
# Run summary
# =====================================================================
def write_run_summary(result: RouteResult,
                      run_index: int,
                      filepath: str):
    """Write a human-readable summary for one GA run."""
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
    with open(filepath, "w") as f:
        f.write(f"=== GA Run {run_index} Summary ===\n\n")
        
        # FOUR-VALUE REPORTING
        raw_obj = result.raw_objective if result.raw_objective is not None else result.objective_value
        penalty = result.penalty_amount if result.penalty_amount is not None else 0.0
        fitness = result.fitness
        
        f.write(f"RAW Objective (OPL-compatible):  {raw_obj:.6f}\n")
        f.write(f"Penalty Amount:                   {penalty:.6f}\n")
        f.write(f"Fitness (GA selection):            {fitness:.6f}\n")
        
        # Feasibility summary
        if result.constraint_violations:
            violations = result.constraint_violations
            max_viol = violations.get("max_battery_violation", 0.0)
            num_viol = violations.get("battery_violations", 0)
            all_visited = violations.get("all_customers_visited", True)
            returns_depot = violations.get("returns_to_depot", False)
            
            f.write(f"\nFeasibility Summary:\n")
            f.write(f"  Feasible:                    {result.is_feasible}\n")
            f.write(f"  Max battery violation:       {max_viol:.6f} kWh\n")
            f.write(f"  Battery violations count:     {num_viol}\n")
            f.write(f"  All customers visited:        {all_visited}\n")
            f.write(f"  Returns to depot:             {returns_depot}\n")
        else:
            f.write(f"Feasible:                       {result.is_feasible}\n")
        
        # Legacy field
        f.write(f"Objective Value (legacy):         {result.objective_value:.6f}\n\n")
        f.write(f"Total Travel Time:         {result.total_travel_time:.4f} hours "
                f"({result.total_travel_time * 60:.2f} min)\n")
        f.write(f"Total Distance:            {result.total_distance:.4f} km\n")
        f.write(f"Total Energy Consumed:     {result.total_energy_consumed:.4f} kWh\n")
        f.write(f"Total Energy Charged (SC): {result.total_energy_charged_static:.4f} kWh\n")
        f.write(f"Total Energy Charged (DWC):{result.total_energy_charged_dynamic:.4f} kWh\n")
        f.write(f"Final Battery:             {result.final_battery_kwh:.4f} kWh "
                f"({result.final_battery_pct:.1f}%)\n")
        f.write(f"Packages Delivered:        {result.packages_delivered}\n\n")

        f.write(f"Route Sequence: {' -> '.join(result.route)}\n\n")

        # SoC trail
        soc_parts = []
        E_bat = 100.0  # default; used for % display
        for node, batt in zip(result.route, result.battery_levels):
            pct = batt / E_bat * 100.0 if E_bat > 0 else 0.0
            soc_parts.append(f"{node}({pct:.1f}%)")
        f.write(f"SoC Trail: {' -> '.join(soc_parts)}\n\n")

        # Energy consumption trail
        if result.energy_per_edge:
            e_parts = [result.route[0]]
            for i, ec in enumerate(result.energy_per_edge):
                e_parts.append(f" - {ec:.1f} kWh > {result.route[i + 1]}")
            f.write(f"Energy Consumption Trail: {''.join(e_parts)}\n\n")

        # Travel time trail
        if result.time_per_edge:
            t_parts = [result.route[0]]
            for i, tt in enumerate(result.time_per_edge):
                t_parts.append(f" - {tt * 60:.2f} min > {result.route[i + 1]}")
            f.write(f"Travel Time Trail: {''.join(t_parts)}\n\n")

        # Charging stops
        if result.charging_stops:
            f.write("Charging Stops:\n")
            for cs in result.charging_stops:
                f.write(f"  Station {cs['station']}: "
                        f"{cs['time_hours'] * 60:.2f} min, "
                        f"{cs['energy_kwh']:.4f} kWh\n")


# =====================================================================
# Multi-run aggregate
# =====================================================================
def write_aggregate_summary(all_results: list,
                            filepath: str):
    """
    Write aggregate statistics across all independent runs.

    *all_results* is a list of (RouteResult, gen_log, run_elapsed_seconds) tuples.
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
    fits = [r.fitness for r, _, _ in all_results]
    best_fit = min(fits)
    worst_fit = max(fits)
    mean_fit = sum(fits) / len(fits)
    std_fit = (sum((x - mean_fit) ** 2 for x in fits) / len(fits)) ** 0.5

    best_idx = fits.index(best_fit)
    best_result = all_results[best_idx][0]
    
    # Extract raw objectives for statistics
    raw_objs = [r.raw_objective if r.raw_objective is not None else r.objective_value 
                for r, _, _ in all_results]
    best_raw = raw_objs[best_idx]
    worst_raw = max(raw_objs) if raw_objs else 0.0
    mean_raw = sum(raw_objs) / len(raw_objs) if raw_objs else 0.0

    with open(filepath, "w") as f:
        f.write("=== Aggregate Results Across All Runs ===\n\n")
        f.write(f"Number of runs:   {len(all_results)}\n\n")
        
        f.write("--- Fitness Statistics (GA selection) ---\n")
        f.write(f"Best fitness:     {best_fit:.6f}\n")
        f.write(f"Worst fitness:    {worst_fit:.6f}\n")
        f.write(f"Mean fitness:     {mean_fit:.6f}\n")
        f.write(f"Std fitness:      {std_fit:.6f}\n\n")
        
        f.write("--- Raw Objective Statistics (OPL-compatible) ---\n")
        f.write(f"Best raw objective:     {best_raw:.6f}\n")
        f.write(f"Worst raw objective:    {worst_raw:.6f}\n")
        f.write(f"Mean raw objective:     {mean_raw:.6f}\n\n")

        f.write("--- Best Solution ---\n")
        f.write(f"From run:               {best_idx + 1}\n")
        
        # FOUR-VALUE REPORTING
        raw_obj = best_result.raw_objective if best_result.raw_objective is not None else best_result.objective_value
        penalty = best_result.penalty_amount if best_result.penalty_amount is not None else 0.0
        
        f.write(f"RAW Objective (OPL-compatible):  {raw_obj:.6f}\n")
        f.write(f"Penalty Amount:                   {penalty:.6f}\n")
        f.write(f"Fitness (GA selection):            {best_result.fitness:.6f}\n")
        
        # Feasibility summary
        if best_result.constraint_violations:
            violations = best_result.constraint_violations
            f.write(f"Feasibility:                      {best_result.is_feasible}\n")
            f.write(f"  Max battery violation:         {violations.get('max_battery_violation', 0.0):.6f} kWh\n")
            f.write(f"  Battery violations count:       {violations.get('battery_violations', 0)}\n")
        else:
            f.write(f"Feasible:                         {best_result.is_feasible}\n")
        f.write(f"Total Travel Time:      {best_result.total_travel_time:.4f} hours "
                f"({best_result.total_travel_time * 60:.2f} min)\n")
        f.write(f"Total Distance:         {best_result.total_distance:.4f} km\n")
        f.write(f"Total Energy Consumed:  {best_result.total_energy_consumed:.4f} kWh\n")
        f.write(f"Energy Charged (SC):    {best_result.total_energy_charged_static:.4f} kWh\n")
        f.write(f"Energy Charged (DWC):   {best_result.total_energy_charged_dynamic:.4f} kWh\n")
        f.write(f"Final Battery:          {best_result.final_battery_kwh:.4f} kWh "
                f"({best_result.final_battery_pct:.1f}%)\n")
        f.write(f"Packages Delivered:     {best_result.packages_delivered}\n")
        f.write(f"Route: {' -> '.join(best_result.route)}\n")
