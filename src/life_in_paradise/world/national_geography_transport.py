"""Build the complete fictional national geography and transport layer.

All coordinates are design coordinates in kilometres. Generated road and rail
alignments are deterministic, schematic routes for the game world; they are
not surveyed engineering designs or live transport schedules.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from .national_admin_map import (
    NationalAdminMapDataError,
    expand_metropolitan_localities,
    load_national_admin_map_500,
)


class NationalGeographyTransportError(ValueError):
    """Raised when the national physical geography or transport graph is invalid."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise NationalGeographyTransportError(f"Unable to read national geography data: {path}") from exc
    if not isinstance(value, dict):
        raise NationalGeographyTransportError(f"Expected a JSON object in {path}")
    return value


def _stable_int(value: str) -> int:
    return int.from_bytes(hashlib.sha256(value.encode("utf-8")).digest()[:8], "big")


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def _inside_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        if (yi > y) != (yj > y):
            crossing_x = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < crossing_x:
                inside = not inside
        j = i
    return inside


def _polygon_centroid(polygon: list[list[float]]) -> tuple[float, float]:
    area_twice = 0.0
    cx = 0.0
    cy = 0.0
    for index, (x1, y1) in enumerate(polygon):
        x2, y2 = polygon[(index + 1) % len(polygon)]
        cross = x1 * y2 - x2 * y1
        area_twice += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(area_twice) < 1e-9:
        return (
            sum(point[0] for point in polygon) / len(polygon),
            sum(point[1] for point in polygon) / len(polygon),
        )
    return cx / (3.0 * area_twice), cy / (3.0 * area_twice)


def _feature_point(
    centre: dict[str, Any],
    polygon: list[list[float]] | None,
    seed: str,
    radius_km: float = 8.0,
) -> dict[str, float]:
    angle = (_stable_int(seed) % 1_000_000) / 1_000_000 * math.tau
    scale = 0.25 + ((_stable_int(seed + ":radius") % 700_000) / 1_000_000)
    for attempt in range(20):
        candidate_angle = angle + attempt * 2.399963229728653
        radius = radius_km * scale * (1.0 if attempt == 0 else 0.5)
        x = float(centre["x"]) + math.cos(candidate_angle) * radius
        y = float(centre["y"]) + math.sin(candidate_angle) * radius
        if polygon is None or _inside_polygon(x, y, polygon):
            return {"x": round(x, 3), "y": round(y, 3)}
    return {"x": round(float(centre["x"]), 3), "y": round(float(centre["y"]), 3)}


def _resolve_pardis_city_records(pardis: dict[str, Any]) -> list[dict[str, Any]]:
    records = []
    for shard in pardis.get("city_shards", []):
        major = shard.get("major_city")
        if not isinstance(major, dict) or not major.get("id"):
            raise NationalGeographyTransportError("A Pardis city shard has no major-city record")
        records.append(dict(major))
    if len(records) != 50:
        raise NationalGeographyTransportError(f"Pardis Province requires 50 physical major cities, found {len(records)}")
    return records


def _territory_centroid(territory: dict[str, Any], polygon: list[list[float]]) -> tuple[float, float]:
    point = _polygon_centroid(polygon)
    if _inside_polygon(point[0], point[1], polygon):
        return point
    for city in territory.get("major_cities", []):
        if _inside_polygon(float(city["x"]), float(city["y"]), polygon):
            return float(city["x"]), float(city["y"])
    return float(polygon[0][0]), float(polygon[0][1])


def _terrain_profile(territory: dict[str, Any], hub: dict[str, Any]) -> dict[str, str]:
    y = float(hub["y"])
    seed = _stable_int(territory["id"])
    if territory["id"] == "province_pardis":
        return {
            "biome": "five_zone_regional_mosaic",
            "elevation_class": "mixed_highland_plateau_basin",
            "climate": "regional_variation",
        }
    if y >= 1950:
        choice = seed % 3
        return {
            "biome": ("alpine_forest", "cold_mountain", "subalpine_meadow")[choice],
            "elevation_class": "high_mountain",
            "climate": "cold",
        }
    if y >= 950:
        choice = seed % 3
        return {
            "biome": ("temperate_forest", "mountain_woodland", "highland_steppe")[choice],
            "elevation_class": "highland",
            "climate": "cool_temperate",
        }
    if y <= -2050:
        choice = seed % 3
        return {
            "biome": ("hot_desert", "salt_steppe", "arid_shrubland")[choice],
            "elevation_class": "low_basin",
            "climate": "arid",
        }
    if y <= -1050:
        choice = seed % 3
        return {
            "biome": ("dry_steppe", "semi_arid_plain", "seasonal_wetland")[choice],
            "elevation_class": "plain_or_basin",
            "climate": "semi_arid",
        }
    choice = seed % 4
    return {
        "biome": ("temperate_plain", "river_valley", "rolling_hills", "mixed_woodland")[choice],
        "elevation_class": "plain_or_foothill",
        "climate": "temperate_or_semi_arid",
    }


def _local_geographic_features(
    territory: dict[str, Any],
    hub: dict[str, Any],
    polygon: list[list[float]] | None,
    terrain: dict[str, str],
) -> list[dict[str, Any]]:
    suffix = territory["name"].replace("استان ", "").replace("ایالت ", "")
    features: list[dict[str, Any]] = []

    def add(kind: str, label: str, en: str, index: int, radius: float = 12.0) -> None:
        point = _feature_point(hub, polygon, f"{territory['id']}:{kind}:{index}", radius)
        features.append({
            "id": f"local_{kind}_{territory['id']}_{index:02d}",
            "name": f"{label} {suffix}",
            "en": f"{en} of {suffix}",
            "feature_type": kind,
            "territory_id": territory["id"],
            "landmass_id": territory["landmass_id"],
            "geometry": {"type": "Point", "coordinates_km": [point["x"], point["y"]]},
            "status": "generated_schematic_feature",
        })

    biome = terrain["biome"]
    if "mountain" in biome or "alpine" in biome or "highland" in biome:
        add("mountain_group", "کوهستان", "Mountains", 1, 18.0)
        add("forest", "جنگل", "Forest", 2, 14.0)
    elif "desert" in biome or "arid" in biome or "salt" in biome:
        add("desert_or_steppe", "دشت و بیابان", "Steppe and Desert", 1, 18.0)
        add("seasonal_wetland", "آبگیر فصلی", "Seasonal Waterbody", 2, 12.0)
    else:
        add("forest", "جنگل", "Forest", 1, 14.0)
        add("river_valley", "دره رود", "River Valley", 2, 12.0)
        if _stable_int(territory["id"] + ":lake") % 3 == 0:
            add("lake", "دریاچه", "Lake", 3, 10.0)
    return features


def _road_class(distance_km: float, *, trunk: bool = False) -> str:
    if trunk and distance_km >= 160:
        return "national_motorway"
    if distance_km >= 100:
        return "national_highway"
    if distance_km >= 30:
        return "regional_highway"
    return "provincial_connector"


