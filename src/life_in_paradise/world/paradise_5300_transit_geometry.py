"""Generate routable schematic geometry for Paradise's 5,300 km² expansion transit.

The new district hubs extend the existing 48-district arterial graph without
rewriting legacy nodes. Each new transit station is snapped to a real edge in
that combined graph, and each service line receives an ordered stop-to-stop
sequence. Alignments are game-planning geometry, not surveyed construction data.
"""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path
from typing import Any

from .paradise_5300_city_services import load_paradise_5300_city_services_expansion


class Paradise5300TransitGeometryError(ValueError):
    """Raised when expansion transit cannot be connected to the city graph."""


def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Paradise5300TransitGeometryError(f"Unable to read {path}") from exc
    if not isinstance(value, dict):
        raise Paradise5300TransitGeometryError(f"Expected an object in {path}")
    return value


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def _build_district_extension(city: dict[str, Any], services: dict[str, Any]):
    old_hubs = list(city["district_hubs"])
    districts = services["districts"]
    nodes = {row["id"]: dict(row) for row in city["junctions"]}
    edges = {row["id"]: dict(row) for row in city["road_segments"]}
    added_hubs: list[dict[str, Any]] = []
    added_roads: list[dict[str, Any]] = []

    for index, district in enumerate(districts):
        side_index = index % 8
        y = -18.9 + side_index * 5.4
        radius = 31.5 + (side_index % 3) * 0.35
        x_abs = math.sqrt(max(0.0, radius * radius - y * y))
        x = -x_abs if district["bank"] == "western_bank" else x_abs
        hub_id = f"paradise_hub_{49 + index:02d}"
        hub = {
            "id": hub_id,
            "name": f'مرکز جابه‌جایی {district["name"]}',
            "name_en": f'{district["en"]} Mobility Hub',
            "node_type": "municipal_district_hub",
            "district_id": district["id"],
            "side": district["bank"],
            "x": round(x, 6),
            "y": round(y, 6),
            "transfer_modes": ["road", "bus", "taxi", "metrobus", "lrt", "monorail", "cycle", "walk"],
            "accessibility": ["step_free_access", "audible_wayfinding", "tactile_wayfinding", "screen_reader_information"],
            "geometry_status": "generated_expansion_district_hub_on_schematic_arterial_graph",
        }
        added_hubs.append(hub)
        nodes[hub_id] = hub
        candidates = [row for row in old_hubs if row.get("side") == district["bank"]]
        if not candidates:
            raise Paradise5300TransitGeometryError(f"No preserved {district['bank']} hub for {district['id']}")
        nearest = min(candidates, key=lambda row: (_distance(hub, row), row["id"]))
        length = max(0.1, _distance(hub, nearest) * 1.12)
        road = {
            "id": f"paradise_5300_district_access_{49 + index:02d}",
            "from": nearest["id"],
            "to": hub_id,
            "name": f'محور دسترسی {district["name"]}',
            "name_en": f'{district["en"]} District Access Arterial',
            "length_km": round(length, 4),
            "road_class": "expansion_primary_arterial",
            "lanes": 6,
            "speed_limit_kmh": 70,
            "surface": "asphalt",
            "allowed_modes": ["road", "bus", "brt", "taxi", "emergency", "cycle", "walk"],
            "one_way": False,
            "sidewalk_both_sides": True,
            "accessible_crossing": True,
            "geometry": [[float(nearest["x"]), float(nearest["y"])], [hub["x"], hub["y"]]],
            "geometry_status": "generated_schematic_connector_to_preserved_citywide_hub",
        }
        added_roads.append(road)
        edges[road["id"]] = road

    return added_hubs, added_roads, nodes, edges


def _shortest_path(nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], start: str, end: str):
    adjacency: dict[str, list[tuple[str, str, float]]] = {node_id: [] for node_id in nodes}
    for edge in edges.values():
        if "bus" not in edge.get("allowed_modes", []):
            continue
        a, b = edge["from"], edge["to"]
        weight = float(edge["length_km"])
        adjacency[a].append((b, edge["id"], weight))
        if not edge.get("one_way", False):
            adjacency[b].append((a, edge["id"], weight))
    distances = {node_id: math.inf for node_id in nodes}
    previous: dict[str, tuple[str, str]] = {}
    distances[start] = 0.0
    queue = [(0.0, start)]
    while queue:
        distance, current = heapq.heappop(queue)
        if distance != distances[current]:
            continue
        if current == end:
            break
        for neighbour, edge_id, weight in adjacency[current]:
            candidate = distance + weight
            if candidate < distances[neighbour]:
                distances[neighbour] = candidate
                previous[neighbour] = (current, edge_id)
                heapq.heappush(queue, (candidate, neighbour))
    if not math.isfinite(distances[end]):
        return None
    node_path, edge_path = [end], []
    current = end
    while current != start:
        prior, edge_id = previous[current]
        node_path.append(prior)
        edge_path.append(edge_id)
        current = prior
    node_path.reverse()
    edge_path.reverse()
    return round(distances[end], 6), node_path, edge_path


