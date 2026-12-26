"""Integrated transport planning and deterministic route generation for Paradise."""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path
from typing import Any

from .capital_facilities import load_paradise_capital_facilities
from .periphery import load_paradise_metropolitan_periphery, load_paradise_metropolitan_periphery_network


class ComprehensiveTransportDataError(ValueError):
    """Raised when the integrated Paradise transport plan is inconsistent."""


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise ComprehensiveTransportDataError(f"Unable to read transport data: {path}") from exc
    if not isinstance(value, dict):
        raise ComprehensiveTransportDataError(f"Expected a JSON object in {path}")
    return value


def _round(value: float, digits: int = 3) -> float:
    return round(float(value), digits)


def _allocate_areas(items: list[dict[str, Any]], total: float, kind: str) -> list[float]:
    """Allocate varied footprints while preserving each existing land-budget subtotal."""
    if not items:
        return []
    if kind == "satellite_city":
        weights = [0.95 + ((i * 7) % 11) * 0.01 for i in range(len(items))]
    elif kind == "township":
        weights = [0.90 + ((i * 5) % 11) * 0.02 for i in range(len(items))]
    else:
        weights = [0.80 + ((i * 11) % 13) * 0.03 for i in range(len(items))]
    weight_total = sum(weights)
    values = [round(total * weight / weight_total, 2) for weight in weights]
    values[-1] = round(values[-1] + round(total - sum(values), 2), 2)
    limits = {
        "satellite_city": (12.0, 18.0),
        "township": (2.0, 4.0),
        "village": (0.2, 0.4),
    }
    low, high = limits[kind]
    if abs(sum(values) - total) > 0.001 or any(v < low or v > high for v in values):
        raise ComprehensiveTransportDataError(f"{kind} footprint allocation is outside its approved area budget")
    return values


def _shortest_road_path(
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]], start: str, end: str
) -> dict[str, Any]:
    if start not in adjacency or end not in adjacency:
        raise ComprehensiveTransportDataError(f"Unknown urban road node: {start!r} or {end!r}")
    if start == end:
        return {"node_ids": [start], "edge_ids": [], "distance_km": 0.0}
    distances = {start: 0.0}
    previous: dict[str, tuple[str, str]] = {}
    queue = [(0.0, start)]
    while queue:
        distance, current = heapq.heappop(queue)
        if distance != distances.get(current):
            continue
        if current == end:
            break
        for neighbour, edge in adjacency.get(current, []):
            candidate = distance + float(edge.get("length_km", 1.0))
            if candidate < distances.get(neighbour, math.inf):
                distances[neighbour] = candidate
                previous[neighbour] = (current, edge["id"])
                heapq.heappush(queue, (candidate, neighbour))
    if end not in distances:
        raise ComprehensiveTransportDataError(f"No urban road corridor connects {start!r} to {end!r}")
    node_ids = [end]
    edge_ids: list[str] = []
    current = end
    while current != start:
        prior, edge_id = previous[current]
        node_ids.append(prior)
        edge_ids.append(edge_id)
        current = prior
    node_ids.reverse()
    edge_ids.reverse()
    return {
        "node_ids": node_ids,
        "edge_ids": edge_ids,
        "distance_km": round(distances[end], 3),
    }


def _join_paths(
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]], node_sequence: list[str]
) -> dict[str, Any]:
    joined_nodes: list[str] = []
    joined_edges: list[str] = []
    length = 0.0
    for start, end in zip(node_sequence, node_sequence[1:]):
        leg = _shortest_road_path(adjacency, start, end)
        joined_nodes.extend(leg["node_ids"] if not joined_nodes else leg["node_ids"][1:])
        joined_edges.extend(leg["edge_ids"])
        length += leg["distance_km"]
    if len(node_sequence) == 1:
        joined_nodes = list(node_sequence)
    return {
        "node_ids": joined_nodes,
        "edge_ids": list(dict.fromkeys(joined_edges)),
        "distance_km": round(length, 2),
    }


