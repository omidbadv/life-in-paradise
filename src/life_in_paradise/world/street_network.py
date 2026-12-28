"""Assemble and route across Paradise's unified metropolitan street graph."""
from __future__ import annotations

import heapq
import json
from pathlib import Path
from typing import Any

from .local_streets import LocalStreetDataError, load_paradise_local_street_network
from .paradise_5300_transit_geometry import load_paradise_5300_transit_geometry


class RouteNotFoundError(ValueError):
    """Raised when no path exists for the requested travel mode."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise LocalStreetDataError(f"Unable to read street-network data: {path}") from exc
    if not isinstance(value, dict):
        raise LocalStreetDataError(f"Expected a JSON object in {path}")
    return value


def _add_unique(target: dict[str, dict[str, Any]], record: dict[str, Any], collection: str) -> None:
    record_id = record.get("id")
    if not isinstance(record_id, str):
        raise LocalStreetDataError(f"{collection} record needs a string id")
    existing = target.get(record_id)
    if existing is not None and existing != record:
        raise LocalStreetDataError(f"Conflicting {collection} id {record_id!r}")
    target[record_id] = record


def load_paradise_street_network(repository_root: str | Path) -> dict[str, Any]:
    """Merge local streets, the citywide backbone, and the detailed central core.

    All coordinates are returned in the metropolitan kilometre grid. District
    access links and the two central-core links are explicit graph edges.
    """
    root = Path(repository_root).expanduser().resolve()
    master = _read_json(root / "data/world/cities/paradise_metropolis_masterplan.json")
    city = _read_json(root / "data/world/cities/paradise_metropolitan_street_graph.json")
    core = _read_json(root / "data/world/cities/paradise_street_graph.json")
    local = load_paradise_local_street_network(root)
    expansion = load_paradise_5300_transit_geometry(root)

    transform = master["central_core"]["frame_transform"]["transform"]
    scale = float(transform["scale"])
    translate_x = float(transform["translate_x_km"])
    translate_y = float(transform["translate_y_km"])

    nodes: dict[str, dict[str, Any]] = {}
    roads: dict[str, dict[str, Any]] = {}

    for node in city.get("junctions", []):
        _add_unique(nodes, dict(node), "junction")
    for node in local["junctions"]:
        _add_unique(nodes, dict(node), "junction")
    for node in expansion["district_hubs"]:
        _add_unique(nodes, dict(node), "junction")

    for node in core.get("junctions", []):
        mapped = dict(node)
        mapped["local_coordinates_km"] = {"x": node["x"], "y": node["y"]}
        mapped["x"] = node["x"] * scale + translate_x
        mapped["y"] = node["y"] * scale + translate_y
        mapped["side"] = "western_bank"
        mapped["coordinate_transform"] = "central_core_to_metropolitan"
        _add_unique(nodes, mapped, "junction")

    for source, records in (
        ("metropolitan_backbone", city.get("road_segments", [])),
        ("local_streets", local["road_segments"]),
        ("central_core", core.get("road_segments", [])),
    ):
        for record in records:
            edge = dict(record)
            edge["source_graph"] = source
            if "allowed_modes" not in edge:
                edge["allowed_modes"] = ["road", "bus", "taxi", "emergency", "cycle", "walk"]
            edge.setdefault("one_way", False)
            edge.setdefault("surface", "asphalt")
            edge.setdefault("link_type", "street_segment")
            _add_unique(roads, edge, "road segment")

    for record in expansion["district_access_connectors"]:
        edge = dict(record)
        edge["source_graph"] = "paradise_5300_expansion_district_access"
        edge["link_type"] = "expansion_district_access"
        _add_unique(roads, edge, "road segment")

    connector_count = 0
    for connector in local["district_access_connectors"]:
        edge = {
            "id": f"{connector['id']}_edge",
            "from": connector["citywide_hub_id"],
            "to": connector["local_junction_id"],
            "length_km": connector["length_km"],
            "allowed_modes": connector.get("modes", ["road", "bus", "taxi", "walk"]),
            "one_way": False,
            "road_class": "district_access",
            "link_type": "district_local_access",
            "source_graph": "district_access_connector",
            "district_id": connector["district_id"],
            "geometry_status": "schematic_access_connector",
        }
        _add_unique(roads, edge, "road segment")
        connector_count += 1

    core_connector_count = 0
    for connector in city.get("core_access_connectors", []):
        edge = {
            "id": f"{connector['id']}_edge",
            "from": connector["citywide_hub_id"],
            "to": connector["core_junction_id"],
            "length_km": connector["distance_km"],
            "allowed_modes": connector["modes"],
            "one_way": False,
            "road_class": "central_core_access",
            "link_type": "central_core_access",
            "source_graph": "central_core_connector",
            "geometry_status": "schematic_access_connector",
        }
        _add_unique(roads, edge, "road segment")
        core_connector_count += 1

    for edge in roads.values():
        if edge.get("from") not in nodes or edge.get("to") not in nodes:
            raise LocalStreetDataError(f"Road {edge['id']} references an unknown junction")
        if edge.get("length_km", 0) < 0:
            raise LocalStreetDataError(f"Road {edge['id']} has a negative length")

    return {
        "schema_version": 1,
        "city_id": "city_paradise",
        "status": "schematic_connected_metropolitan_graph",
        "coordinate_system": city["coordinate_system"],
        "nodes": list(nodes.values()),
        "road_segments": list(roads.values()),
        "district_access_connectors": connector_count + len(expansion["district_access_connectors"]),
        "expansion_district_hub_count": len(expansion["district_hubs"]),
        "expansion_district_access_road_count": len(expansion["district_access_connectors"]),
        "central_core_connectors": core_connector_count,
        "sources": {
            "metropolitan_backbone": len(city["road_segments"]),
            "local_streets": len(local["road_segments"]),
            "central_core": len(core["road_segments"]),
            "paradise_5300_expansion_access": len(expansion["district_access_connectors"]),
        },
        "design_note": (
            "A single connected planning graph assembled from the two-bank arterial "
            "backbone, local district grids, and detailed central core. Geometry is "
            "schematic and should be refined before representing surveyed street alignments."
        ),
    }


def find_shortest_path(
    network: dict[str, Any],
    start_node_id: str,
    end_node_id: str,
    *,
    mode: str | list[str] = "walk",
) -> dict[str, Any]:
    """Find the shortest permitted path using Dijkstra's algorithm.

    The walk mode also accepts edges explicitly tagged pedestrian. The returned
    distance is a planning estimate in kilometres.
    """
    nodes = {node["id"] for node in network.get("nodes", [])}
    if start_node_id not in nodes:
        raise KeyError(f"Unknown start node: {start_node_id}")
    if end_node_id not in nodes:
        raise KeyError(f"Unknown destination node: {end_node_id}")
    selected_modes = {mode} if isinstance(mode, str) else set(mode)
    if not selected_modes or any(not item for item in selected_modes):
        raise ValueError("Travel mode must be a non-empty string or non-empty list")
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]] = {node_id: [] for node_id in nodes}
    for edge in network.get("edges", network.get("road_segments", [])):
        allowed = set(edge.get("allowed_modes", []))
        permitted = bool(selected_modes & allowed) or ("walk" in selected_modes and "pedestrian" in allowed)
        if not permitted:
            continue
        start, end = edge["from"], edge["to"]
        adjacency[start].append((end, edge))
        if not edge.get("one_way", False):
            adjacency[end].append((start, edge))

    distances = {node_id: float("inf") for node_id in nodes}
    previous: dict[str, tuple[str, str]] = {}
    distances[start_node_id] = 0.0
    queue = [(0.0, start_node_id)]
    while queue:
        distance, current = heapq.heappop(queue)
        if distance != distances[current]:
            continue
        if current == end_node_id:
            break
        for neighbour, edge in adjacency[current]:
            candidate = distance + float(edge["length_km"])
            if candidate < distances[neighbour]:
                distances[neighbour] = candidate
                previous[neighbour] = (current, edge["id"])
                heapq.heappush(queue, (candidate, neighbour))

    if distances[end_node_id] == float("inf"):
        raise RouteNotFoundError(
            f"No route from {start_node_id!r} to {end_node_id!r} for mode {mode!r}"
        )

    node_path = [end_node_id]
    edge_path = []
    current = end_node_id
    while current != start_node_id:
        prior_node, edge_id = previous[current]
        node_path.append(prior_node)
        edge_path.append(edge_id)
        current = prior_node
    node_path.reverse()
    edge_path.reverse()
    return {
        "mode": mode,
        "node_ids": node_path,
        "edge_ids": edge_path,
        "distance_km": round(distances[end_node_id], 4),
    }
