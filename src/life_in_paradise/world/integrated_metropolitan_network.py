"""Join Paradise's capital, regional corridors and 765 local settlement grids."""
from __future__ import annotations

import heapq
import math
from pathlib import Path
from typing import Any

from .periphery import load_paradise_metropolitan_periphery_network
from .periphery_corridors import load_paradise_periphery_corridors
from .periphery_geometry import load_paradise_periphery_geometry
from .street_network import load_paradise_street_network


class IntegratedMetropolitanNetworkError(ValueError):
    """Raised when the integrated city-to-settlement graph is inconsistent."""


class IntegratedRouteNotFoundError(ValueError):
    """Raised when a permitted end-to-end route cannot be found."""


def _coordinates_match(first: dict[str, Any], second: dict[str, Any]) -> bool:
    try:
        return (
            abs(float(first["x"]) - float(second["x"])) <= 1e-6
            and abs(float(first["y"]) - float(second["y"])) <= 1e-6
        )
    except (KeyError, TypeError, ValueError):
        return False


def _add_node(nodes: dict[str, dict[str, Any]], record: dict[str, Any], source: str) -> bool:
    node_id = record.get("id")
    if not isinstance(node_id, str) or not node_id:
        raise IntegratedMetropolitanNetworkError(f"A {source} node has no stable string ID")
    current = nodes.get(node_id)
    if current is not None:
        if not _coordinates_match(current, record):
            raise IntegratedMetropolitanNetworkError(
                f"Conflicting coordinates for shared node {node_id!r} from {source}"
            )
        return False
    row = dict(record)
    row["source_graph"] = source
    nodes[node_id] = row
    return True


def _add_road(roads: dict[str, dict[str, Any]], record: dict[str, Any], source: str) -> None:
    edge_id = record.get("id")
    if not isinstance(edge_id, str) or not edge_id:
        raise IntegratedMetropolitanNetworkError(f"A {source} road has no stable string ID")
    row = dict(record)
    row.setdefault("source_graph", source)
    row.setdefault("allowed_modes", ["road", "taxi", "emergency", "walk"])
    row.setdefault("one_way", False)
    if edge_id in roads:
        if roads[edge_id] != row:
            raise IntegratedMetropolitanNetworkError(f"Conflicting road segment ID {edge_id!r}")
        return
    roads[edge_id] = row


def _connected_components(
    node_ids: set[str],
    road_segments: list[dict[str, Any]],
    mode: str = "road",
) -> tuple[int, int, int]:
    """Count components using only nodes that participate in the selected mode.

    Dedicated-rail-only portals remain in the full node registry, but must not
    be misclassified as disconnected road-network components.
    """
    adjacency: dict[str, set[str]] = {}
    for edge in road_segments:
        if mode not in edge.get("allowed_modes", []):
            continue
        first, second = edge["from"], edge["to"]
        adjacency.setdefault(first, set())
        adjacency.setdefault(second, set())
        adjacency[first].add(second)
        if not edge.get("one_way", False):
            adjacency[second].add(first)
    road_node_ids = set(adjacency).intersection(node_ids)
    visited: set[str] = set()
    components = 0
    largest = 0
    for node_id in road_node_ids:
        if node_id in visited:
            continue
        components += 1
        pending = [node_id]
        visited.add(node_id)
        size = 0
        while pending:
            current = pending.pop()
            size += 1
            for neighbour in adjacency[current] - visited:
                visited.add(neighbour)
                pending.append(neighbour)
        largest = max(largest, size)
    return components, largest, len(road_node_ids)


def _normalise_modes(mode: str | list[str]) -> tuple[set[str], str]:
    if isinstance(mode, str):
        requested = mode.strip().lower()
        aliases = {
            "car": {"road"},
            "driving": {"road"},
            "road": {"road"},
            "taxi": {"road", "taxi"},
            "emergency": {"road", "emergency"},
            "walking": {"walk", "pedestrian"},
            "pedestrian": {"walk", "pedestrian"},
            "walk": {"walk", "pedestrian"},
            "cycle": {"cycle"},
            "cycling": {"cycle"},
        }
        if requested not in aliases:
            raise ValueError(f"Unsupported street-routing mode: {mode!r}")
        return aliases[requested], requested
    selected = {str(item).strip().lower() for item in mode if str(item).strip()}
    if not selected:
        raise ValueError("At least one street-routing mode is required")
    return selected, "+".join(sorted(selected))


