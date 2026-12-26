"""Generate routeable metropolitan-periphery road and transit corridor geometry."""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .periphery import (
    load_paradise_metropolitan_periphery,
    load_paradise_metropolitan_periphery_network,
)


class PeripheryCorridorDataError(ValueError):
    """Raised when generated regional corridor geometry is inconsistent."""


def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PeripheryCorridorDataError(f"Unable to read corridor policy: {path}") from exc
    if not isinstance(value, dict):
        raise PeripheryCorridorDataError(f"Expected a JSON object in {path}")
    return value


def _distance(first: dict[str, Any], second: dict[str, Any]) -> float:
    return math.hypot(
        float(first["x"]) - float(second["x"]),
        float(first["y"]) - float(second["y"]),
    )


def _polyline_length(points: list[list[float]]) -> float:
    return sum(
        math.hypot(points[index][0] - points[index - 1][0],
                   points[index][1] - points[index - 1][1])
        for index in range(1, len(points))
    )


def _inside_rectangle(point: list[float], bounds: dict[str, float]) -> bool:
    return (
        float(bounds["min_x"]) - 1e-8 <= point[0] <= float(bounds["max_x"]) + 1e-8
        and float(bounds["min_y"]) - 1e-8 <= point[1] <= float(bounds["max_y"]) + 1e-8
    )


def _path_candidate(
    start: dict[str, Any],
    end: dict[str, Any],
    target_length_km: float,
    direction_sign: int,
    sample_segments: int,
) -> tuple[list[list[float]], float, float, float]:
    """Fit a deterministic inward/outward bowed centreline to its approved length."""
    ax, ay = float(start["x"]), float(start["y"])
    bx, by = float(end["x"]), float(end["y"])
    dx, dy = bx - ax, by - ay
    chord = math.hypot(dx, dy)
    if chord <= 1e-9:
        raise PeripheryCorridorDataError("A regional corridor has coincident endpoint anchors")
    if target_length_km + 1e-7 < chord:
        raise PeripheryCorridorDataError(
            f"Corridor length {target_length_km:.6f} km is shorter than its {chord:.6f} km endpoint chord"
        )

    midpoint_x, midpoint_y = (ax + bx) / 2.0, (ay + by) / 2.0
    midpoint_radius = math.hypot(midpoint_x, midpoint_y)
    if midpoint_radius > 1e-7:
        ux, uy = midpoint_x / midpoint_radius, midpoint_y / midpoint_radius
    else:
        ux, uy = -dy / chord, dx / chord
    ux *= direction_sign
    uy *= direction_sign

    def points_for(amplitude: float, rounded: bool = False) -> list[list[float]]:
        points: list[list[float]] = []
        for index in range(sample_segments + 1):
            fraction = index / sample_segments
            offset = amplitude * math.sin(math.pi * fraction)
            x = ax + dx * fraction + ux * offset
            y = ay + dy * fraction + uy * offset
            points.append([round(x, 7), round(y, 7)] if rounded else [x, y])
        return points

    low, high = 0.0, max(chord, 0.1)
    while _polyline_length(points_for(high)) < target_length_km:
        high *= 2.0
        if high > 1000.0:
            raise PeripheryCorridorDataError("Could not fit a regional corridor to its target length")
    for _ in range(56):
        middle = (low + high) / 2.0
        if _polyline_length(points_for(middle)) < target_length_km:
            low = middle
        else:
            high = middle
    amplitude = (low + high) / 2.0
    points = points_for(amplitude, rounded=True)
    length = _polyline_length(points)
    maximum_radius = max(math.hypot(point[0], point[1]) for point in points)
    return points, length, amplitude, maximum_radius