def _polyline(a: dict[str, Any], b: dict[str, Any], seed: str) -> list[list[float]]:
    ax, ay = float(a["x"]), float(a["y"])
    bx, by = float(b["x"]), float(b["y"])
    length = math.hypot(bx - ax, by - ay)
    if length < 12:
        return [[round(ax, 3), round(ay, 3)], [round(bx, 3), round(by, 3)]]
    sign = 1 if _stable_int(seed) % 2 == 0 else -1
    offset = min(12.0, length * 0.035) * sign
    mx = (ax + bx) / 2 - (by - ay) / length * offset
    my = (ay + by) / 2 + (bx - ax) / length * offset
    return [
        [round(ax, 3), round(ay, 3)],
        [round(mx, 3), round(my, 3)],
        [round(bx, 3), round(by, 3)],
    ]


def _make_road(
    first: dict[str, Any],
    second: dict[str, Any],
    *,
    route_id: str,
    route_name: str,
    trunk: bool = False,
    corridor_kind: str = "land",
) -> dict[str, Any]:
    distance = _distance(first, second)
    road_class = _road_class(distance, trunk=trunk)
    if corridor_kind != "land":
        road_class = "strategic_remote_corridor"
    return {
        "id": route_id,
        "name": route_name,
        "from": first["id"],
        "to": second["id"],
        "from_name": first.get("name", first["id"]),
        "to_name": second.get("name", second["id"]),
        "distance_km": round(distance, 3),
        "road_class": road_class,
        "corridor_kind": corridor_kind,
        "landmass_id": first.get("landmass_id"),
        "geometry": {"type": "LineString", "coordinates_km": _polyline(first, second, route_id)},
        "status": "schematic_routable_game_corridor",
        "engineering_note": "Designed route corridor; final terrain, bridge, tunnel and construction engineering is not surveyed.",
        "accessibility": ["audible_route_guidance", "screen_reader_route_steps", "accessible_emergency_pull_offs"],
    }


