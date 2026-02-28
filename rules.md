This project introduces Single-Electric-Vehicle Routing Problem. The vehicle navigates a dynamic urban network, deciding routes and charging stops based on real-time traffic and the vehicle's changing payload weight. Energy consumption depends on how loaded the truck is, and it must choose between charging at dedicated statsic charging stations or using dynamic wireless electric roads. In short, you’re fine-tuning the route, timing, and energy decisions for one vehicle to minimize delivery time.

- The EV has limited battery capacity
- Fixed locations where the vehicle can recharge
- Special road segments that provide dynamic (while-driving) charging
- The vehicle must visit specific customer locations to drop boxes
- Can only move to nodes that are adjacent to the current node

Optimization Objective: Minimize: Total travel time - (Sum of all battery levels / 100)

Primary goal: Minimize total travel time
Secondary goal: Maximize remaining battery (battery levels are slightly favored)
The division by 100 makes battery a minor factor compared to time

Enviroment is made of roads(edges) and locations(nodes). There are 4 types of node: Depot, Intersections, Charging Station, Customers. Now, we introduce 'electric road boundary' nodes—special markers at the start and end of electric road segments. These act as key checkpoints: the vehicle can gain in-motion energy efficiency between them. Thus, when a route is planned, crossing these boundary nodes signifies entering a zone with different energy rules. Instruct the system that these boundary nodes should be treated as distinct decision points—if the vehicle enters them, it changes energy modeling logic for that segment. In short, you’re giving them a special category that modifies energy rules but still fits into the existing node framework. There are 2 types of edges: normal roads and electric roads(that allow vehicle to charge while its driving).

- Program will always have one depot, represented by lebel D.
- Program can aslo have 1 to n number of customers, lebled like L1, L2, L3,...Ln.
- Program can also have 1 to n number of Swaping stations, lebled as CS1, CS2,....CSn.
- Program can also have Intersections, lebled like 1, 2, 3,...n.
- Electric road boundary nodes: Ns1, Ne1, Ns2, Ne2, …
  Where:
    - Nsx = start of electric road segment x
    - Nex = end of electric road segment x

- every time ev starts from depot the starting charge is 100% (fully charged at depot)

for each edge we have 
- Distance of edge
- Traffic factor of an edge 
- Type: i. normal or ii.electric

we will have variable called base_speed. that will be considered as base speed at each edge.

5. Summary inputs to consider
    5.1. nodes (Depot, Intersections, Charging Station, Customers, special nodes that shows the starting and ending of electric road like Ns1 to Ne1)
    5.2. edges (including distance and traffic factor for each edge, and type of road: normal or electric)
    5.3. base speed (km)
    5.4. percentage battery level at which we start hour journey from.
    5.5. starting node (From which node are we starting our journey, By defualt its depot)
    5.6. Capacity of battery
    M   = total vehicle mass (kg)
    f   = rolling resistance coefficient (unitless)
    Cx  = aerodynamic drag coefficient (unitless)
    A   = vehicle cross-sectional area (m²)
    m = mass_factor

- Program should take input from a json file. so all program input will be given json file. so for each example instance we will need different json file.

note that Charging Station = Static Charging Station = Parked / Plug-in / Static Linear Charging

6. Program
- Overall goal of program is to start journey from current node to delivery packages to all the customers and return to depot, while minimizing arrival time.

Obejctive: The objective gives higher priority to reducing arrival time and a smaller priority to keeping more battery.

```
cost(R) = sum_arrival_times(R) - 0.01 * total_remaining_battery(R)
```

Where:
- sum_arrival_times(R) : sum of arrival times at each node in the decoded route.
- total_remaining_battery(R) : sum of battery levels measured at arrival to each node.

- speed of vehicle on each electric road is constant and same for all electric roads. Additionally, traffic will have no impract on them as well.
- In this program each customer will have exactly 1 package.
- weight of each package is 5kg. this is the package that we will deliver to customer, know that each package will have same weight.

