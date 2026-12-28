"""Generate detailed, connected local geometry for every Paradise periphery settlement."""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .periphery import load_paradise_metropolitan_periphery, load_paradise_metropolitan_periphery_network
from .periphery_facilities import load_paradise_periphery_facilities


class PeripheryGeometryDataError(ValueError):
    """Raised when the detailed peripheral geometry cannot be validated."""


def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PeripheryGeometryDataError(f"Unable to read {path}") from exc
    if not isinstance(value, dict):
        raise PeripheryGeometryDataError(f"Expected a JSON object in {path}")
    return value


def _fa_digits(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _frame(settlement: dict[str, Any]) -> tuple[float, float, float, float]:
    center = settlement["centroid_km"]
    x, y = float(center["x"]), float(center["y"])
    theta = math.atan2(y, x)
    if math.hypot(x, y) < 1e-8:
        theta = math.radians(float(settlement.get("bearing_degrees", 0.0)))
    return x, y, math.cos(theta), math.sin(theta)


def _point(
    local_radial: float, local_tangential: float,
    frame: tuple[float, float, float, float],
) -> dict[str, float]:
    cx, cy, ux, uy = frame
    return {
        "x": round(cx + local_radial * ux - local_tangential * uy, 7),
        "y": round(cy + local_radial * uy + local_tangential * ux, 7),
    }


def _polygon(points: list[tuple[float, float]], frame: tuple[float, float, float, float]) -> list[list[float]]:
    return [
        [point["x"], point["y"]]
        for point in (_point(x, y, frame) for x, y in points)
    ]


def _area(polygon: list[list[float]]) -> float:
    return abs(sum(
        polygon[i][0] * polygon[(i + 1) % len(polygon)][1]
        - polygon[(i + 1) % len(polygon)][0] * polygon[i][1]
        for i in range(len(polygon))
    )) / 2.0


def _bounds(polygon: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def _axes(polygon: list[list[float]]) -> list[tuple[float, float]]:
    axes = []
    for index, first in enumerate(polygon):
        second = polygon[(index + 1) % len(polygon)]
        dx, dy = second[0] - first[0], second[1] - first[1]
        length = math.hypot(dx, dy)
        if length > 1e-12:
            axes.append((-dy / length, dx / length))
    return axes


def _projection(polygon: list[list[float]], axis: tuple[float, float]) -> tuple[float, float]:
    values = [point[0] * axis[0] + point[1] * axis[1] for point in polygon]
    return min(values), max(values)


def _polygons_overlap(first: list[list[float]], second: list[list[float]]) -> bool:
    a, b = _bounds(first), _bounds(second)
    if a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]:
        return False
    for axis in _axes(first) + _axes(second):
        amin, amax = _projection(first, axis)
        bmin, bmax = _projection(second, axis)
        if amax <= bmin + 1e-8 or bmax <= amin + 1e-8:
            return False
    return True


def _tier(settlement: dict[str, Any]) -> str:
    if settlement.get("legacy"):
        return "legacy_village"
    value = settlement.get("tier")
    return {
        "satellite_city": "satellite_city",
        "township": "township",
        "village": "village",
    }[value]


def _supplemental_street_names(policy: dict[str, Any]) -> list[tuple[str, str]]:
    return list(zip(
        policy["street_naming"]["supplemental_fa_suffixes"],
        policy["street_naming"]["supplemental_en_suffixes"],
        strict=True,
    ))


def _street_registry(
    settlement: dict[str, Any], tier: str, profile: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    existing = settlement["local_structure"]["streets"]
    required = int(profile["grid"]["radial_rows"]) + 1 + int(profile["grid"]["tangential_columns"]) + 1
    streets: list[dict[str, Any]] = []
    for row in existing:
        streets.append({
            "id": row["id"],
            "name": row["name"],
            "name_en": row.get("en", row["name"]),
            "source": "preserved_local_structure_street_name",
        })
    names = _supplemental_street_names(policy)
    name_index = 0
    while len(streets) < required:
        fa_suffix, en_suffix = names[name_index % len(names)]
        ordinal = len(streets) + 1
        streets.append({
            "id": f"{settlement['settlement_id']}_geometry_street_{ordinal:02d}",
            "name": f"{settlement['name']}، {fa_suffix}",
            "name_en": f"{settlement['en']} {en_suffix}",
            "source": "supplemental_unique_geometry_street_name",
        })
        name_index += 1
    radial_rows = int(profile["grid"]["radial_rows"])
    tangential_columns = int(profile["grid"]["tangential_columns"])
    radial_street_ids = [row["id"] for row in streets[: radial_rows + 1]]
    tangential_street_ids = [
        row["id"] for row in streets[radial_rows + 1 : radial_rows + 1 + tangential_columns + 1]
    ]
    return streets, radial_street_ids, tangential_street_ids


def _line_class(index: int, count: int, tier: str) -> str:
    if tier in {"satellite_city", "city"}:
        if index in {0, count} or index % 4 == 0:
            return "primary"
        if index % 2 == 0:
            return "collector"
        return "local"
    if tier == "township":
        if index in {0, count, count // 2}:
            return "primary"
        if index % 2 == 0:
            return "collector"
        return "local"
    if index in {0, count}:
        return "primary"
    return "local"


def _road_spec(tier: str, road_class: str, profile: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    width = float(profile["road_width_m"][road_class])
    speed = int(profile["road_speed_kmh"][road_class])
    if tier in {"satellite_city", "city"}:
        modes = policy["roads"]["allowed_modes_city"]
        lanes = 4 if road_class == "primary" else 2
        surface = profile["road_surface"]
        sidewalks = True
    elif tier == "township":
        modes = policy["roads"]["allowed_modes_township"]
        lanes = 2
        surface = profile["road_surface"]
        sidewalks = True
    else:
        modes = policy["roads"]["allowed_modes_village"]
        lanes = 2 if road_class == "primary" else 1
        surface = profile["road_surface"]
        sidewalks = road_class == "primary"
    if road_class == "local" and tier in {"satellite_city", "city"}:
        modes = [mode for mode in modes if mode != "bus"]
    if road_class != "primary" and tier == "township":
        modes = [mode for mode in modes if mode != "bus"]
    return {
        "right_of_way_width_m": width,
        "speed_limit_kmh": speed,
        "lanes": lanes,
        "surface": surface,
        "allowed_modes": modes,
        "sidewalk_both_sides": sidewalks,
        "cycle_lane": tier in {"satellite_city", "city"} and road_class in {"primary", "collector"},
        "accessible_crossing": True,
        "tactile_crossing": True,
        "audible_crossing_signal": True,
    }


def _weighted_land_use(
    settlement: dict[str, Any], tier: str, row: int, column: int,
    policy: dict[str, Any],
) -> str:
    weights = policy["land_use_weights"][tier]
    seed = sum(settlement["settlement_id"].encode("utf-8"))
    bucket = (seed * 17 + row * 37 + column * 53 + row * column * 11) % 100
    cursor = 0
    for category, weight in weights.items():
        cursor += int(weight)
        if bucket < cursor:
            return category
    return next(reversed(weights))


def _facility_building_profile(facility: dict[str, Any], tier: str) -> tuple[int, int, int, float]:
    group = facility.get("facility_group", "civic")
    category = facility.get("category", "")
    if category in {"public_park", "local_park", "playground", "local_playground", "mountain_trailhead", "rural_bus_stop", "demand_pickup_point"}:
        return 1, 0, 0, 0.28
    floors_by_group = {
        "government": (2, 6),
        "health": (2, 8),
        "education": (2, 5),
        "culture": (1, 5),
        "sport": (1, 4),
        "commerce": (1, 5),
        "transport": (1, 3),
        "utility": (1, 2),
        "environment": (1, 2),
        "agriculture": (1, 3),
        "industry": (1, 4),
        "tourism": (1, 4),
        "finance": (2, 6),
        "safety": (1, 4),
        "civic": (1, 3),
    }
    low, high = floors_by_group.get(group, (1, 4))
    seed = sum(facility["id"].encode("utf-8"))
    floors = low + seed % (high - low + 1)
    return floors, 0, 0, 0.62


def _residential_profile(tier: str, parcel_index: int, policy: dict[str, Any], profile: dict[str, Any]) -> tuple[int, int, float]:
    seed = parcel_index * 31 + sum(tier.encode("utf-8")) * 13
    floor_range = profile["residential_building_floors"]
    floors = int(floor_range[0]) + seed % (int(floor_range[1]) - int(floor_range[0]) + 1)
    unit_tier = "village" if tier == "legacy_village" else tier
    unit_range = policy["buildings"]["residential_unit_counts_by_tier"][unit_tier]
    units = int(unit_range[0]) + (seed * 7) % (int(unit_range[1]) - int(unit_range[0]) + 1)
    return floors, units, 0.62


def _accessibility(tier: str, facility: dict[str, Any] | None) -> dict[str, Any]:
    if facility is not None:
        return {
            "step_free_public_entrance": True,
            "accessible_restroom": True,
            "tactile_wayfinding": True,
            "audible_wayfinding": True,
            "screen_reader_information": True,
        }
    return {
        "step_free_common_entry": tier in {"satellite_city", "township"},
        "accessible_common_path": True,
        "address_screen_reader_compatible": True,
    }


def load_paradise_periphery_geometry(repository_root: str | Path) -> dict[str, Any]:
    """Generate street, block, parcel and building geometry for all 765 settlements.

    Existing catalogue centroids, IDs, names, parentage and land budgets are never
    edited. Compact non-overlapping detailed cores are generated around those
    anchors; unbuilt portions of the original footprints remain explicit growth
    reserves. Five legacy villages attach to existing citywide hub references.
    """
    root = Path(repository_root).expanduser().resolve()
    policy = _read(root / "data/world/cities/paradise_periphery_geometry.json")
    periphery = load_paradise_metropolitan_periphery(root)
    regional = load_paradise_metropolitan_periphery_network(root)
    facility_data = load_paradise_periphery_facilities(root)
    atlas = _read(root / "data/world/atlas.json")
    city_graph = _read(root / "data/world/cities/paradise_metropolitan_street_graph.json")

    blueprint_by_id = {row["settlement_id"]: row for row in facility_data["settlement_blueprints"]}
    facilities_by_settlement: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in facility_data["facilities"]:
        facilities_by_settlement[row["settlement_id"]].append(row)
    regional_nodes = {row["id"]: row for row in regional["node_registry"]}
    hubs = list(city_graph["district_hubs"])
    settlements: list[dict[str, Any]] = []
    for source, tier in (
        (periphery["satellite_cities"], "satellite_city"),
        (periphery["townships"], "township"),
        (periphery["villages"], "village"),
    ):
        for row in source:
            settlements.append({
                **row,
                "tier": tier,
                "legacy": False,
                "centroid_km": dict(row["centroid_km"]),
                "settlement_id": row["id"],
            })
    legacy_ids = {f"village_{index:02d}" for index in range(1, 6)}
    legacy_rows = [row for row in atlas.get("villages", []) if row.get("id") in legacy_ids]
    if len(legacy_rows) != 5:
        raise PeripheryGeometryDataError("The five preserved legacy villages were not found in atlas.json")
    for row in legacy_rows:
        settlements.append({
            **row,
            "tier": "legacy_village",
            "legacy": True,
            "centroid_km": {"x": float(row["x"]), "y": float(row["y"])},
            "built_up_footprint_km2": 0.3,
            "sector_id": "legacy_paradise_villages",
            "settlement_id": row["id"],
        })
    if len(settlements) != 765 or len({row["settlement_id"] for row in settlements}) != 765:
        raise PeripheryGeometryDataError("Expected 765 unique settlement geometry records")

    all_junctions: list[dict[str, Any]] = []
    all_roads: list[dict[str, Any]] = []
    all_blocks: list[dict[str, Any]] = []
    all_parcels: list[dict[str, Any]] = []
    all_buildings: list[dict[str, Any]] = []
    all_streets: list[dict[str, Any]] = []
    access_connectors: list[dict[str, Any]] = []
    facility_sites: list[dict[str, Any]] = []
    settlement_geometry: list[dict[str, Any]] = []
    settlement_polygons: list[dict[str, Any]] = []
    neighborhood_registry: list[dict[str, Any]] = []
    area_by_tier: Counter[str] = Counter()
    block_counts: Counter[str] = Counter()
    parcel_counts: Counter[str] = Counter()
    building_counts: Counter[str] = Counter()
    residential_units_by_tier: Counter[str] = Counter()
    facility_building_count = 0

    for settlement_index, settlement in enumerate(settlements):
        sid = settlement["settlement_id"]
        tier = _tier(settlement)
        profile = policy["geometry_profiles"][tier]
        blueprint = blueprint_by_id[sid]
        frame = _frame(settlement)
        radial_size = float(profile["core_dimensions_km"]["radial"])
        tangential_size = float(profile["core_dimensions_km"]["tangential"])
        rows = int(profile["grid"]["radial_rows"])
        columns = int(profile["grid"]["tangential_columns"])
        radial_step = radial_size / rows
        tangential_step = tangential_size / columns
        zones = blueprint["local_structure"]["districts"]
        neighborhoods = blueprint["local_structure"].get("neighborhoods", [])
        neighborhoods_by_district: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for neighborhood in neighborhoods:
            neighborhoods_by_district[neighborhood["district_id"]].append(neighborhood)
        zone_neighborhood_counts: Counter[str] = Counter()
        neighborhood_registry.extend({**row, "settlement_id": sid, "settlement_name": settlement["name"], "settlement_tier": tier} for row in neighborhoods)
        streets, radial_street_ids, tangential_street_ids = _street_registry(
            blueprint, tier, profile, policy
        )
        street_by_id = {row["id"]: row for row in streets}
        all_streets.extend({
            **row,
            "settlement_id": sid,
            "settlement_tier": tier,
            "geometry_status": "named_local_street_geometry_generated",
        } for row in streets)

        radial_classes = [_line_class(index, rows, tier) for index in range(rows + 1)]
        tangential_classes = [_line_class(index, columns, tier) for index in range(columns + 1)]
        radial_specs = [
            _road_spec(tier, radial_classes[index], profile, policy)
            for index in range(rows + 1)
        ]
        tangential_specs = [
            _road_spec(tier, tangential_classes[index], profile, policy)
            for index in range(columns + 1)
        ]
        center_x, center_y, ux, uy = frame
        local_nodes: dict[tuple[int, int], dict[str, Any]] = {}
        for radial_index in range(rows + 1):
            local_radial = -radial_size / 2 + radial_index * radial_step
            for tangential_index in range(columns + 1):
                local_tangent = -tangential_size / 2 + tangential_index * tangential_step
                position = _point(local_radial, local_tangent, frame)
                node_id = f"geometry_junction_{sid}_r{radial_index:02d}_c{tangential_index:02d}"
                node = {
                    "id": node_id,
                    "name": f"تقاطع {settlement['name']}؛ {radial_index + 1}-{tangential_index + 1}",
                    "name_en": f"{settlement.get('en', settlement['name'])} Junction {radial_index + 1}-{tangential_index + 1}",
                    "node_type": "local_street_intersection",
                    "settlement_id": sid,
                    "settlement_tier": tier,
                    "local_radial_km": round(local_radial, 6),
                    "local_tangential_km": round(local_tangent, 6),
                    "x": position["x"],
                    "y": position["y"],
                    "accessible_crossing": True,
                    "tactile_wayfinding": True,
                    "audible_crossing_signal": True,
                }
                local_nodes[(radial_index, tangential_index)] = node
                all_junctions.append(node)

        radial_road_ids: dict[tuple[int, int], str] = {}
        tangential_road_ids: dict[tuple[int, int], str] = {}
        internal_roads: list[dict[str, Any]] = []
        for radial_index in range(rows + 1):
            spec = radial_specs[radial_index]
            for tangential_index in range(columns):
                first = local_nodes[(radial_index, tangential_index)]
                second = local_nodes[(radial_index, tangential_index + 1)]
                road_id = f"geometry_road_{sid}_r{radial_index:02d}_c{tangential_index:02d}_t"
                street_id = radial_street_ids[radial_index]
                street = street_by_id[street_id]
                length = math.hypot(second["x"] - first["x"], second["y"] - first["y"])
                road = {
                    "id": road_id,
                    "from": first["id"],
                    "to": second["id"],
                    "street_id": street_id,
                    "name": street["name"],
                    "name_en": street["name_en"],
                    "settlement_id": sid,
                    "settlement_tier": tier,
                    "orientation": "tangential",
                    "road_class": f"{spec['surface']}_{radial_classes[radial_index]}_street",
                    "right_of_way_width_m": spec["right_of_way_width_m"],
                    "lanes": spec["lanes"],
                    "speed_limit_kmh": spec["speed_limit_kmh"],
                    "length_km": round(length, 7),
                    "geometry": [[first["x"], first["y"]], [second["x"], second["y"]]],
                    "allowed_modes": list(spec["allowed_modes"]),
                    "one_way": False,
                    "surface": spec["surface"],
                    "sidewalk_both_sides": spec["sidewalk_both_sides"],
                    "cycle_lane": spec["cycle_lane"],
                    "accessible_crossing": spec["accessible_crossing"],
                    "tactile_crossing": spec["tactile_crossing"],
                    "audible_crossing_signal": spec["audible_crossing_signal"],
                    "geometry_status": policy["roads"]["geometry_status"],
                }
                radial_road_ids[(radial_index, tangential_index)] = road_id
                internal_roads.append(road)
        for tangential_index in range(columns + 1):
            spec = tangential_specs[tangential_index]
            for radial_index in range(rows):
                first = local_nodes[(radial_index, tangential_index)]
                second = local_nodes[(radial_index + 1, tangential_index)]
                road_id = f"geometry_road_{sid}_r{radial_index:02d}_c{tangential_index:02d}_r"
                street_id = tangential_street_ids[tangential_index]
                street = street_by_id[street_id]
                length = math.hypot(second["x"] - first["x"], second["y"] - first["y"])
                road = {
                    "id": road_id,
                    "from": first["id"],
                    "to": second["id"],
                    "street_id": street_id,
                    "name": street["name"],
                    "name_en": street["name_en"],
                    "settlement_id": sid,
                    "settlement_tier": tier,
                    "orientation": "radial",
                    "road_class": f"{spec['surface']}_{tangential_classes[tangential_index]}_street",
                    "right_of_way_width_m": spec["right_of_way_width_m"],
                    "lanes": spec["lanes"],
                    "speed_limit_kmh": spec["speed_limit_kmh"],
                    "length_km": round(length, 7),
                    "geometry": [[first["x"], first["y"]], [second["x"], second["y"]]],
                    "allowed_modes": list(spec["allowed_modes"]),
                    "one_way": False,
                    "surface": spec["surface"],
                    "sidewalk_both_sides": spec["sidewalk_both_sides"],
                    "cycle_lane": spec["cycle_lane"],
                    "accessible_crossing": spec["accessible_crossing"],
                    "tactile_crossing": spec["tactile_crossing"],
                    "audible_crossing_signal": spec["audible_crossing_signal"],
                    "geometry_status": policy["roads"]["geometry_status"],
                }
                tangential_road_ids[(radial_index, tangential_index)] = road_id
                internal_roads.append(road)
        all_roads.extend(internal_roads)

        block_lots: list[dict[str, Any]] = []
        local_block_rows: list[dict[str, Any]] = []
        parcels_per_block = (
            int(profile["parcel_subdivision"]["radial_rows"])
            * int(profile["parcel_subdivision"]["tangential_columns"])
        )
        block_ordinal = 0
        parcel_ordinal = 0
        radial_line_widths = [float(spec["right_of_way_width_m"]) / 1000.0 for spec in radial_specs]
        tangential_line_widths = [float(spec["right_of_way_width_m"]) / 1000.0 for spec in tangential_specs]
        for radial_index in range(rows):
            for tangential_index in range(columns):
                block_ordinal += 1
                x0 = -radial_size / 2 + radial_index * radial_step + radial_line_widths[radial_index] / 2
                x1 = -radial_size / 2 + (radial_index + 1) * radial_step - radial_line_widths[radial_index + 1] / 2
                y0 = -tangential_size / 2 + tangential_index * tangential_step + tangential_line_widths[tangential_index] / 2
                y1 = -tangential_size / 2 + (tangential_index + 1) * tangential_step - tangential_line_widths[tangential_index + 1] / 2
                if x1 <= x0 or y1 <= y0:
                    raise PeripheryGeometryDataError(f"Street right-of-way leaves no usable block in {sid}")
                local_polygon = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                polygon = _polygon(local_polygon, frame)
                block_id = f"geometry_block_{sid}_{radial_index:02d}_{tangential_index:02d}"
                zone = zones[(radial_index * 3 + tangential_index * 5 + settlement_index) % len(zones)]
                district_neighborhoods = neighborhoods_by_district.get(zone["id"], [])
                neighborhood = None
                if district_neighborhoods:
                    neighborhood_index = zone_neighborhood_counts[zone["id"]] % len(district_neighborhoods)
                    neighborhood = district_neighborhoods[neighborhood_index]
                    zone_neighborhood_counts[zone["id"]] += 1
                land_use = _weighted_land_use(settlement, tier if tier != "legacy_village" else "village", radial_index, tangential_index, policy)
                frontage_ids = {
                    "inner": radial_road_ids[(radial_index, tangential_index)],
                    "outer": radial_road_ids[(radial_index + 1, tangential_index)],
                    "tangential_negative": tangential_road_ids[(radial_index, tangential_index)],
                    "tangential_positive": tangential_road_ids[(radial_index, tangential_index + 1)],
                }
                block = {
                    "id": block_id,
                    "settlement_id": sid,
                    "settlement_tier": tier,
                    "local_zone_id": zone["id"],
                    "local_zone_name": zone["name"],
                    "local_neighborhood_id": neighborhood["id"] if neighborhood else None,
                    "local_neighborhood_name": neighborhood["name"] if neighborhood else None,
                    "grid": {"radial_row": radial_index, "tangential_column": tangential_index},
                    "centroid": {
                        "x": round(sum(point[0] for point in polygon) / 4, 7),
                        "y": round(sum(point[1] for point in polygon) / 4, 7),
                    },
                    "polygon": polygon,
                    "area_km2": round(_area(polygon), 8),
                    "frontages": frontage_ids,
                    "land_use": land_use,
                    "building_parcel_count": parcels_per_block,
                    "geometry_status": policy["blocks"]["geometry_status"],
                }
                all_blocks.append(block)
                local_block_rows.append(block)

                parcel_rows = int(profile["parcel_subdivision"]["radial_rows"])
                parcel_columns = int(profile["parcel_subdivision"]["tangential_columns"])
                for parcel_row in range(parcel_rows):
                    for parcel_column in range(parcel_columns):
                        parcel_ordinal += 1
                        lot_x0 = x0 + (x1 - x0) * parcel_row / parcel_rows + 0.001
                        lot_x1 = x0 + (x1 - x0) * (parcel_row + 1) / parcel_rows - 0.001
                        lot_y0 = y0 + (y1 - y0) * parcel_column / parcel_columns + 0.001
                        lot_y1 = y0 + (y1 - y0) * (parcel_column + 1) / parcel_columns - 0.001
                        if lot_x1 <= lot_x0 or lot_y1 <= lot_y0:
                            raise PeripheryGeometryDataError(f"Parcel subdivision is too fine in {block_id}")
                        lot_local = [(lot_x0, lot_y0), (lot_x1, lot_y0), (lot_x1, lot_y1), (lot_x0, lot_y1)]
                        lot_polygon = _polygon(lot_local, frame)
                        lot_center = _point((lot_x0 + lot_x1) / 2, (lot_y0 + lot_y1) / 2, frame)
                        side_distances = {
                            "inner": abs((lot_x0 + lot_x1) / 2 - x0),
                            "outer": abs(x1 - (lot_x0 + lot_x1) / 2),
                            "tangential_negative": abs((lot_y0 + lot_y1) / 2 - y0),
                            "tangential_positive": abs(y1 - (lot_y0 + lot_y1) / 2),
                        }
                        frontage_side = min(side_distances, key=side_distances.get)
                        frontage_road_id = frontage_ids[frontage_side]
                        road = next(
                            item for item in internal_roads if item["id"] == frontage_road_id
                        )
                        parity = "even" if (parcel_ordinal + block_ordinal) % 2 == 0 else "odd"
                        house_number = block_ordinal * 100 + parcel_ordinal * 2 + (0 if parity == "even" else 1)
                        parcel_id = f"geometry_parcel_{sid}_{radial_index:02d}_{tangential_index:02d}_{parcel_row:02d}_{parcel_column:02d}"
                        parcel = {
                            "id": parcel_id,
                            "settlement_id": sid,
                            "settlement_tier": tier,
                            "block_id": block_id,
                            "local_zone_id": zone["id"],
                            "polygon": lot_polygon,
                            "centroid": lot_center,
                            "area_m2": round(_area(lot_polygon) * 1_000_000, 2),
                            "land_use": land_use,
                            "frontage_road_id": frontage_road_id,
                            "frontage_side": frontage_side,
                            "access_type": "direct_frontage" if parcel_row in {0, parcel_rows - 1} or parcel_column in {0, parcel_columns - 1} else "shared_court_access",
                            "address": {
                                "street_id": road["street_id"],
                                "street_name": road["name"],
                                "street_name_en": road["name_en"],
                                "house_number": house_number,
                                "parity": parity,
                                "block_id": block_id,
                                "local_zone_name": zone["name"],
                                "local_neighborhood_id": neighborhood["id"] if neighborhood else None,
                                "local_neighborhood_name": neighborhood["name"] if neighborhood else None,
                            },
                            "geometry_status": policy["parcels"]["geometry_status"],
                        }
                        all_parcels.append(parcel)
                        block_lots.append({
                            "parcel": parcel,
                            "local_bounds": (lot_x0, lot_x1, lot_y0, lot_y1),
                            "local_center": ((lot_x0 + lot_x1) / 2, (lot_y0 + lot_y1) / 2),
                            "road": road,
                            "block": block,
                        })

        facility_rows = sorted(facilities_by_settlement.get(sid, []), key=lambda row: row["id"])
        if len(facility_rows) >= len(block_lots):
            raise PeripheryGeometryDataError(f"Not enough parcels for all facilities in {sid}")
        assigned_lots: dict[int, dict[str, Any]] = {}
        available = set(range(len(block_lots)))
        for facility in facility_rows:
            target = facility.get("location", {})
            tx, ty = float(target.get("x", center_x)), float(target.get("y", center_y))
            best_index = min(
                available,
                key=lambda index: (
                    (block_lots[index]["parcel"]["centroid"]["x"] - tx) ** 2
                    + (block_lots[index]["parcel"]["centroid"]["y"] - ty) ** 2,
                    block_lots[index]["parcel"]["id"],
                ),
            )
            assigned_lots[best_index] = facility
            available.remove(best_index)

        settlement_buildings: list[dict[str, Any]] = []
        residential_ordinal = 0
        settlement_parcels = [item["parcel"] for item in block_lots]
        for lot_index, lot in enumerate(block_lots):
            parcel = lot["parcel"]
            facility = assigned_lots.get(lot_index)
            x0, x1, y0, y1 = lot["local_bounds"]
            cx, cy = lot["local_center"]
            if facility is not None:
                group = facility.get("facility_group", "civic")
                category = facility.get("category", "community_facility")
                floors, _, _, footprint_ratio = _facility_building_profile(facility, tier)
                use = f"facility:{category}"
                name = facility["name"]
                name_en = facility.get("en", name)
                residential_units = 0
                structure_type = "facility_structure"
                facility_id = facility["id"]
                facility_building_count += 1
            else:
                residential_ordinal += 1
                facility_id = None
                group = "residential"
                category = "residential_building"
                floors, residential_units, footprint_ratio = _residential_profile(tier, residential_ordinal, policy, profile)
                use = "residential" if parcel["land_use"] not in {"agriculture_or_orchard", "parks_agriculture", "industry_employment", "local_employment", "transport_utilities"} else parcel["land_use"]
                name = f"ساختمان مسکونی {settlement['name']} {_fa_digits(residential_ordinal).zfill(3)}"
                name_en = f"{settlement.get('en', settlement['name'])} Residential Building {residential_ordinal:03d}"
                structure_type = "residential_or_mixed_use_building"
            half_x = (x1 - x0) * footprint_ratio / 2
            half_y = (y1 - y0) * footprint_ratio / 2
            building_local = [
                (cx - half_x, cy - half_y),
                (cx + half_x, cy - half_y),
                (cx + half_x, cy + half_y),
                (cx - half_x, cy + half_y),
            ]
            building_polygon = _polygon(building_local, frame)
            building_id = f"geometry_building_{sid}_{lot_index + 1:05d}"
            parcel["building_id"] = building_id
            parcel["facility_id"] = facility_id
            building = {
                "id": building_id,
                "name": name,
                "name_en": name_en,
                "settlement_id": sid,
                "settlement_tier": tier,
                "block_id": parcel["block_id"],
                "parcel_id": parcel["id"],
                "local_neighborhood_id": parcel["address"].get("local_neighborhood_id"),
                "local_neighborhood_name": parcel["address"].get("local_neighborhood_name"),
                "local_neighborhood_id": parcel["address"].get("local_neighborhood_id"),
                "local_neighborhood_name": parcel["address"].get("local_neighborhood_name"),
                "facility_id": facility_id,
                "facility_category": facility.get("category") if facility is not None else None,
                "building_group": group,
                "building_use": use,
                "structure_type": structure_type,
                "centroid": _point(cx, cy, frame),
                "footprint_polygon": building_polygon,
                "footprint_area_m2": round(_area(building_polygon) * 1_000_000, 2),
                "storeys": floors,
                "height_m": round(floors * 3.2, 1),
                "gross_floor_area_m2": round(_area(building_polygon) * 1_000_000 * floors, 2),
                "residential_units": residential_units,
                "estimated_resident_capacity": residential_units * 3,
                "frontage_road_id": parcel["frontage_road_id"],
                "street_address": parcel["address"],
                "accessibility": _accessibility(tier, facility),
                "geometry_status": policy["buildings"]["building_geometry_status"],
            }
            settlement_buildings.append(building)
            all_buildings.append(building)
            if facility is not None:
                facility["geometry"] = {
                    "building_id": building_id,
                    "parcel_id": parcel["id"],
                    "block_id": parcel["block_id"],
                    "frontage_road_id": parcel["frontage_road_id"],
                    "street_id": parcel["address"]["street_id"],
                    "street_name": parcel["address"]["street_name"],
                    "house_number": parcel["address"]["house_number"],
                    "building_location": building["centroid"],
                    "facility_anchor_to_building_m": round(
                        math.hypot(
                            float(facility["location"]["x"]) - building["centroid"]["x"],
                            float(facility["location"]["y"]) - building["centroid"]["y"],
                        ) * 1000, 2
                    ),
                    "geometry_status": "facility_assigned_to_unique_parcel_and_building",
                }
                facility_sites.append({
                    "facility_id": facility["id"],
                    "building_id": building_id,
                    "parcel_id": parcel["id"],
                    "settlement_id": sid,
                    "location": building["centroid"],
                    "street_address": parcel["address"],
                    "access_road_segment_id": parcel["frontage_road_id"],
                    "geometry_status": "snapped_to_named_local_parcel_and_frontage",
                })

        gateway_column = columns // 2
        gateway_node_id = local_nodes[(0, gateway_column)]["id"]
        gateway_position = {
            "x": local_nodes[(0, gateway_column)]["x"],
            "y": local_nodes[(0, gateway_column)]["y"],
        }
        if settlement.get("legacy"):
            nearest_hub = min(
                hubs,
                key=lambda hub: (
                    (float(hub["x"]) - gateway_position["x"]) ** 2
                    + (float(hub["y"]) - gateway_position["y"]) ** 2,
                    hub["id"],
                ),
            )
            external_node_id = nearest_hub["id"]
            external_position = {"x": float(nearest_hub["x"]), "y": float(nearest_hub["y"])}
            connector_type = "legacy_village_to_existing_citywide_hub"
            connector_status = "planned_schematic_access_connector_not_new_capital_road"
        else:
            external_node = regional_nodes.get(sid)
            if external_node is None:
                raise PeripheryGeometryDataError(f"Missing preserved regional network node for {sid}")
            external_node_id = sid
            external_position = {"x": float(external_node["x"]), "y": float(external_node["y"])}
            connector_type = "periphery_settlement_to_local_gateway"
            connector_status = "generated_local_access_link_to_preserved_regional_node"
        connector_length = math.hypot(
            gateway_position["x"] - external_position["x"],
            gateway_position["y"] - external_position["y"],
        )
        connector_id = f"geometry_access_{sid}"
        access_connectors.append({
            "id": connector_id,
            "from_node_id": external_node_id,
            "to_node_id": gateway_node_id,
            "from_location": external_position,
            "to_location": gateway_position,
            "geometry": [
                [external_position["x"], external_position["y"]],
                [gateway_position["x"], gateway_position["y"]],
            ],
            "length_km": round(connector_length, 6),
            "settlement_id": sid,
            "settlement_tier": tier,
            "connector_type": connector_type,
            "allowed_modes": list(policy["access_connectors"]["modes"]),
            "status": connector_status,
        })

        core_polygon = _polygon([
            (-radial_size / 2, -tangential_size / 2),
            (radial_size / 2, -tangential_size / 2),
            (radial_size / 2, tangential_size / 2),
            (-radial_size / 2, tangential_size / 2),
        ], frame)
        declared_footprint = float(settlement.get("built_up_footprint_km2", 0.3))
        core_area = radial_size * tangential_size
        growth_reserve = max(0.0, declared_footprint - core_area)
        core_id = f"geometry_core_{sid}"
        settlement_polygons.append({
            "id": core_id,
            "settlement_id": sid,
            "settlement_tier": tier,
            "polygon": core_polygon,
            "core_area_km2": round(core_area, 6),
            "declared_built_up_footprint_km2": declared_footprint,
            "reserved_growth_area_km2": round(growth_reserve, 6),
            "geometry_status": "compact_non_overlapping_detailed_core",
        })
        area_by_tier[tier] += core_area
        block_counts[tier] += len(local_block_rows)
        parcel_counts[tier] += len(settlement_parcels)
        building_counts[tier] += len(settlement_buildings)
        residential_units_by_tier[tier] += sum(
            int(row["residential_units"]) for row in settlement_buildings
        )
        settlement_geometry.append({
            "settlement_id": sid,
            "name": settlement["name"],
            "en": settlement.get("en", settlement["name"]),
            "settlement_tier": tier,
            "legacy": bool(settlement.get("legacy", False)),
            "parent_city_id": settlement.get("parent_city_id") or settlement.get("parent_satellite_city_id") or "city_paradise",
            "parent_satellite_city_id": settlement.get("parent_satellite_city_id"),
            "parent_township_id": settlement.get("parent_township_id"),
            "sector_id": settlement.get("sector_id"),
            "planning_role": settlement.get("planning_role") or settlement.get("village_profile"),
            "preserved_centroid_km": settlement["centroid_km"],
            "frame_rotation_degrees": round(math.degrees(math.atan2(frame[3], frame[2])), 4),
            "core_boundary_id": core_id,
            "core_dimensions_km": {"radial": radial_size, "tangential": tangential_size},
            "detailed_core_area_km2": round(core_area, 6),
            "declared_built_up_footprint_km2": declared_footprint,
            "reserved_growth_area_km2": round(growth_reserve, 6),
            "grid": {
                "radial_rows": rows,
                "tangential_columns": columns,
                "block_count": len(local_block_rows),
                "parcel_count": len(settlement_parcels),
                "building_count": len(settlement_buildings),
                "junction_count": (rows + 1) * (columns + 1),
                "internal_road_count": len(internal_roads),
            },
            "street_ids": [row["id"] for row in streets],
            "local_zone_ids": [row["id"] for row in zones],
            "local_neighborhoods": neighborhoods,
            "local_neighborhood_ids": [row["id"] for row in neighborhoods],
            "local_neighborhood_count": len(neighborhoods),
            "gateway_node_id": gateway_node_id,
            "access_connector_id": connector_id,
            "facility_ids": [row["id"] for row in facility_rows],
            "facility_count": len(facility_rows),
            "residential_unit_count": sum(int(row["residential_units"]) for row in settlement_buildings),
            "planning_status": "detailed_game_geometry_generated_growth_reserve_preserved",
        })

    if len(all_junctions) != 24530:
        raise PeripheryGeometryDataError(f"Expected 24,530 local junctions; got {len(all_junctions)}")
    if len(all_roads) != 40855:
        raise PeripheryGeometryDataError(f"Expected 40,855 internal road segments; got {len(all_roads)}")
    if len(all_blocks) != 17090:
        raise PeripheryGeometryDataError(f"Expected 17,090 blocks; got {len(all_blocks)}")
    if len(all_parcels) != 92460 or len(all_buildings) != 92460:
        raise PeripheryGeometryDataError("Parcel/building inventory does not match the generated grid profile")
    if len(facility_sites) != facility_data["facility_count"]:
        raise PeripheryGeometryDataError("Some generated facilities were not assigned to a building parcel")

    facility_by_id = {row["id"]: row for row in facility_data["facilities"]}
    if len(facility_by_id) != len(facility_data["facilities"]):
        raise PeripheryGeometryDataError("Facility IDs are not unique before geometry assignment")
    assigned_facility_ids = [row["facility_id"] for row in facility_sites]
    if len(assigned_facility_ids) != len(set(assigned_facility_ids)):
        raise PeripheryGeometryDataError("A facility was assigned to more than one building")

    overlaps: list[tuple[str, str]] = []
    ordered_polygons = sorted(
        settlement_polygons,
        key=lambda row: _bounds(row["polygon"])[0],
    )
    for index, first in enumerate(ordered_polygons):
        first_bounds = _bounds(first["polygon"])
        for second in ordered_polygons[index + 1 :]:
            second_bounds = _bounds(second["polygon"])
            if second_bounds[0] >= first_bounds[2]:
                break
            if second_bounds[1] >= first_bounds[3] or first_bounds[1] >= second_bounds[3]:
                continue
            if _polygons_overlap(first["polygon"], second["polygon"]):
                overlaps.append((first["settlement_id"], second["settlement_id"]))
                if len(overlaps) > 10:
                    break
        if overlaps:
            break
    if overlaps:
        raise PeripheryGeometryDataError(f"Detailed settlement cores overlap: {overlaps[:5]}")

    planned_footprint = {
        "satellite_city": float(periphery["land_area_budget"]["satellite_city_footprints_km2"]),
        "township": float(periphery["land_area_budget"]["satellite_township_footprints_km2"]),
        "village": float(periphery["land_area_budget"]["village_settlement_footprints_km2"]),
    }
    core_areas = {
        "satellite_city": round(area_by_tier["satellite_city"], 4),
        "township": round(area_by_tier["township"], 4),
        "village": round(area_by_tier["village"], 4),
        "legacy_village": round(area_by_tier["legacy_village"], 4),
    }
    growth_reserves = {
        tier: round(planned_footprint[tier] - core_areas[tier], 4)
        for tier in planned_footprint
    }
    return {
        "schema_version": 1,
        "city_id": "city_paradise",
        "name": "هندسهٔ تفصیلی حومهٔ پردیس؛ خیابان، بلوک، قطعه و ساختمان",
        "en": "Paradise Periphery Detailed Street, Block, Parcel and Building Geometry",
        "status": "generated_routable_local_cores_with_reserved_growth_areas",
        "settlement_counts": {
            "satellite_cities": 60,
            "townships": 100,
            "new_villages": 600,
            "legacy_villages": 5,
            "total": 765,
        },
        "summary": {
            "junction_count": len(all_junctions),
            "internal_road_segment_count": len(all_roads),
            "regional_access_connector_count": len(access_connectors),
            "block_count": len(all_blocks),
            "parcel_count": len(all_parcels),
            "building_footprint_count": len(all_buildings),
            "facility_site_count": len(facility_sites),
            "facility_building_count": facility_building_count,
            "satellite_city_neighborhood_count": sum(1 for row in neighborhood_registry if row["settlement_tier"] == "satellite_city"),
            "township_neighborhood_count": sum(1 for row in neighborhood_registry if row["settlement_tier"] == "township"),
            "residential_and_mixed_building_count": len(all_buildings) - facility_building_count,
            "residential_units_by_tier": dict(residential_units_by_tier),
            "detailed_core_area_km2_by_tier": core_areas,
            "reserved_growth_area_km2_by_tier": growth_reserves,
            "overlapping_settlement_cores": len(overlaps),
            "all_facilities_have_unique_buildings": True,
            "all_settlement_cores_non_overlapping": True,
        },
        "preservation": {
            "source_periphery_catalogue": "data/world/cities/paradise_metropolitan_periphery.json",
            "source_facility_catalogue": "data/world/cities/paradise_periphery_facilities.json",
            "source_regional_network": "data/world/cities/paradise_periphery_network.json",
            "capital_street_graph_modified": False,
            "central_48_districts_modified": False,
            "central_50_neighbourhoods_modified": False,
            "periphery_settlement_centroids_modified": False,
            "periphery_hierarchy_modified": False,
            "original_land_area_budgets_modified": False,
            "legacy_village_atlas_records_modified": False,
        },
        "coordinate_system": policy["coordinate_frame"],
        "settlements": settlement_geometry,
        "neighborhood_registry": neighborhood_registry,
        "settlement_core_polygons": settlement_polygons,
        "street_registry": all_streets,
        "junctions": all_junctions,
        "road_segments": all_roads,
        "access_connectors": access_connectors,
        "blocks": all_blocks,
        "parcels": all_parcels,
        "buildings": all_buildings,
        "facility_sites": facility_sites,
        "facilities": facility_data["facilities"],
        "regional_network_reference": "data/world/cities/paradise_periphery_network.json",
        "citywide_hub_reference": "data/world/cities/paradise_metropolitan_street_graph.json",
        "geometry_policy_reference": "data/world/cities/paradise_periphery_geometry.json",
        "accessibility": policy["accessibility"],
        "geometry_boundary": {
            "detailed_geometry_scope": "compact_non_overlapping_local_core_for_every_periphery_settlement",
            "growth_reserve_scope": "remaining_original_built_up_footprint_is_reserved_but_not_yet_subdivided_into_local_streets",
            "survey_status": "fictional_game_geometry_not_legal_cadastre_or_construction_survey",
            "legacy_villages": "heritage_enclaves_attached_to_nearest_existing_citywide_mobility_hub_without_replacing_capital_streets",
        },
    }
