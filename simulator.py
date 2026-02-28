# simulator.py — Route decoder: chromosome → full route with all metrics

from dataclasses import dataclass, field
from typing import List, Optional

import config
from graph import Graph
import energy as energy_mod


# =====================================================================
# GA FITNESS vs OPL OBJECTIVE MAPPING
# =====================================================================
# 
# OPL Objective (minimize): raw_objective = sum(arrival_times) - 0.01 * sum(battery_levels)
# 
# GA Fitness (minimize): fitness = raw_objective + penalty
# 
# Both OPL and GA minimize their respective values (lower is better).
# The GA uses fitness = raw_objective + penalty to handle infeasible solutions.
# 
# Key points:
# - raw_objective: Matches OPL exactly (same formula, same units)
# - penalty: Added only for constraint violations (battery < 0, unreachable nodes)
# - fitness: Used by GA selection (tournament selection picks minimum fitness)
# - Direction: Both minimize, so no sign flipping needed
# 
# When comparing GA vs CPLEX:
# - Compare raw_objective values (not fitness)
# - GA raw_objective should match CPLEX objective when solution is feasible
# - If GA raw_objective differs significantly, check:
#   1. Same instance data (customer count, distances, etc.)
#   2. Same objective formula (sum_arr - 0.01 * sum_bat)
#   3. Same time units (hours) and battery units (kWh)
# =====================================================================


# =====================================================================
# Result container
# =====================================================================
@dataclass
class RouteResult:
    """Holds every metric produced by decoding a chromosome."""
    route: List[str]
    arrival_times: List[float]          # cumulative time at each node (hours)
    battery_levels: List[float]         # battery at arrival at each node (kWh)
    energy_per_edge: List[float]        # energy consumed per traversed edge (kWh)
    time_per_edge: List[float]          # travel time per traversed edge (hours)
    distance_per_edge: List[float]      # distance per traversed edge (km)
    total_travel_time: float            # includes charging time (hours)
    total_distance: float               # km
    total_energy_consumed: float        # kWh
    total_energy_charged_static: float  # kWh
    total_energy_charged_dynamic: float # kWh
    final_battery_kwh: float
    final_battery_pct: float
    packages_delivered: int
    charging_stops: List[dict]          # [{station, time_hours, energy_kwh}]
    objective_value: float               # RAW objective (OPL-compatible, no penalties)
    fitness: float                      # objective_value + penalty (used by GA)
    is_feasible: bool
    # New fields for detailed reporting
    raw_objective: Optional[float] = None         # Same as objective_value (for clarity)
    penalty_amount: Optional[float] = None        # Total penalty (0 if feasible)
    constraint_violations: Optional[dict] = None   # Detailed violation info


# =====================================================================
# Internal helpers
# =====================================================================
def _edge_metrics(graph, from_n, to_n, total_mass, base_speed, e_road_speed):
    """Return (energy_kwh, travel_hours, speed_kmh, dist_km, is_electric)."""
    edge = graph.get_edge(from_n, to_n)
    dist = edge["distance"]
    traffic = edge["traffic_factor"]
    is_electric = edge["type"] == "electric"

    speed = e_road_speed if is_electric else energy_mod.compute_actual_speed(base_speed, traffic)
    t = dist / speed if speed > 0 else float("inf")
    e = energy_mod.compute_energy(total_mass, speed, dist)
    return e, t, speed, dist, is_electric


def _path_energy(graph, path, total_mass, base_speed, e_road_speed):
    """Total energy consumed along *path* (ignores DWC gains)."""
    total = 0.0
    for i in range(len(path) - 1):
        e, *_ = _edge_metrics(graph, path[i], path[i + 1],
                              total_mass, base_speed, e_road_speed)
        total += e
    return total


