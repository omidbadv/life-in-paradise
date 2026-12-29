"""End-to-end multimodal routing across Paradise's capital and 765 periphery settlements."""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path
from typing import Any

from .detailed_transport import load_paradise_detailed_transport
from .paradise_5300_transit_geometry import load_paradise_5300_transit_geometry
from .integrated_metropolitan_network import (
    IntegratedMetropolitanNetworkError,
    find_paradise_destination_by_address,
    load_paradise_integrated_metropolitan_network,
)


class IntegratedMultimodalRoutingError(ValueError):
    """Raised when a multimodal route or its transfer graph is inconsistent."""


WALK_SPEED_KMH = 4.5
DEFAULT_TRANSFER_PENALTY_MIN = 3.0


def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IntegratedMultimodalRoutingError(f"Unable to read multimodal source: {path}") from exc
    if not isinstance(value, dict):
        raise IntegratedMultimodalRoutingError(f"Expected a JSON object in {path}")
    return value


def _distance(first: dict[str, Any], second: dict[str, Any]) -> float:
    return math.hypot(
        float(first["x"]) - float(second["x"]),
        float(first["y"]) - float(second["y"]),
    )


def _headway(schedule: dict[str, Any] | None, fallback: float) -> float:
    if not schedule:
        return fallback
    value = schedule.get("headway_min", {})
    if isinstance(value, dict):
        candidate = value.get("peak", value.get("midday", fallback))
    else:
        candidate = value
    try:
        return max(1.0, float(candidate))
    except (TypeError, ValueError):
        return fallback


def _speed(schedule: dict[str, Any] | None, fallback: float) -> float:
    if not schedule:
        return fallback
    try:
        return max(4.0, float(schedule.get("average_operating_speed_kmh", fallback)))
    except (TypeError, ValueError):
        return fallback


def _add_node(nodes: dict[str, dict[str, Any]], node: dict[str, Any]) -> None:
    node_id = node.get("id")
    if not isinstance(node_id, str) or not node_id:
        raise IntegratedMultimodalRoutingError("A multimodal stop has no stable ID")
    existing = nodes.get(node_id)
    if existing is not None:
        if abs(float(existing.get("x", 0)) - float(node.get("x", 0))) > 1e-6 or abs(
            float(existing.get("y", 0)) - float(node.get("y", 0))
        ) > 1e-6:
            raise IntegratedMultimodalRoutingError(f"Conflicting multimodal node ID: {node_id}")
        return
    nodes[node_id] = dict(node)


def _append_service_edge(
    service_edges: list[dict[str, Any]],
    *,
    line_id: str,
    line_name: str,
    line_name_en: str,
    mode: str,
    first: str,
    second: str,
    distance_km: float,
    schedule: dict[str, Any] | None = None,
    fallback_speed_kmh: float = 35.0,
    fallback_headway_min: float = 15.0,
    running_time_min: float | None = None,
    service_status: str = "planned",
    direction: str = "both",
) -> None:
    if distance_km < -1e-9:
        raise IntegratedMultimodalRoutingError(f"Negative transit distance on {line_id}")
    speed = _speed(schedule, fallback_speed_kmh)
    ride = running_time_min
    if ride is None:
        ride = max(0.1, distance_km * 60.0 / speed)
        if schedule:
            ride += float(schedule.get("dwell_per_intermediate_stop_min", 0) or 0)
    headway = _headway(schedule, fallback_headway_min)
    record = {
        "id": f"transit_{line_id}_{len(service_edges) + 1:06d}",
        "from": first,
        "to": second,
        "edge_type": "transit_service",
        "line_id": line_id,
        "line_name": line_name,
        "line_name_en": line_name_en,
        "mode": mode,
        "distance_km": round(max(0.0, distance_km), 5),
        "ride_time_min": round(max(0.1, float(ride)), 3),
        "headway_min": headway,
        "expected_wait_min": round(headway / 2.0, 2),
        "service_status": service_status,
        "direction": direction,
    }
    service_edges.append(record)


def _nearest_district_node(
    nodes: dict[str, dict[str, Any]],
    district_nodes: dict[str, list[str]],
    district_id: str | None,
    point: dict[str, Any],
) -> tuple[str, float] | None:
    candidates = district_nodes.get(district_id or "", [])
    if not candidates:
        return None
    best_id, best_distance = None, math.inf
    for node_id in candidates:
        node = nodes[node_id]
        if "x" not in node or "y" not in node:
            continue
        distance = _distance(point, node)
        if distance < best_distance:
            best_id, best_distance = node_id, distance
    if best_id is None:
        return None
    return best_id, best_distance


def _access_edge(
    edges: list[dict[str, Any]],
    *,
    edge_id: str,
    first: str,
    second: str,
    length_km: float,
    name: str,
    name_en: str,
    source: str,
) -> None:
    if length_km < -1e-9:
        raise IntegratedMultimodalRoutingError(f"Negative walking connector length: {edge_id}")
    edges.append({
        "id": edge_id,
        "from": first,
        "to": second,
        "edge_type": "walking_access",
        "mode": "walk",
        "length_km": round(max(0.0, length_km), 6),
        "name": name,
        "name_en": name_en,
        "source": source,
    })