- Do not create two directed edges for normal roads.
- Electric roads are directional (start→end only).

- Calculate the Total_load that vehicle is caryying, by number_of_package * Weight_of_packages.
- Now calculate the actual_speed and Travel_time as mentioned below.
- actual_speed (v0) km/h = base_speed * traffic_factor(for  that edge)
- Travel_time(of an edge) = distance (of that edge in km) / actual_speed (at an edge in km/h) 
- compute it for every edge on the path and sum the results to get the total energy for the whole path
- Total_travel_time = sum(Travel_time_of_edge)

7. now we calculate the energy, based on this euqation
    -  energy_consumption = E = (1/3600) * [ M * g * ( f * cos(alpha) + sin(alpha) ) + 0.0386 * ( rho * Cx * A * v^2 ) + (M + m) * (dv/dt) ] * d

    - meaning of symbols

        M   = total vehicle mass including payload (kg)
        g   = gravity (9.81 m/s²)
        f   = rolling resistance coefficient (unitless)
        rho   = air density (kg/m³)
        Cx  = aerodynamic drag coefficient (unitless)
        A   = vehicle cross-sectional area (m²)
        v   = vehicle speed (m/s)
        m = mass_factor
        alpha = angle
        d = distance

    if 50 <= v0 <= 80:
        dv_dt = 0.3
    elif 81 <= v0 <= 120:
        dv_dt = 2
    else:
        dv_dt = 0

- note that all value like 50, 80, 81, 120 are in km/h
        
- the above mentioned equation can help to find the energy consuption to between two nodes meaning an edge.
- to find the total energy consumption on a route we need to compute it for every edge on the path and sum the results to get the total energy for the whole path.
    - it should consider the change in speed on each edge except the electric road (based on traffic).
    - it should consider change in weight after delivery.
    Total_energy = sum(Travel_energy)
    - speed of vehicle on each electric road is constant and same for all electric roads. Additionally, traffic will have no impract on them as well.

- the route must start AND end at depot D
- time cost for dropping off a package is 0
- When traversing an electric road time cost for dropping off a package
- Initial node "By default its depot" 

• Vehicle speed: vij = 50 km/h
• Total vehicle mass: mij = 1800 kg
• Mass of rolling inertia(aka mass factor): mf = 1.1 kg
• Gravitational acceleration: g = 9.8 m/s2
• Rolling resistance coefficient: f = 0.01
• Air density: ρ = 1.205 kg/m3
• Vehicle cross-sectional area: A = 3.5 m2
• Drag coefficient: Cx = 0.6
• Average road angle: θ = 0.86◦ degrees
• EV battery capacity: 100 kWh
• Charging station speed: 100 kW [40, 41, 8]
• Average acceleration: dv
dt 
= 0.3 m/s2 [11, 31]
• Battery threshold: 20% of total capacity

# EV Static Charging Model for Static Charging Station

## 1. Variable Definitions

All energy values must use consistent units (recommended: **kWh**).
Charging power should be in **kW**.

* `E_i(t)` → Remaining battery energy at time `t` (kWh)
* `E_bat` → Full battery capacity (kWh)
* `γ` → Mileage anxiety coefficient (0 < γ < 1)
* `E_edge(i→j)` → Energy required to traverse edge (kWh)
* `Ere_i_k` → Remaining energy upon arrival at charging station `CS_k` (kWh)
* `E_ex_i_k` → Energy after charging at `CS_k` (kWh)
* `P` → Charging power (kW)
* `ε` → Charging efficiency (0 < ε ≤ 1)
* `t_c` → Charging time (hours)

note that here Mileage anxiety coefficient = • Battery threshold = 20%

## 2. Charging Decision Rule (Equation 4.2)

Before traveling from node `i` to node `j`, charge if:

```
E_i(t) ≤ γ * E_bat
OR
E_i(t) ≤ E_edge(i→j)
```

This means:

* Charge if battery is below safety threshold
* OR if battery cannot reach next segment