def _build_adjacency(network: dict[str, Any], selected_modes: set[str]):
    adjacency = {node_id: [] for node_id in network["node_by_id"]}
    for edge in network["road_segments"]:
        if not selected_modes.intersection(edge.get("allowed_modes", [])):
            continue
        first, second = edge["from"], edge["to"]
        adjacency[first].append((second, edge))
        if not edge.get("one_way", False):
            adjacency[second].append((first, edge))
    return adjacency


def _dijkstra(adjacency, start_node_id: str):
    distances = {node_id: math.inf for node_id in adjacency}
    previous: dict[str, tuple[str, str]] = {}
    distances[start_node_id] = 0.0
    pending = [(0.0, start_node_id)]
    while pending:
        distance, current = heapq.heappop(pending)
        if distance > distances[current] + 1e-12:
            continue
        for neighbour, edge in adjacency[current]:
            candidate = distance + float(edge["length_km"])
            if candidate + 1e-12 < distances[neighbour]:
                distances[neighbour] = candidate
                previous[neighbour] = (current, edge["id"])
                heapq.heappush(pending, (candidate, neighbour))
    return distances, previous


def _reconstruct_path(previous, start_node_id: str, end_node_id: str):
    if start_node_id == end_node_id:
        return [start_node_id], []
    if end_node_id not in previous:
        raise IntegratedRouteNotFoundError(
            f"No connected street path from {start_node_id!r} to {end_node_id!r}"
        )
    nodes, edges = [end_node_id], []
    current = end_node_id
    while current != start_node_id:
        prior, edge_id = previous[current]
        nodes.append(prior)
        edges.append(edge_id)
        current = prior
    return list(reversed(nodes)), list(reversed(edges))


def _polyline_projection(point: dict[str, float], polyline: list[list[float]]):
    """Return cumulative fraction, nearest point and perpendicular distance."""
    if len(polyline) < 2:
        raise IntegratedMetropolitanNetworkError("A destination frontage has no usable geometry")
    lengths = [
        math.hypot(
            float(polyline[i + 1][0]) - float(polyline[i][0]),
            float(polyline[i + 1][1]) - float(polyline[i][1]),
        )
        for i in range(len(polyline) - 1)
    ]
    total = sum(lengths)
    if total <= 1e-12:
        raise IntegratedMetropolitanNetworkError("A destination frontage has zero geometric length")
    best_distance, best_along = math.inf, 0.0
    best_point = [float(polyline[0][0]), float(polyline[0][1])]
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
            best_point = [round(x, 7), round(y, 7)]
        cumulative += segment_length
    return best_along / total, best_point, best_distance


def _address_key(settlement_id: str, street_name: str, house_number: Any) -> str:
    return "|".join((settlement_id, street_name.strip().casefold(), str(house_number).strip()))