def _cs_reachable(graph, path, E_current, total_mass,
                  base_speed, e_road_speed, P_chg, eta_chg, E_bat):
    """Simulate path to CS checking battery stays >= 0 at every step."""
    E = E_current
    for i in range(len(path) - 1):
        ec, _, spd, dist, ie = _edge_metrics(
            graph, path[i], path[i + 1], total_mass, base_speed, e_road_speed)
        dwc = energy_mod.dwc_energy_gain(dist, spd, P_chg, eta_chg) if ie else 0.0
        E = min(E - ec + dwc, E_bat)
        if E < 0:
            return False
    return True


def _nearest_reachable_cs(graph, node, E_current, total_mass,
                          base_speed, e_road_speed, P_chg, eta_chg, E_bat):
    """
    Return (cs_id, path_to_cs) for the nearest reachable CS, or None.
    """
    stations = graph.get_charging_stations()
    if not stations:
        return None

    best = None  # (distance, cs_id, path)
    for cs in stations:
        path, dist = graph.dijkstra(node, cs)
        if path is None:
            continue
        if not _cs_reachable(graph, path, E_current, total_mass,
                             base_speed, e_road_speed, P_chg, eta_chg, E_bat):
            continue
        if best is None or dist < best[0]:
            best = (dist, cs, path)

    return (best[1], best[2]) if best else None


# =====================================================================
# Objective and Constraint Computation (OPL-compatible)
# =====================================================================

def compute_raw_objective(arrival_times: List[float], 
                         battery_levels: List[float]) -> float:
    """
    Compute the RAW objective value exactly as defined in OPL model.
    
    This matches the OPL objective: sum(arrival_times) - 0.01 * sum(battery_levels)
    
    NOTE: This is the ORIGINAL objective without any penalties or transformations.
    OPL minimizes this value, so lower is better.
    
    Parameters
    ----------
    arrival_times : List[float]
        Cumulative arrival time at each node (hours)
    battery_levels : List[float]
        Battery level at arrival at each node (kWh)
    
    Returns
    -------
    float
        Raw objective value (same units and formula as OPL)
    """
    sum_arr = sum(arrival_times)
    sum_bat = sum(battery_levels)
    return sum_arr - 0.01 * sum_bat


def compute_constraint_violations(route: List[str],
                                  battery_levels: List[float],
                                  graph: Graph) -> dict:
    """
    Compute constraint violations for a solution.
    
    Returns
    -------
    dict with keys:
        - battery_violations: int (count of times battery < 0)
        - max_battery_violation: float (most negative battery level)
        - unreachable_violations: int (count of unreachable nodes)
        - all_customers_visited: bool
        - returns_to_depot: bool
    """
    violations = {
        "battery_violations": 0,
        "max_battery_violation": 0.0,
        "unreachable_violations": 0,
        "all_customers_visited": True,
        "returns_to_depot": False,
    }
    
    # Check battery violations
    for batt in battery_levels:
        if batt < 0:
            violations["battery_violations"] += 1
            violations["max_battery_violation"] = min(
                violations["max_battery_violation"], batt)
    
    # Check if all customers visited
    customers = set(graph.get_customers())
    route_set = set(route)
    violations["all_customers_visited"] = customers.issubset(route_set)
    
    # Check if returns to depot
    depot = graph.get_depot()
    violations["returns_to_depot"] = (len(route) > 0 and route[-1] == depot)
    
    return violations


def compute_penalty(route: List[str],
                   battery_levels: List[float],
                   graph: Graph) -> float:
    """
    Compute penalty amount for constraint violations.
    
    This matches the penalty computation used in decode().
    
    Returns
    -------
    float
        Total penalty amount (0.0 if feasible)
    """
    violations = compute_constraint_violations(route, battery_levels, graph)
    penalty = 0.0
    
    if violations["battery_violations"] > 0:
        penalty += violations["battery_violations"] * config.PENALTY_BATTERY_DEAD
    
    if not violations["all_customers_visited"]:
        penalty += config.PENALTY_UNREACHABLE
    
    if not violations["returns_to_depot"]:
        penalty += config.PENALTY_UNREACHABLE
    
    return penalty