## 3. Remaining Energy at Charging Station (Equation 4.3)

When arriving at charging station `CS_k`:

```
Ere_i_k = E_i(tr) - E_edge(i→CS_k)
```

Where:

* `E_i(tr)` is energy before traveling to `CS_k`
* `E_edge(i→CS_k)` is energy required to reach the station

---

## 4. Charging Time Formula (Equation 4.4)

```
t_c = (E_ex_i_k - Ere_i_k) / (P * ε)
```

Conditions:

```
0 ≤ Ere_i_k ≤ E_ex_i_k ≤ E_bat
```

After charging:

```
E_current = E_ex_i_k
total_time += t_c
```


## 5. Charging Policies (Using Static Charging Station)

### Option A — Full Charge Policy

```
E_ex_i_k = E_bat
t_c = (E_bat - Ere_i_k) / (P * ε)
```

Simple and stable.

---

### Option B — Minimum Required Charge

Compute required energy to safely reach next charging station or depot:

```
E_needed_ahead = sum of E_edge until next CS or depot
safety = γ * E_bat
E_ex_i_k = min(E_bat, E_needed_ahead + safety)
t_c = (E_ex_i_k - Ere_i_k) / (P * ε)
```

More efficient, avoids unnecessary full charging.

---

### Charging Policy — Which one to use?

**Recommendation: Implement Option B (Minimum Required Charge) as the primary policy, with Option A (Full Charge) as fallback.**

**Implementation logic:**
- **Primary:** Use Option B to compute `E_needed_ahead` and charge only what's needed plus safety margin
- **Fallback:** If Option B calculation fails (e.g., cannot determine next CS/depot, or computed `E_ex_i_k` is invalid), use Option A (full charge to `E_bat`)
- **Rationale:** Option B is smarter and better for optimization (minimizes charging time), while Option A provides a safe, simple fallback

## 6. Battery Update During Travel

After traversing edge `(i → j)`:

```
E_current = E_current - E_edge(i→j)
total_time += travel_time(i→j)
```

Feasibility condition:

```
If E_current < 0 → Infeasible solution (apply heavy penalty and you decide)
```

## 8. Important Implementation Notes

* Use consistent energy units (kWh recommended)
* Clamp battery values within `[0, E_bat]`
* Charging time directly affects total travel time
* Keep charging policy deterministic during GA evaluation
* Apply strong penalties for infeasible chromosomes

* Equation (4.2) → Charging decision
* Equation (4.3) → Remaining energy calculation
* Equation (4.4) → Charging time calculation

Below is the Markdown file content you can paste into a `.md` file. It adds the PIC and DWC (electric road system) charging models and shows exactly how to integrate them into your GA simulator alongside the static charging model you already have.

# EV Charging Models — Static + Electric Road System (MD Version)

## 1. Variable / Unit Conventions (use consistently)

* Energies: **kWh**
* Power: **kW**
* Time: **hours**
* Distance / length: **km** (or meters — be consistent)
* Speed: **km/h**
* `E_current`, `E_bat`, `Ere`, `E_ex` → kWh
* `P_chg` → charging power (kW)
* `η_chg` → charging efficiency (0 < η ≤ 1)
* `t_charging` → charging time (hours)
* `L_DWC` → length of dynamic wireless charging section (km)
* `v` → average vehicle speed while on DWC section (km/h)

## 2. PIC (Parked / Plug-in / Static Linear Charging) — Linear Static Model

The common linear static charging model (PIC) updates battery state as a linear function of charging time:

**Equation (7)**
[
\lambda_{R_{k,w}} = \lambda_{i_{k,w}} + R_r \cdot t_{charging}
]

* `\lambda_{i_{k,w}}` — battery state (kWh or SOC in same units) before charging.
* `\lambda_{R_{k,w}}` — battery state after charging.
* `R_r` — effective charging rate (kW). **Clarification: R_r = P * ε**, where:
  - `P` = Charging power (kW) — same as in the static charging model
  - `ε` = Charging efficiency (0 < ε ≤ 1) — same as in the static charging model
  - This makes PIC consistent with the static charging model (Equation 4.4).
