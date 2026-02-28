# graph.py — Graph representation, JSON loader, and Dijkstra shortest path

import json
import heapq
import config


class Graph:
    """
    Graph representation for the EV routing problem.

    Nodes are stored as a dict:  node_id -> {"type": ..., "segment": ...}
    Edges are stored as an adjacency list:
        adj[from_node][to_node] = {"distance": ..., "traffic_factor": ..., "type": ...}

    Normal roads are bidirectional (auto-added in both directions).
    Electric roads are directional (start -> end only).
    """

    def __init__(self):
        self.nodes = {}       # node_id -> {"type": str, ...}
        self.adj = {}         # from_node -> {to_node -> edge_dict}
        self.params = {}      # instance-level parameter overrides

    # -----------------------------------------------------------------
    # Loading
    # -----------------------------------------------------------------
    @classmethod
    def from_json(cls, filepath):
        """Load a graph instance from a JSON file."""
        with open(filepath, "r") as f:
            data = json.load(f)

        g = cls()

        # --- Nodes ---
        for node in data["nodes"]:
            nid = node["id"]
            g.nodes[nid] = {
                "type": node["type"],
            }
            if "segment" in node:
                g.nodes[nid]["segment"] = node["segment"]
            g.adj.setdefault(nid, {})

        # --- Edges ---
        for edge in data["edges"]:
            src = edge["from"]
            dst = edge["to"]
            edge_info = {
                "distance": edge["distance"],
                "traffic_factor": edge["traffic_factor"],
                "type": edge.get("type", "normal"),
            }

            g.adj.setdefault(src, {})
            g.adj.setdefault(dst, {})

            # Add forward direction
            g.adj[src][dst] = dict(edge_info)

            # Normal roads: also add reverse direction
            if edge_info["type"] == "normal":
                g.adj[dst][src] = dict(edge_info)

        # --- Instance-level parameter overrides ---
        for key in ("base_speed", "initial_battery_percent", "starting_node",
                     "battery_capacity", "vehicle_mass", "rolling_resistance",
                     "drag_coefficient", "cross_sectional_area", "mass_factor",
                     "package_weight", "charging_power", "charging_efficiency",
                     "dwc_power", "dwc_efficiency", "electric_road_speed",
                     "air_density", "angle"):
            if key in data:
                g.params[key] = data[key]

        return g

    # -----------------------------------------------------------------
    # Node queries
    # -----------------------------------------------------------------
    def get_depot(self):
        """Return the depot node id."""
        for nid, info in self.nodes.items():
            if info["type"] == "depot":
                return nid
        raise ValueError("No depot node found in graph")

    def get_customers(self):
        """Return a list of customer node ids."""
        return [nid for nid, info in self.nodes.items()
                if info["type"] == "customer"]

    def get_charging_stations(self):
        """Return a list of charging station node ids."""
        return [nid for nid, info in self.nodes.items()
                if info["type"] == "charging_station"]

    def get_node_type(self, node_id):
        """Return the type of a node."""
        return self.nodes[node_id]["type"]

    def get_neighbors(self, node_id):
        """Return list of neighbor node ids."""
        return list(self.adj.get(node_id, {}).keys())

    def get_edge(self, from_node, to_node):
        """Return edge info dict or None if no direct edge."""
        return self.adj.get(from_node, {}).get(to_node, None)

    def has_edge(self, from_node, to_node):
        """Check whether a direct edge exists."""
        return to_node in self.adj.get(from_node, {})

    # -----------------------------------------------------------------
    # Shortest path (Dijkstra)
    # -----------------------------------------------------------------
    def dijkstra(self, source, target):
        """
        Find shortest path (by distance) from source to target.

        Returns:
            (path, total_distance)
            path is a list of node ids from source to target (inclusive).
            Returns (None, float('inf')) if no path exists.
        """
        if source == target:
            return [source], 0.0

        dist = {source: 0.0}
        prev = {source: None}
        visited = set()
        heap = [(0.0, source)]

        while heap:
            d, u = heapq.heappop(heap)

            if u in visited:
                continue
            visited.add(u)

            if u == target:
                # Reconstruct path
                path = []
                node = target
                while node is not None:
                    path.append(node)
                    node = prev[node]
                path.reverse()
                return path, d

            for v, edge_info in self.adj.get(u, {}).items():
                if v in visited:
                    continue
                new_dist = d + edge_info["distance"]
                if new_dist < dist.get(v, float("inf")):
                    dist[v] = new_dist
                    prev[v] = u
                    heapq.heappush(heap, (new_dist, v))

        return None, float("inf")

    def dijkstra_all(self, source):
        """
        Dijkstra from source to ALL reachable nodes.

        Returns:
            dist_map: {node_id: shortest_distance}
            prev_map: {node_id: previous_node}  (for path reconstruction)
        """
        dist = {source: 0.0}
        prev = {source: None}
        visited = set()
        heap = [(0.0, source)]

        while heap:
            d, u = heapq.heappop(heap)
            if u in visited:
                continue
            visited.add(u)

            for v, edge_info in self.adj.get(u, {}).items():
                if v in visited:
                    continue
                new_dist = d + edge_info["distance"]
                if new_dist < dist.get(v, float("inf")):
                    dist[v] = new_dist
                    prev[v] = u
                    heapq.heappush(heap, (new_dist, v))

        return dist, prev

    def reconstruct_path(self, prev_map, target):
        """Reconstruct a path from a prev_map produced by dijkstra_all."""
        if target not in prev_map:
            return None
        path = []
        node = target
        while node is not None:
            path.append(node)
            node = prev_map[node]
        path.reverse()
        return path

    # -----------------------------------------------------------------
    # Param helpers (merge instance params with config defaults)
    # -----------------------------------------------------------------
    def get_param(self, key):
        """
        Return a parameter value, preferring instance override, else config default.
        """
        _CONFIG_MAP = {
            "base_speed": config.BASE_SPEED,
            "initial_battery_percent": config.INITIAL_BATTERY_PERCENT,
            "starting_node": None,   # determined by depot if not given
            "battery_capacity": config.BATTERY_CAPACITY,
            "vehicle_mass": config.VEHICLE_MASS,
            "rolling_resistance": config.ROLLING_RESISTANCE,
            "drag_coefficient": config.DRAG_COEFFICIENT,
            "cross_sectional_area": config.CROSS_SECTIONAL_AREA,
            "mass_factor": config.MASS_FACTOR,
            "package_weight": config.PACKAGE_WEIGHT,
            "charging_power": config.CHARGING_POWER,
            "charging_efficiency": config.CHARGING_EFFICIENCY,
            "dwc_power": config.DWC_POWER,
            "dwc_efficiency": config.DWC_EFFICIENCY,
            "electric_road_speed": config.ELECTRIC_ROAD_SPEED,
            "air_density": config.AIR_DENSITY,
            "angle": config.ROAD_ANGLE_DEG,
        }
        if key in self.params:
            return self.params[key]
        if key in _CONFIG_MAP:
            return _CONFIG_MAP[key]
        raise KeyError(f"Unknown parameter: {key}")
