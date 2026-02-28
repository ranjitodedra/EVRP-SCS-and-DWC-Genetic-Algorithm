# config.py — All constants, hyperparameters, and defaults for EVRP-GA

import math

# =============================================================================
# Physics Constants
# =============================================================================
GRAVITY = 9.8                    # m/s²
AIR_DENSITY = 1.205              # kg/m³  (rho)
ROAD_ANGLE_DEG = 0.86            # degrees
ROAD_ANGLE_RAD = math.radians(ROAD_ANGLE_DEG)

# =============================================================================
# Vehicle Parameters
# =============================================================================
VEHICLE_MASS = 1800              # kg  (curb weight, without payload)
ROLLING_RESISTANCE = 0.01        # f  (unitless)
DRAG_COEFFICIENT = 0.6           # Cx (unitless)
CROSS_SECTIONAL_AREA = 3.5       # A  (m²)
MASS_FACTOR = 1.1                # m  (rolling inertia factor, kg)

# =============================================================================
# Speed
# =============================================================================
BASE_SPEED = 50                  # km/h
ELECTRIC_ROAD_SPEED = 50         # km/h (constant for all e-roads)

# =============================================================================
# Battery Parameters
# =============================================================================
BATTERY_CAPACITY = 100           # kWh  (E_bat)
INITIAL_BATTERY_PERCENT = 100    # %  (start fully charged)
BATTERY_THRESHOLD = 0.20         # gamma (mileage anxiety coefficient)

# =============================================================================
# Package / Payload
# =============================================================================
PACKAGE_WEIGHT = 5               # kg per package

# =============================================================================
# Static Charging (PIC)
# =============================================================================
CHARGING_POWER = 100             # kW  (P)
CHARGING_EFFICIENCY = 0.95       # epsilon  (0 < epsilon <= 1)

# =============================================================================
# Dynamic Wireless Charging (DWC)
# =============================================================================
DWC_POWER = 20                   # kW  (P_chg)
DWC_EFFICIENCY = 0.85            # eta_chg  (0 < eta <= 1)

# =============================================================================
# GA Hyperparameters
# =============================================================================
POPULATION_SIZE = 100
MAX_GENERATIONS = 500
CROSSOVER_RATE = 0.85
MUTATION_RATE = 0.15
TOURNAMENT_SIZE = 3
ELITISM_COUNT = 2
RANDOM_SEED = 42
CONVERGENCE_CHECK = True
CONVERGENCE_PATIENCE = 50        # generations without improvement

# =============================================================================
# Independent Runs
# =============================================================================
INDEPENDENT_RUNS = 10

# =============================================================================
# Penalty Constants
# =============================================================================
PENALTY_BATTERY_DEAD = 99999     # battery drops below 0
PENALTY_UNREACHABLE = 99999      # cannot reach next node or depot

# =============================================================================
# Parallelization
# =============================================================================
USE_PARALLEL   = True           # True = parallel chromosome evaluation
NUM_WORKERS    = None            # None = auto-detect (os.cpu_count())
PARALLEL_RUNS  = True           # True = run independent GA runs in parallel
