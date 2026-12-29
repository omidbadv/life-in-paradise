"""Generate the complete civic and service inventory for Paradise's periphery."""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any



class PeripheryFacilitiesDataError(ValueError):
    """Raised when the peripheral settlement facilities plan is inconsistent."""



def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PeripheryFacilitiesDataError(f"Unable to read {path}") from exc
    if not isinstance(value, dict):
        raise PeripheryFacilitiesDataError(f"Expected a JSON object in {path}")
    return value


def _fa_digits(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _nearest_city(village: dict[str, Any], cities: list[dict[str, Any]]) -> str:
    point = village
    x, y = float(point["x"]), float(point["y"])
    return min(
        cities,
        key=lambda city: math.hypot(
            x - float(city["centroid_km"]["x"]),
            y - float(city["centroid_km"]["y"]),
        ),
    )["id"]


def _local_structure(settlement: dict[str, Any], tier: str, policy: dict[str, Any]) -> dict[str, Any]:
    profile = policy["local_structure_profiles"][tier]
    name = settlement["name"]
    suffixes = [
        "مرکز اداری", "بافت مسکونی شمال", "بافت مسکونی جنوب", "بازار و تجارت",
        "آموزش و سلامت", "صنعت و اشتغال", "پارک‌ها و فراغت", "حمل‌ونقل و خدمات",
        "باغستان", "محله چشمه", "محله سرو", "محله بهار",
    ]
    district_count = int(profile["district_count"])
    districts = [
        {
            "id": f"{settlement['id']}_local_district_{i:02d}",
            "name": f"{name}؛ {suffixes[(i - 1) % len(suffixes)]}",
            "ordinal": i,
        }
        for i in range(1, district_count + 1)
    ]
    neighborhood_count = int(profile.get("neighborhood_count", 0))
    if neighborhood_count and (neighborhood_count < district_count or neighborhood_count % district_count):
        raise PeripheryFacilitiesDataError(
            f"Neighborhood count must be zero or a positive multiple of districts for {settlement['id']}"
        )
    neighborhood_suffixes = [
        "باغ‌نو", "چشمه‌سار", "سروستان", "بهارستان", "فرهنگ", "دانش",
        "آفتاب", "نیلوفر", "ارغوان", "نارون", "لاله‌زار", "سپیدار",
        "مهتاب", "باران", "رودکنار", "بلوطستان", "گلستان", "نگین",
        "آسمان", "کوثر", "مهرآیین", "دشت‌سبز", "پارک‌محور", "بازارچه",
    ]
    per_district = neighborhood_count // district_count if neighborhood_count else 0
    neighborhoods = [
        {
            "id": f"{settlement['id']}_neighborhood_{i:02d}",
            "name": f"محلهٔ {name}؛ {neighborhood_suffixes[(i - 1) % len(neighborhood_suffixes)]}",
            "name_en": f"{settlement.get('en', name)} Neighborhood {i:02d}",
            "ordinal": i,
            "district_id": districts[(i - 1) // per_district]["id"],
            "district_name": districts[(i - 1) // per_district]["name"],
            "planning_status": "named_local_neighborhood_linked_to_district",
        }
        for i in range(1, neighborhood_count + 1)
    ]
    street_suffixes = [
        "بلوار مرکزی", "بلوار آزادی", "خیابان فرهنگ", "خیابان دانش",
        "خیابان بهار", "خیابان سرو", "خیابان بازار", "خیابان رود",
        "خیابان کوهستان", "خیابان باغستان", "خیابان ورزش", "خیابان سلامت",
        "خیابان صنعت", "خیابان نیایش", "خیابان چشمه", "خیابان کارآفرین",
    ]
    streets = [
        {
            "id": f"{settlement['id']}_street_{i:02d}",
            "name": f"{name}، {street_suffixes[(i - 1) % len(street_suffixes)]}",
            "en": f"{name} {street_suffixes[(i - 1) % len(street_suffixes)]}",
            "street_class": "primary" if i <= 2 else ("collector" if i <= 6 else "local"),
            "geometry_status": "named_street_reservation_no_polyline_yet",
        }
        for i in range(1, int(profile["street_name_count"]) + 1)
    ]
    return {
        "districts": districts,
        "neighborhoods": neighborhoods,
        "streets": streets,
        "block_reference_count": int(profile["block_reference_count"]),
        "block_references": [
            f"{settlement['id']}_block_{i:03d}"
            for i in range(1, int(profile["block_reference_count"]) + 1)
        ],
        "geometry_status": "district_and_neighborhood_hierarchy_with_named_local_streets",
    }


def _land_use(tier: str, settlement: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    shares = dict(policy["land_use_profiles"][tier])
    footprint = float(settlement.get("built_up_footprint_km2", 0.3))
    return {
        "built_up_footprint_km2": footprint,
        "land_use_percentages": shares,
        "allocated_built_up_area_km2": {
            key: round(footprint * value / 100.0, 5)
            for key, value in shares.items()
        },
        "area_status": "deterministic_planning_allocation_not_parcel_survey",
    }


def _route_access(settlement_id: str, routes_by_stop: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    return [
        {
            "route_id": route["id"],
            "route_name": route.get("name"),
            "route_name_en": route.get("en") or route.get("name_en"),
            "mode": route.get("mode"),
            "station_ids": route.get("station_ids", []),
            "status": route.get("status", "planned_not_operational"),
        }
        for route in routes_by_stop.get(settlement_id, [])
    ]


def _facility_location(
    settlement: dict[str, Any], tier: str, ordinal: int, category_index: int
) -> dict[str, float]:
    center = settlement["centroid_km"]
    radii = {"satellite_city": 0.32, "township": 0.11, "village": 0.035}
    radius = radii[tier] * (0.25 + 0.75 * ((ordinal % 7) + 1) / 8.0)
    angle = (ordinal * 2.399963229728653 + category_index * 0.71) % (2 * math.pi)
    return {
        "x": round(float(center["x"]) + math.cos(angle) * radius, 6),
        "y": round(float(center["y"]) + math.sin(angle) * radius, 6),
    }


def _facility(
    settlement: dict[str, Any],
    tier: str,
    category: str,
    ordinal: int,
    category_index: int,
    definition: dict[str, Any],
    structure: dict[str, Any],
    route_access: list[dict[str, Any]],
) -> dict[str, Any]:
    districts = structure["districts"]
    streets = structure["streets"]
    district = districts[(ordinal + category_index * 3 - 1) % len(districts)]
    neighborhoods = [row for row in structure.get("neighborhoods", []) if row["district_id"] == district["id"]]
    neighborhood = neighborhoods[(ordinal + category_index - 1) % len(neighborhoods)] if neighborhoods else None
    street = streets[(ordinal * 5 + category_index) % len(streets)]
    location = _facility_location(settlement, tier, ordinal, category_index)
    capacity_min, capacity_max = definition.get("capacity_range", [1, 100])
    capacity = int(capacity_min) + (
        (ordinal * 37 + category_index * 19) % (int(capacity_max) - int(capacity_min) + 1)
    )
    facility_id = f"periphery_facility_{settlement['id']}_{category}_{ordinal:03d}"
    regulated = bool(definition.get("regulated", False))
    return {
        "id": facility_id,
        "name": f"{definition['name_prefix_fa']} {settlement['name']} {_fa_digits(ordinal).zfill(2)}",
        "en": f"{definition['name_prefix_en']} in {settlement['en']} {ordinal:02d}",
        "category": category,
        "facility_group": definition["group"],
        "settlement_id": settlement["id"],
        "settlement_name": settlement["name"],
        "settlement_tier": tier,
        "parent_city_id": settlement.get("parent_city_id"),
        "parent_satellite_city_id": settlement.get("parent_satellite_city_id"),
        "parent_township_id": settlement.get("parent_township_id"),
        "service_catchment_city_id": settlement.get("service_catchment_city_id"),
        "sector_id": settlement.get("sector_id"),
        "planning_role": settlement.get("planning_role") or settlement.get("village_profile"),
        "population_target": settlement.get("population_target"),
        "capacity": capacity,
        "capacity_range": [int(capacity_min), int(capacity_max)],
        "capacity_unit": "planned_service_capacity_index",
        "location": location,
        "location_quality": "deterministic_settlement_cluster_offset_not_surveyed_parcel",
        "address": {
            "local_district_id": district["id"],
            "local_district_name": district["name"],
            "local_neighborhood_id": neighborhood["id"] if neighborhood else None,
            "local_neighborhood_name": neighborhood["name"] if neighborhood else None,
            "planned_street_id": street["id"],
            "planned_street_name": street["name"],
            "block_reference": structure["block_references"][
                (ordinal * 7 + category_index) % len(structure["block_references"])
            ],
            "address_status": "named_planning_address_no_cadastral_parcel_or_house_number",
        },
        "operating_profile": definition.get("operating_profile", "daytime_and_evening"),
        "public_access": bool(definition.get("public_access", True)),
        "regulated": regulated,
        "accessibility": {
            "step_free_entrance": True,
            "accessible_restroom": True,
            "tactile_wayfinding": True,
            "audio_wayfinding": True,
            "screen_reader_information": True,
        } if definition.get("accessibility_required", True) else {
            "staff_accessible_routes": True,
            "clear_audio_safety_alerts": True,
        },
        "transit_route_access": route_access,
        "planning_status": "planned_facility_site_no_building_footprint_yet",
    }


def load_paradise_periphery_facilities(repository_root: str | Path) -> dict[str, Any]:
    """Generate named facilities and local structure for all 765 Paradise periphery settlements.

    The 760 new settlements retain their existing records and hierarchy. The five
    legacy villages are included as an additional preserved cohort sourced from atlas.json.
    """
    root = Path(repository_root).expanduser().resolve()
    policy = _read(root / "data/world/cities/paradise_periphery_facilities.json")
    periphery = _read(root / "data/world/cities/paradise_metropolitan_periphery.json")
    atlas = _read(root / "data/world/atlas.json")
    network = _read(root / "data/world/cities/paradise_periphery_network.json")

    cities = periphery.get("satellite_cities", [])
    townships = periphery.get("townships", [])
    villages = periphery.get("villages", [])
    if (len(cities), len(townships), len(villages)) != (60, 100, 600):
        raise PeripheryFacilitiesDataError("The existing 60/100/600 settlement hierarchy has changed")
    city_ids = {row["id"] for row in cities}
    township_ids = {row["id"] for row in townships}
    for row in townships:
        if row.get("parent_satellite_city_id") not in city_ids:
            raise PeripheryFacilitiesDataError(f"Unknown parent city for {row['id']}")
    for row in villages:
        if row.get("parent_township_id") not in township_ids:
            raise PeripheryFacilitiesDataError(f"Unknown parent township for {row['id']}")

    settlements: list[dict[str, Any]] = []
    for row in cities:
        settlements.append({**row, "tier": "satellite_city", "service_catchment_city_id": row["id"]})
    for row in townships:
        settlements.append({**row, "tier": "township", "service_catchment_city_id": row["parent_satellite_city_id"]})
    for row in villages:
        settlements.append({**row, "tier": "village", "service_catchment_city_id": row["parent_satellite_city_id"]})

    legacy_rows = [
        row for row in atlas.get("villages", [])
        if row.get("id") in {"village_01", "village_02", "village_03", "village_04", "village_05"}
    ]
    if len(legacy_rows) != 5:
        raise PeripheryFacilitiesDataError("The five legacy Paradise villages were not found in atlas.json")
    for row in legacy_rows:
        settlements.append({
            **row,
            "tier": "village",
            "settlement_type": "legacy_paradise_village",
            "sector_id": "legacy_paradise_villages",
            "centroid_km": {"x": float(row["x"]), "y": float(row["y"])},
            "built_up_footprint_km2": 0.3,
            "parent_satellite_city_id": _nearest_city(row, cities),
            "parent_township_id": None,
            "service_catchment_city_id": _nearest_city(row, cities),
            "legacy": True,
        })

    ids = [row["id"] for row in settlements]
    if len(settlements) != 765 or len(ids) != len(set(ids)):
        raise PeripheryFacilitiesDataError("Expected 765 unique settlement IDs including five legacy villages")

    # Expand the eight preserved radial rail corridors to all cities in their
    # existing sectors. The original graph remains the source for bus/minibus feeders.
    source_routes = network.get("transit_routes", [])
    route_by_id = {row["id"]: row for row in source_routes}
    route_groups: list[dict[str, Any]] = []
    for sector in periphery.get("sectors", []):
        suffix = sector["id"].replace("paradise_periphery_", "")
        route_id = f"periphery_commuter_rail_{suffix}"
        source_route = route_by_id.get(route_id)
        if source_route is None:
            raise PeripheryFacilitiesDataError(f"Missing radial rail corridor {route_id}")
        route_groups.append({
            **source_route,
            "mode": "commuter_rail",
            "settlement_stop_ids": [f"paradise_outer_gate_{suffix}", *sector["satellite_city_ids"]],
        })
    orbital_order = list(network.get("orbital_ring_order", []))
    if len(orbital_order) == 8:
        route_groups.extend([
            {
                "id": "POR01", "name": "قطار حلقوی حومه؛ جهت ساعت‌گرد",
                "mode": "commuter_rail", "settlement_stop_ids": orbital_order,
                "status": "planned_not_operational",
            },
            {
                "id": "POR02", "name": "قطار حلقوی حومه؛ جهت پادساعت‌گرد",
                "mode": "commuter_rail", "settlement_stop_ids": list(reversed(orbital_order)),
                "status": "planned_not_operational",
            },
        ])
    route_groups.extend(
        row for row in source_routes
        if row.get("mode") in {"express_regional_bus", "regional_bus", "rural_minibus"}
    )
    routes_by_stop: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for route in route_groups:
        stop_ids = route.get("settlement_stop_ids") or route.get("stop_ids", [])
        for stop_id in set(stop_ids):
            routes_by_stop[stop_id].append(route)

    definitions = {row["category_id"]: row for row in policy["facility_catalog"]}
    profiles = policy["settlement_profiles"]
    aliases = policy["village_local_service_mapping"]
    specializations = policy.get("role_specializations", {})
    all_facilities: list[dict[str, Any]] = []
    blueprints: list[dict[str, Any]] = []
    per_settlement_counts: dict[str, dict[str, int]] = {}
    total_by_category: Counter[str] = Counter()
    total_by_tier: Counter[str] = Counter()

    for settlement in settlements:
        tier = settlement["tier"]
        role = settlement.get("planning_role")
        if tier == "village":
            role = settlement.get("village_profile", role)
        profile = dict(profiles[tier])
        if tier == "satellite_city":
            for source_service in settlement.get("municipality_services", []):
                category = policy.get("city_service_mapping", {}).get(source_service)
                if category:
                    profile[category] = max(profile.get(category, 0), 1)
        if tier == "township":
            for source_service in settlement.get("services", []):
                category = policy.get("township_service_mapping", {}).get(source_service)
                if category:
                    profile[category] = max(profile.get(category, 0), 1)
        if tier == "village" and not settlement.get("legacy"):
            for source_service in settlement.get("local_services", []):
                category = aliases.get(source_service)
                if category:
                    profile[category] = max(profile.get(category, 0), 1)
        if tier == "village" and settlement.get("legacy"):
            profile.update({"village_general_store": 1, "rural_health_post": 1, "rural_bus_stop": 1, "village_school": 1, "agricultural_cooperative": 1})
        if tier == "satellite_city":
            for category, count in specializations.get(role, {}).items():
                if category not in definitions:
                    raise PeripheryFacilitiesDataError(f"Missing specialization definition: {category}")
                profile[category] = profile.get(category, 0) + int(count)

        structure = _local_structure(settlement, tier, policy)
        route_access = _route_access(settlement["id"], routes_by_stop)
        if not route_access and settlement.get("legacy"):
            route_access = [{
                "route_id": None,
                "route_name": "دسترسی جاده‌ای قدیمی پردیس",
                "mode": "legacy_regional_road",
                "status": "existing_atlas_access_reference",
            }]
        facility_ids: list[str] = []
        settlement_counts: Counter[str] = Counter()
        for category_index, (category, count) in enumerate(sorted(profile.items())):
            if category not in definitions:
                raise PeripheryFacilitiesDataError(f"Unknown facility category {category}")
            definition = definitions[category]
            for ordinal in range(1, int(count) + 1):
                record = _facility(
                    settlement, tier, category, ordinal, category_index,
                    definition, structure, route_access,
                )
                all_facilities.append(record)
                facility_ids.append(record["id"])
                settlement_counts[category] += 1
                total_by_category[category] += 1
                total_by_tier[tier] += 1
        per_settlement_counts[settlement["id"]] = dict(settlement_counts)
        land_use = _land_use(tier, settlement, policy)
        blueprints.append({
            "settlement_id": settlement["id"],
            "name": settlement["name"],
            "en": settlement.get("en", settlement["name"]),
            "tier": tier,
            "legacy": bool(settlement.get("legacy", False)),
            "parent_city_id": settlement.get("parent_city_id"),
            "parent_satellite_city_id": settlement.get("parent_satellite_city_id"),
            "parent_township_id": settlement.get("parent_township_id"),
            "sector_id": settlement.get("sector_id"),
            "planning_role": role,
            "population_target": settlement.get("population_target"),
            "centroid_km": settlement["centroid_km"],
            "local_structure": structure,
            "land_use": land_use,
            "transit_access": route_access,
            "facility_ids": facility_ids,
            "facility_count": len(facility_ids),
            "social_venue_policy_ref": "data/world/settlement_social_venues.json",
            "social_venues_generated_separately": True,
            "planning_status": "complete_service_blueprint_planning_geometry_not_surveyed",
        })

    facility_ids = [row["id"] for row in all_facilities]
    if len(facility_ids) != len(set(facility_ids)):
        raise PeripheryFacilitiesDataError("Generated peripheral facility IDs are not unique")
    if len(blueprints) != 765:
        raise PeripheryFacilitiesDataError("Not every peripheral settlement received a blueprint")
    if any(not row["facility_ids"] for row in blueprints):
        raise PeripheryFacilitiesDataError("A peripheral settlement has no generated facilities")

    return {
        "schema_version": 1,
        "city_id": "city_paradise",
        "name": "تأسیسات و خدمات حومه کلان‌شهر پردیس",
        "en": "Paradise Metropolitan Periphery Facilities",
        "status": "generated_planning_inventory_not_surveyed_building_inventory",
        "settlement_counts": {
            "satellite_cities": 60,
            "townships": 100,
            "new_villages": 600,
            "legacy_paradise_villages": 5,
            "total": 765,
        },
        "facility_count": len(all_facilities),
        "facility_counts_by_tier": dict(total_by_tier),
        "facility_counts_by_category": dict(total_by_category),
        "settlement_blueprints": blueprints,
        "facilities": all_facilities,
        "per_settlement_category_counts": per_settlement_counts,
        "social_venue_policy_ref": "data/world/settlement_social_venues.json",
        "accessibility_contract": policy["accessibility_contract"],
        "geometry_policy": policy["geometry_policy"],
    }