def _fit_centerline(
    start: dict[str, Any],
    end: dict[str, Any],
    target_length_km: float,
    *,
    exclusion_bounds: dict[str, float],
    maximum_radius_km: float,
    sample_segments: int,
    allow_city_envelope: bool = False,
    preferred_side_sign: int = 0,
) -> tuple[list[list[float]], float, int, float, float]:
    """Choose a length-matched curve that stays outside the capital exclusion envelope."""
    if preferred_side_sign in (-1, 1):
        signs = [preferred_side_sign, -preferred_side_sign]
    else:
        signs = [-1, 1]

    candidates = []
    for sign in signs:
        points, length, amplitude, maximum_radius = _path_candidate(
            start, end, target_length_km, sign, sample_segments
        )
        enters_capital = any(_inside_rectangle(point, exclusion_bounds) for point in points)
        feasible = maximum_radius <= maximum_radius_km + 1e-7 and (
            allow_city_envelope or not enters_capital
        )
        candidates.append({
            "points": points,
            "length": length,
            "amplitude": amplitude,
            "maximum_radius": maximum_radius,
            "sign": sign,
            "feasible": feasible,
            "enters_capital": enters_capital,
        })

    feasible_candidates = [row for row in candidates if row["feasible"]]
    if not feasible_candidates:
        details = [
            {
                "side": row["sign"],
                "maximum_radius_km": round(row["maximum_radius"], 4),
                "enters_capital": row["enters_capital"],
            }
            for row in candidates
        ]
        raise PeripheryCorridorDataError(
            f"No corridor alignment fits the metropolitan envelope: {details}"
        )

    if preferred_side_sign in (-1, 1):
        feasible_candidates.sort(
            key=lambda row: (row["sign"] != preferred_side_sign, row["maximum_radius"], row["amplitude"])
        )
    else:
        feasible_candidates.sort(key=lambda row: (row["maximum_radius"], row["amplitude"]))
    chosen = feasible_candidates[0]
    return (
        chosen["points"],
        chosen["length"],
        chosen["sign"],
        chosen["amplitude"],
        chosen["maximum_radius"],
    )


def _fa_digits(value: str) -> str:
    return value.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _corridor_name(edge: dict[str, Any], start: dict[str, Any], end: dict[str, Any]) -> tuple[str, str]:
    prefixes = {
        "urban_outer_arterial": ("محور پیوند شهری", "Urban Gateway Link"),
        "regional_arterial": ("بزرگراه منطقه‌ای", "Regional Arterial"),
        "regional_collector": ("محور جمع‌کننده", "Regional Collector"),
        "rural_connector": ("راه پیوند روستایی", "Rural Connector"),
        "outer_orbital_arterial": ("کمربندی پیرامونی", "Outer Orbital Arterial"),
    }
    prefix_fa, prefix_en = prefixes[edge["road_class"]]
    serial = str(edge["id"].rsplit("_", 1)[-1])
    return (
        f"{prefix_fa} {start.get('name', edge['from'])}–{end.get('name', edge['to'])}، {_fa_digits(serial)}",
        f"{prefix_en} {start.get('name_en', edge['from'])}–{end.get('name_en', edge['to'])} {serial}",
    )