def _edge_polyline(edge: dict[str, Any], nodes: dict[str, dict[str, Any]], first: str, second: str):
    raw = edge.get("geometry")
    if raw and len(raw) >= 2:
        points = [[float(p[0]), float(p[1])] for p in raw]
        if edge["from"] != first:
            points.reverse()
        return points
    return [
        [float(nodes[first]["x"]), float(nodes[first]["y"])],
        [float(nodes[second]["x"]), float(nodes[second]["y"])],
    ]


def _station_position(path_rows: list[dict[str, Any]], fraction: float):
    total = sum(row["length_km"] for row in path_rows)
    target = total * fraction
    traversed = 0.0
    for row in path_rows:
        length = row["length_km"]
        if target <= traversed + length + 1e-9:
            local = 0.0 if length <= 1e-12 else (target - traversed) / length
            polyline = row["polyline"]
            geometric_lengths = [
                math.hypot(polyline[i + 1][0] - polyline[i][0], polyline[i + 1][1] - polyline[i][1])
                for i in range(len(polyline) - 1)
            ]
            geometric_total = sum(geometric_lengths)
            wanted = geometric_total * min(1.0, max(0.0, local))
            walked = 0.0
            for i, segment_length in enumerate(geometric_lengths):
                if wanted <= walked + segment_length + 1e-9:
                    part = 0.0 if segment_length <= 1e-12 else (wanted - walked) / segment_length
                    a, b = polyline[i], polyline[i + 1]
                    point = [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part]
                    return point, row["edge_id"], local
                walked += segment_length
            return polyline[-1], row["edge_id"], 1.0
        traversed += length
    last = path_rows[-1]
    return last["polyline"][-1], last["edge_id"], 1.0


def _schedule(line_id: str, length: float, family: dict[str, Any], reserve_ratio: float):
    one_way = length / float(family["average_speed_kmh"]) * 60.0 + (int(family["stops_per_line"]) - 1) * float(family["dwell_min"])
    cycle = one_way * 2.0 + float(family["terminal_recovery_min"]) * 2.0
    in_service = math.ceil(cycle / int(family["peak_headway_min"]))
    reserve = max(1, math.ceil(in_service * reserve_ratio))
    return {
        "line_id": line_id,
        "one_way_running_time_min": round(one_way, 1),
        "cycle_time_min": round(cycle, 1),
        "peak_headway_min": int(family["peak_headway_min"]),
        "offpeak_headway_min": int(family["offpeak_headway_min"]),
        "peak_vehicles_in_service": in_service,
        "reserve_vehicles": reserve,
        "peak_fleet_total": in_service + reserve,
        "headway_min": {"peak": int(family["peak_headway_min"]), "offpeak": int(family["offpeak_headway_min"])},
        "average_operating_speed_kmh": float(family["average_speed_kmh"]),
        "dwell_per_intermediate_stop_min": float(family["dwell_min"]),
    }


