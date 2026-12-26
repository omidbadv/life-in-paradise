"""Load and validate the independently mapped Pardis Province."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


class PardisProvinceDataError(ValueError):
    """Raised when Pardis Province master data or a city shard is invalid."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise PardisProvinceDataError(f"Unable to read Pardis Province data: {path}") from exc
    if not isinstance(value, dict):
        raise PardisProvinceDataError(f"Expected a JSON object in {path}")
    return value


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


def _polygon_area(polygon: list[list[float]]) -> float:
    total = 0.0
    for index, (x1, y1) in enumerate(polygon):
        x2, y2 = polygon[(index + 1) % len(polygon)]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def load_pardis_province(repository_root: str | Path) -> dict[str, Any]:
    """Load the province manifest and all 50 city shards.

    All 16,050 settlement locations are planning anchors. This loader validates
    the hierarchy, counts, separation and province polygon; it does not imply
    that local street maps or operational transport routes have been built.
    """
    root = Path(repository_root).expanduser().resolve()
    master_path = root / "data/world/provinces/pardis_province.json"
    master = _read_json(master_path)
    if master.get("id") != "province_pardis":
        raise PardisProvinceDataError("Unexpected province id")

    atlas_path = root / "data/world/atlas.json"
    atlas = _read_json(atlas_path)
    province_records = [item for item in atlas.get("provinces", []) if item.get("id") == "province_pardis"]
    if len(province_records) != 1:
        raise PardisProvinceDataError("Pardis Province must appear exactly once in the national atlas")
    atlas_province = province_records[0]

    manifest = master.get("city_shard_manifest")
    if not isinstance(manifest, list) or len(manifest) != 50:
        raise PardisProvinceDataError("Pardis Province must have exactly fifty city shards")
    major_city_rows = master.get("major_cities")
    if not isinstance(major_city_rows, list) or len(major_city_rows) != 50:
        raise PardisProvinceDataError("Pardis Province must have exactly fifty major cities")

    polygon = master.get("boundary", {}).get("polygon_km")
    if not isinstance(polygon, list) or len(polygon) < 4:
        raise PardisProvinceDataError("Province boundary polygon is missing or incomplete")
    area_from_polygon = _polygon_area(polygon)
    if not math.isclose(area_from_polygon, float(master.get("region_area_km2", 0)), abs_tol=0.001):
        raise PardisProvinceDataError("Province area does not match its boundary polygon")

    excluded_city_centres = [
        city for city in atlas.get("cities", [])
        if city.get("province") != "province_pardis" and isinstance(city.get("x"), (int, float))
        and isinstance(city.get("y"), (int, float))
    ]
    if not excluded_city_centres:
        raise PardisProvinceDataError("Existing national city coordinates are unavailable")
    minimum_separation = float(
        master.get("geographic_separation", {}).get("minimum_distance_from_existing_national_city_centres_km", 0)
    )
    if minimum_separation < 500:
        raise PardisProvinceDataError("Province separation threshold must be at least 500 km")

    atlas_city_ids = {
        city.get("id") for city in atlas.get("cities", [])
        if city.get("province") == "province_pardis"
    }
    listed_city_ids = {city.get("id") for city in major_city_rows}
    province_city_ids = set(atlas_province.get("cities", []))
    if listed_city_ids != atlas_city_ids or listed_city_ids != province_city_ids:
        raise PardisProvinceDataError("Province city references do not match the national atlas")

    seen_ids = set(listed_city_ids)
    loaded_shards: list[dict[str, Any]] = []
    totals = {"major_cities": 0, "satellite_cities": 0, "townships": 0, "villages": 0}
    population = {"major_cities": 0, "satellite_cities": 0, "townships": 0, "villages": 0}
    zone_city_ids: dict[str, set[str]] = {}

    for entry in manifest:
        relative = entry.get("path")
        if not isinstance(relative, str):
            raise PardisProvinceDataError("Every city shard manifest entry needs a relative path")
        shard_path = (root / relative).resolve()
        if root not in shard_path.parents:
            raise PardisProvinceDataError(f"City shard path escapes project root: {relative}")
        shard = _read_json(shard_path)
        major = shard.get("major_city", {})
        expected_id = entry.get("major_city_id")
        if major.get("id") != expected_id or major.get("name") != entry.get("major_city_name"):
            raise PardisProvinceDataError(f"Shard header does not match manifest: {relative}")
        if expected_id not in listed_city_ids:
            raise PardisProvinceDataError(f"Unknown major city in shard: {expected_id}")

        satellite_cities = shard.get("satellite_cities")
        townships = shard.get("townships")
        villages = shard.get("villages")
        if not all(isinstance(rows, list) for rows in (satellite_cities, townships, villages)):
            raise PardisProvinceDataError(f"Shard collections are incomplete: {relative}")
        expected_counts = {"major_cities": 1, "satellite_cities": 40, "townships": 70, "villages": 210}
        if (
            len(satellite_cities) != 40 or len(townships) != 70 or len(villages) != 210
            or shard.get("counts", {}).get("satellite_cities") != 40
            or shard.get("counts", {}).get("townships") != 70
            or shard.get("counts", {}).get("villages") != 210
        ):
            raise PardisProvinceDataError(f"Incorrect settlement counts in {relative}")

        satellite_by_id = {item.get("id"): item for item in satellite_cities}
        township_by_id = {item.get("id"): item for item in townships}
        village_by_id = {item.get("id"): item for item in villages}
        if len(satellite_by_id) != 40 or len(township_by_id) != 70 or len(village_by_id) != 210:
            raise PardisProvinceDataError(f"Duplicate or missing settlement IDs in {relative}")
        satellite_names = [item.get("name") for item in satellite_cities]
        township_names = [item.get("name") for item in townships]
        if len(set(satellite_names)) != 40 or len(set(township_names)) != 70:
            raise PardisProvinceDataError(f"Duplicate local settlement names in {relative}")

        satellite_town_counts = {key: 0 for key in satellite_by_id}
        village_counts = {key: 0 for key in township_by_id}
        local_ids = [item.get("id") for rows in (satellite_cities, townships, villages) for item in rows]
        if any(not isinstance(item_id, str) or not item_id for item_id in local_ids):
            raise PardisProvinceDataError(f"Invalid settlement id in {relative}")
        if len(local_ids) != len(set(local_ids)) or any(item_id in seen_ids for item_id in local_ids):
            raise PardisProvinceDataError(f"Duplicate settlement id across province shards: {relative}")
        seen_ids.update(local_ids)

        def validate_point(record: dict[str, Any], point: dict[str, Any]) -> None:
            try:
                x, y = float(point["x"]), float(point["y"])
            except (KeyError, TypeError, ValueError) as exc:
                raise PardisProvinceDataError(f"Invalid coordinates for {record.get('id')}") from exc
            if not _inside_polygon(x, y, polygon):
                raise PardisProvinceDataError(f"Settlement {record.get('id')} is outside the province boundary")
            nearest_old_city = min(
                math.hypot(x - float(city["x"]), y - float(city["y"]))
                for city in excluded_city_centres
            )
            if nearest_old_city < minimum_separation:
                raise PardisProvinceDataError(f"Settlement {record.get('id')} is too close to an existing national city")

        validate_point(major, {"x": major.get("x"), "y": major.get("y")})
        totals["major_cities"] += 1
        population["major_cities"] += int(shard.get("population_target", {}).get("major_city", 0))
        zone_id = entry.get("zone_id")
        zone_city_ids.setdefault(zone_id, set()).add(expected_id)

        for satellite in satellite_cities:
            if satellite.get("parent_major_city_id") != expected_id:
                raise PardisProvinceDataError(f"Satellite city {satellite['id']} has the wrong major city")
            township_ids = satellite.get("township_ids")
            if not isinstance(township_ids, list) or len(township_ids) not in {1, 2}:
                raise PardisProvinceDataError(f"Satellite city {satellite['id']} must have one or two townships")
            validate_point(satellite, satellite.get("centroid_km", {}))
            for township_id in township_ids:
                if township_id not in township_by_id:
                    raise PardisProvinceDataError(f"Unknown township {township_id} in {relative}")
                satellite_town_counts[satellite["id"]] += 1

        for township in townships:
            parent_id = township.get("parent_satellite_city_id")
            if parent_id not in satellite_by_id or township.get("parent_major_city_id") != expected_id:
                raise PardisProvinceDataError(f"Township {township['id']} has an invalid parent city")
            validate_point(township, township.get("centroid_km", {}))
            village_ids = township.get("village_ids")
            if not isinstance(village_ids, list) or len(village_ids) != 3:
                raise PardisProvinceDataError(f"Township {township['id']} must have exactly three villages")
            for village_id in village_ids:
                if village_id not in village_by_id:
                    raise PardisProvinceDataError(f"Unknown village {village_id} in {relative}")
                village_counts[township["id"]] += 1

        if sorted(satellite_town_counts.values()) != [1] * 10 + [2] * 30:
            raise PardisProvinceDataError(f"Satellite township distribution is invalid in {relative}")
        if any(count != 3 for count in village_counts.values()):
            raise PardisProvinceDataError(f"Each township must own three villages in {relative}")

        for village in villages:
            parent_town = village.get("parent_township_id")
            parent_sat = village.get("parent_satellite_city_id")
            if parent_town not in township_by_id or parent_sat not in satellite_by_id:
                raise PardisProvinceDataError(f"Village {village['id']} has an unknown parent")
            township = township_by_id[parent_town]
            if township.get("parent_satellite_city_id") != parent_sat:
                raise PardisProvinceDataError(f"Village {village['id']} has an inconsistent parent chain")
            if village.get("parent_major_city_id") != expected_id:
                raise PardisProvinceDataError(f"Village {village['id']} has the wrong major city")
            validate_point(village, village.get("centroid_km", {}))

        totals["satellite_cities"] += len(satellite_cities)
        totals["townships"] += len(townships)
        totals["villages"] += len(villages)
        population["satellite_cities"] += sum(int(item.get("population_target", 0)) for item in satellite_cities)
        population["townships"] += sum(int(item.get("population_target", 0)) for item in townships)
        population["villages"] += sum(int(item.get("population_target", 0)) for item in villages)
        loaded_shards.append(shard)

    expected_totals = master.get("counts", {})
    for key, value in totals.items():
        if value != expected_totals.get(key):
            raise PardisProvinceDataError(f"Province {key} total is {value}, expected {expected_totals.get(key)}")
    for key in ("major_cities", "satellite_cities", "townships", "villages"):
        if population[key] != master.get("population_target", {}).get(key):
            raise PardisProvinceDataError(f"Province population allocation does not balance for {key}")
    if sum(population.values()) != master.get("population_target", {}).get("total"):
        raise PardisProvinceDataError("Total provincial population allocation does not balance")
    land = master.get("land_use_budget", {})
    component_area = sum(
        value for key, value in land.items()
        if key.endswith("_km2") and key not in {"province_area_km2", "total_allocated_km2"}
    )
    if not math.isclose(component_area, float(land.get("total_allocated_km2", 0)), abs_tol=0.001):
        raise PardisProvinceDataError("Provincial land-use allocation does not balance")
    if not math.isclose(component_area, float(land.get("province_area_km2", 0)), abs_tol=0.001):
        raise PardisProvinceDataError("Provincial land-use allocation does not cover the planned province area")

    rail = master.get("transport_plan", {}).get("intercity_rail", {})
    east_west = rail.get("east_west_lines", [])
    north_south = rail.get("north_south_lines", [])
    if len(east_west) != 5 or len(north_south) != 10:
        raise PardisProvinceDataError("The province must define five east-west and ten north-south rail corridors")
    if any(len(line.get("major_city_ids", [])) != 10 for line in east_west):
        raise PardisProvinceDataError("Each east-west rail corridor must serve ten major cities")
    if any(len(line.get("major_city_ids", [])) != 5 for line in north_south):
        raise PardisProvinceDataError("Each north-south rail corridor must serve five major cities")

    return {**master, "city_shards": loaded_shards, "loaded_totals": totals}