def _attach_stop_to_segment(
    stop_id: str,
    stop_name: str,
    stop_name_en: str,
    node_id: str,
    fraction: float,
    walking_offset_km: float,
    segment: dict[str, Any],
    access_edges: list[dict[str, Any]],
    prefix: str,
) -> bool:
    length = float(segment.get("length_km", 0))
    fraction = min(1.0, max(0.0, float(fraction)))
    common = f"دسترسی پیاده به {stop_name}"
    for suffix, endpoint, partial in (
        ("a", segment["from"], length * fraction),
        ("b", segment["to"], length * (1.0 - fraction)),
    ):
        _access_edge(
            access_edges,
            edge_id=f"{prefix}_{stop_id}_{suffix}",
            first=node_id,
            second=endpoint,
            length_km=partial + max(0.0, walking_offset_km),
            name=common,
            name_en=f"Walk to {stop_name_en}",
            source="stop_to_existing_street_frontage",
        )
    return True


def _station_transfers(
    nodes: dict[str, dict[str, Any]],
    station_ids: list[str],
    access_edges: list[dict[str, Any]],
    max_walk_km: float = 0.25,
) -> int:
    """Connect nearby stations on different lines with explicit walking transfers."""
    cell_size = max_walk_km
    buckets: dict[tuple[int, int], list[str]] = {}
    count = 0
    for station_id in station_ids:
        station = nodes[station_id]
        x, y = float(station["x"]), float(station["y"])
        cell = (math.floor(x / cell_size), math.floor(y / cell_size))
        candidates: list[str] = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                candidates.extend(buckets.get((cell[0] + dx, cell[1] + dy), []))
        for other_id in candidates:
            other = nodes[other_id]
            if station.get("line_id") == other.get("line_id"):
                continue
            distance = _distance(station, other)
            if distance <= max_walk_km + 1e-9:
                _access_edge(
                    access_edges,
                    edge_id=f"station_transfer_{other_id}_{station_id}",
                    first=other_id,
                    second=station_id,
                    length_km=distance,
                    name=f"تعویض پیادهٔ {other['name']} به {station['name']}",
                    name_en=f"Walk transfer {other.get('name_en', other_id)} to {station.get('name_en', station_id)}",
                    source="nearby_station_transfer",
                )
                count += 1
        buckets.setdefault(cell, []).append(station_id)
    return count


def _route_stop_times(route: dict[str, Any], direction: str) -> list[dict[str, Any]]:
    leg = route.get(direction) or {}
    rows = leg.get("stop_timing") or []
    if rows:
        return rows
    return []


def _add_ordered_bus_services(
    service_edges: list[dict[str, Any]],
    routes: list[dict[str, Any]],
    bus_node_ids: dict[str, str],
) -> int:
    added = 0
    for route in routes:
        line_id = route["id"]
        schedule = route.get("schedule")
        stop_ids = list(route.get("stop_ids", []))
        if len(stop_ids) < 2:
            continue
        directions = [("outbound", stop_ids)]
        if route.get("inbound"):
            directions.append(("inbound", list(reversed(stop_ids))))
        for direction, ordered_ids in directions:
            timing = _route_stop_times(route, direction)
            timing_by_id = {row["stop_id"]: row for row in timing}
            for index, (first_id, second_id) in enumerate(zip(ordered_ids, ordered_ids[1:])):
                first_node, second_node = bus_node_ids.get(first_id), bus_node_ids.get(second_id)
                if first_node is None or second_node is None:
                    continue
                first_time = timing_by_id.get(first_id, {}).get("routing_time_from_origin_min")
                second_time = timing_by_id.get(second_id, {}).get("routing_time_from_origin_min")
                first_distance = timing_by_id.get(first_id, {}).get("distance_from_origin_km")
                second_distance = timing_by_id.get(second_id, {}).get("distance_from_origin_km")
                ride_time = None
                distance = 0.0
                if first_time is not None and second_time is not None:
                    ride_time = abs(float(second_time) - float(first_time))
                if first_distance is not None and second_distance is not None:
                    distance = abs(float(second_distance) - float(first_distance))
                if distance <= 1e-8:
                    ride_time = None
                _append_service_edge(
                    service_edges,
                    line_id=line_id,
                    line_name=route.get("name", line_id),
                    line_name_en=route.get("en", route.get("name", line_id)),
                    mode=route.get("service", route.get("mode", route.get("vehicle_type", "bus"))),
                    first=first_node,
                    second=second_node,
                    distance_km=distance,
                    schedule=schedule,
                    fallback_speed_kmh=28.0,
                    fallback_headway_min=15.0,
                    running_time_min=ride_time,
                    service_status=route.get("status", "planned"),
                    direction=direction,
                )
                added += 1
    return added