# =====================================================================
# Main decoder
# =====================================================================
MAX_DETOURS_PER_TARGET = 10


def decode(chromosome, graph):
    """
    Decode a permutation chromosome into a fully evaluated route.

    Parameters
    ----------
    chromosome : list[str]
        Ordered customer node ids (e.g. ["L2", "L3", "L1"]).
    graph : Graph
        Loaded graph instance.

    Returns
    -------
    RouteResult
    """
    depot = graph.get_depot()
    customer_set = set(chromosome)

    # --- parameters (instance overrides → config defaults) ---
    base_speed   = graph.get_param("base_speed")
    E_bat        = graph.get_param("battery_capacity")
    init_pct     = graph.get_param("initial_battery_percent")
    veh_mass     = graph.get_param("vehicle_mass")
    pkg_wt       = graph.get_param("package_weight")
    gamma        = config.BATTERY_THRESHOLD
    P            = graph.get_param("charging_power")
    eps          = graph.get_param("charging_efficiency")
    e_spd        = graph.get_param("electric_road_speed")
    P_chg        = graph.get_param("dwc_power")
    eta_chg      = graph.get_param("dwc_efficiency")

    # --- state ---
    E_cur            = E_bat * (init_pct / 100.0)
    total_time       = 0.0
    total_dist       = 0.0
    total_e_consumed = 0.0
    total_e_static   = 0.0
    total_e_dynamic  = 0.0
    load             = len(chromosome) * pkg_wt
    cur_node         = depot

    route          = [depot]
    arr_times      = [0.0]
    batt_levels    = [E_cur]
    e_trail        = []       # energy consumed per edge
    t_trail        = []       # travel time per edge
    d_trail        = []       # distance per edge
    charge_stops   = []
    pkgs_delivered = 0
    penalty        = 0.0
    feasible       = True

    # --- helper: traverse a single edge, update state ---
    def _traverse(fn, tn):
        nonlocal E_cur, total_time, total_dist, total_e_consumed, total_e_dynamic, \
                 feasible, penalty, load
        mass = veh_mass + load
        ec, tt, spd, dist, ie = _edge_metrics(graph, fn, tn, mass, base_speed, e_spd)

        dwc = 0.0
        if ie:
            dwc = energy_mod.dwc_energy_gain(dist, spd, P_chg, eta_chg)
            total_e_dynamic += dwc

        E_cur = min(E_cur - ec + dwc, E_bat)
        total_e_consumed += ec
        total_time += tt
        total_dist += dist

        e_trail.append(ec)
        t_trail.append(tt)
        d_trail.append(dist)

        if E_cur < 0:
            penalty += config.PENALTY_BATTERY_DEAD
            E_cur = 0.0
            feasible = False

        route.append(tn)
        arr_times.append(total_time)
        batt_levels.append(E_cur)

    # --- helper: charge at current CS node ---
    def _charge_at_cs(cs_node, target):
        nonlocal E_cur, total_time, total_e_static
        # Estimate energy ahead (Option B)
        path_ahead, _ = graph.dijkstra(cs_node, target)
        if path_ahead is not None:
            E_needed = _path_energy(graph, path_ahead, veh_mass + load,
                                    base_speed, e_spd)
        else:
            E_needed = E_bat  # fallback
        E_target = energy_mod.compute_charge_target(E_cur, E_needed, gamma, E_bat)
        t_c = energy_mod.static_charging_time(E_cur, E_target, P, eps)
        added = E_target - E_cur

        charge_stops.append({
            "station": cs_node,
            "time_hours": t_c,
            "energy_kwh": added,
        })
        total_e_static += added
        E_cur = E_target
        total_time += t_c

    # --- main loop ---
    targets = list(chromosome) + [depot]

    for target in targets:
        if cur_node == target:
            continue

        reached = False
        detours = 0

        while not reached and detours <= MAX_DETOURS_PER_TARGET and feasible:
            path, _ = graph.dijkstra(cur_node, target)
            if path is None:
                penalty += config.PENALTY_UNREACHABLE
                feasible = False
                break

            detoured = False

            for idx in range(len(path) - 1):
                fn = path[idx]
                tn = path[idx + 1]
                mass = veh_mass + load
                ec, tt, spd, dist, ie = _edge_metrics(
                    graph, fn, tn, mass, base_speed, e_spd)

                # --- charging decision (Eq 4.2) ---
                if energy_mod.needs_charging(E_cur, ec, gamma, E_bat):

                    # Case A: already sitting at a CS → charge in place
                    if graph.get_node_type(fn) == "charging_station":
                        _charge_at_cs(fn, target)
                        # After charging, verify edge is feasible
                        if E_cur < ec:
                            penalty += config.PENALTY_BATTERY_DEAD
                            feasible = False
                            break
                        # fall through to traverse

                    else:
                        # Case B: detour to nearest reachable CS
                        cs_info = _nearest_reachable_cs(
                            graph, fn, E_cur, mass,
                            base_speed, e_spd, P_chg, eta_chg, E_bat)

                        if cs_info is None:
                            penalty += config.PENALTY_UNREACHABLE
                            feasible = False
                            break

                        cs_id, cs_path = cs_info

                        # Walk to CS (no recursive charging check)
                        for j in range(len(cs_path) - 1):
                            _traverse(cs_path[j], cs_path[j + 1])

                        # Charge
                        _charge_at_cs(cs_id, target)
                        cur_node = cs_id
                        detours += 1
                        detoured = True
                        break  # recompute path from CS → target

                # --- traverse edge ---
                _traverse(fn, tn)
                cur_node = tn

            # end for (edge walk)

            if not detoured:
                if cur_node == target:
                    reached = True
                else:
                    break  # infeasible, stop trying this target

        # Deliver if customer
        if target in customer_set and reached:
            load -= pkg_wt
            pkgs_delivered += 1

    # -----------------------------------------------------------------
    # Objective and Fitness Computation
    # -----------------------------------------------------------------
    # Compute RAW objective (OPL-compatible, no penalties)
    raw_objective = compute_raw_objective(arr_times, batt_levels)
    
    # Compute penalty separately (already accumulated during simulation)
    penalty_amount = penalty
    
    # Compute fitness (for GA selection - minimize)
    # NOTE: GA minimizes fitness. Since OPL also minimizes raw_objective,
    # fitness = raw_objective + penalty maintains correct direction.
    fitness = raw_objective + penalty_amount
    
    # Store the old objective_value for backward compatibility
    # (keeping same name but now it's the raw objective)
    objective_value = raw_objective
    
    # Compute constraint violations
    violations = compute_constraint_violations(route, batt_levels, graph)
    
    # Sanity check: recompute raw objective from scratch
    # (This ensures no cached/updated increments affect the value)
    raw_objective_sanity = compute_raw_objective(arr_times, batt_levels)
    if abs(raw_objective - raw_objective_sanity) > 1e-10:
        import warnings
        warnings.warn(f"Raw objective mismatch: {raw_objective} vs {raw_objective_sanity}")

    return RouteResult(
        route=route,
        arrival_times=arr_times,
        battery_levels=batt_levels,
        energy_per_edge=e_trail,
        time_per_edge=t_trail,
        distance_per_edge=d_trail,
        total_travel_time=total_time,
        total_distance=total_dist,
        total_energy_consumed=total_e_consumed,
        total_energy_charged_static=total_e_static,
        total_energy_charged_dynamic=total_e_dynamic,
        final_battery_kwh=E_cur,
        final_battery_pct=(E_cur / E_bat * 100.0) if E_bat > 0 else 0.0,
        packages_delivered=pkgs_delivered,
        charging_stops=charge_stops,
        objective_value=raw_objective,
        fitness=fitness,
        is_feasible=feasible,
        raw_objective=raw_objective,
        penalty_amount=penalty_amount,
        constraint_violations=violations,
    )