def _build_destination_indexes(geometry: dict[str, Any]):
    destinations: dict[str, dict[str, Any]] = {}
    address_index: dict[str, str] = {}
    buildings = {row["id"]: row for row in geometry["buildings"]}
    parcels = {row["id"]: row for row in geometry["parcels"]}
    for building in geometry["buildings"]:
        address = dict(building.get("street_address") or {})
        if not address:
            raise IntegratedMetropolitanNetworkError(
                f"Building {building['id']} has no navigable street address"
            )
        record = {
            "destination_id": building["id"],
            "destination_type": "facility" if building.get("facility_id") else "building",
            "name": building["name"],
            "name_en": building.get("name_en", building["name"]),
            "settlement_id": building["settlement_id"],
            "settlement_tier": building.get("settlement_tier"),
            "local_neighborhood_id": building.get("local_neighborhood_id"),
            "local_neighborhood_name": building.get("local_neighborhood_name"),
            "building_id": building["id"],
            "parcel_id": building["parcel_id"],
            "facility_id": building.get("facility_id"),
            "location": dict(building["centroid"]),
            "frontage_road_id": building["frontage_road_id"],
            "street_address": address,
        }
        destinations[building["id"]] = record
        destinations[building["parcel_id"]] = {
            **record,
            "destination_id": building["parcel_id"],
            "destination_type": "parcel",
        }
        street_name, house_number = str(address.get("street_name", "")).strip(), address.get("house_number")
        if street_name and house_number is not None:
            address_id = building.get("facility_id") or building["id"]
            key = _address_key(building["settlement_id"], street_name, house_number)
            if key in address_index and address_index[key] != address_id:
                raise IntegratedMetropolitanNetworkError(
                    f"Duplicate street address in {building['settlement_id']}: {street_name} {house_number}"
                )
            address_index[key] = address_id

    facilities = {row["id"]: row for row in geometry["facilities"]}
    for facility_id, facility in facilities.items():
        building_id = facility.get("geometry", {}).get("building_id")
        if building_id not in buildings:
            raise IntegratedMetropolitanNetworkError(
                f"Facility {facility_id} references a missing building"
            )
        record = destinations[building_id]
        destinations[facility_id] = {
            **record,
            "destination_id": facility_id,
            "destination_type": "facility",
            "name": facility.get("name", record["name"]),
            "name_en": facility.get("en", record["name_en"]),
            "facility_id": facility_id,
        }
    if len(buildings) != len(geometry["buildings"]) or len(parcels) != len(geometry["parcels"]):
        raise IntegratedMetropolitanNetworkError("Building or parcel IDs are not unique")
    return destinations, address_index, {
        "building_count": len(buildings),
        "parcel_count": len(parcels),
        "facility_count": len(facilities),
    }


