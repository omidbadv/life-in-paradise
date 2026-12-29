"""Street-by-street public transport routing and operating plans for Paradise."""
from __future__ import annotations

import heapq
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from .comprehensive_transport import load_paradise_comprehensive_transport
from .local_streets import load_paradise_local_street_network
from .periphery import load_paradise_metropolitan_periphery_network
from .street_network import load_paradise_street_network


class DetailedTransportDataError(ValueError):
    """Raised when the detailed routing or operating layer is inconsistent."""


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise DetailedTransportDataError(f"Unable to read transport data: {path}") from exc
    if not isinstance(value, dict):
        raise DetailedTransportDataError(f"Expected a JSON object in {path}")
    return value


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def _project(point: dict[str, Any], start: dict[str, Any], end: dict[str, Any]) -> tuple[float, float, float]:
    ax, ay = float(start["x"]), float(start["y"])
    bx, by = float(end["x"]), float(end["y"])
    px, py = float(point["x"]), float(point["y"])
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    fraction = 0.0 if denom <= 1e-15 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    x, y = ax + fraction * dx, ay + fraction * dy
    return fraction, x, y


def _effective_bus_speed(edge: dict[str, Any]) -> float:
    posted = float(edge.get("speed_limit_kmh", 35) or 35)
    return max(8.0, min(35.0, posted * 0.68))


