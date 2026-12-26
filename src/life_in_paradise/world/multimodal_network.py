"""Build an integrated walk, rail, tram, BRT, and vapur graph."""
from __future__ import annotations
import math
import json
from pathlib import Path
from typing import Any
from .street_network import load_paradise_street_network
from .local_streets import LocalStreetDataError


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise LocalStreetDataError(f"Unable to read transit data: {path}") from exc
    if not isinstance(value, dict):
        raise LocalStreetDataError(f"Expected a JSON object in {path}")
    return value


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def _append_node(nodes: dict[str, dict[str, Any]], node: dict[str, Any]) -> None:
    node_id = node.get("id")
    if not isinstance(node_id, str):
        raise LocalStreetDataError("A multimodal node has no string id")
    if node_id in nodes:
        raise LocalStreetDataError(f"Duplicate multimodal node id: {node_id}")
    nodes[node_id] = node


def load_paradise_multimodal_network(repository_root: str | Path) -> dict[str, Any]:
    """Load a connected multimodal graph with land access and service edges."""
    root = Path(repository_root).expanduser().resolve()
    graph = load_paradise_street_network(root)
    transit = _read_json(root / "data/world/cities/paradise_transit_network.json")
    transport = _read_json(root / "data/world/cities/paradise_transport_masterplan.json")
    nodes = {node["id"]: dict(node) for node in graph["nodes"]}
    edges = {edge["id"]: dict(edge) for edge in graph["road_segments"]}
    local_nodes = [node for node in graph["nodes"] if node.get("district_ids")]
    core_nodes = [node for node in graph["nodes"] if node.get("coordinate_transform")]
    hubs = {node["id"]: node for node in graph["nodes"] if node.get("node_type") == "municipal_district_hub"}
    local_by_district: dict[str, list[dict[str, Any]]] = {}
    for node in local_nodes:
        for district_id in node.get("district_ids", []):
            local_by_district.setdefault(district_id, []).append(node)

    def nearest_access_node(district_id: str | None, point: dict[str, Any], preferred_hub_id: str | None = None):
        candidates = local_by_district.get(district_id or "", [])
        if not candidates:
            candidates = list(core_nodes)
            hub = hubs.get(preferred_hub_id or "")
            if hub:
                candidates.append(hub)
        if not candidates:
            raise LocalStreetDataError(f"No land access node for district {district_id!r}")
        return min(candidates, key=lambda candidate: _distance(candidate, point))

    station_access = []
    station_nodes: dict[str, dict[str, Any]] = {}
    for station in transit.get("station_registry", []):
        node = {
            "id": station["id"], "node_type": "transit_station",
            "name": station["name"], "name_en": station["name_en"],
            "x": station["x"], "y": station["y"], "district_id": station["district_id"],
            "line_id": station["line_id"], "service": station["service"],
            "access_design": station.get("access_design", {}),
        }
        _append_node(nodes, node)
        station_nodes[node["id"]] = node
        target = nearest_access_node(station["district_id"], station, station.get("nearest_hub_id"))
        connector = {
            "id": f"paradise_station_access_{station['id']}",
            "from": node["id"], "to": target["id"], "length_km": round(_distance(node, target), 4),
            "allowed_modes": ["walk"], "one_way": False, "link_type": "transit_station_access",
            "source_graph": "station_access_connector", "district_id": station["district_id"],
            "access_design": station.get("access_design", {}),
        }
        edges[connector["id"]] = connector
        station_access.append(connector)

    route_edges = []
    for route in transit.get("high_capacity_routes", []):
        stations = [station_nodes[station_id] for station_id in route["station_ids"]]
        if len(stations) < 2:
            continue
        weights = [_distance(stations[i], stations[i + 1]) for i in range(len(stations) - 1)]
        total_weight = sum(weights)
        target_length = float(route.get("computed_length_km", total_weight))
        for index, (start, end) in enumerate(zip(stations, stations[1:])):
            length = target_length * (weights[index] / total_weight) if total_weight else target_length / len(weights)
            edge = {
                "id": f"paradise_transit_link_{route['id']}_{index + 1:03d}",
                "from": start["id"], "to": end["id"], "length_km": round(length, 4),
                "allowed_modes": [route["service"]], "one_way": False,
                "link_type": "transit_service", "source_graph": "high_capacity_transit",
                "line_id": route["id"], "service": route["service"],
            }
            edges[edge["id"]] = edge
            route_edges.append(edge)

    station_list = list(station_nodes.values())
    transfer_edges = []
    max_transfer_walk_km = 0.25
    for i, first in enumerate(station_list):
        for second in station_list[i + 1:]:
            if first["line_id"] == second["line_id"]:
                continue
            length = _distance(first, second)
            if length > max_transfer_walk_km:
                continue
            first_id, second_id = sorted((first["id"], second["id"]))
            edge = {
                "id": f"paradise_station_transfer_{first_id}_{second_id}",
                "from": first_id, "to": second_id, "length_km": round(length, 4),
                "allowed_modes": ["walk"], "one_way": False,
                "link_type": "station_transfer", "source_graph": "station_transfer",
            }
            edges[edge["id"]] = edge
            transfer_edges.append(edge)

    piers = transport.get("systems", {}).get("vapur", {}).get("piers", [])
    pier_nodes: dict[str, dict[str, Any]] = {}
    pier_access = []
    for pier in piers:
        point = pier.get("coordinates_km")
        if not isinstance(point, dict):
            raise LocalStreetDataError(f"Pier {pier.get('id')} has no coordinates")
        node = {
            "id": pier["id"], "node_type": "ferry_pier", "name": pier["name"], "name_en": pier["en"],
            "x": point["x"], "y": point["y"], "district_id": pier.get("district_id"),
            "shore": pier.get("shore"), "sector": pier.get("sector"),
        }
        _append_node(nodes, node)
        pier_nodes[node["id"]] = node
        if pier.get("district_id"):
            target = nearest_access_node(pier["district_id"], point)
            connector = {
                "id": f"paradise_pier_access_{pier['id']}", "from": node["id"], "to": target["id"],
                "length_km": round(_distance(node, target), 4), "allowed_modes": ["walk"],
                "one_way": False, "link_type": "ferry_pier_access",
                "source_graph": "pier_access_connector", "district_id": pier["district_id"],
            }
            edges[connector["id"]] = connector
            pier_access.append(connector)

    vapur_edges = []
    for route in transit.get("vapur_routes", []):
        route_piers = [pier_nodes[pier_id] for pier_id in route["pier_sequence"]]
        weights = [_distance(route_piers[i], route_piers[i + 1]) for i in range(len(route_piers) - 1)]
        total_weight = sum(weights)
        target_length = float(route.get("route_length_km", total_weight))
        for index, (start, end) in enumerate(zip(route_piers, route_piers[1:])):
            length = target_length * (weights[index] / total_weight) if total_weight else target_length / len(weights)
            edge = {
                "id": f"paradise_vapur_link_{route['id']}_{index + 1:02d}",
                "from": start["id"], "to": end["id"], "length_km": round(length, 4),
                "allowed_modes": ["vapur"], "one_way": False, "link_type": "vapur_service",
                "source_graph": "vapur_network", "line_id": route["id"], "service": "vapur",
            }
            edges[edge["id"]] = edge
            vapur_edges.append(edge)

    for edge in edges.values():
        if edge.get("from") not in nodes or edge.get("to") not in nodes:
            raise LocalStreetDataError(f"Multimodal edge {edge['id']} references an unknown node")

    graph["nodes"] = list(nodes.values())
    graph["edges"] = list(edges.values())
    graph["station_access_connectors"] = station_access
    graph["station_transfer_edges"] = transfer_edges
    graph["pier_access_connectors"] = pier_access
    graph["transit_route_edges"] = route_edges
    graph["vapur_route_edges"] = vapur_edges
    graph["multimodal_summary"] = {
        "station_nodes": len(station_nodes), "station_access_connectors": len(station_access),
        "station_transfer_edges": len(transfer_edges), "high_capacity_service_edges": len(route_edges),
        "pier_nodes": len(pier_nodes), "mainland_pier_access_connectors": len(pier_access),
        "vapur_service_edges": len(vapur_edges), "island_piers_without_land_access": len(pier_nodes) - len(pier_access),
        "maximum_station_transfer_walk_km": max_transfer_walk_km,
    }
    graph["status"] = "schematic_multimodal_connected_network"
    return graph