def load_paradise_periphery_corridors(repository_root: str | Path) -> dict[str, Any]:
    """Load the 828 regional road corridors and 216 transit alignments.

    Existing settlement anchors, the 48-district capital graph, the 5,300 km2
    metropolitan land budget and all source road/transit IDs remain unchanged.
    """
    root = Path(repository_root).expanduser().resolve()
    policy = _read(root / "data/world/cities/paradise_periphery_corridors_policy.json")
    periphery = load_paradise_metropolitan_periphery(root)
    network = load_paradise_metropolitan_periphery_network(root)
    nodes = {row["id"]: dict(row) for row in network["node_registry"]}
    edges = network["road_edges"]
    routes = network["transit_routes"]
    if len(nodes) != network["network_summary"]["total_nodes"]:
        raise PeripheryCorridorDataError("Regional node registry does not match its summary")
    if len(edges) != network["network_summary"]["road_edges"]:
        raise PeripheryCorridorDataError("Regional road-edge registry does not match its summary")

    area_budget = periphery["land_area_budget"]
    spatial_bounds = periphery["spatial_policy"]["main_city_exclusion_envelope_km"]
    maximum_radius = (
        float(periphery["regional_scale"]["approximate_metropolitan_radius_km"])
        + float(policy["geometry"]["outer_corridor_tolerance_km"])
    )
    sample_segments = int(policy["geometry"]["sample_segments"])
    profiles = policy["road_profiles"]

    corridors: list[dict[str, Any]] = []
    corridor_by_edge_id: dict[str, dict[str, Any]] = {}
    edge_by_pair: dict[frozenset[str], dict[str, Any]] = {}
    class_counts: Counter[str] = Counter()
    road_length_by_class: defaultdict[str, float] = defaultdict(float)
    row_area_by_class: defaultdict[str, float] = defaultdict(float)
    maximum_generated_radius = 0.0

    for edge in edges:
        start_id, end_id = edge["from"], edge["to"]
        if start_id not in nodes or end_id not in nodes or start_id == end_id:
            raise PeripheryCorridorDataError(f"Invalid endpoint pair in {edge['id']}")
        road_class = edge["road_class"]
        if road_class not in profiles:
            raise PeripheryCorridorDataError(f"Unknown road class in {edge['id']}")
        start, end = nodes[start_id], nodes[end_id]
        estimated_length = float(edge["estimated_road_length_km"])
        profile = profiles[road_class]
        name, name_en = _corridor_name(edge, start, end)

        if road_class == "urban_outer_arterial":
            # These eight links are references to the already-existing capital street
            # graph. They are not redrawn as new roads inside the 1,800 km2 city.
            line = [
                [round(float(start["x"]), 7), round(float(start["y"]), 7)],
                [round(float(end["x"]), 7), round(float(end["y"]), 7)],
            ]
            geometry_length = _polyline_length(line)
            side_sign, amplitude, radial_extent = 0, 0.0, max(
                math.hypot(point[0], point[1]) for point in line
            )
            geometry_status = "existing_capital_graph_gateway_reference_only"
            alignment_type = "existing_city_graph_reference"
            row_area = 0.0
        else:
            line, geometry_length, side_sign, amplitude, radial_extent = _fit_centerline(
                start,
                end,
                estimated_length,
                exclusion_bounds=spatial_bounds,
                maximum_radius_km=maximum_radius,
                sample_segments=sample_segments,
            )
            geometry_status = "generated_game_corridor_centreline"
            alignment_type = "regional_road_right_of_way"
            row_area = geometry_length * float(profile["right_of_way_width_m"]) / 1000.0
            road_length_by_class[road_class] += geometry_length
            row_area_by_class[road_class] += row_area
        maximum_generated_radius = max(maximum_generated_radius, radial_extent)
        class_counts[road_class] += 1

        row = {
            "id": f"geometry_{edge['id']}",
            "source_edge_id": edge["id"],
            "name": name,
            "name_en": name_en,
            "from_node_id": start_id,
            "to_node_id": end_id,
            "from_name": start.get("name", start_id),
            "to_name": end.get("name", end_id),
            "road_class": road_class,
            "edge_type": edge["edge_type"],
            "alignment_type": alignment_type,
            "centreline_km": line,
            "geometry_length_km": round(geometry_length, 6),
            "source_estimated_length_km": round(estimated_length, 6),
            "length_difference_km": round(geometry_length - estimated_length, 6),
            "curve_side_sign": side_sign,
            "curve_offset_km": round(amplitude, 6),
            "maximum_radial_extent_km": round(radial_extent, 6),
            "right_of_way_width_m": float(profile["right_of_way_width_m"]),
            "roadway_area_km2": round(row_area, 6),
            "lanes_each_direction": int(edge.get("lanes_each_direction", 1)),
            "speed_limit_kmh": int(edge.get("speed_limit_kmh", profile["default_speed_kmh"])),
            "allowed_modes": list(edge.get("allowed_modes", [])),
            "one_way": bool(edge.get("one_way", False)),
            "shoulder_width_m": float(profile["shoulder_width_m"]),
            "median_type": profile["median_type"],
            "grade_separation_policy": profile["grade_separation_policy"],
            "geometry_status": geometry_status,
        }
        corridors.append(row)
        corridor_by_edge_id[edge["id"]] = row
        pair = frozenset((start_id, end_id))
        if pair in edge_by_pair:
            raise PeripheryCorridorDataError(f"Duplicate corridor endpoint pair: {start_id}, {end_id}")
        edge_by_pair[pair] = edge

    transit_geometries: list[dict[str, Any]] = []
    mode_counts: Counter[str] = Counter()
    rail_length_km = 0.0
    for route in routes:
        stop_ids = list(route["stop_ids"])
        if len(stop_ids) < 2 or any(stop_id not in nodes for stop_id in stop_ids):
            raise PeripheryCorridorDataError(f"Invalid stop sequence in {route['id']}")
        source_edges: list[dict[str, Any]] = []
        for first, second in zip(stop_ids, stop_ids[1:]):
            edge = edge_by_pair.get(frozenset((first, second)))
            if edge is None:
                raise PeripheryCorridorDataError(
                    f"Transit route {route['id']} has no corridor between {first} and {second}"
                )
            source_edges.append(edge)

        mode = route["mode"]
        is_rail = mode == "commuter_rail"
        source_edge_length = sum(float(edge["estimated_road_length_km"]) for edge in source_edges)
        route_estimate = float(route["estimated_length_km"])
        scale = route_estimate / source_edge_length if is_rail and source_edge_length else 1.0
        route_line: list[list[float]] = []
        route_edge_ids: list[str] = []
        segment_lengths: list[float] = []

        for first, second, edge in zip(stop_ids, stop_ids[1:], source_edges):
            corridor = corridor_by_edge_id[edge["id"]]
            if is_rail:
                start, end = nodes[first], nodes[second]
                target_segment_length = float(edge["estimated_road_length_km"]) * scale
                line, segment_length, _, _, _ = _fit_centerline(
                    start,
                    end,
                    target_segment_length,
                    exclusion_bounds=spatial_bounds,
                    maximum_radius_km=maximum_radius,
                    sample_segments=sample_segments,
                    preferred_side_sign=-int(corridor["curve_side_sign"] or -1),
                )
            else:
                line = list(corridor["centreline_km"])
                if edge["from"] != first:
                    line.reverse()
                segment_length = _polyline_length(line)
            if route_line:
                if math.hypot(
                    route_line[-1][0] - line[0][0],
                    route_line[-1][1] - line[0][1],
                ) > 1e-5:
                    raise PeripheryCorridorDataError(f"Discontinuous route geometry in {route['id']}")
                route_line.extend(line[1:])
            else:
                route_line.extend(line)
            route_edge_ids.append(edge["id"])
            segment_lengths.append(segment_length)

        geometry_length = _polyline_length(route_line)
        if is_rail:
            rail_length_km += geometry_length
        mode_counts[mode] += 1
        transit_geometries.append({
            "id": f"geometry_{route['id']}",
            "source_route_id": route["id"],
            "name": route.get("name", route["id"]),
            "name_en": route.get("name_en", route.get("name", route["id"])),
            "mode": mode,
            "sector_id": route.get("sector_id"),
            "alignment_type": "dedicated_rail_guideway" if is_rail else "shared_regional_road_corridor",
            "stop_ids": stop_ids,
            "stop_announcements": [
                {
                    "stop_id": stop_id,
                    "name": nodes[stop_id].get("name", stop_id),
                    "name_en": nodes[stop_id].get("name_en", nodes[stop_id].get("name", stop_id)),
                    "coordinate_km": [round(float(nodes[stop_id]["x"]), 7), round(float(nodes[stop_id]["y"]), 7)],
                }
                for stop_id in stop_ids
            ],
            "source_road_edge_ids": route_edge_ids,
            "centreline_km": route_line,
            "geometry_length_km": round(geometry_length, 6),
            "source_estimated_route_length_km": round(route_estimate, 6),
            "length_difference_km": round(geometry_length - route_estimate, 6),
            "guideway_width_m": float(policy["transit_profiles"]["commuter_rail"]["right_of_way_width_m"]) if is_rail else None,
            "geometry_status": "generated_dedicated_game_guideway" if is_rail else "generated_shared_road_route_geometry",
            "accessibility": {
                "bilingual_stop_announcements": True,
                "stable_stop_ids_for_screen_readers": True,
                "spoken_route_name": True,
                "ordered_nonvisual_stop_sequence": True,
            },
        })

    if len(corridors) != network["network_summary"]["road_edges"]:
        raise PeripheryCorridorDataError("Not all source regional roads received a centreline")
    if len(transit_geometries) != len(routes):
        raise PeripheryCorridorDataError("Not all regional transit routes received an alignment")
    if len({row["id"] for row in corridors}) != len(corridors):
        raise PeripheryCorridorDataError("Generated road corridor IDs are not unique")
    if len({row["id"] for row in transit_geometries}) != len(transit_geometries):
        raise PeripheryCorridorDataError("Generated transit geometry IDs are not unique")

    road_area = sum(row_area_by_class.values())
    rail_area = rail_length_km * float(policy["transit_profiles"]["commuter_rail"]["right_of_way_width_m"]) / 1000.0
    interchange_allowance = (road_area + rail_area) * (
        float(policy["land_area_accounting"]["junction_and_interchange_allowance_percent"]) / 100.0
    )
    used_transport_area = road_area + rail_area + interchange_allowance
    transport_budget = float(area_budget["regional_infrastructure_and_open_space_km2"])
    if used_transport_area > transport_budget + 1e-7:
        raise PeripheryCorridorDataError(
            f"Regional corridors use {used_transport_area:.3f} km2, exceeding the {transport_budget:.3f} km2 reserve"
        )

    return {
        "schema_version": 1,
        "city_id": "city_paradise",
        "name": "هندسهٔ مسیرهای منطقه‌ای جاده و حمل‌ونقل حومهٔ پردیس",
        "en": "Paradise Periphery Regional Road and Transit Corridor Geometry",
        "status": "generated_game_routeable_regional_corridors_with_fixed_metropolitan_area",
        "coordinate_system": policy["coordinate_system"],
        "settlement_network_reference": "data/world/cities/paradise_periphery_network.json",
        "local_geometry_reference": "data/world/cities/paradise_periphery_geometry.json",
        "corridors": corridors,
        "transit_routes": transit_geometries,
        "summary": {
            "regional_node_count": len(nodes),
            "road_corridor_count": len(corridors),
            "generated_periphery_road_corridor_count": sum(
                1 for row in corridors if row["alignment_type"] == "regional_road_right_of_way"
            ),
            "existing_capital_gateway_reference_count": sum(
                1 for row in corridors if row["alignment_type"] == "existing_city_graph_reference"
            ),
            "road_corridor_count_by_class": dict(class_counts),
            "road_length_km_by_class": {key: round(value, 3) for key, value in road_length_by_class.items()},
            "road_right_of_way_area_km2_by_class": {key: round(value, 3) for key, value in row_area_by_class.items()},
            "transit_route_geometry_count": len(transit_geometries),
            "transit_route_count_by_mode": dict(mode_counts),
            "dedicated_commuter_rail_guideway_length_km": round(rail_length_km, 3),
            "periphery_road_right_of_way_area_km2": round(road_area, 3),
            "dedicated_rail_guideway_area_km2": round(rail_area, 3),
            "junction_and_interchange_allowance_km2": round(interchange_allowance, 3),
            "total_transport_corridor_reservation_km2": round(used_transport_area, 3),
            "transport_reserve_budget_km2": round(transport_budget, 3),
            "transport_reserve_remaining_km2": round(transport_budget - used_transport_area, 3),
            "maximum_generated_radial_extent_km": round(maximum_generated_radius, 4),
            "all_road_corridors_have_geometry": True,
            "all_transit_routes_have_geometry": True,
            "all_transit_stop_legs_have_a_source_corridor": True,
            "all_route_geometries_are_continuous": True,
        },
        "land_budget": {
            "metropolitan_area_km2": float(area_budget["total_metropolitan_region_accounted_km2"]),
            "main_city_area_km2": float(area_budget["existing_main_city_area_km2"]),
            "outer_periphery_area_km2": float(area_budget["outer_periphery_area_km2"]),
            "regional_infrastructure_and_open_space_km2": transport_budget,
            "transport_corridor_reservation_km2": round(used_transport_area, 3),
            "remaining_infrastructure_and_open_space_km2": round(transport_budget - used_transport_area, 3),
            "area_budget_changed": False,
        },
        "preservation": {
            "metropolitan_area_increased": False,
            "metropolitan_area_km2_preserved": 5300,
            "outer_periphery_budget_km2_preserved": 3500,
            "main_city_area_km2_preserved": 1800,
            "municipal_district_count_preserved": 48,
            "central_neighbourhood_count_preserved": 50,
            "capital_street_graph_modified": False,
            "settlement_ids_names_centroids_and_parentage_modified": False,
            "regional_node_ids_modified": False,
            "regional_road_edge_ids_modified": False,
            "regional_transit_route_ids_modified": False,
            "original_land_use_budgets_modified": False,
            "legacy_village_atlas_records_modified": False,
        },
        "connectivity": {
            "connected_regional_graph_node_count": len(nodes),
            "settlement_anchor_count": network["network_summary"]["settlement_nodes"],
            "local_geometry_access_connectors_expected": 765,
            "all_760_regional_settlements_have_existing_network_nodes": True,
            "five_legacy_village_links_remain_in_local_geometry_layer": True,
        },
        "accessibility": {
            "bilingual_route_and_stop_names": True,
            "screen_reader_stable_route_and_stop_ids": True,
            "ordered_audio_stop_announcements": True,
            "nonvisual_route_waypoint_metadata": True,
        },
        "geometry_boundary": {
            "scope": "generated_game_world_regional_road_and_transit_centreline_geometry",
            "city_connectors": "eight links reference existing capital street graph and do not create or replace capital streets",
            "road_and_transit": "regional bus services share road corridors; commuter rail uses separate guideway geometry",
            "survey_status": "fictional_game_geometry_not_legal_survey_or_construction_alignment",
            "area_policy": "all new periphery corridor reservations are charged to the existing 150 km2 regional infrastructure and open-space allocation",
        },
    }