def _build_bus_graph(
    graph: dict[str, Any],
    stop_records: list[dict[str, Any]],
    street_names: dict[str, dict[str, str]],
) -> tuple[dict[str, dict[str, Any]], dict[str, list[tuple[str, dict[str, Any]]]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Build a speed-weighted city street graph and snap each stop to a real edge."""
    nodes = {row["id"]: dict(row) for row in graph["nodes"]}
    edge_by_id = {row["id"]: dict(row) for row in graph["road_segments"]}
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)

    def add_arc(start: str, end: str, edge: dict[str, Any]) -> None:
        if start not in nodes or end not in nodes:
            return
        adjacency[start].append((end, edge))

    for edge in edge_by_id.values():
        if "bus" not in edge.get("allowed_modes", ["road", "bus"]):
            continue
        start, end = edge["from"], edge["to"]
        speed = _effective_bus_speed(edge)
        length = float(edge.get("length_km", 0))
        timed = {**edge, "_routing_minutes": length * 60.0 / speed, "_routing_speed_kmh": speed}
        add_arc(start, end, timed)
        if not edge.get("one_way", False):
            add_arc(end, start, timed)

    edges_by_street: dict[str, list[dict[str, Any]]] = defaultdict(list)
    edges_by_district: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in edge_by_id.values():
        street_id = edge.get("street_id")
        if street_id:
            edges_by_street[street_id].append(edge)
        for district_id in edge.get("district_ids", []):
            edges_by_district[district_id].append(edge)

    snapped: dict[str, dict[str, Any]] = {}
    for stop in stop_records:
        stop_id = stop["id"]
        point = stop["location"]
        district_id = stop.get("municipal_district_id")
        direct_id = stop.get("access", {}).get("road_segment_id")
        street_id = stop.get("address", {}).get("street_id")
        candidates: list[dict[str, Any]] = []
        if direct_id in edge_by_id:
            candidates = [edge_by_id[direct_id]]
        if not candidates and street_id:
            candidates = edges_by_street.get(street_id, [])
        if not candidates and district_id:
            candidates = edges_by_district.get(district_id, [])
        if not candidates:
            raise DetailedTransportDataError(f"No existing street frontage can be found for bus stop {stop_id}")

        best: tuple[float, dict[str, Any], float, float, float] | None = None
        for edge in candidates:
            start = nodes[edge["from"]]
            end = nodes[edge["to"]]
            if "x" not in start or "y" not in start or "x" not in end or "y" not in end:
                continue
            fraction, x, y = _project(point, start, end)
            offset = math.hypot(float(point["x"]) - x, float(point["y"]) - y)
            item = (offset, edge, fraction, x, y)
            if best is None or item[0] < best[0]:
                best = item
        if best is None:
            raise DetailedTransportDataError(f"No georeferenced frontage is available for bus stop {stop_id}")

        offset, edge, fraction, x, y = best
        anchor_id = f"bus_stop_anchor_{stop_id}"
        nodes[anchor_id] = {
            "id": anchor_id,
            "node_type": "bus_stop_road_anchor",
            "facility_id": stop_id,
            "x": round(x, 6),
            "y": round(y, 6),
            "municipal_district_id": district_id,
        }
        segment_length = float(edge.get("length_km", 0))
        speed = _effective_bus_speed(edge)
        common = {
            "street_segment_id": edge["id"],
            "street_id": edge.get("street_id"),
            "street_name": edge.get("name") or street_names.get(edge.get("street_id"), {}).get("fa") or edge.get("street_id") or "اتصال دسترسی",
            "street_name_en": edge.get("name_en") or street_names.get(edge.get("street_id"), {}).get("en") or edge.get("street_id") or "Access connector",
            "geometry_status": edge.get("geometry_status", "existing_georeferenced_street_segment"),
        }
        to_start = {
            "id": f"STOP_LINK_{stop_id}_A",
            "from": anchor_id,
            "to": edge["from"],
            "length_km": segment_length * fraction,
            "_routing_minutes": segment_length * fraction * 60.0 / speed,
            "_routing_speed_kmh": speed,
            "synthetic_type": "stop_position_to_street_node",
            **common,
        }
        to_end = {
            "id": f"STOP_LINK_{stop_id}_B",
            "from": anchor_id,
            "to": edge["to"],
            "length_km": segment_length * (1.0 - fraction),
            "_routing_minutes": segment_length * (1.0 - fraction) * 60.0 / speed,
            "_routing_speed_kmh": speed,
            "synthetic_type": "stop_position_to_street_node",
            **common,
        }
        if edge.get("one_way", False):
            add_arc(edge["from"], anchor_id, to_start)
            add_arc(anchor_id, edge["to"], to_end)
        else:
            add_arc(anchor_id, edge["from"], to_start)
            add_arc(edge["from"], anchor_id, to_start)
            add_arc(anchor_id, edge["to"], to_end)
            add_arc(edge["to"], anchor_id, to_end)

        snapped[stop_id] = {
            "facility_id": stop_id,
            "anchor_node_id": anchor_id,
            "street_segment_id": edge["id"],
            "street_id": edge.get("street_id"),
            "street_name": common["street_name"],
            "street_name_en": common["street_name_en"],
            "segment_fraction": round(fraction, 6),
            "x": round(x, 6),
            "y": round(y, 6),
            "walking_access_distance_km": round(offset, 4),
            "municipal_district_id": district_id,
            "geometry_status": "snapped_to_existing_street_segment",
        }
    return nodes, adjacency, edge_by_id, snapped


def _astar(
    nodes: dict[str, dict[str, Any]],
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]],
    start: str,
    end: str,
    max_speed_kmh: float = 35.0,
) -> dict[str, Any]:
    if start not in nodes or end not in nodes:
        raise DetailedTransportDataError(f"Unknown routing node: {start!r} or {end!r}")
    if start == end:
        return {"node_ids": [start], "edge_ids": [], "distance_km": 0.0, "routing_minutes": 0.0}
    goal = nodes[end]
    best = {start: 0.0}
    previous: dict[str, tuple[str, dict[str, Any]]] = {}
    queue: list[tuple[float, float, str]] = []

    def heuristic(node_id: str) -> float:
        node = nodes[node_id]
        return _distance(node, goal) * 60.0 / max_speed_kmh

    heapq.heappush(queue, (heuristic(start), 0.0, start))
    while queue:
        _, cost, current = heapq.heappop(queue)
        if cost != best.get(current):
            continue
        if current == end:
            break
        for neighbour, edge in adjacency.get(current, []):
            candidate = cost + float(edge.get("_routing_minutes", 0.0))
            if candidate + 1e-9 < best.get(neighbour, math.inf):
                best[neighbour] = candidate
                previous[neighbour] = (current, edge)
                heapq.heappush(queue, (candidate + heuristic(neighbour), candidate, neighbour))
    if end not in best:
        raise DetailedTransportDataError(f"No bus-permitted street path from {start} to {end}")

    node_ids = [end]
    edge_records: list[dict[str, Any]] = []
    current = end
    while current != start:
        prior, edge = previous[current]
        node_ids.append(prior)
        edge_records.append(edge)
        current = prior
    node_ids.reverse()
    edge_records.reverse()
    return {
        "node_ids": node_ids,
        "edge_records": edge_records,
        "edge_ids": [edge["id"] for edge in edge_records],
        "distance_km": round(sum(float(edge.get("length_km", 0)) for edge in edge_records), 4),
        "routing_minutes": round(best[end], 3),
    }


def _street_traversal(edge: dict[str, Any], start: str, end: str, edge_by_id: dict[str, dict[str, Any]], street_names: dict[str, dict[str, str]]) -> dict[str, Any]:
    original = edge_by_id.get(edge.get("id"))
    if original is not None:
        street_id = original.get("street_id")
        return {
            "road_segment_id": original["id"],
            "street_id": street_id,
            "street_name": original.get("name") or street_names.get(street_id, {}).get("fa") or street_id or "محور دسترسی",
            "street_name_en": original.get("name_en") or street_names.get(street_id, {}).get("en") or street_id or "Access corridor",
            "from_node_id": start,
            "to_node_id": end,
            "length_km": round(float(original.get("length_km", 0)), 4),
            "road_class": original.get("road_class"),
            "geometry_status": original.get("geometry_status", "existing_street_graph_segment"),
            "direction": "forward" if original["from"] == start else "reverse",
        }
    return {
        "road_segment_id": edge.get("street_segment_id"),
        "street_id": edge.get("street_id"),
        "street_name": edge.get("street_name", "اتصال دسترسی ایستگاه"),
        "street_name_en": edge.get("street_name_en", "Stop access connector"),
        "from_node_id": start,
        "to_node_id": end,
        "length_km": round(float(edge.get("length_km", 0)), 4),
        "road_class": "partial_street_segment",
        "geometry_status": "fractional_stop_anchor_link",
        "direction": "partial",
        "connector_id": edge.get("id"),
    }


def _route_waypoints(
    nodes: dict[str, dict[str, Any]],
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]],
    edge_by_id: dict[str, dict[str, Any]],
    origin_node: str,
    destination_node: str,
    stop_ids: list[str],
    snapped: dict[str, dict[str, Any]],
    street_names: dict[str, dict[str, str]],
    *,
    loop: bool = False,
) -> dict[str, Any]:
    targets = [snapped[stop_id]["anchor_node_id"] for stop_id in stop_ids]
    waypoints = [origin_node, *targets, destination_node]
    legs = [
        _astar(nodes, adjacency, first, second)
        for first, second in zip(waypoints, waypoints[1:])
    ]
    outbound_nodes: list[str] = []
    outbound_edges: list[dict[str, Any]] = []
    stop_times: list[dict[str, Any]] = []
    elapsed_distance = 0.0
    elapsed_routing = 0.0
    for index, leg in enumerate(legs):
        outbound_nodes.extend(leg["node_ids"] if not outbound_nodes else leg["node_ids"][1:])
        outbound_edges.extend(leg.get("edge_records", []))
        elapsed_distance += leg["distance_km"]
        elapsed_routing += leg["routing_minutes"]
        if index < len(stop_ids):
            stop_times.append({
                "stop_id": stop_ids[index],
                "stop_sequence": index + 1,
                "distance_from_origin_km": round(elapsed_distance, 4),
                "routing_time_from_origin_min": round(elapsed_routing, 2),
                "stop_anchor": snapped[stop_ids[index]],
            })
    traversals = [
        _street_traversal(edge, first, second, edge_by_id, street_names)
        for first, second, edge in zip(outbound_nodes, outbound_nodes[1:], outbound_edges)
    ]
    return {
        "node_path": outbound_nodes,
        "edge_path": [edge["id"] for edge in outbound_edges],
        "street_segment_ids": list(dict.fromkeys(
            traversal["road_segment_id"] for traversal in traversals if traversal.get("road_segment_id")
        )),
        "street_traversals": traversals,
        "stop_timing": stop_times,
        "route_length_km": round(elapsed_distance, 3),
        "routing_estimate_min": round(elapsed_routing, 2),
        "loop": loop,
        "geometry_status": "street_by_street_path_on_existing_connected_street_graph",
    }


def _order_stops(
    route: dict[str, Any],
    assignments: dict[str, set[str]],
    stops: dict[str, dict[str, Any]],
    hubs: dict[str, dict[str, Any]],
) -> list[str]:
    route_id = route["id"]
    ordered: list[str] = []
    used: set[str] = set()
    for district_id in route["district_path"]:
        candidates = [
            stops[stop_id] for stop_id in assignments[route_id]
            if stops[stop_id]["municipal_district_id"] == district_id and stop_id not in used
        ]
        if not candidates:
            continue
        hub = hubs[district_id]
        current = {"x": hub["x"], "y": hub["y"]}
        while candidates:
            selected = min(candidates, key=lambda row: _distance(current, row["location"]))
            ordered.append(selected["id"])
            used.add(selected["id"])
            current = selected["location"]
            candidates.remove(selected)
    return ordered


def _profile(policy: dict[str, Any], key: str) -> dict[str, Any]:
    profiles = policy.get("service_profiles", {})
    if key not in profiles:
        raise DetailedTransportDataError(f"Missing service profile: {key}")
    return profiles[key]


def _make_schedule(
    line_id: str,
    profile_key: str,
    policy: dict[str, Any],
    outbound_distance_km: float,
    return_distance_km: float,
    stop_count: int,
    *,
    circular: bool = False,
    operating_hours: str | None = None,
) -> dict[str, Any]:
    profile = _profile(policy, profile_key)
    speed = float(profile["average_speed_kmh"])
    dwell = float(profile.get("dwell_min", 0))
    terminal = float(profile.get("terminal_recovery_min", 5))
    stop_dwell = max(0, stop_count - 2) * dwell
    outbound = outbound_distance_km * 60.0 / speed + stop_dwell
    returning = 0.0 if circular else return_distance_km * 60.0 / speed + stop_dwell
    cycle = outbound + returning + (terminal if circular else 2 * terminal)
    headways = dict(profile["headways_min"])
    peak_headway = int(headways["peak"])
    offpeak_headway = int(headways["midday"])
    reserve_ratio = float(policy.get("fleet_policy", {}).get("reserve_ratio", 0.15))
    in_service = max(1, math.ceil(cycle / peak_headway))
    offpeak_in_service = max(1, math.ceil(cycle / offpeak_headway))
    reserve = max(int(policy.get("fleet_policy", {}).get("minimum_spare_vehicles", 1)), math.ceil(in_service * reserve_ratio))
    late_headway = int(headways.get("late", headways.get("evening", offpeak_headway)))
    return {
        "line_id": line_id,
        "service_profile": profile_key,
        "vehicle_type": profile["vehicle_type"],
        "vehicle_capacity_passengers": int(profile["vehicle_capacity_passengers"]),
        "average_operating_speed_kmh": speed,
        "dwell_per_intermediate_stop_min": dwell,
        "outbound_running_time_min": round(outbound, 2),
        "return_running_time_min": round(returning, 2),
        "terminal_recovery_min": terminal,
        "cycle_time_min": round(cycle, 2),
        "headway_min": headways,
        "peak_vehicles_in_service": in_service,
        "reserve_vehicles": reserve,
        "peak_fleet_total": in_service + reserve,
        "offpeak_vehicles_in_service": offpeak_in_service,
        "offpeak_fleet_total": offpeak_in_service + max(1, math.ceil(offpeak_in_service * reserve_ratio)),
        "first_departure": operating_hours.split("-")[0] if operating_hours else profile["operating_hours"].split("-")[0],
        "last_departure": operating_hours.split("-")[1] if operating_hours else profile["operating_hours"].split("-")[1],
        "operating_hours": operating_hours or profile["operating_hours"],
        "late_headway_min": late_headway,
        "fleet_method": "ceil(cycle_time / peak_headway) plus at least one reserve vehicle",
        "status": "planned_operational_timetable_and_fleet_assumption",
    }


def _route_line_segments(
    route: dict[str, Any],
    station_by_id: dict[str, dict[str, Any]],
    city_edges: dict[str, dict[str, Any]],
    street_names: dict[str, dict[str, str]],
) -> dict[str, Any]:
    edge_ids = list(route["edge_path"])
    edge_index = {edge_id: index for index, edge_id in enumerate(edge_ids)}
    station_ids = list(route["station_ids"])
    station_sections = []
    total = 0.0
    for first_id, second_id in zip(station_ids, station_ids[1:]):
        first, second = station_by_id[first_id], station_by_id[second_id]
        first_edge = first.get("source_segment_id")
        second_edge = second.get("source_segment_id")
        if first_edge not in edge_index or second_edge not in edge_index:
            raise DetailedTransportDataError(f"Station source segment is outside route {route['id']}")
        a, b = edge_index[first_edge], edge_index[second_edge]
        fa, fb = float(first.get("segment_fraction", 0)), float(second.get("segment_fraction", 0))
        if a > b or (a == b and fa > fb):
            raise DetailedTransportDataError(f"Station order is inconsistent on route {route['id']}")
        traversals = []
        if a == b:
            edge = city_edges[first_edge]
            length = float(edge["length_km"]) * (fb - fa)
            traversals.append({
                "road_segment_id": first_edge, "street_id": edge.get("street_id"),
                "street_name": edge.get("name") or street_names.get(edge.get("street_id"), {}).get("fa") or first_edge,
                "street_name_en": edge.get("name_en") or street_names.get(edge.get("street_id"), {}).get("en") or first_edge,
                "start_fraction": fa, "end_fraction": fb, "length_km": round(length, 4),
            })
        else:
            first_record = city_edges[first_edge]
            first_length = float(first_record["length_km"]) * (1.0 - fa)
            traversals.append({
                "road_segment_id": first_edge, "street_id": first_record.get("street_id"),
                "street_name": first_record.get("name") or street_names.get(first_record.get("street_id"), {}).get("fa") or first_edge,
                "street_name_en": first_record.get("name_en") or street_names.get(first_record.get("street_id"), {}).get("en") or first_edge,
                "start_fraction": fa, "end_fraction": 1.0, "length_km": round(first_length, 4),
            })
            for edge_id in edge_ids[a + 1:b]:
                edge = city_edges[edge_id]
                traversals.append({
                    "road_segment_id": edge_id, "street_id": edge.get("street_id"),
                    "street_name": edge.get("name") or street_names.get(edge.get("street_id"), {}).get("fa") or edge_id,
                    "street_name_en": edge.get("name_en") or street_names.get(edge.get("street_id"), {}).get("en") or edge_id,
                    "start_fraction": 0.0, "end_fraction": 1.0, "length_km": round(float(edge["length_km"]), 4),
                })
            last_record = city_edges[second_edge]
            last_length = float(last_record["length_km"]) * fb
            traversals.append({
                "road_segment_id": second_edge, "street_id": last_record.get("street_id"),
                "street_name": last_record.get("name") or street_names.get(last_record.get("street_id"), {}).get("fa") or second_edge,
                "street_name_en": last_record.get("name_en") or street_names.get(last_record.get("street_id"), {}).get("en") or second_edge,
                "start_fraction": 0.0, "end_fraction": fb, "length_km": round(last_length, 4),
            })
        section_length = sum(item["length_km"] for item in traversals)
        total += section_length
        station_sections.append({
            "from_station_id": first_id,
            "to_station_id": second_id,
            "from_station_name": first["name"],
            "to_station_name": second["name"],
            "length_km": round(section_length, 4),
            "street_traversals": traversals,
        })
    surface = route["service"] in {"tram", "brt"}
    return {
        "line_id": route["id"],
        "service": route["service"],
        "name": route["name"],
        "station_count": len(station_ids),
        "station_sections": station_sections,
        "street_segment_ids": list(dict.fromkeys(
            traversal["road_segment_id"]
            for section in station_sections for traversal in section["street_traversals"]
        )),
        "route_length_km": round(total, 3),
        "alignment_type": "surface_street_running_transit" if surface else "dedicated_rail_guideway_reference",
        "geometry_status": "surface_street_corridor_on_existing_named_arterials" if surface else "dedicated_track_alignment_reference_only_not_a_road_route",
    }


def load_paradise_detailed_transport(repository_root: str | Path) -> dict[str, Any]:
    """Build detailed city-street routes and a coherent timetable/fleet plan.

    Detailed urban bus paths are routed on the existing combined street graph.
    The citywide and periphery source maps remain planning geometry rather than
    surveyed engineering centre-lines. Metro and rail references are not treated
    as road lanes; regional services remain settlement-anchor corridors.
    """
    root = Path(repository_root).expanduser().resolve()
    policy = _read(root / "data/world/cities/paradise_transport_operations_policy.json")
    transit_master = _read(root / "data/world/cities/paradise_transit_network.json")
    transport_master = _read(root / "data/world/cities/paradise_transport_masterplan.json")
    base = load_paradise_comprehensive_transport(root)
    street_graph = load_paradise_street_network(root)
    local = load_paradise_local_street_network(root)
    periphery_graph = load_paradise_metropolitan_periphery_network(root)

    street_names: dict[str, dict[str, str]] = {}
    for row in local["street_registry"]:
        street_names[row["id"]] = {"fa": row.get("name", row["id"]), "en": row.get("en", row["id"])}
    core = _read(root / "data/world/cities/paradise_street_graph.json")
    for row in core.get("street_registry", []):
        street_names[row["id"]] = {"fa": row.get("name", row["id"]), "en": row.get("en", row["id"])}

    district_hubs = {
        node["district_id"]: node
        for node in street_graph["nodes"]
        if node.get("node_type") == "municipal_district_hub"
        and int(str(node.get("district_id", "0")).rsplit("_", 1)[-1]) <= 48
    }
    if len(district_hubs) != 48:
        raise DetailedTransportDataError("The detailed transport graph must retain all 48 municipal hubs")

    stops = {
        row["id"]: row
        for row in base["city_bus"]["stops"]
    }
    if len(stops) != 2600:
        raise DetailedTransportDataError(f"Expected 2,600 existing bus stops, got {len(stops)}")
    nodes, adjacency, city_edges, snapped = _build_bus_graph(
        street_graph, list(stops.values()), street_names
    )

    # Assign every existing stop to a route that actually crosses its district.
    bus_templates = base["city_bus"]["routes"]
    routes_by_district: dict[str, list[str]] = defaultdict(list)
    template_by_id = {row["id"]: row for row in bus_templates}
    route_stops: dict[str, set[str]] = {row["id"]: set() for row in bus_templates}
    for route in bus_templates:
        for district_id in route["district_path"]:
            if route["id"] not in routes_by_district[district_id]:
                routes_by_district[district_id].append(route["id"])
    for district_id in district_hubs:
        if not routes_by_district.get(district_id):
            raise DetailedTransportDataError(f"No existing bus route traverses district {district_id}")

    stops_by_district: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for stop in stops.values():
        stops_by_district[stop["municipal_district_id"]].append(stop)
    for district_id, rows in stops_by_district.items():
        rows.sort(key=lambda row: row["id"])

    # Give every line a boarding point at each end; stops may be shared between connecting lines.
    for index, route in enumerate(bus_templates):
        origin_rows = stops_by_district[route["origin_district_id"]]
        destination_rows = stops_by_district[route["destination_district_id"]]
        route_stops[route["id"]].add(origin_rows[index % len(origin_rows)]["id"])
        route_stops[route["id"]].add(destination_rows[(index * 7 + 1) % len(destination_rows)]["id"])

    stop_assignment: dict[str, str] = {}
    for district_id, rows in stops_by_district.items():
        candidates = routes_by_district[district_id]
        for stop in rows:
            route_id = min(candidates, key=lambda candidate: (len(route_stops[candidate]), candidate))
            route_stops[route_id].add(stop["id"])
            stop_assignment[stop["id"]] = route_id

    if set(stop_assignment) != set(stops):
        raise DetailedTransportDataError("Not all 2,600 existing city bus stops were assigned")
    city_bus_routes = []
    for template in bus_templates:
        ordered = _order_stops(template, route_stops, stops, district_hubs)
        if len(ordered) < 2:
            raise DetailedTransportDataError(f"City bus route {template['id']} has fewer than two stops")
        origin = district_hubs[template["origin_district_id"]]["id"]
        destination = district_hubs[template["destination_district_id"]]["id"]
        outbound = _route_waypoints(
            nodes, adjacency, city_edges, origin, destination, ordered, snapped, street_names
        )
        inbound = _route_waypoints(
            nodes, adjacency, city_edges, destination, origin, list(reversed(ordered)), snapped, street_names
        )
        service_class = template["service_class"]
        profile_key = f"city_bus_{service_class}"
        schedule = _make_schedule(
            template["id"], profile_key, policy,
            outbound["route_length_km"], inbound["route_length_km"], len(ordered),
            operating_hours=policy["service_profiles"][profile_key]["operating_hours"],
        )
        city_bus_routes.append({
            **template,
            "stop_ids": ordered,
            "stop_count": len(ordered),
            "stop_assignment": "district_route_coverage_balanced_by_lowest_assigned_stop_count",
            "outbound": outbound,
            "inbound": inbound,
            "route_length_km": outbound["route_length_km"],
            "return_length_km": inbound["route_length_km"],
            "street_segment_ids": outbound["street_segment_ids"],
            "schedule": schedule,
            "fleet": schedule["peak_fleet_total"],
            "geometry_status": "ordered_stops_snapped_to_existing_street_edges_and_routed_stop_to_stop",
        })

    bus_stop_ids = set(stops)
    served = {stop_id for route in city_bus_routes for stop_id in route["stop_ids"]}
    if served != bus_stop_ids:
        raise DetailedTransportDataError("City bus routes do not serve every original bus-stop ID")

    # Preserve 36 electric-bus line IDs and give each the complete street path of its source line.
    city_bus_by_id = {row["id"]: row for row in city_bus_routes}
    electric_bus_routes = []
    for row in base["electric_bus"]["routes"]:
        source = city_bus_by_id[row["source_city_bus_route_id"]]
        profile_key = "electric_bus"
        schedule = _make_schedule(
            row["id"], profile_key, policy,
            source["route_length_km"], source["return_length_km"], source["stop_count"]
        )
        electric_bus_routes.append({
            **row, "stop_ids": source["stop_ids"], "stop_count": source["stop_count"],
            "outbound": source["outbound"], "inbound": source["inbound"],
            "street_segment_ids": source["street_segment_ids"], "schedule": schedule,
            "fleet": schedule["peak_fleet_total"],
            "geometry_status": "electric_service_on_source_city_bus_street_path",
        })

    # The 48 district minibuses run as local loops on the same snapped street graph.
    minibus_routes = []
    for row in base["urban_minibus"]["routes"]:
        facility_stops = [stop_id for stop_id in row["stop_ids"] if stop_id in stops]
        if len(facility_stops) < 2:
            raise DetailedTransportDataError(f"Minibus {row['id']} has too few existing facility stops")
        hub_id = district_hubs[row["district_id"]]["id"]
        loop_path = _route_waypoints(
            nodes, adjacency, city_edges, hub_id, hub_id, facility_stops, snapped, street_names, loop=True
        )
        schedule = _make_schedule(
            row["id"], "urban_minibus", policy,
            loop_path["route_length_km"], 0.0, len(facility_stops), circular=True,
            operating_hours=policy["service_profiles"]["urban_minibus"]["operating_hours"],
        )
        minibus_routes.append({
            **row, "stop_ids": facility_stops, "outbound": loop_path,
            "street_segment_ids": loop_path["street_segment_ids"],
            "route_length_km": loop_path["route_length_km"],
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
            "geometry_status": "district_loop_routed_on_existing_local_streets",
        })

    # Tourist routes preserve their 12 POI themes and return to their first district.
    tourist_routes = []
    for row in base["tourist_bus"]["routes"]:
        stop_ids = [stop_id for stop_id in row["stop_ids"] if stop_id in stops]
        if len(stop_ids) < 2:
            raise DetailedTransportDataError(f"Tourist route {row['id']} has too few existing street stops")
        first_district = row["district_ids"][0]
        hub_id = district_hubs[first_district]["id"]
        loop_path = _route_waypoints(
            nodes, adjacency, city_edges, hub_id, hub_id, stop_ids, snapped, street_names, loop=True
        )
        schedule = _make_schedule(
            row["id"], "tourist_bus", policy,
            loop_path["route_length_km"], 0.0, len(stop_ids), circular=True,
            operating_hours=policy["service_profiles"]["tourist_bus"]["operating_hours"],
        )
        tourist_routes.append({
            **row, "stop_ids": stop_ids, "outbound": loop_path,
            "street_segment_ids": loop_path["street_segment_ids"],
            "route_length_km": loop_path["route_length_km"],
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
            "geometry_status": "thematic_loop_routed_on_existing_streets_and_named_POI_stops",
        })

    # Existing metro, tram, BRT and urban-rail line IDs/stations are kept unchanged.
    station_by_id = {row["id"]: row for row in base["urban_high_capacity"]["station_registry"]}
    high_capacity_lines = []
    for route in base["urban_high_capacity"]["preserved_route_records"]:
        path = _route_line_segments(route, station_by_id, city_edges, street_names)
        profile_key = {
            "metro": "metro", "tram": "tram", "brt": "brt", "commuter_rail": "urban_commuter_rail"
        }[route["service"]]
        schedule = _make_schedule(
            route["id"], profile_key, policy, path["route_length_km"],
            path["route_length_km"], route["station_count"]
        )
        high_capacity_lines.append({
            "id": route["id"], **path, "station_ids": route["station_ids"],
            "corridor_edge_ids": list(route["edge_path"]),
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
        })

    # The 8 radial and 2 orbital regional rail services remain separate track alignments.
    regional_rail_lines = []
    for row in base["regional_rail"]["radial_routes"] + base["regional_rail"]["orbital_routes"]:
        distance = float(row.get("estimated_corridor_length_km", 0))
        if not distance:
            distance = sum(
                float(edge["estimated_road_length_km"])
                for edge in periphery_graph["road_edges"]
                if edge["id"] in row.get("road_corridor_edge_ids", [])
            )
        profile_key = "orbital_rail" if row["id"].startswith("POR") else "regional_rail"
        schedule = _make_schedule(row["id"], profile_key, policy, distance, distance, row["station_count"])
        regional_rail_lines.append({
            **row,
            "road_corridor_edge_ids": row.get("road_corridor_edge_ids", []),
            "alignment_type": "dedicated_regional_rail_alignment_parallel_to_existing_corridor",
            "geometry_status": "settlement_to_settlement_rail_corridor_reference_not_engineered_track",
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
        })

    # Regional bus routes use their validated, named settlement-to-settlement road edges.
    periphery_edges = {row["id"]: row for row in periphery_graph["road_edges"]}
    pair_edge = {
        frozenset((row["from"], row["to"])): row
        for row in periphery_graph["road_edges"]
    }
    regional_bus_lines = []
    for row in periphery_graph["transit_routes"]:
        mode = row.get("mode")
        if mode == "commuter_rail":
            continue
        stop_ids = list(row["stop_ids"])
        edge_records = []
        for first, second in zip(stop_ids, stop_ids[1:]):
            edge = pair_edge.get(frozenset((first, second)))
            if edge is None:
                raise DetailedTransportDataError(f"Regional service {row['id']} has a missing road link")
            edge_records.append(edge)
        distance = sum(float(edge["estimated_road_length_km"]) for edge in edge_records)
        profile_key = {
            "express_regional_bus": "regional_express_bus",
            "regional_bus": "township_feeder_bus",
            "rural_minibus": "rural_minibus",
        }[mode]
        schedule = _make_schedule(row["id"], profile_key, policy, distance, distance, len(stop_ids))
        regional_bus_lines.append({
            **row,
            "road_edge_ids": [edge["id"] for edge in edge_records],
            "road_traversals": [{
                "road_edge_id": edge["id"],
                "from_node_id": edge["from"], "to_node_id": edge["to"],
                "length_km": edge["estimated_road_length_km"],
                "road_class": edge.get("road_class"),
                "geometry_status": edge.get("geometry_status", "schematic_settlement_corridor"),
            } for edge in edge_records],
            "route_length_km": round(distance, 3),
            "geometry_status": "validated_settlement_corridor_edges_not_parcel_level_street_geometry",
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
        })

    # Vapur schedules are derived from pier order and the existing 20 named piers.
    pier_by_id = {
        row["id"]: row
        for row in transport_master.get("systems", {}).get("vapur", {}).get("piers", [])
    }
    vapur_lines = []
    for route in transit_master["vapur_routes"]:
        pier_ids = list(route["pier_sequence"])
        piers = [pier_by_id[pier_id] for pier_id in pier_ids]
        weights = [
            _distance(first["coordinates_km"], second["coordinates_km"])
            for first, second in zip(piers, piers[1:])
        ]
        total_weight = sum(weights)
        total_distance = float(route.get("route_length_km", total_weight))
        sections = []
        for first, second, weight in zip(piers, piers[1:], weights):
            sections.append({
                "from_pier_id": first["id"], "to_pier_id": second["id"],
                "from_name": first["name"], "to_name": second["name"],
                "length_km": round(total_distance * weight / total_weight, 3) if total_weight else 0.0,
                "geometry_status": "pier_to_pier_schematic_water_route",
            })
        schedule = _make_schedule(route["id"], "vapur", policy, total_distance, total_distance, len(pier_ids))
        vapur_lines.append({
            **route, "pier_sections": sections, "route_length_km": round(total_distance, 3),
            "geometry_status": "existing_named_pier_sequence_with_estimated_water_segments",
            "schedule": schedule, "fleet": schedule["peak_fleet_total"],
        })

    # Expand the 20 existing road corridors into ordered, named segment records.
    city_road_corridors = []
    road_system = base["road_system"]
    for collection, rows, ids_key, name_key in (
        ("urban_expressway_ring", road_system["urban_expressway_rings"], "road_segment_ids", "name"),
        ("urban_radial_expressway", road_system["urban_radial_expressways"], "city_road_segment_ids", "name"),
        ("regional_highway", road_system["regional_highways"], "road_edge_ids", "name"),
    ):
        for row in rows:
            segments = []
            corridor_edge_ids = list(row.get(ids_key, []))
            if collection == "urban_radial_expressway" and row.get("gateway_road_edge_id"):
                corridor_edge_ids.append(row["gateway_road_edge_id"])
            for edge_id in corridor_edge_ids:
                edge = city_edges.get(edge_id) or periphery_edges.get(edge_id)
                if edge is None:
                    raise DetailedTransportDataError(f"Road corridor {row.get('id')} references unknown edge {edge_id}")
                segments.append({
                    "segment_id": edge_id,
                    "name": edge.get("name") or edge.get("name_en") or edge_id,
                    "from_node_id": edge.get("from"), "to_node_id": edge.get("to"),
                    "length_km": edge.get("length_km", edge.get("estimated_road_length_km")),
                    "geometry_status": edge.get("geometry_status", "schematic_existing_road_edge"),
                })
            city_road_corridors.append({
                "id": row.get("id"), "name": row.get(name_key, row.get("name", row.get("id"))),
                "corridor_type": collection, "segments": segments,
                "segment_ids": [segment["segment_id"] for segment in segments],
                "route_length_km": row.get("route_length_km", row.get("estimated_network_km", row.get("estimated_length_km"))),
            })
    outer = road_system["outer_orbital_road"]
    outer_segments = []
    for edge_id in outer.get("road_edge_ids", []):
        edge = periphery_edges[edge_id]
        outer_segments.append({
            "segment_id": edge_id, "name": edge.get("name", edge_id),
            "from_node_id": edge["from"], "to_node_id": edge["to"],
            "length_km": edge["estimated_road_length_km"],
            "geometry_status": edge.get("geometry_status", "schematic_existing_road_edge"),
        })
    city_road_corridors.append({
        "id": outer.get("id", "ORBITAL_01"), "name": outer.get("name", "کمربندی بیرونی پردیس"),
        "corridor_type": "outer_orbital_road", "segments": outer_segments,
        "segment_ids": [segment["segment_id"] for segment in outer_segments],
        "route_length_km": outer.get("route_length_km"),
    })

    all_schedules = []
    for group in (
        high_capacity_lines, regional_rail_lines, city_bus_routes, electric_bus_routes,
        minibus_routes, tourist_routes, regional_bus_lines, vapur_lines,
    ):
        all_schedules.extend(row["schedule"] for row in group)
    if len(all_schedules) != 666:
        raise DetailedTransportDataError(f"Expected schedules for 666 public-transport lines, got {len(all_schedules)}")

    fleet_by_profile: dict[str, dict[str, int]] = defaultdict(lambda: {
        "line_count": 0, "peak_vehicles_in_service": 0, "reserve_vehicles": 0, "peak_fleet_total": 0,
    })
    for schedule in all_schedules:
        summary = fleet_by_profile[schedule["service_profile"]]
        summary["line_count"] += 1
        summary["peak_vehicles_in_service"] += schedule["peak_vehicles_in_service"]
        summary["reserve_vehicles"] += schedule["reserve_vehicles"]
        summary["peak_fleet_total"] += schedule["peak_fleet_total"]

    return {
        "status": "detailed_street_routing_and_planned_operational_service_design",
        "preservation": {
            "municipal_districts": 48,
            "central_neighborhoods": 50,
            "existing_high_capacity_lines": 38,
            "existing_high_capacity_stations": 722,
            "existing_city_bus_stops": 2600,
            "periphery_road_edges": len(periphery_graph["road_edges"]),
            "existing_stop_ids_preserved": True,
            "existing_line_ids_preserved": True,
        },
        "street_graph": {
            "node_count": len(street_graph["nodes"]),
            "road_segment_count": len(street_graph["road_segments"]),
            "source_counts": street_graph["sources"],
            "bus_stop_anchor_count": len(snapped),
            "max_stop_walk_access_km": round(max(row["walking_access_distance_km"] for row in snapped.values()), 4),
            "geometry_status": "detailed_routable_internal_graph_with_schematic_metropolitan_and_district_connectors",
        },
        "bus_stop_registry": list(snapped.values()),
        "high_capacity_lines": high_capacity_lines,
        "regional_rail_lines": regional_rail_lines,
        "city_bus_lines": city_bus_routes,
        "electric_bus_lines": electric_bus_routes,
        "urban_minibus_lines": minibus_routes,
        "tourist_bus_lines": tourist_routes,
        "regional_bus_lines": regional_bus_lines,
        "vapur_lines": vapur_lines,
        "road_corridors": city_road_corridors,
        "operating_plan": {
            "scheduled_line_count": len(all_schedules),
            "fleet_policy": policy["fleet_policy"],
            "service_periods": policy["service_periods"],
            "fleet_by_profile": dict(fleet_by_profile),
            "peak_fleet_total": sum(row["peak_fleet_total"] for row in all_schedules),
            "peak_vehicles_in_service": sum(row["peak_vehicles_in_service"] for row in all_schedules),
            "reserve_vehicles": sum(row["reserve_vehicles"] for row in all_schedules),
            "headway_basis": "profile-specific peak, midday, evening and late headways",
            "timetable_status": "calculated_service_frequency_and_fleet_plan_not_dispatch_control",
        },
        "validation": {
            "high_capacity_lines": len(high_capacity_lines),
            "regional_rail_lines": len(regional_rail_lines),
            "city_bus_lines": len(city_bus_routes),
            "electric_bus_lines": len(electric_bus_routes),
            "urban_minibus_lines": len(minibus_routes),
            "tourist_bus_lines": len(tourist_routes),
            "regional_bus_lines": len(regional_bus_lines),
            "vapur_lines": len(vapur_lines),
            "scheduled_line_count": len(all_schedules),
            "city_bus_stops_served": len(served),
        },
        "geometry_boundary": {
            "urban_bus": "street-by-street paths on the existing connected graph; block-centroid-to-curb access is recorded separately",
            "tram_and_brt": "surface corridors reference the existing georeferenced arterial street segments",
            "metro_and_urban_rail": "dedicated guideway alignments reference the existing corridor edges and are not road-lane routes",
            "regional_rail": "settlement-to-settlement corridor anchors; detailed railway centre-lines and track geometry remain future work",
            "regional_bus": "all route legs reference validated regional road edges, not parcel-level streets",
            "vapur": "existing pier order with estimated segment lengths; not hydrographic survey geometry",
            "engineering_status": "internal game-world routing data, not surveyed civil-engineering or construction drawings",
        },
    }
