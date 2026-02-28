# EVRP-SCS-and-DWC-Genetic-Algorithm

A Genetic Algorithm (GA) based solution for the **Single-Electric-Vehicle Routing Problem (EVRP)** with **Static Charging Stations (SCS)** and **Dynamic Wireless Charging (DWC)**. The algorithm finds the optimal path to deliver packages to all customers and return to the depot, minimizing total travel time while considering battery constraints.

## Features

- **Energy-aware routing** with realistic physics-based energy consumption model
- **Static charging stations** for vehicle recharging at fixed locations
- **Dynamic wireless charging** on electric road segments (in-motion charging)
- **Genetic Algorithm optimization** with tournament selection, order crossover, and swap mutation
- **Comprehensive metrics** tracking travel time, distance, energy consumption, and battery levels
- **Visualization** with convergence curves and fitness distribution plots

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Setup

1. Clone or download this repository:
   ```bash
   cd EVRP-SCS-and-DWC-Genetic-Algorithm
   ```

2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

   This will install:
   - `matplotlib` (for plotting convergence curves and box plots)

## Usage

### Basic Command

```bash
python main.py <instance.json> [num_runs]
```

### Arguments

- `instance.json` (required): Path to the JSON instance file containing the problem definition
- `num_runs` (optional): Number of independent GA runs to perform (default: 10)

### Examples

Run with a single independent run:
```bash
python main.py instances/instance_1.json 1
```

Run with 10 independent runs (default):
```bash
python main.py instances/instance_2.json
```

Run with 20 independent runs:
```bash
python main.py instances/instance_4.json 20
```

## Input Format (JSON Instance File)

Each instance file must be a JSON object with the following structure:

```json
{
    "nodes": [
        {"id": "D", "type": "depot"},
        {"id": "L1", "type": "customer"},
        {"id": "L2", "type": "customer"},
        {"id": "CS1", "type": "charging_station"},
        {"id": "1", "type": "intersection"},
        {"id": "Ns1", "type": "electric_road_start", "segment": 1},
        {"id": "Ne1", "type": "electric_road_end", "segment": 1}
    ],
    "edges": [
        {
            "from": "D",
            "to": "L1",
            "distance": 5,
            "traffic_factor": 1.0,
            "type": "normal"
        },
        {
            "from": "Ns1",
            "to": "Ne1",
            "distance": 8,
            "traffic_factor": 1.0,
            "type": "electric"
        }
    ],
    "base_speed": 50,
    "initial_battery_percent": 100,
    "starting_node": "D",
    "battery_capacity": 100,
    "vehicle_mass": 1800,
    "rolling_resistance": 0.01,
    "drag_coefficient": 0.6,
    "cross_sectional_area": 3.5,
    "mass_factor": 1.1,
    "package_weight": 5,
    "charging_power": 100,
    "charging_efficiency": 0.95,
    "dwc_power": 20,
    "dwc_efficiency": 0.85,
    "electric_road_speed": 50,
    "air_density": 1.205,
    "angle": 0.86
}
```

### Node Types

- `depot`: Starting and ending point (labeled as "D")
- `customer`: Delivery locations (labeled as "L1", "L2", etc.)
- `charging_station`: Static charging stations (labeled as "CS1", "CS2", etc.)
- `intersection`: Road intersections (labeled as "1", "2", etc.)
- `electric_road_start`: Start of an electric road segment (labeled as "Ns1", "Ns2", etc.)
- `electric_road_end`: End of an electric road segment (labeled as "Ne1", "Ne2", etc.)

### Edge Types

- `normal`: Regular bidirectional road (automatically creates reverse direction)
- `electric`: Unidirectional electric road (start → end only, provides DWC charging)

### Parameters

All parameters are optional and will use defaults from `config.py` if not specified:

- `base_speed`: Base vehicle speed (km/h)
- `initial_battery_percent`: Starting battery level (default: 100%)
- `starting_node`: Starting node (default: depot)
- `battery_capacity`: Battery capacity (kWh)
- `vehicle_mass`: Vehicle curb weight (kg)
- `rolling_resistance`: Rolling resistance coefficient
- `drag_coefficient`: Aerodynamic drag coefficient
- `cross_sectional_area`: Vehicle cross-sectional area (m²)
- `mass_factor`: Mass factor for rolling inertia (kg)
- `package_weight`: Weight per package (kg)
- `charging_power`: Static charging power (kW)
- `charging_efficiency`: Static charging efficiency (0-1)
- `dwc_power`: Dynamic wireless charging power (kW)
- `dwc_efficiency`: DWC efficiency (0-1)
- `electric_road_speed`: Speed on electric roads (km/h)
- `air_density`: Air density (kg/m³)
- `angle`: Road angle (degrees)