* `t_charging` — charging duration (hours).

**Implementation notes**

* Energy added: `E_added = R_r * t_charging` (kWh).
* After charging: `E_current := min(E_bat, E_current + E_added)`.
* Charging time for given `E_target`: `t_charging = (E_target - E_current) / R_r` (hours).
* Clamp `E_target ≤ E_bat` and `E_current ≥ 0`.

## 3. DWC (Dynamic Wireless Charging — on-road charging)

DWC links charging energy to the distance traveled on the charging lane and the time spent on it. Two equivalent perspectives:

**Instantaneous rate view**

* Effective charging power while on ERS: `R_r = P_chg * η_chg` (kW).
* Time spent on ERS section: `t_on = L_DWC / v` (hours).
* Energy gained crossing the section: `E_gain = R_r * t_on`.

**Direct energy formula (paper form)**

**Equation (8)**
[
E_{DWC} = P_{chg} \cdot \eta_{chg} \cdot \frac{L_{DWC}}{v}
]

* `P_chg` — charging power capacity of the DWC infrastructure (kW).
* `η_chg` — charging efficiency.
* `L_DWC` — length of ERS section (km).
* `v` — speed on that section (km/h).
* `E_DWC` (kWh) is the energy added while traversing the charging section.

**Implementation notes**

* When a route edge (or subsegment) is an ERS-enabled segment, compute:

  ```
  t_on = L_DWC / v
  E_gain = P_chg * η_chg * t_on   # same as Eq (8)
  E_current := min(E_bat, E_current + E_gain)
  total_time += t_on   # only if the time spent is not already counted in travel_time
  ```
* Often `t_on` is already included in `travel_time` for that edge; do not double-count travel time. Only add `t_on` separately if your travel_time model excluded ERS dwell time.
* DWC can produce *net positive* energy (reduces net consumption) or simply reduce net drain on that segment.

---

## 4. Integration: Static Charging (Eq. 4.2–4.4) + PIC + DWC

### Core rules summary (use these exactly in simulator)

* **Static station charging** (use Eq. 4.3 & 4.4 style):

  * `Ere = E_before - E_edge_to_CS`
  * Choose `E_ex` (target after charge) per policy (full / minimal / hybrid)
  * `t_charging = (E_ex - Ere) / (P * ε)` or using PIC `t_charging = (E_ex - Ere) / R_r` (same if `R_r = P*ε`)
  * `E_current := E_ex`
* **PIC**: follow Eq (7) directly:

  * `E_after = E_before + R_r * t_charging` (clamped to `E_bat`)
* **DWC**: while traversing ERS section:

  * `E_gain = P_chg * η_chg * (L_DWC / v)` (Eq 8)
  * `E_current := min(E_bat, E_current + E_gain)`

### Conflicts / precedence

* If traversing DWC and also planning a static stop at a charging node located inside the ERS section, decide ordering:

  * Typical: add `E_gain` from DWC during traversal, then compute `Ere` at arrival and evaluate static charging decision (Eq. 4.2).
* Always clamp battery to `[0, E_bat]`.

## 6. Practical Points and Gotchas

* **Units:** be obsessive. Convert Wh ↔ kWh correctly.
* **Double counting time:** travel_time for an ERS edge usually already accounts for time spent on the ERS; only add extra charging time for static charging. DWC energy is obtained during travel, not as extra stop time.
* **Single-session constraint:** if you adopt Song & Cheng’s constraint (one charging session per OD), enforce it by marking nodes as "already charged" for that route evaluation.
* **Nonlinear charging / power limits:** PIC linear model assumes constant effective power. If you later include tapering curves, replace linear `R_r * t` with an integral over `P(t)`.
* **Look-ahead:** when using minimal-charge policies, compute `E_needed_ahead` until next CS or depot; if next CS is only reachable via ERS that will add energy, include expected `E_gain` from DWC when computing feasibility.
* **Regeneration:** include regen separately if needed (can be applied on downhill edges).

