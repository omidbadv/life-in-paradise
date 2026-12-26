"""Load and validate Paradise's metropolitan periphery catalogue."""
from __future__ import annotations
import json, math
from pathlib import Path
from typing import Any

class MetropolitanPeripheryDataError(ValueError):
    """Raised when the metropolitan-periphery catalogue is invalid."""

def load_paradise_metropolitan_periphery(repository_root: str | Path) -> dict[str, Any]:
    """Load the periphery catalogue and validate hierarchy and planning bounds.

    Coordinates are planning anchors, not surveyed parcel polygons.
    """
    root = Path(repository_root).expanduser().resolve()
    path = root / "data/world/cities/paradise_metropolitan_periphery.json"
    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise MetropolitanPeripheryDataError(f"Unable to read periphery data: {path}") from exc
    if not isinstance(data, dict):
        raise MetropolitanPeripheryDataError("Periphery data must be a JSON object")
    counts = data.get("settlement_counts", {})
    groups = {"satellite_cities": data.get("satellite_cities"), "townships": data.get("townships"), "villages": data.get("villages")}
    for key, rows in groups.items():
        if not isinstance(rows, list) or len(rows) != counts.get(key):
            raise MetropolitanPeripheryDataError(f"Invalid {key} count")
    records = [item for rows in groups.values() for item in rows]
    ids = [item.get("id") for item in records]
    if any(not isinstance(value, str) or not value for value in ids) or len(ids) != len(set(ids)):
        raise MetropolitanPeripheryDataError("Settlement IDs must be non-empty and globally unique")
    cities = {item["id"]: item for item in groups["satellite_cities"]}
    townships = {item["id"]: item for item in groups["townships"]}
    for town in groups["townships"]:
        if town.get("parent_satellite_city_id") not in cities:
            raise MetropolitanPeripheryDataError(f"Township {town['id']} has an unknown parent city")
    village_counts: dict[str, int] = {}
    for village in groups["villages"]:
        parent = village.get("parent_township_id")
        if parent not in townships:
            raise MetropolitanPeripheryDataError(f"Village {village['id']} has an unknown parent township")
        if village.get("parent_satellite_city_id") != townships[parent].get("parent_satellite_city_id"):
            raise MetropolitanPeripheryDataError(f"Village {village['id']} has inconsistent parent hierarchy")
        village_counts[parent] = village_counts.get(parent, 0) + 1
    if len(village_counts) != len(townships) or any(value != 6 for value in village_counts.values()):
        raise MetropolitanPeripheryDataError("Every township must have exactly six villages")
    bounds = data.get("spatial_policy", {}).get("main_city_exclusion_envelope_km", {})
    if not {"min_x", "max_x", "min_y", "max_y"} <= set(bounds):
        raise MetropolitanPeripheryDataError("Main-city exclusion envelope is incomplete")
    max_radius = float(data.get("regional_scale", {}).get("approximate_metropolitan_radius_km", 0))
    if max_radius <= 0:
        raise MetropolitanPeripheryDataError("Metropolitan radius must be positive")
    for item in records:
        try:
            x, y = float(item["centroid_km"]["x"]), float(item["centroid_km"]["y"])
        except (KeyError, TypeError, ValueError) as exc:
            raise MetropolitanPeripheryDataError(f"Invalid coordinates for {item['id']}") from exc
        if bounds["min_x"] <= x <= bounds["max_x"] and bounds["min_y"] <= y <= bounds["max_y"]:
            raise MetropolitanPeripheryDataError(f"Settlement {item['id']} falls inside the main-city envelope")
        if math.hypot(x, y) > max_radius:
            raise MetropolitanPeripheryDataError(f"Settlement {item['id']} exceeds the metropolitan radius")
    population = data.get("population_allocation", {})
    if sum(v for k, v in population.items() if k != "total_metropolitan_target") != population.get("total_metropolitan_target"):
        raise MetropolitanPeripheryDataError("Population allocation does not balance")
    area = data.get("land_area_budget", {})
    excluded = {"outer_periphery_area_km2", "outer_periphery_budget_total_km2", "existing_main_city_area_km2", "total_metropolitan_region_accounted_km2"}
    area_sum = sum(v for k, v in area.items() if k.endswith("_km2") and k not in excluded)
    if area_sum != area.get("outer_periphery_budget_total_km2") or area.get("existing_main_city_area_km2", 0) + area_sum != area.get("total_metropolitan_region_accounted_km2"):
        raise MetropolitanPeripheryDataError("Metropolitan land budget does not balance")
    return data