def load_paradise_integrated_multimodal_network(
    repository_root: str | Path,
    integrated_network: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Join streets, metro, tram, BRT, buses, rail, regional services and vapur."""
    root = Path(repository_root).expanduser().resolve()
    integrated = integrated_network or load_paradise_integrated_metropolitan_network(root)
    detailed = load_paradise_detailed_transport(root)
    transit = _read(root / "data/world/cities/paradise_transit_network.json")
    transport = _read(root / "data/world/cities/paradise_transport_masterplan.json")
    expansion_geometry = load_paradise_5300_transit_geometry(root)

    nodes = {key: dict(value) for key, value in integrated["node_by_id"].items()}
    access_edges: list[dict[str, Any]] = []
    service_edges: list[dict[str, Any]] = []
    district_nodes: dict[str, list[str]] = {}
    for node_id, node in nodes.items():
        for district_id in node.get("district_ids", []):
            district_nodes.setdefault(district_id, []).append(node_id)
        district_id = node.get("district_id")
        if district_id:
            district_nodes.setdefault(district_id, []).append(node_id)

    station_by_id: dict[str, dict[str, Any]] = {}
    for station in [*transit.get("station_registry", []), *expansion_geometry["station_registry"]]:
        node = {
            "id": station["id"], "node_type": "transit_station",
            "name": station["name"], "name_en": station["name_en"],
            "x": float(station["x"]), "y": float(station["y"]),
            "district_id": station["district_id"], "line_id": station["line_id"],
            "service": station["service"],
            "route_distance_from_origin_km": station.get("route_distance_from_origin_km"),
            "access_design": dict(station.get("access_design", {})),
        }
        _add_node(nodes, node)
        station_by_id[node["id"]] = node
        segment = integrated["road_by_id"].get(station.get("source_segment_id"))
        if segment is not None:
            _attach_stop_to_segment(
                station["id"], station["name"], station["name_en"], station["id"],
                station.get("segment_fraction", 0), 0.0, segment,
                access_edges, "station_walk_access",
            )
        else:
            nearest = _nearest_district_node(
                nodes, district_nodes, station.get("district_id"), station
            )
            if nearest and nearest[1] <= 2.5:
                _access_edge(
                    access_edges,
                    edge_id=f"station_walk_access_{station['id']}",
                    first=station["id"], second=nearest[0],
                    length_km=nearest[1],
                    name=f"دسترسی پیاده به {station['name']}",
                    name_en=f"Walk access to {station['name_en']}",
                    source="nearest_district_street_node",
                )

    bus_node_ids: dict[str, str] = {}
    stop_registry = detailed["bus_stop_registry"]
    for stop in stop_registry:
        facility_id = stop["facility_id"]
        node_id = f"bus_stop_{facility_id}"
        bus_node_ids[facility_id] = node_id
        node = {
            "id": node_id, "node_type": "city_bus_stop",
            "name": stop["facility_id"], "name_en": stop["facility_id"],
            "facility_id": facility_id,
            "x": float(stop["x"]), "y": float(stop["y"]),
            "district_id": stop.get("municipal_district_id"),
            "access_design": {
                "step_free_boarding": True,
                "audible_route_announcements": True,
                "screen_reader_timetables": True,
            },
        }
        _add_node(nodes, node)
        segment = integrated["road_by_id"].get(stop.get("street_segment_id"))
        if segment is not None:
            _attach_stop_to_segment(
                facility_id, facility_id, facility_id, node_id,
                stop.get("segment_fraction", 0),
                float(stop.get("walking_access_distance_km", 0)),
                segment, access_edges, "bus_stop_walk_access",
            )
        else:
            nearest = _nearest_district_node(
                nodes, district_nodes, stop.get("municipal_district_id"), stop
            )
            if nearest and nearest[1] <= 2.5:
                _access_edge(
                    access_edges,
                    edge_id=f"bus_stop_walk_access_{facility_id}",
                    first=node_id, second=nearest[0], length_km=nearest[1],
                    name=f"دسترسی پیاده به توقفگاه {facility_id}",
                    name_en=f"Walk access to bus stop {facility_id}",
                    source="nearest_district_street_node",
                )

    pier_nodes: dict[str, dict[str, Any]] = {}
    for pier in transport.get("systems", {}).get("vapur", {}).get("piers", []):
        point = pier.get("coordinates_km") or {}
        node = {
            "id": pier["id"], "node_type": "vapur_pier",
            "name": pier["name"], "name_en": pier.get("en", pier["name"]),
            "x": float(point["x"]), "y": float(point["y"]),
            "district_id": pier.get("district_id"),
            "shore": pier.get("shore"), "sector": pier.get("sector"),
            "access_design": {"step_free_pier_access": True, "audible_departure_announcements": True},
        }
        _add_node(nodes, node)
        pier_nodes[node["id"]] = node
        nearest = _nearest_district_node(
            nodes, district_nodes, pier.get("district_id"), point
        )
        if nearest and nearest[1] <= 2.5:
            _access_edge(
                access_edges,
                edge_id=f"pier_walk_access_{pier['id']}",
                first=pier["id"], second=nearest[0], length_km=nearest[1],
                name=f"دسترسی پیاده به {pier['name']}",
                name_en=f"Walk access to {node['name_en']}",
                source="nearest_waterfront_street_node",
            )

    # Keep pedestrians off expressway carriageways while still connecting the
    # capital's walkable street network to each regional rail/bus gateway.
    gateway_walk_count = 0
    for edge in integrated["road_segments"]:
        if edge.get("alignment_type") != "existing_city_graph_reference":
            continue
        first, second = edge["from"], edge["to"]
        if first not in nodes or second not in nodes:
            raise IntegratedMultimodalRoutingError(
                f"Gateway pedestrian access references an unknown node: {edge['id']}"
            )
        _access_edge(
            access_edges,
            edge_id=f"gateway_pedestrian_access_{edge['id']}",
            first=first,
            second=second,
            length_km=float(edge["length_km"]),
            name=f"مسیر پیادهٔ دسترسی به {nodes[second].get('name', second)}",
            name_en=f"Pedestrian access path to {nodes[second].get('name_en', second)}",
            source="separate_gateway_pedestrian_access_not_expressway_carriageway",
        )
        gateway_walk_count += 1
    if gateway_walk_count != 8:
        raise IntegratedMultimodalRoutingError(
            f"Expected eight pedestrian gateway access links, got {gateway_walk_count}"
        )

    transfer_count = _station_transfers(nodes, list(station_by_id), access_edges)
    high_capacity_schedule = {
        row["id"]: row.get("schedule") for row in detailed["high_capacity_lines"]
    }
    high_capacity_schedule.update({
        row["id"]: row.get("schedule") for row in expansion_geometry["high_capacity_routes"]
    })
    for route in [*transit.get("high_capacity_routes", []), *expansion_geometry["high_capacity_routes"]]:
        station_ids = list(route.get("station_ids", []))
        line_id = route["id"]
        schedule = high_capacity_schedule.get(line_id)
        for first_id, second_id in zip(station_ids, station_ids[1:]):
            first, second = station_by_id.get(first_id), station_by_id.get(second_id)
            if first is None or second is None:
                continue
            first_chainage = first.get("route_distance_from_origin_km")
            second_chainage = second.get("route_distance_from_origin_km")
            length = (abs(float(second_chainage) - float(first_chainage))
                      if first_chainage is not None and second_chainage is not None
                      else _distance(first, second))
            _append_service_edge(
                service_edges,
                line_id=line_id, line_name=route["name"], line_name_en=route.get("en", route["name"]),
                mode=route.get("service", "metro"), first=first_id, second=second_id,
                distance_km=length, schedule=schedule, fallback_speed_kmh=40.0,
                fallback_headway_min=8.0, service_status=route.get("status", "planned"),
            )

    bus_route_groups = (
        ("city_bus", detailed["city_bus_lines"]),
        ("electric_bus", detailed["electric_bus_lines"]),
        ("urban_minibus", detailed["urban_minibus_lines"]),
        ("tourist_bus", detailed["tourist_bus_lines"]),
    )
    bus_service_edge_count = 0
    for _, routes in bus_route_groups:
        bus_service_edge_count += _add_ordered_bus_services(service_edges, routes, bus_node_ids)

    regional_schedule: dict[str, dict[str, Any]] = {}
    for collection in (
        "regional_rail_lines", "regional_bus_lines",
    ):
        for line in detailed.get(collection, []):
            regional_schedule[line["id"]] = line.get("schedule") or {}
    regional_modes = {}
    for line in integrated.get("transit_lines", []):
        regional_modes[line["id"]] = line
    for leg in integrated.get("transit_legs", []):
        line = regional_modes.get(leg["route_id"], {})
        mode = leg.get("mode", line.get("mode", "regional_bus"))
        fallback = {
            "commuter_rail": (70.0, 12.0),
            "express_regional_bus": (45.0, 15.0),
            "regional_bus": (35.0, 20.0),
            "rural_minibus": (25.0, 30.0),
        }.get(mode, (30.0, 20.0))
        _append_service_edge(
            service_edges,
            line_id=leg["route_id"],
            line_name=leg.get("route_name", line.get("name", leg["route_id"])),
            line_name_en=leg.get("route_name_en", line.get("name_en", leg["route_id"])),
            mode=mode, first=leg["from"], second=leg["to"],
            distance_km=float(leg["length_km"]),
            schedule=regional_schedule.get(leg["route_id"]),
            fallback_speed_kmh=fallback[0], fallback_headway_min=fallback[1],
            service_status=leg.get("service_status", "planned"),
        )

    integrated_regional_ids = set(regional_modes)
    extra_rail_count = 0
    for route in detailed["regional_rail_lines"]:
        line_id = route["id"]
        if line_id in integrated_regional_ids:
            continue
        stop_ids = list(route.get("stop_ids", route.get("station_ids", [])))
        if len(stop_ids) < 2 or any(stop_id not in nodes for stop_id in stop_ids):
            continue
        schedule = route.get("schedule")
        distance = float(route.get("route_length_km", route.get("estimated_corridor_length_km", 0)) or 0)
        leg_distance = distance / (len(stop_ids) - 1) if distance else 0.0
        for first_id, second_id in zip(stop_ids, stop_ids[1:]):
            _append_service_edge(
                service_edges,
                line_id=line_id, line_name=route.get("name", line_id),
                line_name_en=route.get("en", route.get("name", line_id)),
                mode="commuter_rail", first=first_id, second=second_id,
                distance_km=leg_distance, schedule=schedule,
                fallback_speed_kmh=70.0, fallback_headway_min=12.0,
                service_status=route.get("status", "planned"),
            )
        extra_rail_count += 1

    vapur_count = 0
    for route in detailed["vapur_lines"]:
        line_id = route["id"]
        schedule = route.get("schedule")
        for section in route.get("pier_sections", []):
            first, second = section["from_pier_id"], section["to_pier_id"]
            if first not in pier_nodes or second not in pier_nodes:
                continue
            _append_service_edge(
                service_edges,
                line_id=line_id, line_name=route.get("name", line_id),
                line_name_en=route.get("en", route.get("name", line_id)),
                mode="vapur", first=first, second=second,
                distance_km=float(section.get("length_km", 0)),
                schedule=schedule, fallback_speed_kmh=30.0, fallback_headway_min=20.0,
                service_status=route.get("status", "planned"),
            )
            vapur_count += 1

    # District feeder shuttles bridge every municipal district hub to its
    # nearest same-bank high-capacity interchange. These are passenger-graph
    # services; their alignments remain schematic until local feeder streets
    # and neighborhood stop coordinates are surveyed/generated.
    district_hubs_by_id = {
        node.get("district_id"): node
        for node in nodes.values()
        if node.get("node_type") == "municipal_district_hub" and node.get("district_id")
    }
    district_side = {
        district_id: hub.get("side")
        for district_id, hub in district_hubs_by_id.items()
    }
    feeder_line_registry: list[dict[str, Any]] = []
    for sequence, (district_id, hub) in enumerate(sorted(district_hubs_by_id.items()), start=1):
        same_bank = [
            station for station in station_by_id.values()
            if district_side.get(station.get("district_id")) == hub.get("side")
        ]
        candidates = same_bank or list(station_by_id.values())
        if not candidates:
            raise IntegratedMultimodalRoutingError(
                f"No high-capacity interchange is available for feeder district {district_id}"
            )
        interchange = min(
            candidates,
            key=lambda station: (_distance(hub, station), station["id"]),
        )
        # The factor is a planning allowance for street-following distance,
        # not a claim that a surveyed road alignment already exists.
        straight_km = _distance(hub, interchange)
        route_km = max(0.25, straight_km * 1.30)
        line_id = f"FDR{sequence:03d}"
        peak_headway, offpeak_headway = 8, 12
        speed_kmh, recovery_min = 22.0, 5.0
        one_way_min = route_km / speed_kmh * 60.0 + 0.5
        cycle_min = one_way_min * 2.0 + recovery_min * 2.0
        in_service = math.ceil(cycle_min / peak_headway)
        reserve = max(1, math.ceil(in_service * 0.15))
        schedule = {
            "line_id": line_id,
            "one_way_running_time_min": round(one_way_min, 1),
            "cycle_time_min": round(cycle_min, 1),
            "peak_headway_min": peak_headway,
            "offpeak_headway_min": offpeak_headway,
            "peak_vehicles_in_service": in_service,
            "reserve_vehicles": reserve,
            "peak_fleet_total": in_service + reserve,
            "average_operating_speed_kmh": speed_kmh,
            "dwell_per_intermediate_stop_min": 0.5,
        }
        _append_service_edge(
            service_edges,
            line_id=line_id,
            line_name=f"خط فیدر ناحیه {sequence:02d}",
            line_name_en=f"District {sequence:02d} Feeder Shuttle",
            mode="feeder_bus",
            first=hub["id"],
            second=interchange["id"],
            distance_km=route_km,
            schedule=schedule,
            fallback_speed_kmh=speed_kmh,
            fallback_headway_min=peak_headway,
            service_status="planned",
        )
        feeder_line_registry.append({
            "id": line_id,
            "district_id": district_id,
            "name": f"خط فیدر ناحیه {sequence:02d}",
            "name_en": f"District {sequence:02d} Feeder Shuttle",
            "mode": "feeder_bus",
            "stop_ids": [hub["id"], interchange["id"]],
            "origin_hub_id": hub["id"],
            "interchange_station_id": interchange["id"],
            "interchange_mode": interchange.get("service"),
            "route_length_km": round(route_km, 4),
            "schedule": schedule,
            "vehicle_type": "low-floor 8-10 metre feeder bus or accessible minibus",
            "vehicle_capacity_passengers": 45,
            "accessibility": {
                "step_free_boarding": True,
                "wheelchair_space": True,
                "audible_stop_announcements": True,
                "tactile_stop_identification": True,
                "screen_reader_timetables": True,
            },
            "geometry_status": "schematic_hub_to_interchange_link_pending_neighborhood_feeder_street_geometry",
        })

    for edge in access_edges + service_edges:
        if edge["from"] not in nodes or edge["to"] not in nodes:
            raise IntegratedMultimodalRoutingError(
                f"Multimodal edge {edge['id']} references a missing node"
            )

    adjacency: dict[str, list[dict[str, Any]]] = {node_id: [] for node_id in nodes}
    for road in integrated["road_segments"]:
        if "walk" not in road.get("allowed_modes", []):
            continue
        edge = {
            "id": road["id"],
            "from": road["from"], "to": road["to"],
            "edge_type": "walk", "mode": "walk",
            "length_km": float(road["length_km"]),
            "name": road.get("name", road["id"]),
            "name_en": road.get("name_en", road["id"]),
            "source": road.get("source_graph", "street_graph"),
        }
        adjacency[edge["from"]].append(edge)
        reverse = {**edge, "from": edge["to"], "to": edge["from"], "direction": "reverse"}
        adjacency[reverse["from"]].append(reverse)
    for edge in access_edges:
        adjacency[edge["from"]].append(edge)
        adjacency[edge["to"]].append({
            **edge, "from": edge["to"], "to": edge["from"], "direction": "reverse",
        })
    for edge in service_edges:
        adjacency[edge["from"]].append(edge)
        adjacency[edge["to"]].append({
            **edge, "from": edge["to"], "to": edge["from"], "direction": "reverse",
        })

    line_ids = {edge["line_id"] for edge in service_edges}
    return {
        "status": "integrated_capital_and_periphery_multimodal_passenger_graph",
        "integrated_network": integrated,
        "nodes": list(nodes.values()),
        "node_by_id": nodes,
        "adjacency": adjacency,
        "access_edges": access_edges,
        "service_edges": service_edges,
        "service_line_ids": sorted(line_ids),
        "feeder_line_registry": feeder_line_registry,
        "line_stop_sequences": {
            **{
                row["id"]: list(row.get("station_ids", []))
                for row in transit.get("high_capacity_routes", [])
            },
            **{
                row["id"]: list(row.get("station_ids", []))
                for row in expansion_geometry["high_capacity_routes"]
            },
            **{
                row["id"]: list(row.get("stop_ids", []))
                for row in feeder_line_registry
            },
            **{
                row["id"]: list(row.get("stop_ids", []))
                for row in integrated.get("transit_lines", [])
            },
            **{
                row["id"]: list(row.get("stop_ids", []))
                for collection in ("city_bus_lines", "electric_bus_lines", "urban_minibus_lines", "tourist_bus_lines", "regional_rail_lines", "regional_bus_lines", "vapur_lines")
                for row in detailed.get(collection, [])
            },
        },
        "summary": {
            "road_node_count": len(integrated["node_by_id"]),
            "total_node_count": len(nodes),
            "urban_high_capacity_station_count": len(transit.get("station_registry", [])),
            "expansion_high_capacity_station_count": len(expansion_geometry["station_registry"]),
            "total_high_capacity_station_count": len(station_by_id),
            "feeder_line_count": len(feeder_line_registry),
            "feeder_district_coverage_count": len({row["district_id"] for row in feeder_line_registry}),
            "feeder_interchange_count": len({row["interchange_station_id"] for row in feeder_line_registry}),
            "city_bus_stop_count": len(bus_node_ids),
            "vapur_pier_count": len(pier_nodes),
            "regional_transit_line_count": len(regional_modes),
            "urban_high_capacity_line_count": len(transit.get("high_capacity_routes", [])),
            "expansion_high_capacity_line_count": len(expansion_geometry["high_capacity_routes"]),
            "total_high_capacity_line_count": len(high_capacity_schedule),
            "expansion_district_hub_count": len(expansion_geometry["district_hubs"]),
            "city_bus_line_count": len(detailed["city_bus_lines"]),
            "electric_bus_line_count": len(detailed["electric_bus_lines"]),
            "urban_minibus_line_count": len(detailed["urban_minibus_lines"]),
            "tourist_bus_line_count": len(detailed["tourist_bus_lines"]),
            "vapur_line_count": len(detailed["vapur_lines"]),
            "extra_regional_rail_line_count": extra_rail_count,
            "total_transit_service_line_count": len(line_ids),
            "transit_service_edge_count": len(service_edges),
            "walking_access_and_transfer_edge_count": len(access_edges),
            "station_transfer_count": transfer_count,
            "regional_gateway_pedestrian_access_count": gateway_walk_count,
            "bus_service_edge_count": bus_service_edge_count,
            "all_service_edges_have_valid_endpoints": True,
            "growth_building_destinations_available": integrated["summary"]["growth_reserve_building_count"],
            "timetable_basis": "planned_peak_headway_half_wait_and_schedule_running_time",
            "transfer_walk_limit_km": 0.25,
        },
        "policy": {
            "walking_speed_kmh": WALK_SPEED_KMH,
            "transfer_penalty_min": DEFAULT_TRANSFER_PENALTY_MIN,
            "expected_wait": "half the planned peak headway when boarding a service",
            "service_status": "planned timetable assumptions, not live dispatch",
        },
    }


def _project_on_frontage(
    point: dict[str, Any], polyline: list[list[float]],
) -> tuple[float, float, float]:
    lengths = [
        math.hypot(
            float(polyline[i + 1][0]) - float(polyline[i][0]),
            float(polyline[i + 1][1]) - float(polyline[i][1]),
        )
        for i in range(len(polyline) - 1)
    ]
    total = sum(lengths)
    if total <= 1e-12:
        raise IntegratedMultimodalRoutingError("Destination frontage has zero length")
    best_distance, best_along = math.inf, 0.0
    cumulative = 0.0
    for index, segment_length in enumerate(lengths):
        first, second = polyline[index], polyline[index + 1]
        ax, ay = float(first[0]), float(first[1])
        dx, dy = float(second[0]) - ax, float(second[1]) - ay
        denominator = dx * dx + dy * dy
        fraction = 0.0 if denominator <= 1e-15 else max(
            0.0, min(1.0, (
                (float(point["x"]) - ax) * dx
                + (float(point["y"]) - ay) * dy
            ) / denominator)
        )
        x, y = ax + fraction * dx, ay + fraction * dy
        offset = math.hypot(float(point["x"]) - x, float(point["y"]) - y)
        if offset < best_distance:
            best_distance = offset
            best_along = cumulative + fraction * segment_length
        cumulative += segment_length
    return best_along / total, best_distance, total


def _endpoint_access(
    network: dict[str, Any], destination_id: str, side: str,
) -> tuple[str, list[dict[str, Any]]]:
    destination = network["integrated_network"]["destinations_by_id"].get(destination_id)
    if destination is None:
        raise KeyError(f"Unknown multimodal address destination: {destination_id}")
    road_id = destination.get("frontage_road_id")
    frontage = network["integrated_network"]["road_by_id"].get(road_id)
    if frontage is None:
        raise IntegratedMetropolitanRoutingError(
            f"Destination {destination_id} references missing frontage {road_id}"
        )
    first, second = frontage["from"], frontage["to"]
    node_first = network["node_by_id"][first]
    node_second = network["node_by_id"][second]
    polyline = frontage.get("geometry") or [
        [float(node_first["x"]), float(node_first["y"])],
        [float(node_second["x"]), float(node_second["y"])],
    ]
    fraction, door_offset, length = _project_on_frontage(destination["location"], polyline)
    anchor_id = f"__address_anchor__{side}__{destination_id}"
    edges = []
    for suffix, endpoint, partial in (
        ("a", first, length * fraction),
        ("b", second, length * (1.0 - fraction)),
    ):
        edges.append({
            "id": f"address_walk_{side}_{destination_id}_{suffix}",
            "from": anchor_id, "to": endpoint,
            "edge_type": "walking_access", "mode": "walk",
            "length_km": round(partial + door_offset, 6),
            "name": f"دسترسی پیاده به {destination['name']}",
            "name_en": f"Walk access to {destination['name_en']}",
            "source": "building_frontage_and_entrance_access",
        })
    return anchor_id, edges


def _route_node_name(network: dict[str, Any], node_id: str) -> str:
    return network["node_by_id"].get(node_id, {}).get("name", node_id)


def find_paradise_multimodal_destination_by_address(
    network: dict[str, Any],
    settlement_id: str,
    street_name: str,
    house_number: int | str,
) -> dict[str, Any]:
    """Resolve a building, parcel or facility by settlement-local street address."""
    return find_paradise_destination_by_address(
        network["integrated_network"], settlement_id, street_name, house_number
    )


def find_paradise_multimodal_route(
    network: dict[str, Any],
    origin_id: str,
    destination_id: str,
    *,
    transfer_penalty_min: float = DEFAULT_TRANSFER_PENALTY_MIN,
) -> dict[str, Any]:
    """Find a screen-reader-ready walk/transit route between any two graph nodes or addresses."""
    if transfer_penalty_min < 0:
        raise ValueError("Transfer penalty cannot be negative")
    adjacency = network["adjacency"]
    virtual_access: dict[str, list[dict[str, Any]]] = {}
    endpoint_names: dict[str, str] = {}
    start_id = origin_id
    end_id = destination_id

    if start_id not in network["node_by_id"]:
        start_id, edges = _endpoint_access(network, origin_id, "origin")
        virtual_access[start_id] = edges
        endpoint_names[start_id] = network["integrated_network"]["destinations_by_id"][origin_id]["name"]
    if end_id not in network["node_by_id"]:
        end_id, edges = _endpoint_access(network, destination_id, "destination")
        virtual_access[end_id] = edges
        endpoint_names[end_id] = network["integrated_network"]["destinations_by_id"][destination_id]["name"]

    # Register both directions so routes can leave an origin building and enter a
    # destination building through its frontage without copying the full graph.
    for anchor_id, anchor_edges in list(virtual_access.items()):
        for edge in list(anchor_edges):
            virtual_access.setdefault(edge["to"], []).append({
                **edge, "from": edge["to"], "to": anchor_id,
                "id": f'{edge["id"]}_reverse',
            })

    if start_id not in network["node_by_id"] and start_id not in virtual_access:
        raise KeyError(f"Unknown route origin: {origin_id}")
    if end_id not in network["node_by_id"] and end_id not in virtual_access:
        raise KeyError(f"Unknown route destination: {destination_id}")
    if start_id == end_id:
        return {
            "origin_id": origin_id, "destination_id": destination_id,
            "steps": [], "duration_min": 0.0, "distance_km": 0.0,
            "transfer_count": 0, "boardings": 0, "route_status": "already_at_destination",
        }

    def outgoing(node_id: str) -> list[dict[str, Any]]:
        return list(adjacency.get(node_id, [])) + list(virtual_access.get(node_id, []))

    start_state = (start_id, None)
    best: dict[tuple[str, str | None], float] = {start_state: 0.0}
    previous: dict[
        tuple[str, str | None],
        tuple[tuple[str, str | None], dict[str, Any], float, float, int],
    ] = {}
    pending: list[tuple[float, str, str]] = [(0.0, start_id, "")]
    final_state: tuple[str, str | None] | None = None

    while pending:
        cost, current, service_marker = heapq.heappop(pending)
        last_service = service_marker or None
        state = (current, last_service)
        if cost > best.get(state, math.inf) + 1e-9:
            continue
        if current == end_id:
            final_state = state
            break
        for edge in outgoing(current):
            if edge["edge_type"] in {"walk", "walking_access"}:
                length = float(edge.get("length_km", 0))
                walk_minutes = length * 60.0 / WALK_SPEED_KMH
                transfer_minutes = transfer_penalty_min if last_service else 0.0
                candidate = cost + walk_minutes + transfer_minutes
                next_service = None
                wait_minutes = 0.0
                ride_minutes = 0.0
                transfer_increment = 1 if last_service else 0
            else:
                line_id = edge["line_id"]
                wait_minutes = float(edge.get("expected_wait_min", 0)) if line_id != last_service else 0.0
                transfer_minutes = transfer_penalty_min if last_service and line_id != last_service else 0.0
                ride_minutes = float(edge.get("ride_time_min", 0))
                walk_minutes = 0.0
                candidate = cost + wait_minutes + transfer_minutes + ride_minutes
                next_service = line_id
                transfer_increment = 1 if last_service and line_id != last_service else 0
            next_state = (edge["to"], next_service)
            if candidate + 1e-9 < best.get(next_state, math.inf):
                best[next_state] = candidate
                previous[next_state] = (
                    state, edge, walk_minutes + ride_minutes, wait_minutes + transfer_minutes,
                    transfer_increment,
                )
                heapq.heappush(pending, (candidate, edge["to"], next_service or ""))

    if final_state is None:
        raise IntegratedMultimodalRoutingError(
            f"No multimodal passenger route from {origin_id!r} to {destination_id!r}"
        )

    records = []
    state = final_state
    total_walk = total_ride = total_wait = 0.0
    transfers = boardings = 0
    while state != start_state:
        prior_state, edge, travel, wait, transfer_increment = previous[state]
        records.append(edge)
        if edge["edge_type"] in {"walk", "walking_access"}:
            total_walk += travel
        else:
            total_ride += travel
            if edge["line_id"] != prior_state[1]:
                boardings += 1
        total_wait += wait
        transfers += transfer_increment
        state = prior_state
    records.reverse()

    steps = []
    for edge in records:
        if edge["edge_type"] in {"walk", "walking_access"}:
            length = float(edge.get("length_km", 0))
            steps.append({
                "step_number": len(steps) + 1, "kind": "walk",
                "from_name": _route_node_name(network, edge["from"]),
                "to_name": _route_node_name(network, edge["to"]),
                "instruction": edge.get("name", "پیاده‌روی تا نقطهٔ بعدی"),
                "instruction_en": edge.get("name_en", "Walk to the next point"),
                "distance_km": round(length, 4),
                "duration_min": round(length * 60.0 / WALK_SPEED_KMH, 2),
                "source": edge.get("source"),
            })
        else:
            steps.append({
                "step_number": len(steps) + 1, "kind": "transit",
                "line_id": edge["line_id"], "line_name": edge["line_name"],
                "line_name_en": edge["line_name_en"], "mode": edge["mode"],
                "from_name": _route_node_name(network, edge["from"]),
                "to_name": _route_node_name(network, edge["to"]),
                "distance_km": round(float(edge.get("distance_km", 0)), 4),
                "ride_time_min": round(float(edge.get("ride_time_min", 0)), 2),
                "expected_wait_min": round(float(edge.get("expected_wait_min", 0)), 2),
                "service_status": edge.get("service_status", "planned"),
            })

    unique_lines = []
    for edge in records:
        if edge["edge_type"] == "transit_service" and edge["line_id"] not in unique_lines:
            unique_lines.append(edge["line_id"])
    return {
        "origin_id": origin_id, "destination_id": destination_id,
        "origin_name": endpoint_names.get(start_id, _route_node_name(network, start_id)),
        "destination_name": endpoint_names.get(end_id, _route_node_name(network, end_id)),
        "steps": steps,
        "duration_min": round(best[final_state], 2),
        "walking_duration_min": round(total_walk, 2),
        "in_vehicle_duration_min": round(total_ride, 2),
        "expected_wait_and_transfer_min": round(total_wait, 2),
        "walking_distance_km": round(sum(
            float(edge.get("length_km", 0))
            for edge in records if edge["edge_type"] in {"walk", "walking_access"}
        ), 4),
        "transit_distance_km": round(sum(
            float(edge.get("distance_km", 0))
            for edge in records if edge["edge_type"] == "transit_service"
        ), 4),
        "transfer_count": max(0, boardings - 1),
        "boardings": boardings,
        "line_ids": unique_lines,
        "route_status": "connected_multimodal_route",
        "screen_reader_ready": True,
        "service_basis": "planned headways and calculated running times, not live departures",
    }