## 7. Quick Reference Equations

* PIC (Eq 7): (\lambda_{R} = \lambda_{i} + R_r \cdot t_{charging})
* DWC (Eq 8): (E_{DWC} = P_{chg} \cdot \eta_{chg} \cdot \dfrac{L_{DWC}}{v})
* Static charging time (Eq 4.4 style): (t_c = \dfrac{E_{ex} - E_{re}}{P \cdot \varepsilon})

8.  now we have map with nodes and edges, goal which is make delievry to each customer  from current node and return to depot, and ability to compute total_travel_time and total_energy for any customer furthuremore.

9. now write code
- consider input as we discussed above
- program will find best path make deliveries to all the customers and to return to depot with least travel time.

Assumptions and constraints
- Queuing time at Charging Station is 0
- vehicle payload decreases after each delivery, this reduction in mass is accounted for in the energy calculations.

Values to remember
- battery_threshold = 20%

Clarifications

- Unit of energy is kWh everywhere, only where we need to explain the user like State of charge of total battery, printed it in percentages.

- air_density and angle for each road are following.
    
    air_density = 1.205 
    angle = 0.86


Key Metrics to Track(I want you to print in output)
- Total Travel Time: Time to reach destination
- Total Distance: Sum of distances traveled
- Total Energy Depletion: Sum of energy consumed on all edges
- Total Energy Charged at Stations: Sum of all stationary charging
- Total Energy Charged on E-Roads: Sum of all dynamic charging
- Route Sequence: Exact order of nodes visited
- Final Battery Level: Battery percentage when reaching destination
- Boxes Delivered:  Confirmation that all boxes were dropped
- Charging Stops: Which stations were used and for how long
- Runtime of program

also princt follwoing just like Route Sequence for better understanding (ignore the value just focus on idea that I want SoC Trail:, Energy Consumption Trail:, Travel Time Trail:)

"
SoC Trail: D(100.0%) -> 2(99.4%) -> C11(97.6%) -> BSS7(96.6%) -> C16(96.2%) -> C5(95.4%) -> C13(94.7%) -> C9(93.8%) -> C6(93.4%) -> BSS3(92.9%) -> C12(92.4%) -> 11(91.9%) -> 16(90.6%) -> BSS1(89.8%) -> C1(89.2%) -> BSS5(88.3%) -> C2(87.9%) -> BSS5(87.4%) -> 18(86.4%) -> C15(85.9%) -> C18(85.0%) -> C17(84.0%) -> C4(82.8%) -> C15(81.9%) -> 18(81.4%) -> C20(80.6%) -> C8(79.9%) -> C7(79.6%) -> 12(79.2%) -> C19(78.8%) -> C14(78.2%) -> C3(77.4%) -> C10(76.9%) -> 14(76.3%) -> 1(75.4%) -> D(74.8%)
Energy consumption Trail: D - 0.6 kWh > 2 - 1.9 kWh > C11 - 0.9 kWh > BSS7 - 0.5 kWh > C16 - 0.8 kWh > C5 - 0.7 kWh > C13 - 0.9 kWh > C9 - 0.4 kWh > C6 - 0.5 kWh > BSS3 - 0.5 kWh > C12 - 0.5 kWh > 11 - 1.3 kWh > 16 - 0.8 kWh > BSS1 - 0.6 kWh > C1 - 0.9 kWh > BSS5 - 0.4 kWh > C2 - 0.4 kWh > BSS5 - 1.0 kWh > 18 - 0.5 kWh > C15 - 0.9 kWh > C18 - 1.0 kWh > C17 - 1.2 kWh > C4 - 0.9 kWh > C15 - 0.5 kWh > 18 - 0.8 kWh > C20 - 0.6 kWh > C8 - 0.4 kWh > C7 - 0.4 kWh > 12 - 0.4 kWh > C19 - 0.6 kWh > C14 - 0.8 kWh > C3 - 0.5 kWh > C10 - 0.6 kWh > 14 - 0.9 kWh > 1 - 0.5 kWh > D
Travel Time Trail: D - 8.40 min > 2 - 8.20 min > C11 - 9.37 min > BSS7 - 5.95 min > C16 - 7.07 min > C5 - 6.35 min > C13 - 9.73 min > C9 - 5.18 min > C6 - 4.74 min > BSS3 - 6.30 min > C12 - 8.56 min > 11 - 5.94 min > 16 - 7.62 min > BSS1 - 7.31 min > C1 - 10.24 min > BSS5 - 4.99 min > C2 - 4.99 min > BSS5 - 9.49 min > 18 - 6.62 min > C15 - 8.76 min > C18 - 9.69 min > C17 - 5.39 min > C4 - 12.92 min > C15 - 6.62 min > 18 - 11.05 min > C20 - 9.51 min > C8 - 4.75 min > C7 - 5.02 min > 12 - 6.86 min > C19 - 6.08 min > C14 - 9.36 min > C3 - 6.33 min > C10 - 8.06 min > 14 - 9.99 min > 1 - 8.40 min > D
"