def load_paradise_5300_transit_geometry(repository_root: str | Path) -> dict[str, Any]:
    """Build 16 district access hubs and connect 24 expansion lines to street edges."""
    root = Path(repository_root).expanduser().resolve()
    city = _read(root / "data/world/cities/paradise_metropolitan_street_graph.json")
    services = load_paradise_5300_city_services_expansion(root)
    hubs, roads, nodes, edges = _build_district_extension(city, services)
    district_by_id = {row["id"]: row for row in services["districts"]}
    family_by_mode = {row["mode"]: row for row in services["config"]["transport"]["line_families"]}
    reserve_ratio = float(services["config"]["transport"]["fleet_policy"]["reserve_ratio"])
    new_lines: list[dict[str, Any]] = []
    station_registry: list[dict[str, Any]] = []
    road_cache: dict[tuple[str, str], Any] = {}

    for line in services["transport"]["high_capacity_lines"]:
        if line["mode"] not in {"metrobus", "lrt", "monorail"}:
            continue
        family = family_by_mode[line["mode"]]
        districts = [district_id for district_id in line["district_path"] if district_id in district_by_id]
        candidates = []
        for first_index in range(len(districts)):
            for second_index in range(first_index + 1, len(districts)):
                first_district, second_district = districts[first_index], districts[second_index]
                first_hub = f'paradise_hub_{int(first_district.rsplit("_", 1)[-1]):02d}'
                second_hub = f'paradise_hub_{int(second_district.rsplit("_", 1)[-1]):02d}'
                key = (first_hub, second_hub)
                if key not in road_cache:
                    road_cache[key] = _shortest_path(nodes, edges, first_hub, second_hub)
                result = road_cache[key]
                if result is None:
                    continue
                distance, node_path, edge_path = result
                low, high = map(float, family["route_length_km"])
                if low - 1e-6 <= distance <= high + 1e-6:
                    candidates.append((abs(distance - float(line["route_length_km"])), distance, first_district, second_district, node_path, edge_path))
        if not candidates:
            raise Paradise5300TransitGeometryError(
                f'No connected {line["mode"]} corridor within the approved length band for {line["id"]}'
            )
        _, route_length, first_district, second_district, node_path, edge_path = min(candidates, key=lambda row: (row[0], row[1], row[2], row[3]))

        path_rows = []
        for first, second, edge_id in zip(node_path[:-1], node_path[1:], edge_path, strict=True):
            edge = edges[edge_id]
            path_rows.append({
                "edge_id": edge_id,
                "from_node": first,
                "to_node": second,
                "length_km": float(edge["length_km"]),
                "polyline": _edge_polyline(edge, nodes, first, second),
            })
        line_stations = []
        station_count = len(line["station_ids"])
        for sequence, station_id in enumerate(line["station_ids"], start=1):
            fraction = (sequence - 1) / max(1, station_count - 1)
            point, source_edge_id, segment_fraction = _station_position(path_rows, fraction)
            # _station_position measures fractions in travel direction, while
            # _attach_stop_to_segment interprets them in the road edge's native
            # from->to direction. Reverse the fraction when this corridor uses
            # the edge backwards; otherwise walking access can create shortcuts.
            source_path_row = next(row for row in path_rows if row["edge_id"] == source_edge_id)
            source_edge = edges[source_edge_id]
            if source_edge["from"] != source_path_row["from_node"]:
                segment_fraction = 1.0 - segment_fraction
            nearest_district = min(
                hubs,
                key=lambda hub: (
                    (float(hub["x"]) - point[0]) ** 2 + (float(hub["y"]) - point[1]) ** 2,
                    hub["id"],
                ),
            )
            source_station = next(row for row in services["transport"]["high_capacity_station_registry"] if row["id"] == station_id)
            station = {
                **source_station,
                "x": round(point[0], 6),
                "y": round(point[1], 6),
                "district_id": nearest_district["district_id"],
                "service": line["mode"],
                "source_segment_id": source_edge_id,
                "segment_fraction": round(segment_fraction, 8),
                "route_distance_from_origin_km": round(route_length * fraction, 6),
                "access_design": {
                    "step_free_access": True,
                    "level_boarding_or_lift_access": True,
                    "audible_wayfinding": True,
                    "tactile_wayfinding": True,
                    "screen_reader_information": True,
                },
                "geometry_status": "schematic_station_snapped_to_connected_city_arterial",
            }
            station_registry.append(station)
            line_stations.append(station_id)

        infrastructure = {
            "metrobus": "dedicated_bi_articulated_busway_on_primary_arterial_alignment",
            "lrt": "segregated_low_floor_light_rail_reservation",
            "monorail": "elevated_automated_straddle_beam_guideway",
        }.get(line["mode"], "expansion_high_capacity_transit_alignment")
        new_lines.append({
            **line,
            "service": line["mode"],
            "station_ids": line_stations,
            "route_length_km": round(route_length, 4),
            "planned_target_route_length_km": line["route_length_km"],
            "node_path": node_path,
            "edge_path": edge_path,
            "from_district_id": first_district,
            "to_district_id": second_district,
            "infrastructure": infrastructure,
            "schedule": _schedule(line["id"], route_length, family, reserve_ratio),
            "geometry_status": "connected_schematic_corridor_on_integrated_city_street_graph",
        })

    expected_station_count = sum(row["station_count"] for row in services["transport"]["high_capacity_lines"] if row["mode"] in {"metrobus", "lrt", "monorail"})
    if len(hubs) != 16 or len(new_lines) != 24 or len(station_registry) != expected_station_count:
        raise Paradise5300TransitGeometryError("Expansion hub, line or station inventory is incomplete")
    if len({row["id"] for row in hubs + station_registry}) != len(hubs) + len(station_registry):
        raise Paradise5300TransitGeometryError("Expansion hub and station IDs are not globally unique")

    return {
        "district_hubs": hubs,
        "district_access_connectors": roads,
        "high_capacity_routes": new_lines,
        "station_registry": station_registry,
        "summary": {
            "new_district_hub_count": len(hubs),
            "new_district_access_road_count": len(roads),
            "new_high_capacity_line_count": len(new_lines),
            "new_high_capacity_station_count": len(station_registry),
            "mode_line_counts": {
                mode: sum(row["mode"] == mode for row in new_lines)
                for mode in ("metrobus", "lrt", "monorail")
            },
            "all_lines_have_connected_street_corridors": True,
            "all_stations_snap_to_existing_or_expansion_road_edges": True,
        },
    }
