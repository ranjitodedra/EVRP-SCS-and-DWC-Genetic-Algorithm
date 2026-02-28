# energy.py — Energy consumption, charging calculations, and DWC formulas

import math
import config


# =============================================================================
# Acceleration lookup (dv/dt) based on speed in km/h
# =============================================================================
def get_acceleration(speed_kmh):
    """
    Return acceleration (dv/dt in m/s²) based on vehicle speed (km/h).

    Rules from spec:
        50 <= v0 <= 80  -> 0.3 m/s²
        81 <= v0 <= 120 -> 2.0 m/s²
        else            -> 0.0 m/s²
    """
    v0 = speed_kmh
    if 50 <= v0 <= 80:
        return 0.3
    elif 81 <= v0 <= 120:
        return 2.0
    else:
        return 0.0


# =============================================================================
# Energy consumption on a single edge  (Equation from section 7)
# =============================================================================
def compute_energy(total_mass_kg, speed_kmh, distance_km,
                   f=None, Cx=None, A=None, rho=None,
                   angle_deg=None, mass_factor=None):
    """
    Compute energy consumption (kWh) for traversing a single edge.

    Formula from paper (Energies 2015):
        E = (1/3600) * [M*g*(f*cos(α) + sin(α)) + 0.0386*ρ*Cx*A*v² + (M+m)*dv/dt] * d

    Where:
        v: Vehicle speed [km/h]
        d: Distance [km]
        E: Energy [kWh]

    Parameters:
        total_mass_kg : vehicle mass + payload (kg)
        speed_kmh     : actual speed on this edge (km/h)
        distance_km   : edge distance (km)
        (remaining params default to config values if not provided)

    Returns:
        Energy consumed in kWh (always >= 0)
    """
    # Defaults from config
    if f is None:
        f = config.ROLLING_RESISTANCE
    if Cx is None:
        Cx = config.DRAG_COEFFICIENT
    if A is None:
        A = config.CROSS_SECTIONAL_AREA
    if rho is None:
        rho = config.AIR_DENSITY
    if angle_deg is None:
        angle_deg = config.ROAD_ANGLE_DEG
    if mass_factor is None:
        mass_factor = config.MASS_FACTOR

    M = total_mass_kg
    g = config.GRAVITY
    alpha = math.radians(angle_deg)
    v_kmh = speed_kmh                        # speed in km/h (as per paper)
    d_km = distance_km                       # distance in km (as per paper)
    dv_dt = get_acceleration(speed_kmh)

    # Energy consumption formula from paper (Energies 2015):
    # E = (1/3600) * [M*g*(f*cos(α) + sin(α)) + 0.0386*ρ*Cx*A*v² + (M+m)*dv/dt] * d
    # Where: v in [km/h], d in [km], E in [kWh]
    rolling = M * g * (f * math.cos(alpha) + math.sin(alpha))
    aero = 0.0386 * (rho * Cx * A * (v_kmh ** 2))  # 0.0386 constant is designed for km/h
    accel = (M + mass_factor) * dv_dt

    # Formula gives energy in kWh directly when distance is in km
    energy_kwh = (1.0 / 3600.0) * (rolling + aero + accel) * d_km

    return max(energy_kwh, 0.0)


# =============================================================================
# Travel time
# =============================================================================
def compute_travel_time(distance_km, base_speed_kmh, traffic_factor):
    """
    Compute travel time (hours) for a single edge.

    actual_speed = base_speed * traffic_factor
    travel_time  = distance / actual_speed
    """
    actual_speed = base_speed_kmh * traffic_factor
    if actual_speed <= 0:
        return float("inf")
    return distance_km / actual_speed


def compute_actual_speed(base_speed_kmh, traffic_factor):
    """Return actual speed in km/h."""
    return base_speed_kmh * traffic_factor


# =============================================================================
# Charging decision  (Equation 4.2)
# =============================================================================
def needs_charging(E_current, E_edge, gamma, E_bat):
    """
    Check if the vehicle needs to charge before traversing an edge.

    Charge if:
        E_current <= gamma * E_bat    (below safety threshold)
        OR
        E_current <= E_edge           (not enough to reach next node)

    Returns True if charging is needed.
    """
    return E_current <= gamma * E_bat or E_current <= E_edge


# =============================================================================
# Static charging time  (Equation 4.4)
# =============================================================================
def static_charging_time(E_current, E_target, P=None, epsilon=None):
    """
    Compute charging time (hours) at a static charging station.

    t_c = (E_target - E_current) / (P * epsilon)

    Conditions: 0 <= E_current <= E_target <= E_bat
    """
    if P is None:
        P = config.CHARGING_POWER
    if epsilon is None:
        epsilon = config.CHARGING_EFFICIENCY

    if E_target <= E_current:
        return 0.0

    R_r = P * epsilon
    return (E_target - E_current) / R_r


# =============================================================================
# Charging target — Option B with Option A fallback
# =============================================================================
def compute_charge_target(E_current_at_cs, E_needed_ahead, gamma, E_bat):
    """
    Compute the target battery level after charging.

    Option B (primary): charge only what's needed + safety margin
        E_target = min(E_bat, E_needed_ahead + gamma * E_bat)

    Option A (fallback): full charge if Option B fails
        E_target = E_bat

    Returns E_target (kWh)
    """
    safety = gamma * E_bat
    E_target = min(E_bat, E_needed_ahead + safety)

    # Fallback: if computed target is less than or equal to current, just full charge
    if E_target <= E_current_at_cs:
        E_target = E_bat

    return E_target


# =============================================================================
# DWC energy gain  (Equation 8)
# =============================================================================
def dwc_energy_gain(L_dwc_km, v_kmh, P_chg=None, eta_chg=None):
    """
    Compute energy gained from dynamic wireless charging on an electric road.

    E_DWC = P_chg * eta_chg * (L_DWC / v)

    Parameters:
        L_dwc_km : length of DWC section (km)
        v_kmh    : speed on e-road (km/h)
        P_chg    : charging power (kW)
        eta_chg  : charging efficiency

    Returns:
        E_DWC in kWh
    """
    if P_chg is None:
        P_chg = config.DWC_POWER
    if eta_chg is None:
        eta_chg = config.DWC_EFFICIENCY

    if v_kmh <= 0:
        return 0.0

    t_on = L_dwc_km / v_kmh   # hours
    return P_chg * eta_chg * t_on