# GA Design Specifications

## 2.1 GA Encoding

Encoding: Permutation-based chromosome

Chromosome = ordered list of customer nodes only
Example: If customers are [L1, L2, L3], a chromosome might be [L2, L3, L1]

The decoder builds the full route:
  D → (shortest feasible path to L2) → L2 → (shortest feasible path to L3) → L3 → ... → D

Charging station visits and intermediate nodes are NOT encoded in the chromosome.
They are determined by the decoder/simulator during route evaluation.
This keeps the search space small and avoids invalid chromosomes.

## 2.2 Decoder / Simulator Logic

def decode(chromosome, graph, params):
    route = [Depot]
    E_current = initial_battery (kWh)
    total_time = 0
    load = num_customers * package_weight
    
    for each customer in chromosome:
        # Find shortest path from current_node to customer
        # For each edge on that path:
        #   1. Check charging decision (Eq 4.2) BEFORE traversing
        #   2. If charge needed and CS reachable, detour to nearest CS
        #   3. Traverse edge: update time, energy, handle electric roads
        #   4. If customer reached, deliver package (load -= package_weight)
    
    # Return to depot from last customer
    # Final: compute fitness = sum_arrival_times - 0.01 * sum_battery_levels

## 2.3 GA Operators

Selection:       Tournament selection (tournament size = 3)
Crossover:       Order Crossover (OX) — preserves relative order, ideal for permutations
Mutation:        Swap mutation — randomly swap two customer positions
                 (probability applied per chromosome, then two random indices swapped)
Elitism:         Top 2 individuals carry over unchanged to next generation
Replacement:     Generational with elitism

## 2.4 Hyperparameters (Sensible Defaults)

population_size: 100
max_generations: 500
crossover_rate: 0.85          # probability of applying crossover
mutation_rate: 0.15           # probability of applying mutation per chromosome
tournament_size: 3
elitism_count: 2
random_seed: 42               # for reproducibility
convergence_check: True       # stop early if no improvement for N generations
convergence_patience: 50      # generations without improvement before early stop

## 2.5 Repair & Feasibility

Repair Strategy: The permutation encoding naturally avoids duplicates/missing customers.

Infeasibility Handling:
  - If battery < 0 at any point during simulation → INFEASIBLE
  - Penalty: fitness += PENALTY_INFEASIBLE (large value, e.g., 99999)
  - If vehicle cannot reach any CS or depot from current position → INFEASIBLE
  
No repair of chromosomes is needed because:
  - OX crossover preserves valid permutations
  - Swap mutation preserves valid permutations
  - Charging decisions are handled by the simulator, not the encoding

## 2.6 Penalty Constants