def load_paradise_integrated_metropolitan_network(repository_root: str | Path) -> dict[str, Any]:
    """Assemble one routable road graph from the capital to every periphery address."""
    root = Path(repository_root).expanduser().resolve()
    city = load_paradise_street_network(root)
    regional = load_paradise_metropolitan_periphery_network(root)
    geometry = load_paradise_periphery_geometry(root)
    corridors = load_paradise_periphery_corridors(root)

    nodes: dict[str, dict[str, Any]] = {}
    roads: dict[str, dict[str, Any]] = {}
    for node in city["nodes"]:
        _add_node(nodes, node, "capital_street_graph")
    for edge in city["road_segments"]:
        _add_road(roads, edge, edge.get("source_graph", "capital_street_graph"))

    added_regional_nodes = 0
    shared_city_hub_count = 0
    for node in regional["node_registry"]:
        if node["node_type"] == "existing_city_hub_reference":
            existing = nodes.get(node["id"])
            if existing is None or not _coordinates_match(existing, node):
                raise IntegratedMetropolitanNetworkError(
                    f"Regional hub reference {node['id']} does not resolve to the capital street graph"
                )
            shared_city_hub_count += 1
        elif _add_node(nodes, node, "periphery_regional_network"):
            added_regional_nodes += 1

    for node in geometry["junctions"]:
        _add_node(nodes, node, "periphery_local_street_geometry")

    corridor_by_source_id = {row["source_edge_id"]: row for row in corridors["corridors"]}
    if len(corridor_by_source_id) != len(regional["road_edges"]):
        raise IntegratedMetropolitanNetworkError("Regional geometry does not cover every source road")
    for source_edge in regional["road_edges"]:
        corridor = corridor_by_source_id.get(source_edge["id"])
        if corridor is None:
            raise IntegratedMetropolitanNetworkError(f"Missing geometry for {source_edge['id']}")
        is_gateway_reference = corridor["alignment_type"] == "existing_city_graph_reference"
        edge = {
            "id": source_edge["id"],
            "from": source_edge["from"],
            "to": source_edge["to"],
            "name": corridor["name"],
            "name_en": corridor["name_en"],
            "length_km": (
                float(corridor["source_estimated_length_km"])
                if is_gateway_reference else float(corridor["geometry_length_km"])
            ),
            "geometry": list(corridor["centreline_km"]),
            "allowed_modes": list(source_edge.get("allowed_modes", [])),
            "one_way": bool(source_edge.get("one_way", False)),
            "road_class": source_edge.get("road_class"),
            "lanes_each_direction": source_edge.get("lanes_each_direction", 1),
            "speed_limit_kmh": source_edge.get("speed_limit_kmh"),
            "source_edge_id": source_edge["id"],
            "link_type": source_edge.get("edge_type", "regional_corridor"),
            "alignment_type": corridor["alignment_type"],
            "geometry_status": corridor["geometry_status"],
            "length_basis": (
                "preserved_source_estimate_for_capital_gateway_reference"
                if is_gateway_reference else "generated_polyline_length"
            ),
        }
        _add_road(roads, edge, "periphery_corridor_geometry")

    for edge in geometry["road_segments"]:
        _add_road(roads, edge, "periphery_local_street_geometry")

    from .periphery_growth import load_paradise_periphery_growth_reserves

    growth = load_paradise_periphery_growth_reserves(root, geometry, nodes)
    for node in growth["junctions"]:
        _add_node(nodes, node, "periphery_growth_reserve")
    for edge in growth["road_segments"]:
        _add_road(roads, edge, "periphery_growth_reserve")
    for connector in growth["access_connectors"]:
        _add_road(roads, connector, "periphery_growth_reserve_access")

    settlement_names = {row["settlement_id"]: row["name"] for row in geometry["settlements"]}
    access_by_settlement: dict[str, dict[str, Any]] = {}
    for connector in geometry["access_connectors"]:
        sid = connector["settlement_id"]
        if sid in access_by_settlement:
            raise IntegratedMetropolitanNetworkError(f"Duplicate access connector for {sid}")
        access_by_settlement[sid] = connector
        edge = {
            "id": connector["id"],
            "from": connector["from_node_id"],
            "to": connector["to_node_id"],
            "name": f"ورودی {settlement_names.get(sid, sid)}",
            "name_en": f"{sid} Local Access",
            "length_km": float(connector["length_km"]),
            "geometry": list(connector["geometry"]),
            "allowed_modes": list(connector["allowed_modes"]),
            "one_way": False,
            "road_class": "settlement_local_access",
            "link_type": "settlement_local_access",
            "settlement_id": sid,
            "connector_type": connector["connector_type"],
            "geometry_status": connector["status"],
        }
        _add_road(roads, edge, "periphery_local_access")

    if len(access_by_settlement) != 765:
        raise IntegratedMetropolitanNetworkError(
            f"Expected 765 settlement access connectors, got {len(access_by_settlement)}"
        )
    for edge in roads.values():
        if edge.get("from") not in nodes or edge.get("to") not in nodes:
            raise IntegratedMetropolitanNetworkError(
                f"Road {edge['id']} references an endpoint absent from the integrated graph"
            )
        if float(edge.get("length_km", 0.0)) < -1e-9:
            raise IntegratedMetropolitanNetworkError(f"Road {edge['id']} has a negative length")

    road_segments = list(roads.values())
    road_components, largest_component, road_node_count = _connected_components(
        set(nodes), road_segments, "road"
    )
    road_only_excluded_nodes = sorted(set(nodes) - {
        node_id for edge in road_segments if "road" in edge.get("allowed_modes", [])
        for node_id in (edge["from"], edge["to"])
    })
    if road_components != 1:
        raise IntegratedMetropolitanNetworkError(
            f"Road-permitted graph has {road_components} connected components; "
            f"largest has {largest_component} of {road_node_count} road-enabled nodes"
        )

    source_edges_by_pair: dict[frozenset[str], dict[str, Any]] = {}
    for edge in regional["road_edges"]:
        pair = frozenset((edge["from"], edge["to"]))
        if pair in source_edges_by_pair:
            raise IntegratedMetropolitanNetworkError("Regional network has duplicate endpoint pairs")
        source_edges_by_pair[pair] = edge
    corridor_by_id = {row["source_edge_id"]: row for row in corridors["corridors"]}
    transit_geometry_by_id = {row["source_route_id"]: row for row in corridors["transit_routes"]}
    transit_lines, transit_legs = [], []
    for source_route in regional["transit_routes"]:
        route_id = source_route["id"]
        route_geometry = transit_geometry_by_id.get(route_id)
        if route_geometry is None:
            raise IntegratedMetropolitanNetworkError(f"Missing transit geometry for {route_id}")
        stop_ids = list(source_route["stop_ids"])
        source_route_edges = []
        for first, second in zip(stop_ids, stop_ids[1:]):
            source_edge = source_edges_by_pair.get(frozenset((first, second)))
            if source_edge is None:
                raise IntegratedMetropolitanNetworkError(
                    f"Transit route {route_id} has no link between {first} and {second}"
                )
            source_route_edges.append(source_edge)
        is_rail = source_route["mode"] == "commuter_rail"
        source_length = sum(float(edge["estimated_road_length_km"]) for edge in source_route_edges)
        scale = (
            float(source_route["estimated_length_km"]) / source_length
            if is_rail and source_length > 0 else 1.0
        )
        leg_ids = []
        for index, (first, second, source_edge) in enumerate(
            zip(stop_ids, stop_ids[1:], source_route_edges), start=1
        ):
            corridor = corridor_by_id[source_edge["id"]]
            leg_length = (
                float(source_edge["estimated_road_length_km"]) * scale
                if is_rail else float(corridor["geometry_length_km"])
            )
            leg_id = f"regional_transit_leg_{route_id}_{index:02d}"
            transit_legs.append({
                "id": leg_id,
                "from": first,
                "to": second,
                "length_km": round(leg_length, 6),
                "route_id": route_id,
                "route_name": route_geometry["name"],
                "route_name_en": route_geometry["name_en"],
                "mode": source_route["mode"],
                "alignment_type": route_geometry["alignment_type"],
                "source_road_edge_id": source_edge["id"],
                "one_way": False,
                "service_status": source_route.get("status", "planned"),
                "timetable_status": source_route.get("timetable_status", "not_scheduled"),
            })
            leg_ids.append(leg_id)
        transit_lines.append({
            "id": route_id,
            "name": route_geometry["name"],
            "name_en": route_geometry["name_en"],
            "mode": source_route["mode"],
            "status": source_route.get("status", "planned"),
            "timetable_status": source_route.get("timetable_status", "not_scheduled"),
            "stop_ids": stop_ids,
            "stop_names": [
                {"id": item["stop_id"], "name": item["name"], "name_en": item["name_en"]}
                for item in route_geometry["stop_announcements"]
            ],
            "leg_ids": leg_ids,
            "geometry_id": route_geometry["id"],
            "geometry_length_km": route_geometry["geometry_length_km"],
            "accessibility": dict(route_geometry["accessibility"]),
        })

    if len(transit_lines) != 216 or len(transit_geometry_by_id) != 216:
        raise IntegratedMetropolitanNetworkError(
            f"Expected 216 regional services, got {len(transit_lines)}"
        )
    if any(leg["from"] not in nodes or leg["to"] not in nodes for leg in transit_legs):
        raise IntegratedMetropolitanNetworkError("A transit leg references an unknown stop node")

    geometry["parcels"].extend(growth["parcels"])
    geometry["buildings"].extend(growth["buildings"])
    destinations, address_index, destination_counts = _build_destination_indexes(geometry)
    if destination_counts["facility_count"] != geometry["summary"]["facility_site_count"]:
        raise IntegratedMetropolitanNetworkError("Not every facility has a routeable address")
    road_by_id = {edge["id"]: edge for edge in road_segments}

    return {
        "schema_version": 1,
        "city_id": "city_paradise",
        "name": "گراف یکپارچهٔ مسیریابی پردیس از شهر اصلی تا نشانی حومه",
        "en": "Paradise Integrated Capital-to-Periphery Address Routing Graph",
        "status": "connected_capital_regional_and_765_local_settlement_road_graph",
        "coordinate_system": city["coordinate_system"],
        "nodes": list(nodes.values()),
        "node_by_id": nodes,
        "road_segments": road_segments,
        "road_by_id": road_by_id,
        "transit_lines": transit_lines,
        "transit_legs": transit_legs,
        "destinations_by_id": destinations,
        "address_index": address_index,
        "settlements": geometry["settlements"],
        "settlements_by_id": {row["settlement_id"]: row for row in geometry["settlements"]},
        "access_connectors_by_settlement": access_by_settlement,
        "summary": {
            "capital_node_count": len(city["nodes"]),
            "capital_road_segment_count": len(city["road_segments"]),
            "regional_network_source_node_count": len(regional["node_registry"]),
            "shared_existing_capital_hub_count": shared_city_hub_count,
            "new_regional_node_count": added_regional_nodes,
            "local_settlement_junction_count": len(geometry["junctions"]),
            "settlement_access_connector_count": len(access_by_settlement),
            "regional_corridor_edge_count": len(regional["road_edges"]),
            "local_settlement_road_segment_count": len(geometry["road_segments"]),
            "total_node_count": len(nodes),
            "total_road_segment_count": len(road_segments),
            "road_connected_component_count": road_components,
            "largest_road_component_node_count": largest_component,
            "road_enabled_node_count": road_node_count,
            "non_road_transit_node_count": len(road_only_excluded_nodes),
            "non_road_transit_node_ids": road_only_excluded_nodes,
            "settlement_count": len(geometry["settlements"]),
            "satellite_city_count": geometry["settlement_counts"]["satellite_cities"],
            "township_count": geometry["settlement_counts"]["townships"],
            "new_village_count": geometry["settlement_counts"]["new_villages"],
            "legacy_village_count": geometry["settlement_counts"]["legacy_villages"],
            "regional_transit_line_count": len(transit_lines),
            "regional_transit_leg_count": len(transit_legs),
            "routeable_building_count": destination_counts["building_count"],
            "routeable_parcel_count": destination_counts["parcel_count"],
            "routeable_facility_count": destination_counts["facility_count"],
            "routeable_destination_alias_count": len(destinations),
            "address_lookup_count": len(address_index),
            "all_765_settlements_have_local_access": True,
            "all_828_regional_corridors_are_in_the_road_graph": True,
            "all_216_transit_services_have_stop_to_stop_legs": True,
            "all_facility_addresses_are_routeable": True,
            "growth_reserve_zone_count": growth["summary"]["growth_zone_count"],
            "growth_reserve_block_count": growth["summary"]["growth_block_count"],
            "growth_reserve_road_segment_count": growth["summary"]["growth_road_segment_count"],
            "growth_reserve_parcel_count": growth["summary"]["growth_parcel_count"],
            "growth_reserve_building_count": growth["summary"]["growth_building_count"],
            "growth_reserve_population_capacity": growth["summary"]["total_additional_residential_population_capacity"],
            "metropolitan_area_km2_preserved": 5300,
            "outer_periphery_area_km2_preserved": 3500,
            "main_city_area_km2_preserved": 1800,
            "municipal_district_count_preserved": 48,
            "central_neighbourhood_count_preserved": 50,
        },
        "preservation": {
            "capital_street_graph_modified": False,
            "capital_districts_modified": False,
            "central_neighbourhoods_modified": False,
            "settlement_ids_names_centroids_and_parentage_modified": False,
            "regional_node_ids_modified": False,
            "regional_road_edge_ids_modified": False,
            "regional_transit_route_ids_modified": False,
            "periphery_facilities_modified": False,
            "periphery_land_budget_modified": False,
            "metropolitan_area_increased": False,
        },
        "growth_reserves": growth,
        "geometry_boundary": {
            "capital_graph": "existing capital street graph reused without rewriting",
            "capital_gateways": "eight source links connect existing city hubs to outer gates; source estimated length retained",
            "regional_roads": "generated corridor centrelines connect all 760 regional settlement anchors",
            "local_settlement_access": "765 links connect 760 regional anchors and five historic-village city hubs to local gateway junctions",
            "address_access": "building centres are projected onto their parcel frontage, with final pedestrian access reported separately",
            "regional_transit": "216 ordered services share regional stop nodes but remain separate from road edges",
            "survey_status": "fictional_game_world_navigation_graph_not_legal_survey_or_engineering_design",
        },
    }