## Output

The program generates several output files in the `results/<instance_name>/` directory:

### Console Output

- Instance loading information
- Per-generation progress (best/worst/avg fitness)
- Aggregate statistics across all runs
- Best solution summary with:
  - Fitness value
  - Total travel time and distance
  - Energy consumption and charging statistics
  - Route sequence
  - SoC (State of Charge) trail
  - Energy consumption trail
  - Travel time trail
  - Charging stops information
  - Runtime

### Generated Files

1. **`generations_run_N.csv`**: Per-generation statistics for each run
   - Columns: generation, best_fitness, worst_fitness, avg_fitness, best_chromosome

2. **`summary_run_N.txt`**: Detailed summary for each run
   - All key metrics, route details, charging stops

3. **`aggregate_summary.txt`**: Statistics across all independent runs
   - Best/worst/mean/std fitness, best solution details

4. **`convergence_run_N.png`**: Convergence curve plot for each run
   - Shows best and average fitness vs. generation

5. **`fitness_boxplot.png`**: Box plot of fitness distribution
   - Shows fitness variation across all independent runs

## Project Structure

```
EVRP-SCS-and-DWC-Genetic-Algorithm/
├── main.py                  # Entry point: CLI interface, runs GA
├── config.py                # Constants, hyperparameters, defaults
├── graph.py                 # Graph representation, Dijkstra shortest path
├── energy.py                # Energy consumption & charging calculations
├── simulator.py             # Route decoder: chromosome → full route
├── ga.py                    # GA engine: selection, crossover, mutation
├── logger.py                # CSV logging, run summaries
├── plotter.py               # Convergence curves, box plots
├── requirements.txt         # Python dependencies
├── instances/               # Test instance JSON files
│   ├── instance_1.json     # Trivial: 1 customer
│   ├── instance_2.json      # 2 customers, 1 CS
│   ├── instance_3.json      # 2 customers, 1 CS, 1 electric road
│   └── instance_4.json      # 5 customers, 2 CS, 2 electric roads
├── results/                 # Output directory (created at runtime)
│   └── <instance_name>/    # Results for each instance
└── README.md                # This file
```

## Key Metrics Tracked

- **Total Travel Time**: Time to complete the route (hours)
- **Total Distance**: Sum of distances traveled (km)
- **Total Energy Depletion**: Sum of energy consumed on all edges (kWh)
- **Total Energy Charged (Static)**: Energy added at charging stations (kWh)
- **Total Energy Charged (DWC)**: Energy gained from electric roads (kWh)
- **Final Battery Level**: Battery percentage when reaching destination
- **Packages Delivered**: Number of packages successfully delivered
- **Charging Stops**: List of charging stations used with time and energy added

## GA Configuration

Default hyperparameters (can be modified in `config.py`):

- Population size: 100
- Max generations: 500
- Crossover rate: 0.85
- Mutation rate: 0.15
- Tournament size: 3
- Elitism count: 2
- Convergence patience: 50 generations
- Independent runs: 10

## Energy Model

The energy consumption follows a physics-based model:

```
E = (1/3600) × [M × g × (f × cos(α) + sin(α)) + 0.0386 × (ρ × Cx × A × v²) + (M + m) × (dv/dt)] × d
```

Where:
- M = total vehicle mass including payload (kg)
- g = gravity (9.8 m/s²)
- f = rolling resistance coefficient
- ρ = air density (kg/m³)
- Cx = drag coefficient
- A = cross-sectional area (m²)
- v = vehicle speed (m/s)
- m = mass factor
- α = road angle (degrees)
- d = distance (m)

Dynamic wireless charging energy gain:

```
E_DWC = P_chg × η_chg × (L_DWC / v)
```

## License

This project is provided as-is for research and educational purposes.

## Contact

For questions or issues, please refer to the project documentation in `rules.md`.