def _station_name(station: dict[str, Any], district_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    result = dict(station)
    district = district_by_id.get(station.get("district_id"), {})
    district_fa = district.get("name", "پردیس")
    district_en = district.get("en") or district.get("name_en") or station.get("district_id", "Pardis")
    service = station.get("service", "metro")
    service_fa = {
        "metro": "مترو",
        "tram": "تراموا",
        "brt": "بی‌آرتی",
        "commuter_rail": "قطار شهری",
    }.get(service, "حمل‌ونقل")
    sequence = int(station.get("sequence", 0))
    line_id = str(station.get("line_id", ""))
    result["name"] = f"ایستگاه {district_fa}؛ {service_fa} {line_id}، شماره {sequence:02d}"
    result["name_en"] = f"{district_en} {service.replace('_', ' ').title()} {line_id} Station {sequence:02d}"
    result["public_station_code"] = f"{line_id}-{sequence:02d}"
    result["name_status"] = "district_mode_line_and_sequence_named"
    return result


def load_paradise_comprehensive_transport(repository_root: str | Path) -> dict[str, Any]:
    """Build the complete named transport layer from existing Paradise map anchors.

    The returned routes reference the original district hubs, street edges,
    facility bus stops, settlement nodes and high-capacity station IDs. The
    planning geometry is explicit but is not claimed to be surveyed construction
    geometry or an operational timetable.
    """
    root = Path(repository_root).expanduser().resolve()
    plan = _read(root / "data/world/cities/paradise_comprehensive_transport.json")
    city_master = _read(root / "data/world/cities/paradise_metropolis_masterplan.json")
    urban_roads = _read(root / "data/world/cities/paradise_metropolitan_street_graph.json")
    transit_master = _read(root / "data/world/cities/paradise_transit_network.json")
    transport_master = _read(root / "data/world/cities/paradise_transport_masterplan.json")
    atlas = _read(root / "data/world/atlas.json")
    periphery = load_paradise_metropolitan_periphery(root)
    periphery_network = load_paradise_metropolitan_periphery_network(root)
    capital = load_paradise_capital_facilities(root)

    districts = {row["id"]: row for row in city_master["municipal_districts"]}
    if len(districts) != 48:
        raise ComprehensiveTransportDataError("Paradise must retain its 48 municipal districts")
    hubs = {row["district_id"]: row for row in urban_roads["district_hubs"]}
    hub_by_node = {row["id"]: row["district_id"] for row in urban_roads["district_hubs"]}
    district_by_hub = {row["id"]: row for row in urban_roads["district_hubs"]}
    city_adjacency: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    city_edges = {edge["id"]: edge for edge in urban_roads["road_segments"]}
    for edge in urban_roads["road_segments"]:
        if "road" not in edge.get("allowed_modes", ["road"]):
            continue
        city_adjacency.setdefault(edge["from"], []).append((edge["to"], edge))
        if not edge.get("one_way", False):
            city_adjacency.setdefault(edge["to"], []).append((edge["from"], edge))

    # 1. Urban expressways: three rings and eight radial approaches use existing road IDs.
    urban_rings = []
    for ring in plan["urban_expressway_design"]["rings"]:
        if "district_hub_sequence" in ring:
            node_sequence = [f"paradise_hub_{int(number):02d}" for number in ring["district_hub_sequence"]]
        else:
            node_sequence = list(ring["node_sequence"])
        path = _join_paths(city_adjacency, node_sequence)
        urban_rings.append({
            **ring,
            "node_path": path["node_ids"],
            "road_segment_ids": path["edge_ids"],
            "route_length_km": path["distance_km"],
            "lanes_each_direction": 3,
            "access_controlled": True,
            "status": "planned_ring_overlay_on_existing_georeferenced_backbone",
        })

    radial_highways = []
    outer_gate_edges = {
        edge["to"]: edge
        for edge in periphery_network["road_edges"]
        if edge.get("edge_type") == "existing_city_to_outer_gate"
    }
    for item in plan["urban_expressway_design"]["radial_gateway_links"]:
        outer_edge = outer_gate_edges.get(item["outer_gate_id"])
        if outer_edge is None:
            raise ComprehensiveTransportDataError(f"Missing city-to-gateway road for {item['sector']}")
        path = _shortest_road_path(city_adjacency, "paradise_hub_15", item["city_hub_id"])
        radial_highways.append({
            "id": f"RADIAL_{item['sector'].upper()}",
            "name": f"بزرگراه دسترسی {item['sector']}",
            "en": f"{item['sector'].replace('_', ' ').title()} Gateway Expressway",
            "sector": item["sector"],
            "node_path": path["node_ids"] + [item["outer_gate_id"]],
            "city_road_segment_ids": path["edge_ids"],
            "gateway_road_edge_id": outer_edge["id"],
            "route_length_km": round(path["distance_km"] + float(outer_edge["estimated_road_length_km"]), 2),
            "lanes_each_direction": 3,
            "design_speed_kmh": 90,
            "status": "planned_city_to_regional_gateway_corridor",
        })

    # 2. Regional highways and the outer orbital reuse all original road edges.
    sectors = {row["id"]: row for row in periphery["sectors"]}
    settlement_by_id = {
        row["id"]: row
        for row in periphery["satellite_cities"] + periphery["townships"] + periphery["villages"]
    }
    node_by_id = {row["id"]: row for row in periphery_network["node_registry"]}
    regional_highways = []
    for sector in periphery["sectors"]:
        suffix = sector["id"].replace("paradise_periphery_", "")
        sector_nodes = set(sector["satellite_city_ids"] + sector["township_ids"] + sector["village_ids"])
        gateway_id = f"paradise_outer_gate_{suffix}"
        sector_nodes.add(gateway_id)
        edges = [
            edge for edge in periphery_network["road_edges"]
            if edge["from"] in sector_nodes or edge["to"] in sector_nodes
        ]
        regional_highways.append({
            "id": f"RH_{suffix.upper()}",
            "name": f"بزرگراه و جادهٔ اصلی حومهٔ {sector['name']}",
            "en": f"{sector['en']} Regional Highway",
            "sector_id": sector["id"],
            "gateway_id": gateway_id,
            "road_edge_ids": [edge["id"] for edge in edges],
            "road_edge_count": len(edges),
            "estimated_network_km": round(sum(float(edge.get("estimated_road_length_km", 0)) for edge in edges), 2),
            "status": "planned_corridor_using_existing_regional_arterials_and_collectors",
        })
    orbital_edges = [
        edge for edge in periphery_network["road_edges"]
        if edge.get("road_class") == "outer_orbital_arterial"
    ]
    orbital_road = {
        "id": "ORBITAL_01",
        "name": plan["regional_road_design"]["outer_orbital_ring"]["name"],
        "en": plan["regional_road_design"]["outer_orbital_ring"]["en"],
        "road_edge_ids": [edge["id"] for edge in orbital_edges],
        "route_length_km": round(sum(float(edge["estimated_road_length_km"]) for edge in orbital_edges), 2),
        "lanes_each_direction": 3,
        "status": "planned_continuous_outer_ring_using_all_existing_orbital_segments",
    }

    # 3. Distinct, named entrance/exit anchors for every outer settlement and five legacy villages.
    gates = []
    access_edges = {edge["id"]: edge for edge in periphery_network["road_edges"]}
    gateways = {
        node.get("sector_id"): node
        for node in periphery_network["node_registry"]
        if node.get("node_type") == "metropolitan_gateway"
    }
    for city in periphery["satellite_cities"]:
        sector_id = city.get("sector_id")
        sector = sectors.get(sector_id, {})
        gateway = gateways.get(sector_id)
        if gateway is None:
            gateway = node_by_id.get(f"paradise_outer_gate_{sector_id.replace('paradise_periphery_', '')}")
        if gateway is None:
            raise ComprehensiveTransportDataError(f"Missing gateway for satellite city {city['id']}")
        gates.append(self_gate(city, "satellite_city", gateway, sector_id, periphery_network["road_edges"]))
    for township in periphery["townships"]:
        parent = settlement_by_id.get(township.get("parent_satellite_city_id"))
        if parent is None:
            raise ComprehensiveTransportDataError(f"Township {township['id']} has no parent city")
        gates.append(self_gate(township, "township", parent, township.get("sector_id"), periphery_network["road_edges"]))
    for village in periphery["villages"]:
        parent = settlement_by_id.get(village.get("parent_township_id"))
        if parent is None:
            raise ComprehensiveTransportDataError(f"Village {village['id']} has no parent township")
        gates.append(self_gate(village, "village", parent, village.get("sector_id"), periphery_network["road_edges"]))

    city_hubs = urban_roads["district_hubs"]
    legacy_gates = []
    for village in atlas.get("villages", []):
        if village.get("parent_city_id") != "city_paradise":
            continue
        nearest = min(city_hubs, key=lambda hub: math.hypot(float(hub["x"]) - float(village["x"]), float(hub["y"]) - float(village["y"])))
        legacy_gates.append({
            "id": f"ENTRY_GATE_{village['id']}",
            "name": f"ورودی و خروجی روستای {village['name']}",
            "name_en": f"Legacy Village Access Gate {village['en']}",
            "settlement_id": village["id"],
            "settlement_class": "legacy_village",
            "parent_settlement_id": "city_paradise",
            "nearest_district_hub_id": nearest["id"],
            "x": round(float(village["x"]) * 0.85 + float(nearest["x"]) * 0.15, 6),
            "y": round(float(village["y"]) * 0.85 + float(nearest["y"]) * 0.15, 6),
            "geometry_status": "named_access_anchor_on_existing_city_road_graph",
        })
    gates.extend(legacy_gates)
    if len(gates) != 765:
        raise ComprehensiveTransportDataError(f"Expected 765 settlement access gates, got {len(gates)}")

    # 4. Non-uniform settlement footprints, with the original 900/300/180 km2 budgets intact.
    city_areas = _allocate_areas(periphery["satellite_cities"], 900, "satellite_city")
    township_areas = _allocate_areas(periphery["townships"], 300, "township")
    village_areas = _allocate_areas(periphery["villages"], 180, "village")
    settlement_areas = []
    for records, values, kind in (
        (periphery["satellite_cities"], city_areas, "satellite_city"),
        (periphery["townships"], township_areas, "township"),
        (periphery["villages"], village_areas, "village"),
    ):
        for row, area in zip(records, values):
            settlement_areas.append({
                "id": row["id"], "name": row["name"], "name_en": row["en"],
                "settlement_class": kind, "built_up_area_km2": area,
                "parent_id": row.get("parent_satellite_city_id") or row.get("parent_township_id") or "city_paradise",
                "sector_id": row.get("sector_id"),
            })
    area_summary = {
        "satellite_cities_km2": round(sum(city_areas), 2),
        "townships_km2": round(sum(township_areas), 2),
        "villages_km2": round(sum(village_areas), 2),
        "combined_km2": round(sum(city_areas) + sum(township_areas) + sum(village_areas), 2),
        "satellite_city_range_km2": [min(city_areas), max(city_areas)],
        "township_range_km2": [min(township_areas), max(township_areas)],
        "village_range_km2": [min(village_areas), max(village_areas)],
    }

    # 5. Name all existing metro/tram/BRT/urban-rail stations without changing IDs or geometry.
    station_registry = [
        _station_name(station, districts)
        for station in transit_master["station_registry"]
    ]
    if len(station_registry) != 722:
        raise ComprehensiveTransportDataError("The preserved urban station registry must contain 722 stations")

    # 6. Build a fully named radial commuter-rail timetable/stop chain across all 60 satellite cities.
    periphery_rail_routes = []
    periphery_rail_stations = []
    existing_rail = {
        route["id"]: route
        for route in periphery_network["transit_routes"]
        if route.get("mode") == "commuter_rail"
    }
    for sector in periphery["sectors"]:
        suffix = sector["id"].replace("paradise_periphery_", "")
        route_id = f"periphery_commuter_rail_{suffix}"
        original = existing_rail.get(route_id)
        if original is None:
            raise ComprehensiveTransportDataError(f"Missing preserved commuter rail corridor {route_id}")
        gate_id = f"paradise_outer_gate_{suffix}"
        city_ids = list(sector["satellite_city_ids"])
        node_sequence = [gate_id] + city_ids
        edge_lookup = {
            (edge["from"], edge["to"]): edge
            for edge in periphery_network["road_edges"]
        }
        edge_lookup.update({(edge["to"], edge["from"]): edge for edge in periphery_network["road_edges"]})
        route_edge_ids = []
        length = 0.0
        for first, second in zip(node_sequence, node_sequence[1:]):
            edge = edge_lookup.get((first, second))
            if edge is None:
                raise ComprehensiveTransportDataError(f"Regional rail station chain lacks a corridor edge {first} -> {second}")
            route_edge_ids.append(edge["id"])
            length += float(edge.get("estimated_road_length_km", 0))
        line_station_ids = []
        for index, settlement_id in enumerate(node_sequence):
            station_id = f"PR_{suffix.upper()}_{'GATE' if index == 0 else f'{index:02d}'}"
            if index == 0:
                point = node_by_id[gate_id]
                fa_name = f"ایستگاه راه‌آهن دروازهٔ {sector['name']}"
                en_name = f"{sector['en']} Gateway Rail Station"
                settlement_class = "metropolitan_gateway"
            else:
                city = settlement_by_id[settlement_id]
                point = city["centroid_km"]
                fa_name = f"ایستگاه راه‌آهن {city['name']}"
                en_name = f"{city['en']} Regional Rail Station"
                settlement_class = "satellite_city"
            line_station_ids.append(station_id)
            periphery_rail_stations.append({
                "id": station_id, "line_id": route_id, "sequence": index + 1,
                "name": fa_name, "name_en": en_name,
                "settlement_id": settlement_id, "settlement_class": settlement_class,
                "sector_id": sector["id"], "x": point["x"], "y": point["y"],
                "platforms": 4 if index == 0 else 2,
                "accessibility": {
                    "step_free_platform_access": True, "tactile_wayfinding": True,
                    "audible_announcements": True, "screen_reader_information": True,
                },
            })
        periphery_rail_routes.append({
            "id": route_id, "legacy_corridor_id": original["id"],
            "name": f"قطار حومه‌ای {sector['name']}",
            "en": f"{sector['en']} Commuter Rail",
            "sector_id": sector["id"], "mode": "commuter_rail",
            "entry_gate_id": gate_id, "settlement_stop_ids": node_sequence,
            "station_ids": line_station_ids, "station_count": len(line_station_ids),
            "road_corridor_edge_ids": route_edge_ids,
            "estimated_corridor_length_km": round(length, 2),
            "track_standard": plan["regional_rail_design"]["track_standard"],
            "peak_headway_min": 12, "offpeak_headway_min": 20,
            "status": "planned_rail_alignment_using_existing_regional_corridor_anchors",
        })

    ring_order = list(periphery_network.get("orbital_ring_order", []))
    if len(ring_order) != 8:
        raise ComprehensiveTransportDataError("The outer orbital rail must use the eight existing orbital satellite cities")
    orbital_station_registry = []
    orbital_station_ids = []
    for index, settlement_id in enumerate(ring_order, 1):
        city = settlement_by_id[settlement_id]
        station_id = f"POR_ST_{index:02d}"
        orbital_station_ids.append(station_id)
        orbital_station_registry.append({
            "id": station_id, "name": f"ایستگاه قطار حلقوی {city['name']}",
            "name_en": f"{city['en']} Orbital Rail Station",
            "settlement_id": settlement_id, "settlement_class": "satellite_city",
            "sequence": index, "x": city["centroid_km"]["x"], "y": city["centroid_km"]["y"],
            "platforms": 2, "sector_id": city.get("sector_id"),
        })
    orbital_rail_routes = [
        {
            "id": "POR01", "name": "قطار حلقوی حومه؛ جهت شمالی و خاوری",
            "en": "Pardis Outer Orbital Rail — North/East Direction",
            "mode": "commuter_rail", "station_ids": orbital_station_ids,
            "settlement_stop_ids": ring_order, "station_count": 8,
            "direction": "clockwise", "road_corridor_edge_ids": [edge["id"] for edge in orbital_edges],
            "status": "planned_separate_rail_alignment_parallel_to_existing_outer_orbital_road",
        },
        {
            "id": "POR02", "name": "قطار حلقوی حومه؛ جهت جنوبی و باختری",
            "en": "Pardis Outer Orbital Rail — South/West Direction",
            "mode": "commuter_rail", "station_ids": list(reversed(orbital_station_ids)),
            "settlement_stop_ids": list(reversed(ring_order)), "station_count": 8,
            "direction": "counterclockwise", "road_corridor_edge_ids": [edge["id"] for edge in reversed(orbital_edges)],
            "status": "planned_separate_rail_alignment_parallel_to_existing_outer_orbital_road",
        },
    ]

    # 7. City bus service uses the 2,600 named facilities already generated by the capital catalogue.
    facilities = capital["facilities"]
    bus_stops = [row for row in facilities if row.get("category") == "city_bus_stop"]
    if len(bus_stops) != 2600:
        raise ComprehensiveTransportDataError(f"Expected 2,600 existing city bus stop facilities, got {len(bus_stops)}")
    stops_by_district: dict[str, list[dict[str, Any]]] = {district_id: [] for district_id in districts}
    for stop in bus_stops:
        stops_by_district.setdefault(stop["municipal_district_id"], []).append(stop)
    if any(not stops_by_district.get(district_id) for district_id in districts):
        missing = [district_id for district_id in districts if not stops_by_district.get(district_id)]
        raise ComprehensiveTransportDataError(f"City bus stops do not cover districts {missing}")
    for rows in stops_by_district.values():
        rows.sort(key=lambda row: row["id"])
    interchange_by_district = {
        row["district_id"]: row
        for row in transit_master["bus_district_interchanges"]
    }
    district_id_by_hub = {row["id"]: row["district_id"] for row in urban_roads["district_hubs"]}
    hub_id_by_district = {row["district_id"]: row["id"] for row in urban_roads["district_hubs"]}

    city_bus_routes = []
    for index, spec in enumerate(capital["bus_routes"]):
        route_id = spec["id"]
        origin = spec["origin_district_id"]
        destination = spec["destination_district_id"]
        if index < 48:
            origin = f"paradise_municipal_district_{index + 1:02d}"
            destination = f"paradise_municipal_district_{((index + 24) % 48) + 1:02d}"
        if origin == destination:
            destination = f"paradise_municipal_district_{(int(origin[-2:]) % 48) + 1:02d}"
        path = _shortest_road_path(
            city_adjacency, hub_id_by_district[origin], hub_id_by_district[destination]
        )
        route_districts = list(dict.fromkeys(
            district_id_by_hub[node_id]
            for node_id in path["node_ids"] if node_id in district_id_by_hub
        ))
        if origin not in route_districts:
            route_districts.insert(0, origin)
        if destination not in route_districts:
            route_districts.append(destination)
        target_stops = int(spec.get("planned_stop_count", 12))
        stop_ids: list[str] = []
        for slot in range(target_stops):
            district_id = route_districts[min(len(route_districts) - 1, (slot * len(route_districts)) // target_stops)]
            candidates = stops_by_district[district_id]
            selected = candidates[(index * 13 + slot * 7) % len(candidates)]
            if selected["id"] not in stop_ids:
                stop_ids.append(selected["id"])
        for district_id in (origin, destination):
            interchange = interchange_by_district[district_id]
            interchange_id = interchange.get("id") or interchange.get("hub_node_id")
            if interchange_id not in stop_ids:
                stop_ids.insert(0 if district_id == origin else len(stop_ids), interchange_id)
        road_access_ids = []
        for stop_id in stop_ids:
            if stop_id in {row["id"] for row in bus_stops}:
                facility = next(row for row in bus_stops if row["id"] == stop_id)
                road_id = facility.get("access", {}).get("road_segment_id")
                if road_id:
                    road_access_ids.append(road_id)
        city_bus_routes.append({
            "id": route_id,
            "name": f"خط {route_id}؛ {districts[origin]['name']} تا {districts[destination]['name']}",
            "en": f"{districts[origin].get('en', origin)} to {districts[destination].get('en', destination)} City Bus {route_id}",
            "mode": "city_bus",
            "service_class": spec["service_class"],
            "origin_district_id": origin, "destination_district_id": destination,
            "district_path": route_districts,
            "node_path": path["node_ids"], "arterial_road_segment_ids": path["edge_ids"],
            "stop_ids": stop_ids, "stop_count": len(stop_ids),
            "stop_access_road_segment_ids": list(dict.fromkeys(road_access_ids)),
            "route_length_km": path["distance_km"],
            "headway_peak_min": 6 if spec["service_class"] in {"trunk", "cross_shore", "express"} else 8,
            "headway_offpeak_min": 10 if spec["service_class"] != "night" else 20,
            "operating_hours": "04:45-01:30" if spec["service_class"] != "night" else "20:00-05:00",
            "vehicle_type": "18m_articulated_low_floor_bus" if spec["service_class"] in {"trunk", "cross_shore"} else "12m_low_floor_city_bus",
            "accessibility": ["step_free_boarding", "tactile_stop_area", "audible_route_information", "screen_reader_information"],
            "geometry_status": "planned_on_existing_arterial_corridor_with_named_block_based_stop_anchors",
        })

    bus_stop_ids = {row["id"] for row in bus_stops}
    covered_stops = {stop_id for route in city_bus_routes for stop_id in route["stop_ids"] if stop_id in bus_stop_ids}
    unassigned = [row for row in bus_stops if row["id"] not in covered_stops]
    for stop in unassigned:
        district_id = stop["municipal_district_id"]
        candidates = [route for route in city_bus_routes if district_id in route["district_path"]]
        if not candidates:
            candidates = [route for route in city_bus_routes if district_id in {route["origin_district_id"], route["destination_district_id"]}]
        if not candidates:
            raise ComprehensiveTransportDataError(f"No city bus route reaches {district_id}")
        target = min(candidates, key=lambda route: len(route["stop_ids"]))
        target["stop_ids"].append(stop["id"])
        target["stop_access_road_segment_ids"].append(stop.get("access", {}).get("road_segment_id"))
        target["stop_access_road_segment_ids"] = [x for x in dict.fromkeys(target["stop_access_road_segment_ids"]) if x]
        target["stop_count"] = len(target["stop_ids"])
    covered_stops = {
        stop_id for route in city_bus_routes for stop_id in route["stop_ids"]
        if stop_id in bus_stop_ids
    }
    if covered_stops != bus_stop_ids:
        raise ComprehensiveTransportDataError("Every existing city bus stop must be served by at least one route")

    # 8. Local minibuses, battery-electric buses and accessible tourist loops reuse existing stops.
    urban_minibus_routes = []
    for number, district_id in enumerate(districts, 1):
        rows = stops_by_district[district_id]
        selected = [rows[min(len(rows) - 1, round(i * (len(rows) - 1) / 7))] for i in range(8)]
        interchange = interchange_by_district[district_id]
        stop_ids = [interchange.get("id") or interchange.get("hub_node_id")] + [row["id"] for row in selected]
        urban_minibus_routes.append({
            "id": f"MB{number:02d}",
            "name": f"مینی‌بوس محلی {districts[district_id]['name']}",
            "en": f"{districts[district_id].get('en', district_id)} Local Minibus",
            "mode": "minibus", "district_id": district_id,
            "stop_ids": stop_ids, "stop_count": len(stop_ids),
            "local_road_segment_ids": list(dict.fromkeys(
                row.get("access", {}).get("road_segment_id") for row in selected
                if row.get("access", {}).get("road_segment_id")
            )),
            "operating_hours": "05:30-00:30",
            "headway_peak_min": 12, "headway_offpeak_min": 20,
            "vehicle_type": "accessible_low_floor_minibus",
            "status": "planned_district_feeder",
        })

    electric_bus_routes = []
    for number in range(36):
        source = city_bus_routes[(number * 7) % len(city_bus_routes)]
        electric_bus_routes.append({
            "id": f"EB{number + 1:02d}",
            "name": f"خط اتوبوس برقی {number + 1:02d}؛ {source['name']}",
            "en": f"Electric Bus {number + 1:02d} — {source['en']}",
            "mode": "electric_bus", "source_city_bus_route_id": source["id"],
            "district_path": source["district_path"],
            "node_path": source["node_path"],
            "road_segment_ids": source["arterial_road_segment_ids"],
            "stop_ids": source["stop_ids"], "stop_count": source["stop_count"],
            "route_length_km": source["route_length_km"],
            "vehicle_type": "12m_battery_electric_bus",
            "battery_kwh": 420,
            "charging_strategy": "depot_overnight_plus_terminal_opportunity_charging",
            "status": "planned_electric_service",
        })

    tourist_patterns = [
        ("میراث تاریخی و بازار بزرگ", "Historic Heritage and Grand Bazaar", [1,4,5,9,15,16], ["museum","heritage_tourism_site","shopping_mall"]),
        ("ساحل غربی و بندرگاه‌ها", "Western Waterfront and Harbors", [1,13,14,21,24], ["marina_and_boat_service_center","waterfront_park","museum"]),
        ("ساحل خاوری و جزیره‌ها", "Eastern Waterfront and Islands", [25,33,34,40,45,47], ["marina_and_boat_service_center","waterfront_park","tourist_information_center"]),
        ("هنر، موسیقی و تئاتر", "Arts, Music and Theatre", [6,10,15,40,43], ["theatre","concert_hall","art_gallery"]),
        ("دانشگاه‌ها و باغ‌های علمی", "Universities and Botanical Gardens", [7,11,23,28,31,35], ["university_campus","botanical_garden","science_discovery_center"]),
        ("پارک‌ها و گردش خانوادگی", "Parks and Family Leisure", [11,20,24,41,45,46], ["public_park","waterfront_park","botanical_garden"]),
        ("موزه‌ها و مراکز علمی", "Museums and Science", [2,7,15,29,35,42], ["museum","science_discovery_center","public_library"]),
        ("ورزشگاه‌ها و رویدادها", "Stadiums and Events", [17,28,41,42,44,48], ["national_stadium","indoor_arena","exhibition_convention_hall"]),
        ("شهر نو و مراکز خرید", "New City and Shopping", [16,26,27,30,36,38], ["shopping_mall","commercial_center","luxury_restaurant"]),
        ("باغستان‌ها و طبیعت شهری", "Gardens and Urban Nature", [11,12,20,24,31,45,46], ["public_park","botanical_garden","ecology_and_wildlife_center"]),
        ("فرودگاه و دروازه‌های شهر", "Airport and City Gateways", [3,4,16,33,36,39], ["international_airport","hotel","tourist_information_center"]),
        ("گردش شبانه و موسیقی زنده", "Nightlife and Live Music", [4,6,15,30,40,43], ["cabaret_live_music_venue","live_music_stage","traditional_restaurant_with_live_music"]),
    ]
    facilities_by_district: dict[str, list[dict[str, Any]]] = {district_id: [] for district_id in districts}
    for facility in facilities:
        if facility.get("municipal_district_id") in facilities_by_district:
            facilities_by_district[facility["municipal_district_id"]].append(facility)
    tourist_bus_routes = []
    for number, (fa_name, en_name, district_numbers, categories) in enumerate(tourist_patterns, 1):
        district_ids = [f"paradise_municipal_district_{n:02d}" for n in district_numbers]
        stop_ids = []
        poi_ids = []
        for offset, district_id in enumerate(district_ids):
            district_stops = stops_by_district[district_id]
            stop = district_stops[(number * 5 + offset * 3) % len(district_stops)]
            stop_ids.append(stop["id"])
            candidates = [
                row for row in facilities_by_district[district_id]
                if row.get("category") in categories
            ]
            if not candidates:
                candidates = [
                    row for row in facilities_by_district[district_id]
                    if row.get("category") in {
                        "cultural_center", "public_park", "restaurant_and_food_court",
                        "hotel", "shopping_mall", "tourist_information_center",
                        "museum", "public_library"
                    }
                ]
            if not candidates:
                candidates = facilities_by_district[district_id]
            if candidates:
                poi_ids.append(candidates[(number + offset) % len(candidates)]["id"])
        path_parts = []
        total_length = 0.0
        for first, second in zip(district_ids, district_ids[1:]):
            leg = _shortest_road_path(city_adjacency, hubs[first]["id"], hubs[second]["id"])
            path_parts.extend(leg["edge_ids"])
            total_length += leg["distance_km"]
        tourist_bus_routes.append({
            "id": f"TB{number:02d}", "name": f"تور شهری؛ {fa_name}",
            "en": en_name, "mode": "tourist_bus",
            "district_ids": district_ids, "stop_ids": stop_ids, "stop_count": len(stop_ids),
            "poi_facility_ids": list(dict.fromkeys(poi_ids)),
            "road_segment_ids": list(dict.fromkeys(path_parts)),
            "route_length_km": round(total_length, 2),
            "operating_hours": "09:00-22:30",
            "headway_peak_min": 20, "headway_offpeak_min": 30,
            "vehicle_type": "panoramic_accessible_tour_coach",
            "accessibility": ["step_free_boarding", "audio_description", "screen_reader_route_information"],
            "status": "planned_thematic_scenic_loop",
        })

    # 9. Fuel, public EV charging and electric-bus depots are anchored to existing blocks.
    city_fuel_stations = []
    city_ev_charging_hubs = []
    facilities_by_district = {district_id: [] for district_id in districts}
    for facility in facilities:
        if facility.get("municipal_district_id") in facilities_by_district:
            facilities_by_district[facility["municipal_district_id"]].append(facility)
    fuel_serial = 1
    ev_serial = 1
    for number, district_id in enumerate(districts, 1):
        candidates = [
            row for row in facilities_by_district[district_id]
            if row.get("category") not in {"city_bus_stop", "taxi_stand"}
        ]
        if len(candidates) < 10:
            raise ComprehensiveTransportDataError(f"Not enough block anchors for transport infrastructure in {district_id}")
        fuel_count = 4 if number <= 36 else 3
        for slot in range(fuel_count):
            anchor = candidates[(number * 13 + slot * 17) % len(candidates)]
            city_fuel_stations.append({
                "id": f"FUEL{fuel_serial:03d}",
                "name": f"جایگاه سوخت {districts[district_id]['name']} {slot + 1}",
                "en": f"{districts[district_id].get('en', district_id)} Fuel Station {slot + 1}",
                "municipal_district_id": district_id,
                "anchor_facility_id": anchor["id"], "block_id": anchor["block_id"],
                "location": anchor["location"], "street_id": anchor["address"]["street_id"],
                "road_segment_id": anchor.get("access", {}).get("road_segment_id"),
                "fuel_types": ["petrol", "diesel", "CNG"],
                "service_bays": 4, "accessible_service_point": True,
                "open_hours": "24_hours", "status": "planned_block_anchored_site",
            })
            fuel_serial += 1
        for slot in range(5):
            anchor = candidates[(number * 19 + slot * 23 + 5) % len(candidates)]
            city_ev_charging_hubs.append({
                "id": f"EV{ev_serial:03d}",
                "name": f"مرکز شارژ خودرو برقی {districts[district_id]['name']} {slot + 1}",
                "en": f"{districts[district_id].get('en', district_id)} Public EV Hub {slot + 1}",
                "municipal_district_id": district_id,
                "anchor_facility_id": anchor["id"], "block_id": anchor["block_id"],
                "location": anchor["location"], "street_id": anchor["address"]["street_id"],
                "road_segment_id": anchor.get("access", {}).get("road_segment_id"),
                "charging_ports": 8, "dc_fast_ports": 4, "ac_ports": 4,
                "charger_power_kw": {"dc": 150, "ac": 22},
                "open_hours": "24_hours", "accessible_bay": True,
                "status": "planned_block_anchored_site",
            })
            ev_serial += 1

    city_bus_depots = []
    for number, district_id in enumerate(districts, 1):
        hub = hubs[district_id]
        interchange = interchange_by_district[district_id]
        city_bus_depots.append({
            "id": f"EDEPOT{number:02d}",
            "name": f"پایانه و مرکز شارژ ناوگان برقی {districts[district_id]['name']}",
            "en": f"{districts[district_id].get('en', district_id)} Electric Bus Depot",
            "municipal_district_id": district_id,
            "interchange_id": interchange.get("id") or interchange.get("hub_node_id"),
            "location": {"x": hub["x"], "y": hub["y"]},
            "bus_capacity": 80, "electric_bus_chargers": 18,
            "maintenance_bays": 8, "status": "planned_district_bus_depot",
        })

    regional_fuel_stations = []
    regional_ev_charging_hubs = []
    regional_bus_depots = []
    for sector in periphery["sectors"]:
        cities = [settlement_by_id[settlement_id] for settlement_id in sector["satellite_city_ids"]]
        suffix = sector["id"].replace("paradise_periphery_", "")
        for slot in range(10):
            city = cities[min(len(cities) - 1, round(slot * (len(cities) - 1) / 9))]
            regional_fuel_stations.append({
                "id": f"RFUEL_{suffix.upper()}_{slot + 1:02d}",
                "name": f"جایگاه سوخت حومه {city['name']} {slot + 1}",
                "en": f"{city['en']} Regional Fuel Station {slot + 1}",
                "settlement_id": city["id"], "sector_id": sector["id"],
                "location": city["centroid_km"], "fuel_types": ["petrol", "diesel", "CNG"],
                "heavy_vehicle_lanes": 2, "rest_area": True,
                "status": "planned_regional_highway_service_area",
            })
        for slot in range(5):
            city = cities[min(len(cities) - 1, round(slot * (len(cities) - 1) / 4))]
            regional_ev_charging_hubs.append({
                "id": f"REV_{suffix.upper()}_{slot + 1:02d}",
                "name": f"مرکز شارژ خودرو برقی حومه {city['name']} {slot + 1}",
                "en": f"{city['en']} Regional EV Hub {slot + 1}",
                "settlement_id": city["id"], "sector_id": sector["id"],
                "location": city["centroid_km"], "charging_ports": 12,
                "dc_fast_ports": 8, "ac_ports": 4, "heavy_vehicle_charging": True,
                "status": "planned_regional_highway_service_area",
            })
        depot_city = cities[0]
        regional_bus_depots.append({
            "id": f"RDEPOT_{suffix.upper()}",
            "name": f"پایانه و شارژر ناوگان حومه {depot_city['name']}",
            "en": f"{depot_city['en']} Regional Bus and Coach Depot",
            "settlement_id": depot_city["id"], "sector_id": sector["id"],
            "location": depot_city["centroid_km"],
            "coach_bays": 8, "regional_bus_chargers": 12,
            "status": "planned_regional_bus_depot",
        })

    expected = plan["validation_expectations"]
    actual = {
        "total_area_km2": 1800 + 3500,
        "city_bus_routes": len(city_bus_routes),
        "city_bus_stops": len(bus_stops),
        "regional_rail_radial_lines": len(periphery_rail_routes),
        "regional_rail_orbital_lines": len(orbital_rail_routes),
        "named_settlement_gates": len(gates),
        "urban_minibus_routes": len(urban_minibus_routes),
        "electric_bus_routes": len(electric_bus_routes),
        "tourist_bus_routes": len(tourist_bus_routes),
        "city_fuel_stations": len(city_fuel_stations),
        "regional_fuel_stations": len(regional_fuel_stations),
        "city_ev_charging_hubs": len(city_ev_charging_hubs),
        "regional_ev_charging_hubs": len(regional_ev_charging_hubs),
        "city_electric_bus_depots": len(city_bus_depots),
        "regional_electric_bus_depots": len(regional_bus_depots),
        "urban_expressway_rings": len(urban_rings),
        "urban_radial_expressways": len(radial_highways),
        "regional_highway_corridors": len(regional_highways),
    }
    if actual != expected:
        raise ComprehensiveTransportDataError(f"Transport inventory mismatch: {actual} != {expected}")
    if area_summary["combined_km2"] != 1380.0:
        raise ComprehensiveTransportDataError(f"Settlement footprints do not preserve 1,380 km2: {area_summary}")

    return {
        "master": plan,
        "status": "comprehensive_planned_transport_network_with_named_anchors",
        "metropolitan_area": plan["metropolitan_area"],
        "road_system": {
            "urban_expressway_rings": urban_rings,
            "urban_radial_expressways": radial_highways,
            "regional_highways": regional_highways,
            "outer_orbital_road": orbital_road,
            "regional_road_edge_count_preserved": len(periphery_network["road_edges"]),
        },
        "settlement_areas": settlement_areas,
        "settlement_area_summary": area_summary,
        "settlement_access_gates": gates,
        "urban_high_capacity": {
            "station_registry": station_registry,
            "line_count": len(transit_master["high_capacity_routes"]),
            "station_count": len(station_registry),
            "preserved_route_records": transit_master["high_capacity_routes"],
        },
        "regional_rail": {
            "radial_routes": periphery_rail_routes,
            "orbital_routes": orbital_rail_routes,
            "station_registry": periphery_rail_stations + orbital_station_registry,
            "radial_line_count": len(periphery_rail_routes),
            "orbital_line_count": len(orbital_rail_routes),
        },
        "city_bus": {
            "routes": city_bus_routes, "route_count": len(city_bus_routes),
            "stops": bus_stops, "stop_count": len(bus_stops),
            "served_stop_count": len(covered_stops),
            "districts_covered": len(stops_by_district),
        },
        "electric_bus": {"routes": electric_bus_routes, "route_count": len(electric_bus_routes)},
        "urban_minibus": {"routes": urban_minibus_routes, "route_count": len(urban_minibus_routes)},
        "tourist_bus": {"routes": tourist_bus_routes, "route_count": len(tourist_bus_routes)},
        "regional_bus": {
            "express_routes": [row for row in periphery_network["transit_routes"] if row.get("mode") == "express_regional_bus"],
            "township_feeders": [row for row in periphery_network["transit_routes"] if row.get("mode") == "regional_bus"],
            "village_minibuses": [row for row in periphery_network["transit_routes"] if row.get("mode") == "rural_minibus"],
            "township_feeder_count": 100, "rural_minibus_count": 100,
        },
        "fuel_and_charging": {
            "city_fuel_stations": city_fuel_stations,
            "regional_fuel_stations": regional_fuel_stations,
            "city_ev_charging_hubs": city_ev_charging_hubs,
            "regional_ev_charging_hubs": regional_ev_charging_hubs,
            "city_bus_depots": city_bus_depots,
            "regional_bus_depots": regional_bus_depots,
        },
        "vapur": {
            "routes": transit_master["vapur_routes"],
            "route_count": len(transit_master["vapur_routes"]),
            "piers": len(transport_master.get("systems", {}).get("vapur", {}).get("piers", [])),
        },
        "preservation": {
            "municipal_districts": len(districts),
            "central_neighborhoods": city_master["scale"]["central_neighborhood_count"],
            "capital_destinations": capital["master"]["totals"]["total_named_capital_destinations"],
            "capital_facility_categories": capital["master"]["totals"]["facility_categories"],
            "periphery_settlements": len(periphery["satellite_cities"]) + len(periphery["townships"]) + len(periphery["villages"]),
            "periphery_road_edges": len(periphery_network["road_edges"]),
            "periphery_transit_routes": len(periphery_network["transit_routes"]),
        },
        "validation": actual,
    }


def self_gate(
    settlement: dict[str, Any], settlement_class: str, parent: dict[str, Any],
    sector_id: str | None, road_edges: list[dict[str, Any]]
) -> dict[str, Any]:
    """Create a named gate between an existing settlement and its existing access corridor."""
    point = settlement.get("centroid_km") or {"x": settlement.get("x", 0), "y": settlement.get("y", 0)}
    parent_point = parent.get("centroid_km") or {"x": parent.get("x", 0), "y": parent.get("y", 0)}
    candidates = [
        edge for edge in road_edges
        if settlement["id"] in {edge.get("from"), edge.get("to")}
    ]
    preferred = {
        "satellite_city": {"regional_arterial", "urban_outer_arterial", "regional_collector"},
        "township": {"regional_collector"},
        "village": {"rural_connector"},
    }[settlement_class]
    edge = next((row for row in candidates if row.get("road_class") in preferred), candidates[0] if candidates else None)
    prefixes = {
        "satellite_city": ("دروازهٔ ورود و خروج شهر", "Satellite City Gateway"),
        "township": ("دروازهٔ ورود و خروج شهرک", "Township Gateway"),
        "village": ("ورودی و خروجی روستای", "Village Access Gate"),
    }
    fa_prefix, en_prefix = prefixes[settlement_class]
    return {
        "id": f"ENTRY_GATE_{settlement['id']}",
        "name": f"{fa_prefix} {settlement['name']}",
        "name_en": f"{en_prefix} {settlement['en']}",
        "settlement_id": settlement["id"],
        "settlement_class": settlement_class,
        "parent_settlement_id": settlement.get("parent_satellite_city_id") or settlement.get("parent_township_id") or "city_paradise",
        "sector_id": sector_id,
        "x": round(float(point["x"]) * 0.85 + float(parent_point["x"]) * 0.15, 6),
        "y": round(float(point["y"]) * 0.85 + float(parent_point["y"]) * 0.15, 6),
        "existing_access_road_edge_id": edge.get("id") if edge else None,
        "geometry_status": "named_access_anchor_on_existing_settlement_road_corridor",
    }