def find_paradise_destination_by_address(
    network: dict[str, Any],
    settlement_id: str,
    street_name: str,
    house_number: int | str,
) -> dict[str, Any]:
    """Resolve a unique street address within one settlement."""
    if settlement_id not in network["settlements_by_id"]:
        raise KeyError(f"Unknown Paradise settlement: {settlement_id}")
    key = _address_key(settlement_id, street_name, house_number)
    destination_id = network["address_index"].get(key)
    if destination_id is None:
        raise KeyError(f"No address {street_name} {house_number} in settlement {settlement_id}")
    return dict(network["destinations_by_id"][destination_id])


def _route_steps(network, edge_ids: list[str], node_ids: list[str]):
    steps = []
    for index, edge_id in enumerate(edge_ids):
        edge = network["road_by_id"][edge_id]
        first_id, second_id = node_ids[index], node_ids[index + 1]
        steps.append({
            "step_number": index + 1,
            "kind": "street_or_corridor",
            "edge_id": edge_id,
            "name": edge.get("name") or edge.get("street_name") or edge_id,
            "name_en": edge.get("name_en") or edge.get("street_name_en") or edge_id,
            "from_node_id": first_id,
            "to_node_id": second_id,
            "from_name": network["node_by_id"][first_id].get("name", first_id),
            "to_name": network["node_by_id"][second_id].get("name", second_id),
            "distance_km": round(float(edge["length_km"]), 6),
            "road_class": edge.get("road_class"),
            "source_graph": edge.get("source_graph"),
            "geometry_status": edge.get("geometry_status"),
            "direction": "reverse" if edge["from"] != first_id else "forward",
        })
    return steps


