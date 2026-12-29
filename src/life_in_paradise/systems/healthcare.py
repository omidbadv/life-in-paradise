"""Deterministic national healthcare coverage generated from the canonical atlas."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


class HealthcareDataError(ValueError):
    """Raised when national healthcare source data is inconsistent."""


def _read_json(root: Path, relative: str) -> dict[str, Any]:
    try:
        with (root / relative).open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise HealthcareDataError(f"Unable to read required world data: {relative}") from exc
    if not isinstance(value, dict):
        raise HealthcareDataError(f"Expected an object in {relative}")
    return value


def _coordinates(record: dict[str, Any]) -> tuple[float, float]:
    point = record.get("centroid_km") or record
    try:
        return float(point["x"]), float(point["y"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HealthcareDataError(f"Missing planning coordinates for {record.get('id', 'unknown')}") from exc


def _normalise_settlement(record: dict[str, Any], kind: str, province_id: str | None = None) -> dict[str, Any]:
    x, y = _coordinates(record)
    return {
        "id": str(record["id"]),
        "name": record.get("name", str(record["id"])),
        "name_en": record.get("en", record.get("name", str(record["id"]))),
        "kind": kind,
        "province_id": record.get("province_id", record.get("province", province_id)),
        "parent_city_id": (
            record.get("parent_major_city_id")
            or record.get("parent_city_id")
            or record.get("parent_satellite_city_id")
        ),
        "population": max(0, int(record.get("population_target", 0) or 0)),
        "x": x,
        "y": y,
        "geometry_status": record.get("geometry_status", "atlas_anchor"),
    }


def load_national_settlements(repository_root: str | Path) -> list[dict[str, Any]]:
    """Load every city, village, Pardis settlement shard and Paradise periphery node."""
    root = Path(repository_root).expanduser().resolve()
    atlas = _read_json(root, "data/world/atlas.json")
    rows: list[dict[str, Any]] = []
    for city in atlas.get("cities", []):
        rows.append(_normalise_settlement(city, "major_city", city.get("province")))
    for village in atlas.get("villages", []):
        rows.append(_normalise_settlement(village, "village"))

    province = _read_json(root, "data/world/provinces/pardis_province.json")
    for entry in province.get("city_shard_manifest", []):
        relative = entry.get("path")
        if not isinstance(relative, str):
            raise HealthcareDataError("Every Pardis city shard needs a path")
        shard = _read_json(root, relative)
        for item in shard.get("satellite_cities", []):
            rows.append(_normalise_settlement(item, "satellite_city", "province_pardis"))
        for item in shard.get("townships", []):
            rows.append(_normalise_settlement(item, "township", "province_pardis"))
        for item in shard.get("villages", []):
            rows.append(_normalise_settlement(item, "village", "province_pardis"))

    periphery = _read_json(root, "data/world/cities/paradise_metropolitan_periphery.json")
    for item in periphery.get("satellite_cities", []):
        rows.append(_normalise_settlement(item, "satellite_city", "province_central"))
    for item in periphery.get("townships", []):
        rows.append(_normalise_settlement(item, "township", "province_central"))
    for item in periphery.get("villages", []):
        rows.append(_normalise_settlement(item, "village", "province_central"))

    ids = [item["id"] for item in rows]
    if len(ids) != len(set(ids)):
        duplicates = sorted({item_id for item_id in ids if ids.count(item_id) > 1})
        raise HealthcareDataError(f"Duplicate national settlement IDs: {duplicates[:5]}")
    return rows


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def build_national_healthcare_network(repository_root: str | Path) -> dict[str, Any]:
    """Build one health-access point for every mapped settlement and referral links.

    Coordinates are planning anchors. This function intentionally does not claim
    that a road route or surveyed building footprint already exists.
    """
    root = Path(repository_root).expanduser().resolve()
    config = _read_json(root, "data/world/national_healthcare_aviation.json")
    settlements = load_national_settlements(root)
    hospitals: list[dict[str, Any]] = []
    local_facilities: list[dict[str, Any]] = []
    city_rows = [row for row in settlements if row["kind"] == "major_city"]

    for city in city_rows:
        population = city["population"] or (17_000_000 if city["id"] == "city_paradise" else 250_000)
        beds = max(60, min(1800, round(population * 0.00035)))
        hospital = {
            "id": f"hospital_{city['id']}",
            "name": f"بیمارستان مرکزی {city['name']}",
            "name_en": f"{city['name_en']} General Hospital",
            "facility_type": "general_hospital",
            "settlement_id": city["id"],
            "province_id": city["province_id"],
            "x": city["x"], "y": city["y"],
            "beds": beds,
            "emergency_department": True,
            "service_hours": "24/7",
            "specialties": config["healthcare"]["hospital_specialties"],
            "accessibility": config["healthcare"]["facility_accessibility"],
            "status": "planned_facility_at_atlas_anchor",
        }
        hospitals.append(hospital)
        local_facilities.append(hospital)

        # A capital-scale tertiary network is represented by separate facilities,
        # not by pretending one hospital can absorb an entire megacity.
        specialty_count = 5 if city["id"] == "city_paradise" else (2 if population >= 1_000_000 else 1)
        for index in range(specialty_count):
            specialty = config["healthcare"]["hospital_specialties"][index]
            centre = {
                "id": f"specialty_{city['id']}_{index + 1:02d}",
                "name": f"مرکز تخصصی {specialty}، {city['name']}",
                "name_en": f"{city['name_en']} {specialty.replace('_', ' ').title()} Centre",
                "facility_type": "specialty_hospital",
                "settlement_id": city["id"],
                "province_id": city["province_id"],
                "x": city["x"], "y": city["y"],
                "beds": max(30, min(500, round(beds * 0.22))),
                "emergency_department": index == 0,
                "service_hours": "24/7",
                "specialties": [specialty],
                "accessibility": config["healthcare"]["facility_accessibility"],
                "status": "planned_facility_at_atlas_anchor",
            }
            hospitals.append(centre)
            local_facilities.append(centre)

    hospital_index = [item for item in hospitals if item["facility_type"] in {"general_hospital", "specialty_hospital"}]
    counts: dict[str, int] = {}
    for settlement in settlements:
        kind = settlement["kind"]
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "major_city":
            continue
        policy_key = "satellite_city" if kind == "satellite_city" else "township" if kind == "township" else "village"
        policy = config["healthcare"]["coverage_model"][policy_key]
        facility_type = policy["facility_type"]
        nearest = min(hospital_index, key=lambda item: _distance(settlement, item))
        local_facilities.append({
            "id": f"{facility_type}_{settlement['id']}",
            "name": f"{policy['facility_type'].replace('_', ' ').title()} {settlement['name']}",
            "name_en": f"{settlement['name_en']} {facility_type.replace('_', ' ').title()}",
            "facility_type": facility_type,
            "settlement_id": settlement["id"],
            "province_id": settlement["province_id"],
            "x": settlement["x"], "y": settlement["y"],
            "population_served": settlement["population"],
            "service_hours": policy["service_hours"],
            "emergency_department": policy["minimum_emergency_service"],
            "services": (
                ["first_aid", "vaccination", "maternal_child_health", "chronic_care", "telemedicine"]
                if kind == "village" else
                ["primary_care", "vaccination", "maternal_child_health", "basic_diagnostics", "telemedicine"]
                if kind == "township" else
                ["urgent_care", "primary_care", "laboratory", "pharmacy", "maternal_child_health", "ambulance_coordination"]
            ),
            "referral_hospital_id": nearest["id"],
            "accessibility": config["healthcare"]["facility_accessibility"],
            "status": "planned_facility_at_settlement_anchor",
        })

    atlas = _read_json(root, "data/world/atlas.json")
    islands = []
    for island in atlas.get("islands", []):
        x, y = _coordinates(island)
        islands.append({
            "id": f"island_health_{island['id']}",
            "name": f"پایگاه امداد و سلامت {island.get('name', island['id'])}",
            "facility_type": "island_first_aid_and_telehealth_post",
            "settlement_id": island["id"],
            "x": x, "y": y,
            "service_hours": "on_call",
            "services": ["first_aid", "telemedicine", "medical_evacuation_coordination", "coastal_rescue_coordination"],
            "status": "planned_island_service_anchor",
        })
        local_facilities.append(islands[-1])

    return {
        "schema_version": 1,
        "world_id": atlas["world_id"],
        "coordinate_unit": "km",
        "settlement_count": len(settlements),
        "settlement_counts": counts,
        "hospital_count": len(hospitals),
        "facility_count": len(local_facilities),
        "island_health_post_count": len(islands),
        "settlements": settlements,
        "hospitals": hospitals,
        "facilities": local_facilities,
        "island_health_posts": islands,
        "routing_note": "Referral distances use straight-line planning coordinates until a road and multimodal route adapter is connected.",
    }