def load_paradise_metropolitan_periphery_network(repository_root: str | Path) -> dict[str, Any]:
    """Load and validate the connected schematic regional road/transit graph.

    The returned graph is a planning network, not a surveyed or operational
    navigation graph. All route stop pairs must have a corresponding undirected
    regional access edge.
    """
    root = Path(repository_root).expanduser().resolve()
    path = root / "data/world/cities/paradise_periphery_network.json"
    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise MetropolitanPeripheryDataError(f"Unable to read periphery network: {path}") from exc
    if not isinstance(data, dict):
        raise MetropolitanPeripheryDataError("Periphery network must be a JSON object")
    nodes = data.get("node_registry")
    edges = data.get("road_edges")
    routes = data.get("transit_routes")
    if not isinstance(nodes, list) or not isinstance(edges, list) or not isinstance(routes, list):
        raise MetropolitanPeripheryDataError("Periphery network is missing nodes, edges or routes")
    node_ids = [node.get("id") for node in nodes]
    if any(not isinstance(node_id, str) or not node_id for node_id in node_ids) or len(node_ids) != len(set(node_ids)):
        raise MetropolitanPeripheryDataError("Periphery network node IDs must be unique strings")
    known = set(node_ids)
    adjacency = {node_id: set() for node_id in known}
    edge_pairs = set()
    edge_ids = set()
    for edge in edges:
        edge_id = edge.get("id")
        start, end = edge.get("from"), edge.get("to")
        if not isinstance(edge_id, str) or edge_id in edge_ids:
            raise MetropolitanPeripheryDataError("Periphery road-edge IDs must be unique strings")
        edge_ids.add(edge_id)
        if start not in known or end not in known or start == end:
            raise MetropolitanPeripheryDataError(f"Road edge {edge_id} has invalid endpoints")
        if float(edge.get("estimated_road_length_km", 0)) <= 0:
            raise MetropolitanPeripheryDataError(f"Road edge {edge_id} has a non-positive length")
        pair = frozenset((start, end))
        if pair in edge_pairs:
            raise MetropolitanPeripheryDataError(f"Duplicate road connection in {edge_id}")
        edge_pairs.add(pair)
        adjacency[start].add(end)
        adjacency[end].add(start)
    if known:
        visited = {next(iter(known))}
        pending = list(visited)
        while pending:
            current = pending.pop()
            for neighbour in adjacency[current] - visited:
                visited.add(neighbour)
                pending.append(neighbour)
        if visited != known:
            raise MetropolitanPeripheryDataError("Periphery road graph is disconnected")
    route_ids = set()
    for route in routes:
        route_id = route.get("id")
        stops = route.get("stop_ids")
        if not isinstance(route_id, str) or route_id in route_ids:
            raise MetropolitanPeripheryDataError("Transit route IDs must be unique strings")
        route_ids.add(route_id)
        if not isinstance(stops, list) or len(stops) < 2 or any(stop not in known for stop in stops):
            raise MetropolitanPeripheryDataError(f"Transit route {route_id} has invalid stops")
        for start, end in zip(stops, stops[1:]):
            if frozenset((start, end)) not in edge_pairs:
                raise MetropolitanPeripheryDataError(f"Transit route {route_id} uses a missing road connection")
    summary = data.get("network_summary", {})
    if len(nodes) != summary.get("total_nodes") or len(edges) != summary.get("road_edges") or len(routes) != summary.get("transit_routes"):
        raise MetropolitanPeripheryDataError("Periphery network summary does not match its registries")
    return data