PENALTY_BATTERY_DEAD = 99999      # battery drops below 0 during route
PENALTY_UNREACHABLE = 99999       # cannot reach next node or depot
""" These are added to the fitness (cost) value, making infeasible solutions """
""" extremely undesirable but still present in the population (soft constraint) """
 
## 2.7 Number of Independent Runs

independent_runs: 10
""" Each run uses a different random seed (seed = base_seed + run_index) """
""" Report: best, worst, mean, std of fitness across runs """
""" Also report best solution found across all runs """

## 2.8 Logging & Outputs
Per generation (logged to CSV):
  - generation_number
  - best_fitness
  - worst_fitness  
  - average_fitness
  - best_chromosome (customer visit order)

Per run (final summary):
  - best_fitness
  - best_route (full decoded route with all intermediate nodes)
  - total_travel_time (hours)
  - total_distance (km)
  - total_energy_consumed (kWh)
  - total_energy_charged_static (kWh)
  - total_energy_charged_dynamic (kWh)
  - final_battery_level (kWh and %)
  - packages_delivered (count)
  - charging_stops (list of: station_id, time_charged, energy_added)
  - route_sequence (ordered list of all nodes visited)

Plots (generated automatically):
  - Convergence curve: best fitness vs. generation (per run)
  - Box plot: fitness distribution across all independent runs

Console output:
  - Progress bar or generation counter
  - Final best solution summary

# Test Instances

### Instance 1: Trivial (no charging needed)
```
Nodes: D, L1
Edges: D—L1 (distance=5km, traffic=1.0, type=normal)
Customers: 1
Expected: D → L1 → D, no charging needed
Purpose: Verify basic routing, energy calc, fitness calc
```

### Instance 2: Simple with charging
```
Nodes: D, L1, L2, CS1, 1
Edges: 
  D—1 (10km, traffic=1.0, normal)
  1—L1 (8km, traffic=0.8, normal)
  1—CS1 (5km, traffic=1.0, normal)
  CS1—L2 (7km, traffic=0.9, normal)
  L2—D (12km, traffic=1.0, normal)
Customers: 2
Purpose: Verify charging station detour logic, weight reduction after delivery
```

### Instance 3: With electric road
```
Nodes: D, L1, L2, CS1, Ns1, Ne1, 1, 2
Edges:
  D—1 (10km, traffic=1.0, normal)
  1—Ns1 (3km, traffic=1.0, normal)
  Ns1—Ne1 (8km, traffic=1.0, electric)
  Ne1—L1 (4km, traffic=0.9, normal)
  1—2 (6km, traffic=0.7, normal)
  2—CS1 (5km, traffic=1.0, normal)
  CS1—L2 (7km, traffic=0.85, normal)
  L2—D (9km, traffic=1.0, normal)
  Ne1—2 (3km, traffic=1.0, normal)
Customers: 2
Purpose: Verify DWC energy gain, electric road speed handling, 
         compare route via electric road vs normal road
```

### Instance 4: Stress test (larger)
```
Nodes: D, L1-L5, CS1-CS2, Ns1, Ne1, Ns2, Ne2, 1-5
[Define 15-20 edges with varied traffic factors]
Customers: 5
Purpose: Verify GA convergence, multiple charging options, 
         route optimization with meaningful choices
```

# Project structure

ev-routing-ga/
├── main.py                  # Entry point: runs GA, handles CLI args
├── config.py                # All constants, hyperparameters, defaults
├── graph.py                 # Graph representation, shortest path (Dijkstra)
├── energy.py                # Energy consumption & charging calculations
├── simulator.py             # Route decoder: chromosome → full route with metrics
├── ga.py                    # GA engine: selection, crossover, mutation, evolution
├── logger.py                # CSV logging, convergence tracking
├── plotter.py               # Convergence curves, box plots
├── instances/               # Test instance definitions (JSON or Python dicts)
│   ├── instance_1.json
│   ├── instance_2.json
│   ├── instance_3.json
│   └── instance_4.json
├── results/                 # Output directory for logs and plots
└── README.md