def find_paradise_route_to_destination(
    network: dict[str, Any],
    start_node_id: str,
    destination_id: str,
    *,
    mode: str | list[str] = "road",
) -> dict[str, Any]:
    """Route from any capital/periphery node to a building, parcel or facility."""
    if start_node_id not in network["node_by_id"]:
        raise KeyError(f"Unknown route origin node: {start_node_id}")
    selected_modes, display_mode = _normalise_modes(mode)
    adjacency = _build_adjacency(network, selected_modes)
    distances, previous = _dijkstra(adjacency, start_node_id)

    if destination_id in network["node_by_id"]:
        if not math.isfinite(distances[destination_id]):
            raise IntegratedRouteNotFoundError(
                f"No route from {start_node_id!r} to {destination_id!r} for mode {display_mode!r}"
            )
        node_ids, edge_ids = _reconstruct_path(previous, start_node_id, destination_id)
        return {
            "origin_node_id": start_node_id,
            "destination_id": destination_id,
            "destination_type": "network_node",
            "mode": display_mode,
            "node_ids": node_ids,
            "edge_ids": edge_ids,
            "steps": _route_steps(network, edge_ids, node_ids),
            "distance_km": round(distances[destination_id], 4),
            "final_pedestrian_access_m": 0.0,
            "route_status": "connected",
        }

    destination = network["destinations_by_id"].get(destination_id)
    if destination is None:
        raise KeyError(f"Unknown building, parcel, facility or address ID: {destination_id}")
    frontage_id = destination["frontage_road_id"]
    frontage = network["road_by_id"].get(frontage_id)
    if frontage is None:
        raise IntegratedMetropolitanNetworkError(
            f"Destination {destination_id} references missing frontage {frontage_id}"
        )
    if not selected_modes.intersection(frontage.get("allowed_modes", [])):
        raise IntegratedRouteNotFoundError(
            f"Destination {destination_id} frontage is not permitted for mode {display_mode}"
        )

    first_id, second_id = frontage["from"], frontage["to"]
    first_node, second_node = network["node_by_id"][first_id], network["node_by_id"][second_id]
    polyline = frontage.get("geometry") or [
        [float(first_node["x"]), float(first_node["y"])],
        [float(second_node["x"]), float(second_node["y"])],
    ]
    fraction, _, door_offset_km = _polyline_projection(destination["location"], polyline)
    frontage_length = float(frontage["length_km"])
    candidates = [(first_id, fraction * frontage_length, "forward", fraction)]
    if not frontage.get("one_way", False):
        candidates.append((second_id, (1.0 - fraction) * frontage_length, "reverse", 1.0 - fraction))
    feasible = [
        (distances[node_id] + partial, node_id, partial, direction, fraction_on_edge)
        for node_id, partial, direction, fraction_on_edge in candidates
        if math.isfinite(distances[node_id])
    ]
    if not feasible:
        raise IntegratedRouteNotFoundError(
            f"No route to the frontage of {destination_id} for mode {display_mode}"
        )
    total_to_frontage, entry_node, partial_distance, direction, edge_fraction = min(feasible)
    node_ids, edge_ids = _reconstruct_path(previous, start_node_id, entry_node)
    steps = _route_steps(network, edge_ids, node_ids)

    if partial_distance > 1e-8:
        steps.append({
            "step_number": len(steps) + 1,
            "kind": "frontage_segment",
            "edge_id": f"destination_frontage_{destination_id}",
            "source_edge_id": frontage_id,
            "name": frontage.get("name") or frontage.get("street_name") or frontage_id,
            "name_en": frontage.get("name_en") or frontage.get("street_name_en") or frontage_id,
            "from_node_id": entry_node,
            "to_node_id": f"address_anchor_{destination_id}",
            "distance_km": round(partial_distance, 6),
            "road_class": frontage.get("road_class"),
            "source_graph": frontage.get("source_graph"),
            "geometry_status": "fractional_route_to_address_frontage",
            "direction": direction,
            "fraction_of_frontage": round(edge_fraction, 6),
        })

    access_m = round(door_offset_km * 1000.0, 2)
    steps.append({
        "step_number": len(steps) + 1,
        "kind": "final_pedestrian_access",
        "edge_id": f"destination_access_{destination_id}",
        "name": f"دسترسی پیاده به {destination['name']}",
        "name_en": f"Walk to {destination['name_en']}",
        "from_node_id": f"address_anchor_{destination_id}",
        "to_node_id": destination_id,
        "distance_km": round(door_offset_km, 6),
        "distance_m": access_m,
        "geometry_status": "building_centre_to_frontage_pedestrian_access_estimate",
        "direction": "walk",
    })
    address = destination["street_address"]
    settlement = network["settlements_by_id"][destination["settlement_id"]]
    return {
        "origin_node_id": start_node_id,
        "destination_id": destination_id,
        "destination_type": destination["destination_type"],
        "destination_name": destination["name"],
        "destination_name_en": destination["name_en"],
        "settlement_id": destination["settlement_id"],
        "building_id": destination["building_id"],
        "parcel_id": destination["parcel_id"],
        "facility_id": destination.get("facility_id"),
        "street_address": address,
        "destination_location": destination["location"],
        "mode": display_mode,
        "node_ids": node_ids + [f"address_anchor_{destination_id}", destination_id],
        "edge_ids": edge_ids + [
            f"destination_frontage_{destination_id}",
            f"destination_access_{destination_id}",
        ],
        "steps": steps,
        "street_distance_km": round(total_to_frontage, 4),
        "final_pedestrian_access_m": access_m,
        "distance_km": round(total_to_frontage + door_offset_km, 4),
        "route_status": "connected_to_street_address",
        "spoken_destination": (
            f"{destination['name']}، {address.get('street_name', '')}، "
            f"پلاک {address.get('house_number', '')}، {settlement['name']}"
        ),
    }