def _minimum_spanning_tree(items: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    if len(items) < 2:
        return []
    count = len(items)
    used = [False] * count
    best = [math.inf] * count
    parent = [-1] * count
    best[0] = 0.0
    result = []
    for _ in range(count):
        current = -1
        current_distance = math.inf
        for index in range(count):
            if not used[index] and best[index] < current_distance:
                current = index
                current_distance = best[index]
        if current < 0:
            raise NationalGeographyTransportError("A transport landmass could not be connected by the spanning tree")
        used[current] = True
        if parent[current] >= 0:
            result.append((items[parent[current]], items[current]))
        origin = items[current]["hub"]
        for candidate in range(count):
            if used[candidate]:
                continue
            distance = _distance(origin, items[candidate]["hub"])
            if distance < best[candidate]:
                best[candidate] = distance
                parent[candidate] = current
    return result


def _coords(record: dict[str, Any]) -> dict[str, float]:
    for key in ("centroid_km", "coordinates_km", "coordinates"):
        point = record.get(key)
        if isinstance(point, dict) and "x" in point and "y" in point:
            return {"x": float(point["x"]), "y": float(point["y"])}
        if isinstance(point, (list, tuple)) and len(point) >= 2:
            return {"x": float(point[0]), "y": float(point[1])}
    if "x" in record and "y" in record:
        return {"x": float(record["x"]), "y": float(record["y"])}
    raise NationalGeographyTransportError(f"Missing settlement coordinates for {record.get('id', 'unknown')}")


def _settlement_gate(settlement: dict[str, Any], parent: dict[str, Any]) -> dict[str, Any]:
    point = _coords(settlement)
    parent_point = _coords(parent)
    dx = point["x"] - parent_point["x"]
    dy = point["y"] - parent_point["y"]
    bearing = math.degrees(math.atan2(dx, dy)) % 360
    direction = min(
        ((0, "north", "دروازه شمالی"), (90, "east", "دروازه شرقی"),
         (180, "south", "دروازه جنوبی"), (270, "west", "دروازه غربی")),
        key=lambda item: min(abs(bearing - item[0]), 360 - abs(bearing - item[0])),
    )
    return {
        "id": f"gate_{settlement['id']}",
        "name": f"{settlement.get('name', settlement['id'])} — {direction[2]}",
        "direction": direction[1],
        "x": round(point["x"], 3),
        "y": round(point["y"], 3),
    }


def build_city_gateways(city: dict[str, Any]) -> list[dict[str, Any]]:
    """Return four named, deterministic access gates for a major or small city."""
    point = _coords(city)
    area = float(city.get("urban_area_km2", city.get("area_km2", 20)) or 20)
    radius = max(2.0, min(18.0, math.sqrt(max(area, 1.0) / math.pi) * 0.72))
    directions = [
        ("north", "شمال", 0.0, 1.0),
        ("east", "شرق", 1.0, 0.0),
        ("south", "جنوب", 0.0, -1.0),
        ("west", "غرب", -1.0, 0.0),
    ]
    return [
        {
            "id": f"city_gate_{city['id']}_{direction}",
            "city_id": city["id"],
            "city_name": city.get("name", city["id"]),
            "name": f"ورودی {label}ی شهر {city.get('name', city['id'])}",
            "direction": direction,
            "x": round(point["x"] + dx * radius, 3),
            "y": round(point["y"] + dy * radius, 3),
            "road_access": True,
            "signage": ["persian", "english", "audio", "screen_reader"],
        }
        for direction, label, dx, dy in directions
    ]


def build_settlement_access_route(
    settlement: dict[str, Any],
    parent: dict[str, Any],
) -> dict[str, Any]:
    """Create a routeable local access link and a named entrance for any settlement."""
    point = _coords(settlement)
    parent_point = _coords(parent)
    distance = math.hypot(point["x"] - parent_point["x"], point["y"] - parent_point["y"])
    gate = _settlement_gate(settlement, parent)
    settlement_type = settlement.get("settlement_type", settlement.get("type", "rural_village"))
    if settlement_type in {"satellite_city", "small_city"}:
        feeder_mode = "regional_bus"
        peak_headway = 20
        off_peak_headway = 40
        service_name = "سرویس اتوبوس منطقه‌ای"
    elif settlement_type in {"satellite_township", "township"}:
        feeder_mode = "minibus"
        peak_headway = 30
        off_peak_headway = 60
        service_name = "سرویس مینی‌بوس محلی"
    else:
        feeder_mode = "demand_responsive_minibus"
        peak_headway = 60
        off_peak_headway = 120
        service_name = "سرویس درخواستی روستایی"
    return {
        "id": f"access_{settlement['id']}",
        "from": parent["id"],
        "to": settlement["id"],
        "from_name": parent.get("name", parent["id"]),
        "to_name": settlement.get("name", settlement["id"]),
        "edge_type": "settlement_access_road",
        "road_class": "settlement_access_road",
        "distance_km": round(distance, 3),
        "geometry": {
            "type": "LineString",
            "coordinates_km": [
                [round(parent_point["x"], 3), round(parent_point["y"], 3)],
                [round(point["x"], 3), round(point["y"], 3)],
            ],
        },
        "settlement_entry": gate,
        "feeder_service": {
            "id": f"feeder_{settlement['id']}",
            "name": service_name,
            "mode": feeder_mode,
            "from": parent["id"],
            "to": settlement["id"],
            "peak_headway_min": peak_headway,
            "off_peak_headway_min": off_peak_headway,
            "service_days": "daily",
            "step_free_access": True,
            "audio_announcements": True,
            "screen_reader_timetable": True,
        },
        "status": "schematic_routable_local_access_with_feeder_service",
    }


def _locality_position(
    parent: dict[str, Any],
    seed: str,
    minimum_radius_km: float,
    maximum_radius_km: float,
    polygon: list[list[float]] | None,
) -> dict[str, float]:
    origin = _coords(parent)
    value = _stable_int(seed)
    start_angle = (value % 1_000_000) / 1_000_000 * math.tau
    spread = max(0.0, maximum_radius_km - minimum_radius_km)
    for attempt in range(80):
        angle = start_angle + attempt * 2.399963229728653
        fraction = ((_stable_int(f"{seed}:{attempt}") % 1_000_000) / 1_000_000)
        radius = minimum_radius_km + spread * fraction
        x = origin["x"] + math.cos(angle) * radius
        y = origin["y"] + math.sin(angle) * radius
        if polygon is None or _inside_polygon(x, y, polygon):
            return {"x": round(x, 3), "y": round(y, 3)}
    if polygon:
        min_x = min(point[0] for point in polygon)
        max_x = max(point[0] for point in polygon)
        min_y = min(point[1] for point in polygon)
        max_y = max(point[1] for point in polygon)
        target_radius = (minimum_radius_km + maximum_radius_km) / 2
        best_point = None
        best_score = math.inf
        for x_index in range(1, 41):
            x = min_x + (max_x - min_x) * x_index / 41
            for y_index in range(1, 41):
                y = min_y + (max_y - min_y) * y_index / 41
                if not _inside_polygon(x, y, polygon):
                    continue
                distance = math.hypot(x - origin["x"], y - origin["y"])
                if distance < 0.5:
                    continue
                score = abs(distance - target_radius)
                if score < best_score:
                    best_score = score
                    best_point = {"x": round(x, 3), "y": round(y, 3)}
        if best_point is not None:
            return best_point
    return {"x": round(origin["x"], 3), "y": round(origin["y"], 3)}


def expand_territory_settlement_hierarchy(
    city: dict[str, Any],
    territory_polygon: list[list[float]] | None = None,
) -> dict[str, Any]:
    """Generate nested satellite cities, townships and villages with realistic scale bands.

    This is an on-demand generator for the 499 new provinces and 500 states. The
    existing 50-city Pardis Province is intentionally served by its source shards.
    Stable source IDs are retained; children are nested satellite-city -> township
    -> village and receive deterministic kilometre coordinates, population and area.
    """
    base = expand_metropolitan_localities(city)
    satellites = [dict(row) for row in base["small_cities"]]
    townships = [dict(row) for row in base["satellite_townships"]]
    villages = [dict(row) for row in base["villages"]]
    if not satellites and (townships or villages):
        raise NationalGeographyTransportError("A generated township/village hierarchy needs at least one satellite city")

    major_population = max(10_000, int(city.get("population_target", 100_000) or 100_000))
    major_area = max(10.0, float(city.get("urban_area_km2", 50.0) or 50.0))
    major_radius = math.sqrt(major_area / math.pi)
    parent_territory_id = city.get("territory_id") or city.get("province_id") or city.get("state_id")
    base_name = city.get("name", city["id"])
    base_en = city.get("en", base_name)

    for index, settlement in enumerate(satellites, start=1):
        seed = _stable_int(settlement["id"])
        point = _locality_position(
            city,
            settlement["id"],
            max(8.0, major_radius * 1.6),
            max(18.0, major_radius * 4.0, float(city.get("locality_radius_km", 2.5)) * 5.0),
            territory_polygon,
        )
        population = max(5_000, min(90_000, int(major_population * (0.02 + (seed % 35_000) / 1_000_000))))
        settlement.update({
            "name": f"شهر اقماری {base_name} {index:02d}",
            "en": f"Satellite City {base_en} {index:02d}",
            "type": "satellite_city",
            "settlement_type": "satellite_city",
            "parent_major_city_id": city["id"],
            "parent_territory_id": parent_territory_id,
            "population_target": population,
            "area_km2": round(8.0 + (seed % 4_800) / 100.0, 2),
            "population_band": "small_city",
            "centroid_km": point,
            "x": point["x"],
            "y": point["y"],
            "primary_access": ["regional_road", "intercity_bus", "minibus"],
            "geometry_status": "deterministic_on_demand_settlement_anchor",
        })

    satellite_by_id = {row["id"]: row for row in satellites}
    for index, settlement in enumerate(townships, start=1):
        parent = satellites[(index - 1) % len(satellites)]
        seed = _stable_int(settlement["id"])
        parent_area = float(parent["area_km2"])
        radius = math.sqrt(parent_area / math.pi)
        point = _locality_position(
            parent,
            settlement["id"],
            1.5,
            max(4.0, radius * 2.0),
            territory_polygon,
        )
        population = max(800, min(12_000, int(parent["population_target"] / 8) + seed % 3_000))
        settlement.update({
            "name": f"شهرک {parent['name']} {index:02d}",
            "en": f"Township {parent['en']} {index:02d}",
            "type": "township",
            "settlement_type": "township",
            "parent_major_city_id": city["id"],
            "parent_satellite_city_id": parent["id"],
            "parent_territory_id": parent_territory_id,
            "population_target": population,
            "area_km2": round(0.8 + (seed % 45) / 10.0, 2),
            "centroid_km": point,
            "x": point["x"],
            "y": point["y"],
            "primary_access": ["provincial_connector", "minibus", "demand_responsive_bus"],
            "geometry_status": "deterministic_on_demand_settlement_anchor",
        })

    township_by_id = {row["id"]: row for row in townships}
    for index, settlement in enumerate(villages, start=1):
        parent = townships[(index - 1) % len(townships)]
        satellite = satellite_by_id[parent["parent_satellite_city_id"]]
        seed = _stable_int(settlement["id"])
        point = _locality_position(parent, settlement["id"], 0.4, 2.8, territory_polygon)
        population = max(100, min(2_500, int(parent["population_target"] / 6) + seed % 500))
        settlement.update({
            "name": f"روستای {parent['name']} {index:02d}",
            "en": f"Village {parent['en']} {index:02d}",
            "type": "village",
            "settlement_type": "rural_village",
            "parent_major_city_id": city["id"],
            "parent_satellite_city_id": satellite["id"],
            "parent_township_id": parent["id"],
            "parent_territory_id": parent_territory_id,
            "population_target": population,
            "area_km2": round(0.1 + (seed % 120) / 100.0, 2),
            "centroid_km": point,
            "x": point["x"],
            "y": point["y"],
            "primary_access": ["rural_access_road", "demand_responsive_minibus"],
            "geometry_status": "deterministic_on_demand_settlement_anchor",
        })

    access_edges = []
    for settlement in satellites:
        access_edges.append(build_settlement_access_route(settlement, city))
    for settlement in townships:
        access_edges.append(build_settlement_access_route(settlement, satellite_by_id[settlement["parent_satellite_city_id"]]))
    for settlement in villages:
        access_edges.append(build_settlement_access_route(settlement, township_by_id[settlement["parent_township_id"]]))

    return {
        "parent_major_city_id": city["id"],
        "satellite_cities": satellites,
        "townships": townships,
        "villages": villages,
        "access_edges": access_edges,
        "counts": {
            "satellite_cities": len(satellites),
            "townships": len(townships),
            "villages": len(villages),
            "access_edges": len(access_edges),
        },
    }


def _urban_transit_profile(city: dict[str, Any]) -> dict[str, Any]:
    population = int(city.get("population_target", 0) or 0)
    area = float(city.get("urban_area_km2", city.get("area_km2", 10)) or 10)
    if population >= 5_000_000:
        modes = ["metro", "brt", "tram", "urban_bus", "electric_bus", "minibus", "taxi", "cycling"]
        lines = {"metro": 6, "brt": 6, "tram": 4, "urban_bus": 48, "electric_bus": 10, "minibus": 12}
    elif population >= 1_000_000:
        modes = ["metro", "lrt", "brt", "urban_bus", "electric_bus", "minibus", "taxi", "cycling"]
        lines = {"metro": 2, "lrt": 2, "brt": 2, "urban_bus": 16, "electric_bus": 4, "minibus": 5}
    elif population >= 500_000:
        modes = ["tram", "brt", "urban_bus", "electric_bus", "minibus", "taxi", "cycling"]
        lines = {"tram": 1, "brt": 2, "urban_bus": 10, "electric_bus": 2, "minibus": 3}
    elif population >= 150_000:
        modes = ["brt", "urban_bus", "minibus", "taxi", "cycling"]
        lines = {"brt": 1, "urban_bus": 6, "minibus": 2}
    elif population >= 40_000:
        modes = ["urban_bus", "minibus", "taxi", "cycling"]
        lines = {"urban_bus": 3, "minibus": 2}
    else:
        modes = ["minibus", "demand_responsive_bus", "taxi", "cycling"]
        lines = {"minibus": 1, "demand_responsive_bus": 1}
    return {
        "city_id": city["id"],
        "city_name": city.get("name", city["id"]),
        "population_target": population,
        "urban_area_km2": round(area, 3),
        "modes": modes,
        "planned_line_counts": lines,
        "service_hours": {"first_departure": "05:00", "last_departure": "01:00"},
        "peak_headway_min": 5 if population >= 1_000_000 else 10 if population >= 150_000 else 20,
        "off_peak_headway_min": 10 if population >= 1_000_000 else 20 if population >= 150_000 else 30,
        "accessibility": [
            "step_free_access", "audible_announcements", "tactile_wayfinding",
            "screen_reader_ready_timetables", "wheelchair_space",
        ],
        "route_geometry_status": "urban_service_plan_ready_detailed_street_alignment_pending",
    }


def _place_named_features(
    config: dict[str, Any],
    territories: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    by_landmass: dict[str, list[dict[str, Any]]] = {}
    for territory in territories:
        by_landmass.setdefault(territory["landmass_id"], []).append(territory)
    output: dict[str, list[dict[str, Any]]] = {}
    mapping = {
        "named_mountain_ranges": "mountain_range",
        "named_forests": "forest",
        "named_rivers": "river",
        "named_lakes": "lake",
        "wetlands": "wetland",
    }
    for key, feature_type in mapping.items():
        placed = []
        for feature in config.get(key, []):
            candidates = by_landmass.get(feature["landmass_id"], [])
            if not candidates:
                continue
            index = _stable_int(feature["id"]) % len(candidates)
            territory = candidates[index]
            hub = territory["hub"]
            point = _feature_point(hub, territory.get("polygon"), feature["id"], 5.0)
            row = {
                **feature,
                "feature_type": feature_type,
                "territory_id": territory["id"],
                "geometry": {"type": "Point", "coordinates_km": [point["x"], point["y"]]},
                "status": "named_national_feature_schematic",
            }
            if feature_type == "river":
                candidates_near = [
                    item for item in candidates if item["id"] != territory["id"]
                ]
                if candidates_near:
                    other = min(candidates_near, key=lambda item: _distance(hub, item["hub"]))
                    row["geometry"] = {
                        "type": "LineString",
                        "coordinates_km": _polyline(hub, other["hub"], feature["id"]),
                    }
                    row["from_territory_id"] = territory["id"]
                    row["to_territory_id"] = other["id"]
            placed.append(row)
        output[key] = placed
    return output


def _load_pardis_access_edges(
    pardis: dict[str, Any],
    city_nodes: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    access_edges = []
    expected = {"satellite_cities": 0, "townships": 0, "villages": 0}
    for shard in pardis.get("city_shards", []):
        major = shard["major_city"]
        parent_by_id: dict[str, dict[str, Any]] = {major["id"]: major}
        for settlement in shard.get("satellite_cities", []):
            parent = parent_by_id.get(settlement.get("parent_major_city_id"), major)
            access_edges.append(build_settlement_access_route(settlement, parent))
            parent_by_id[settlement["id"]] = settlement
            expected["satellite_cities"] += 1
        for settlement in shard.get("townships", []):
            parent = parent_by_id.get(settlement.get("parent_satellite_city_id"))
            if parent is None:
                raise NationalGeographyTransportError(f"Missing satellite-city parent for {settlement.get('id')}")
            access_edges.append(build_settlement_access_route(settlement, parent))
            parent_by_id[settlement["id"]] = settlement
            expected["townships"] += 1
        for settlement in shard.get("villages", []):
            parent = parent_by_id.get(settlement.get("parent_township_id"))
            if parent is None:
                raise NationalGeographyTransportError(f"Missing township parent for {settlement.get('id')}")
            access_edges.append(build_settlement_access_route(settlement, parent))
            expected["villages"] += 1
    if expected != {"satellite_cities": 2000, "townships": 3500, "villages": 10500}:
        raise NationalGeographyTransportError(f"Pardis settlement hierarchy changed: {expected}")
    return access_edges


def _connected_components(node_ids: list[str], edges: list[dict[str, Any]]) -> int:
    parent = {node_id: node_id for node_id in node_ids}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for edge in edges:
        first, second = edge["from"], edge["to"]
        if first not in parent or second not in parent:
            continue
        root_a, root_b = find(first), find(second)
        if root_a != root_b:
            parent[root_b] = root_a
    return len({find(node) for node in node_ids})


def load_national_geography_and_transport(repository_root: str | Path) -> dict[str, Any]:
    """Load every province and state, place physical geography and connect travel systems.

    The original Pardis Province files and the already-open city-expansion branch are
    treated as immutable inputs. The returned plan contains deterministic road and rail
    corridors, ferry and aviation links, local entrance/access links, and service stops.
    """
    root = Path(repository_root).expanduser().resolve()
    config = _read_json(root / "data/world/national_geography_transport_master.json")
    atlas = _read_json(root / "data/world/atlas.json")
    try:
        admin = load_national_admin_map_500(root)
    except NationalAdminMapDataError as exc:
        raise NationalGeographyTransportError(f"National administrative map is invalid: {exc}") from exc

    pardis = admin["pardis_province"]
    pardis_city_records = _resolve_pardis_city_records(pardis)
    city_by_id = {city["id"]: dict(city) for city in admin["metropolitan_cities"]}
    for city in pardis_city_records:
        city_by_id[city["id"]] = dict(city)
    if "city_paradise" not in city_by_id:
        raise NationalGeographyTransportError("The national capital city is missing from the atlas")
    if len(city_by_id) != 17031:
        raise NationalGeographyTransportError(f"Expected 17,031 unique major cities, found {len(city_by_id)}")

    territories_raw = list(admin["provinces"]) + list(admin["states"])
    if len(territories_raw) != 1000:
        raise NationalGeographyTransportError("The national map must contain exactly 500 provinces and 500 states")

    territory_profiles: list[dict[str, Any]] = []
    territory_by_id: dict[str, dict[str, Any]] = {}
    city_to_territory: dict[str, str] = {}
    for territory in territories_raw:
        is_pardis = territory["id"] == "province_pardis"
        if is_pardis:
            polygon = pardis["boundary"]["polygon_km"]
            city_records = pardis_city_records
            area = float(pardis["region_area_km2"])
            kind = "province"
            landmass_id = "western_province_landmass"
        else:
            polygon = territory.get("geometry", {}).get("polygon_km")
            if not polygon:
                raise NationalGeographyTransportError(f"Territory {territory['id']} has no polygon")
            city_records = [dict(city) for city in territory.get("major_cities", [])]
            area = float(territory.get("area_km2", 0))
            kind = "province" if territory["id"].startswith("map_province_") else "state"
            landmass_id = "western_province_landmass" if kind == "province" else "eastern_state_landmass"
        if not city_records:
            raise NationalGeographyTransportError(f"Territory {territory['id']} has no physical city anchors")
        centre_x, centre_y = _polygon_centroid(polygon)
        if not _inside_polygon(centre_x, centre_y, polygon):
            centre_x, centre_y = float(city_records[0]["x"]), float(city_records[0]["y"])
        centre = {"x": centre_x, "y": centre_y}
        physical_cities = []
        for row in city_records:
            city_id = row["id"]
            if city_id in city_to_territory:
                raise NationalGeographyTransportError(f"Major city is assigned twice: {city_id}")
            if city_id not in city_by_id:
                city_by_id[city_id] = dict(row)
            city = dict(city_by_id[city_id])
            city["territory_id"] = territory["id"]
            city["territory_name"] = territory["name"]
            city["territory_kind"] = kind
            city["landmass_id"] = landmass_id
            city["x"] = float(row["x"])
            city["y"] = float(row["y"])
            physical_cities.append(city)
            city_to_territory[city_id] = territory["id"]
        capital_id = territory.get("capital_city_id")
        hub = next((city for city in physical_cities if city["id"] == capital_id), None)
        if hub is None:
            hub = min(physical_cities, key=lambda city: _distance(city, centre))
        terrain = _terrain_profile(territory, hub)
        profile = {
            "id": territory["id"],
            "name": territory["name"],
            "en": territory.get("en", territory["name"]),
            "territory_kind": kind,
            "landmass_id": landmass_id,
            "area_km2": round(area, 3),
            "population_target": int(territory.get("population_target", 0) or 0),
            "polygon_km": polygon,
            "centroid_km": {"x": round(centre_x, 3), "y": round(centre_y, 3)},
            "hub": hub,
            "hub_city_id": hub["id"],
            "major_city_ids": [city["id"] for city in physical_cities],
            "major_city_count": len(physical_cities),
            "terrain_profile": terrain,
            "local_geographic_features": _local_geographic_features(
                {**territory, "landmass_id": landmass_id}, hub, polygon, terrain
            ),
            "cities": physical_cities,
            "is_extraterritorial_capital_seat": False,
        }
        if is_pardis:
            profile["administrative_capital_city_id"] = "city_paradise"
            profile["administrative_capital_is_extraterritorial"] = True
            profile["geographic_zones"] = [
                {key: value for key, value in zone.items() if key in {"id", "name", "en", "landscape"}}
                for zone in pardis["geographic_zones"]
            ]
        territory_profiles.append(profile)
        territory_by_id[profile["id"]] = profile

    # The capital of the country and of Pardis Province remains physically in the main city.
    capital = dict(city_by_id["city_paradise"])
    capital["landmass_id"] = "western_province_landmass"
    capital["territory_id"] = "national_capital_seat"
    capital["territory_name"] = "پهنه پایتخت ملی"
    capital["territory_kind"] = "national_capital"
    city_by_id["city_paradise"] = capital

    city_nodes = []
    for city_id, city in sorted(city_by_id.items()):
        row = dict(city)
        if city_id == "city_paradise":
            row["landmass_id"] = "western_province_landmass"
            row["territory_id"] = "national_capital_seat"
            row["territory_name"] = "پهنه پایتخت ملی"
            row["territory_kind"] = "national_capital"
        else:
            if city_id not in city_to_territory:
                raise NationalGeographyTransportError(f"Major city has no territory assignment: {city_id}")
            assigned_territory_id = city_to_territory[city_id]
            assigned_territory = territory_by_id[assigned_territory_id]
            row["territory_id"] = assigned_territory_id
            row["territory_name"] = assigned_territory["name"]
            row["territory_kind"] = assigned_territory["territory_kind"]
            row["landmass_id"] = assigned_territory["landmass_id"]
        city_nodes.append({
            "id": city_id,
            "name": row.get("name", city_id),
            "en": row.get("en", ""),
            "x": float(row["x"]),
            "y": float(row["y"]),
            "population_target": int(row.get("population_target", 0) or 0),
            "urban_area_km2": float(row.get("urban_area_km2", row.get("area_km2", 10)) or 10),
            "locality_profile": dict(row.get("locality_profile", {})),
            "locality_radius_km": float(row.get("locality_radius_km", 2.5) or 2.5),
            "territory_id": row.get("territory_id"),
            "landmass_id": row.get("landmass_id"),
            "is_national_capital": city_id == "city_paradise",
        })
    city_node_by_id = {node["id"]: node for node in city_nodes}

    roads: list[dict[str, Any]] = []
    road_ids: set[str] = set()

    def add_road(first: dict[str, Any], second: dict[str, Any], route_id: str, name: str, trunk: bool = False, corridor_kind: str = "land") -> None:
        if first["id"] == second["id"] or route_id in road_ids:
            return
        road = _make_road(first, second, route_id=route_id, route_name=name, trunk=trunk, corridor_kind=corridor_kind)
        roads.append(road)
        road_ids.add(route_id)

    # Every major city reaches its own provincial/state hub over a road and bus corridor.
    for territory in territory_profiles:
        hub = territory["hub"]
        for city in territory["cities"]:
            if city["id"] == hub["id"]:
                continue
            distance = _distance(hub, city)
            add_road(
                hub,
                city,
                f"local_arterial_{city['id']}",
                f"محور دسترسی {territory['name']} — {city['name']}",
                trunk=False,
            )

    province_network = [item for item in territory_profiles if item["territory_kind"] == "province" and item["id"] != "province_pardis"]
    state_network = [item for item in territory_profiles if item["territory_kind"] == "state"]
    trunk_links: list[dict[str, Any]] = []
    for landmass_id, group in (
        ("western_province_landmass", province_network),
        ("eastern_state_landmass", state_network),
    ):
        for index, (first, second) in enumerate(_minimum_spanning_tree(group), start=1):
            route_id = f"national_trunk_{landmass_id}_{index:04d}"
            name = f"کریدور ملی {first['name']} به {second['name']}"
            add_road(first["hub"], second["hub"], route_id, name, trunk=True)
            trunk_links.append({
                "id": route_id,
                "from_territory_id": first["id"],
                "to_territory_id": second["id"],
                "landmass_id": landmass_id,
                "from_city_id": first["hub_city_id"],
                "to_city_id": second["hub_city_id"],
            })

    # Link the national capital to the nine legacy capital provinces and to distant Pardis Province.
    legacy_cities = [
        city_node_by_id[item["capital_city_id"]]
        for item in admin["master"]["legacy_capital_provinces"]
        if item["capital_city_id"] != "city_paradise"
    ]
    nearest_legacy = min(legacy_cities, key=lambda city: _distance(capital, city))
    add_road(capital, nearest_legacy, "national_capital_ring_access", "محور دسترسی پایتخت به کریدورهای ملی", trunk=True)
    pardis_hub = territory_by_id["province_pardis"]["hub"]
    add_road(
        capital,
        pardis_hub,
        "national_pardis_eastern_expressway",
        "آزادراه ملی پایتخت ـ استان دوردست پردیس",
        trunk=True,
        corridor_kind="remote_land_corridor",
    )

    # The states' eastern continent is separated by the Miyaneh Sea; connect it by ferry, not by a false highway.
    west_port_territory = min(
        territory_profiles,
        key=lambda item: abs(float(item["hub"]["x"]) - 1810.0) if item["landmass_id"] == "western_province_landmass" else math.inf,
    )
    state_port_territory = min(
        state_network,
        key=lambda item: abs(float(item["hub"]["x"]) - 2800.0),
    )
    west_port = west_port_territory["hub"]
    state_port = state_port_territory["hub"]

    intercity_rail_segments = []
    intercity_bus_services = []
    for index, road in enumerate(roads, start=1):
        intercity_bus_services.append({
            "id": f"intercity_bus_{index:06d}",
            "road_id": road["id"],
            "from": road["from"],
            "to": road["to"],
            "service_type": "scheduled_intercity_bus",
            "peak_headway_min": 30 if road["distance_km"] < 100 else 60,
            "off_peak_headway_min": 60 if road["distance_km"] < 100 else 120,
            "accessible_coach": True,
            "audio_announcements": True,
            "screen_reader_timetable": True,
        })
    # A rail tree inside each territory lets every major city reach its regional rail hub.
    for territory in territory_profiles:
        rail_cities = [
            {"id": city["id"], "hub": city}
            for city in territory["cities"]
        ]
        for index, (first, second) in enumerate(_minimum_spanning_tree(rail_cities), start=1):
            intercity_rail_segments.append({
                "id": f"territory_rail_{territory['id']}_{index:03d}",
                "line_id": f"regional_rail_{territory['id']}",
                "territory_id": territory["id"],
                "from": first["id"],
                "to": second["id"],
                "mode": "intercity_electric_rail",
                "service_status": "planned_schematic_service",
                "peak_headway_min": 20 if territory["territory_kind"] == "state" else 30,
                "off_peak_headway_min": 40 if territory["territory_kind"] == "state" else 60,
                "step_free_stations": True,
                "audio_announcements": True,
                "screen_reader_timetable": True,
            })
    for index, link in enumerate(trunk_links, start=1):
        intercity_rail_segments.append({
            "id": f"national_rail_segment_{index:04d}",
            "line_id": f"national_rail_{link['landmass_id']}",
            "from": link["from_city_id"],
            "to": link["to_city_id"],
            "corridor_id": link["id"],
            "mode": "intercity_electric_rail",
            "service_status": "planned_schematic_service",
            "peak_headway_min": 30,
            "off_peak_headway_min": 60,
            "step_free_stations": True,
            "audio_announcements": True,
            "screen_reader_timetable": True,
        })
    for rail_id, first_id, second_id, label in (
        ("rail_capital_ring", "city_paradise", nearest_legacy["id"], "قطار سریع پایتخت و شهرهای مرکزی"),
        ("rail_capital_pardis", "city_paradise", pardis_hub["id"], "راه‌آهن ملی پایتخت تا استان پردیس"),
        ("rail_ferry_miyaneh", west_port["id"], state_port["id"], "راه‌آهن شناور دریای میانگان"),
    ):
        intercity_rail_segments.append({
            "id": rail_id,
            "line_id": rail_id,
            "from": first_id,
            "to": second_id,
            "name": label,
            "mode": "rail_ferry" if "ferry" in rail_id else "intercity_electric_rail",
            "service_status": "planned_schematic_service",
            "peak_headway_min": 60,
            "off_peak_headway_min": 120,
            "step_free_stations": True,
            "audio_announcements": True,
            "screen_reader_timetable": True,
        })

    # Create a named regional airport at each administrative territory hub.
    airports = []
    for territory in territory_profiles:
        city = territory["hub"]
        airports.append({
            "id": f"airport_{territory['id']}",
            "name": f"فرودگاه منطقه‌ای {city['name']}",
            "en": f"{city['name']} Regional Airport",
            "city_id": city["id"],
            "territory_id": territory["id"],
            "landmass_id": territory["landmass_id"],
            "x": float(city["x"]),
            "y": float(city["y"]),
            "runway_class": "international_or_long_haul" if int(city.get("population_target", 0) or 0) >= 2_000_000 else "regional",
            "services": ["domestic_air", "air_ambulance", "cargo", "accessible_terminal", "audio_wayfinding"],
            "status": "planned_airport_anchor",
        })

    # Scheduled domestic flights connect every landmass and its regional hubs.
    air_services = []
    for index, link in enumerate(trunk_links, start=1):
        air_services.append({
            "id": f"domestic_air_{index:04d}",
            "from_airport_id": f"airport_{link['from_territory_id']}",
            "to_airport_id": f"airport_{link['to_territory_id']}",
            "from_city_id": link["from_city_id"],
            "to_city_id": link["to_city_id"],
            "mode": "domestic_air",
            "frequency_per_day": 4,
            "accessible_terminal": True,
            "audio_and_screen_reader_service": True,
        })
    air_services.append({
        "id": "domestic_air_miyaneh_crossing",
        "from_airport_id": f"airport_{west_port_territory['id']}",
        "to_airport_id": f"airport_{state_port_territory['id']}",
        "from_city_id": west_port["id"],
        "to_city_id": state_port["id"],
        "mode": "domestic_air",
        "frequency_per_day": 8,
        "accessible_terminal": True,
        "audio_and_screen_reader_service": True,
    })

    # Intercontinental ferry uses a five-stop chain across the defined sea and island stepping stones.
    miyaneh_islands = [item for item in config["extra_islands"] if item["sea_id"] == "sea_miyaneh"]
    sea_stops = [{"id": west_port["id"], "name": west_port["name"], "x": west_port["x"], "y": west_port["y"]}]
    for island in miyaneh_islands:
        sea_stops.append({"id": island["id"], "name": island["name"], "x": island["x"], "y": island["y"]})
    sea_stops.append({"id": state_port["id"], "name": state_port["name"], "x": state_port["x"], "y": state_port["y"]})
    miyaneh_route = {
        "id": "ferry_miyaneh_national",
        "name": "خط ملی کشتی‌رانی دریای میانگان",
        "sea_id": "sea_miyaneh",
        "mode": "overnight_ferry_and_rail_ferry",
        "stops": sea_stops,
        "stop_ids": [stop["id"] for stop in sea_stops],
        "distance_km": round(sum(
            math.hypot(sea_stops[i + 1]["x"] - sea_stops[i]["x"], sea_stops[i + 1]["y"] - sea_stops[i]["y"])
            for i in range(len(sea_stops) - 1)
        ), 3),
        "peak_headway_hours": 6,
        "off_peak_headway_hours": 12,
        "vehicle_capacity": {"passengers": 1800, "cars": 450, "heavy_vehicles": 80},
        "accessibility": ["step_free_embarkation", "audio_announcements", "accessible_cabins", "screen_reader_timetable"],
        "status": "planned_national_water_corridor",
    }
    national_ferry_routes = [miyaneh_route]

    # Preserve all atlas islands and add the new named archipelagos.
    islands = []
    for old in atlas.get("islands", []):
        row = dict(old)
        row["sea_id"] = "sea_lajvard"
        row["existing_atlas_record"] = True
        islands.append(row)
    islands.extend(dict(item) for item in config.get("extra_islands", []))
    if len(atlas.get("islands", [])) != 30:
        raise NationalGeographyTransportError("The existing 30-island atlas inventory changed")
    for index, island in enumerate(islands, start=1):
        if island["sea_id"] == "sea_miyaneh":
            continue
        point = {"x": float(island["x"]), "y": float(island["y"])}
        nearest_city = min(city_nodes, key=lambda city: _distance(point, city))
        national_ferry_routes.append({
            "id": f"ferry_island_{island['id']}",
            "name": f"مسیر دریایی {island['name']}",
            "sea_id": island["sea_id"],
            "mode": "ferry_and_supply",
            "stops": [
                {"id": nearest_city["id"], "name": nearest_city["name"], "x": nearest_city["x"], "y": nearest_city["y"]},
                {"id": island["id"], "name": island["name"], "x": point["x"], "y": point["y"]},
            ],
            "stop_ids": [nearest_city["id"], island["id"]],
            "distance_km": round(_distance(nearest_city, point), 3),
            "peak_headway_hours": 4,
            "off_peak_headway_hours": 8,
            "accessibility": ["step_free_embarkation", "audio_announcements", "screen_reader_timetable"],
            "status": "planned_ferry_service",
        })

    # Existing sea routes remain available as named network services.
    for old_route in atlas.get("sea_routes", []):
        national_ferry_routes.append({
            **old_route,
            "sea_id": "sea_lajvard",
            "mode": old_route.get("type", "ferry_and_supply"),
            "status": "preserved_existing_atlas_route",
        })

    ports = [
        {
            "id": "port_bandare_nilgun",
            "name": "بندر نیلگون",
            "city_id": "city_bandare_nilgun",
            "port_type": "deep_water_commercial_and_passenger",
            "services": ["container", "bulk_cargo", "passenger_ferry", "island_supply", "coast_guard", "accessible_terminal"],
        },
        {
            "id": "port_miyaneh_west",
            "name": f"بندر غربی میانگان — {west_port['name']}",
            "city_id": west_port["id"],
            "port_type": "national_ferry_terminal",
            "services": ["overnight_ferry", "rail_ferry", "passenger", "vehicle", "cargo", "accessible_terminal"],
        },
        {
            "id": "port_miyaneh_east",
            "name": f"بندر خاوری میانگان — {state_port['name']}",
            "city_id": state_port["id"],
            "port_type": "national_ferry_terminal",
            "services": ["overnight_ferry", "rail_ferry", "passenger", "vehicle", "cargo", "accessible_terminal"],
        },
    ]

    # Place country-wide named physical features and generated local terrain features.
    named_features = _place_named_features(config, territory_profiles)
    pardis_zone_features = []
    for zone in pardis.get("geographic_zones", []):
        zone_city_ids = set(zone.get("major_city_ids", []))
        matching = [
            city for city in pardis_city_records
            if city["id"] in zone_city_ids
        ]
        if not matching:
            continue
        centre = {
            "x": sum(float(city["x"]) for city in matching) / len(matching),
            "y": sum(float(city["y"]) for city in matching) / len(matching),
        }
        kind = {
            "pardis_northern_highlands": "mountain_forest",
            "pardis_central_plateau": "plateau",
            "pardis_eastern_industry": "industrial_steppe",
            "pardis_western_riverlands": "river_forest_valley",
            "pardis_southern_basin": "lake_wetland_basin",
        }.get(zone["id"], "regional_landscape")
        pardis_zone_features.append({
            "id": f"landscape_{zone['id']}",
            "name": zone["name"],
            "en": zone.get("en", zone["name"]),
            "feature_type": kind,
            "territory_id": "province_pardis",
            "major_city_ids": [city["id"] for city in matching],
            "geometry": {"type": "Point", "coordinates_km": [round(centre["x"], 3), round(centre["y"], 3)]},
            "landscape_description": zone.get("landscape", ""),
            "status": "preserved_pardis_zone_with_positioned_anchor",
        })

    # Four accessible entry gates are available for every major city.
    city_gateways = []
    city_gateway_access_edges = []
    for city in city_nodes:
        for gateway in build_city_gateways(city):
            city_gateways.append(gateway)
            city_gateway_access_edges.append({
                "id": f"city_gate_access_{gateway['id']}",
                "from": city["id"],
                "to": gateway["id"],
                "from_name": city["name"],
                "to_name": gateway["name"],
                "edge_type": "city_gateway_access",
                "road_class": "settlement_access_road",
                "distance_km": round(math.hypot(
                    gateway["x"] - city["x"], gateway["y"] - city["y"]
                ), 3),
                "geometry": {
                    "type": "LineString",
                    "coordinates_km": [
                        [round(city["x"], 3), round(city["y"], 3)],
                        [gateway["x"], gateway["y"]],
                    ],
                },
                "signage": gateway["signage"],
                "status": "schematic_city_entrance_access",
            })

    # All existing Pardis satellite cities, townships and villages get real parent-linked access edges.
    pardis_access_edges = _load_pardis_access_edges(pardis, city_node_by_id)
    if len(pardis_access_edges) != 16000:
        raise NationalGeographyTransportError(f"Expected 16,000 Pardis access roads, found {len(pardis_access_edges)}")

    atlas_village_access = []
    for village in atlas.get("villages", []):
        parent_id = village.get("parent_city_id")
        if parent_id not in city_node_by_id:
            continue
        try:
            atlas_village_access.append(build_settlement_access_route(village, city_node_by_id[parent_id]))
        except NationalGeographyTransportError:
            continue

    # Add rest areas and fuel/charging stations at no more than 70 km along long road corridors.
    fuel_stations = []
    roadside_facilities = []
    spacing = float(config["transport_policy"]["rest_service_spacing_km"])
    for road in roads:
        distance = float(road["distance_km"])
        if distance <= spacing or road["road_class"] not in {
            "national_motorway", "national_highway", "regional_highway", "strategic_remote_corridor"
        }:
            continue
        first = city_node_by_id[road["from"]]
        second = city_node_by_id[road["to"]]
        count = max(0, math.ceil(distance / spacing) - 1)
        for stop_index in range(1, count + 1):
            ratio = stop_index / (count + 1)
            x = float(first["x"]) + (float(second["x"]) - float(first["x"])) * ratio
            y = float(first["y"]) + (float(second["y"]) - float(first["y"])) * ratio
            stop_id = f"roadside_{road['id']}_{stop_index:03d}"
            stop = {
                "id": stop_id,
                "name": f"مجتمع خدمات بین‌راهی {len(roadside_facilities) + 1:04d}",
                "en": f"National Road Service Area {len(roadside_facilities) + 1:04d}",
                "road_id": road["id"],
                "road_name": road["name"],
                "chainage_km": round(distance * ratio, 3),
                "x": round(x, 3),
                "y": round(y, 3),
                "facility_types": [
                    "fuel_petrol", "fuel_diesel", "cng_or_lpg", "ev_fast_charging",
                    "food_and_drink", "clean_toilets", "first_aid", "police_or_road_patrol",
                    "vehicle_repair_and_tyre_service", "truck_and_bus_parking",
                    "shaded_rest_area", "accessible_toilets", "audio_and_screen_reader_wayfinding",
                ],
                "opening_hours": "24_hours",
                "accessibility": ["step_free_access", "accessible_toilet", "audio_wayfinding"],
                "status": "planned_roadside_service_anchor",
            }
            roadside_facilities.append(stop)
            fuel_stations.append({
                "id": f"fuel_{stop_id}",
                "name": f"جایگاه سوخت {stop['name']}",
                "road_id": road["id"],
                "x": stop["x"],
                "y": stop["y"],
                "fuel_types": ["petrol", "diesel", "cng_or_lpg"],
                "ev_fast_charging": True,
                "heavy_vehicle_access": True,
                "status": "planned_fuel_and_charging_station",
            })

    # City-by-city service coverage makes a public-transport offer available in every city.
    urban_transit_plans = [_urban_transit_profile(city) for city in city_nodes]

    # The administrative map includes a capital reference in Pardis Province; it is not a city inside that boundary.
    pardis_capital_check = {
        "administrative_capital_city_id": "city_paradise",
        "administrative_capital_coordinates_km": [capital["x"], capital["y"]],
        "province_boundary_km": pardis["boundary"]["polygon_km"],
        "capital_is_physically_inside_province": _inside_polygon(
            float(capital["x"]), float(capital["y"]), pardis["boundary"]["polygon_km"]
        ),
        "physical_major_city_count": 50,
        "administrative_major_city_count_including_external_capital_reference": 51,
    }
    if pardis_capital_check["capital_is_physically_inside_province"]:
        raise NationalGeographyTransportError("The main city must remain outside the remote Pardis Province territory")

    # The road graph is connected within each landmass; sea and ferry links connect the two continents.
    road_component_count = _connected_components([city["id"] for city in city_nodes], roads)
    if road_component_count != 2:
        raise NationalGeographyTransportError(f"Expected two land-connected road components, found {road_component_count}")
    road_connected_city_ids = {node for road in roads for node in (road["from"], road["to"])}
    all_cities_have_road_access = len(road_connected_city_ids.intersection(city_node_by_id)) == len(city_nodes)
    if not all_cities_have_road_access:
        raise NationalGeographyTransportError("One or more major cities have no intercity road access")

    return {
        "master": config,
        "administrative_map": admin,
        "territories": territory_profiles,
        "city_nodes": city_nodes,
        "roads": roads,
        "intercity_bus_services": intercity_bus_services,
        "intercity_rail_segments": intercity_rail_segments,
        "urban_transit_plans": urban_transit_plans,
        "airports": airports,
        "air_services": air_services,
        "ports": ports,
        "national_ferry_routes": national_ferry_routes,
        "islands": islands,
        "major_geographic_features": named_features,
        "pardis_zone_features": pardis_zone_features,
        "pardis_settlement_access_edges": pardis_access_edges,
        "legacy_atlas_village_access_edges": atlas_village_access,
        "city_gateways": city_gateways,
        "city_gateway_access_edges": city_gateway_access_edges,
        "fuel_stations": fuel_stations,
        "roadside_facilities": roadside_facilities,
        "pardis_capital_separation": pardis_capital_check,
        "settlement_generation_policy": {
            "non_pardis_small_cities_are_satellite_cities": True,
            "satellite_city_population_range": [5000, 90000],
            "satellite_city_area_km2_range": [8, 55.99],
            "township_population_range": [800, 12000],
            "township_area_km2_range": [0.8, 5.2],
            "village_population_range": [100, 2500],
            "village_area_km2_range": [0.1, 1.29],
            "parent_chain": ["major_city", "satellite_city", "township", "village"],
            "generation_mode": "deterministic_on_demand",
        },
        "summary": {
            "province_count": len(admin["provinces"]),
            "state_count": len(admin["states"]),
            "territory_count": len(territory_profiles),
            "major_city_count": len(city_nodes),
            "small_city_count": admin["totals"]["small_cities"],
            "on_demand_satellite_city_count": admin["totals"]["small_cities"],
            "township_count": admin["totals"]["townships"],
            "on_demand_township_count": admin["totals"]["townships"] - 3500,
            "village_count": admin["totals"]["villages"],
            "on_demand_village_count": admin["totals"]["villages"] - 10500 - 50,
            "roads_count": len(roads),
            "road_graph_land_components": road_component_count,
            "intercity_bus_service_count": len(intercity_bus_services),
            "intercity_rail_segment_count": len(intercity_rail_segments),
            "domestic_air_service_count": len(air_services),
            "urban_transit_plan_count": len(urban_transit_plans),
            "regional_airport_count": len(airports),
            "port_count": len(ports),
            "ferry_route_count": len(national_ferry_routes),
            "existing_island_count": len(atlas.get("islands", [])),
            "new_island_count": len(config.get("extra_islands", [])),
            "total_island_count": len(islands),
            "named_mountain_range_count": len(named_features["named_mountain_ranges"]),
            "named_forest_count": len(named_features["named_forests"]),
            "named_river_count": len(named_features["named_rivers"]),
            "named_lake_count": len(named_features["named_lakes"]),
            "wetland_count": len(named_features["wetlands"]),
            "generated_territory_landscape_feature_count": sum(
                len(item["local_geographic_features"]) for item in territory_profiles
            ),
            "pardis_internal_major_city_count": len(pardis_city_records),
            "pardis_satellite_city_count": 2000,
            "pardis_township_count": 3500,
            "pardis_village_count": 10500,
            "pardis_settlement_access_edge_count": len(pardis_access_edges),
            "legacy_atlas_village_access_edge_count": len(atlas_village_access),
            "city_gateway_count": len(city_gateways),
            "city_gateway_access_edge_count": len(city_gateway_access_edges),
            "settlement_feeder_service_count": len(pardis_access_edges) + len(atlas_village_access),
            "fuel_station_count": len(fuel_stations),
            "roadside_facility_count": len(roadside_facilities),
            "maximum_roadside_service_spacing_km": spacing,
            "all_major_cities_have_intercity_road_access": all_cities_have_road_access,
            "all_major_cities_have_rail_access": len({
                city_id for segment in intercity_rail_segments for city_id in (segment["from"], segment["to"])
            }.intersection(city_node_by_id)) == len(city_nodes),
            "all_territories_have_geographic_profiles": len(territory_profiles) == 1000,
            "pardis_capital_is_extraterritorial": not pardis_capital_check["capital_is_physically_inside_province"],
            "route_geometry_status": "schematic_routable_game_corridors_not_surveyed_engineering",
        },
    }


__all__ = [
    "NationalGeographyTransportError",
    "load_national_geography_and_transport",
    "build_city_gateways",
    "build_settlement_access_route",
    "expand_metropolitan_localities",
    "expand_territory_settlement_hierarchy",
]
