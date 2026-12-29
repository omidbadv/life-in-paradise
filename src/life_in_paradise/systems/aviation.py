"""National airport, airline, island-access and medical-aviation network."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


class AviationDataError(ValueError):
    """Raised when the national aviation atlas is invalid."""


def _read_json(root: Path, relative: str) -> dict[str, Any]:
    try:
        with (root / relative).open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise AviationDataError(f"Unable to read aviation source data: {relative}") from exc
    if not isinstance(value, dict):
        raise AviationDataError(f"Expected a JSON object in {relative}")
    return value


def _distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))


def _airport_code(index: int, city_id: str) -> str:
    if city_id == "city_paradise":
        return "PDA"
    if city_id == "city_bandare_nilgun":
        return "NIL"
    return f"P{index:03d}"


def build_national_aviation_network(
    repository_root: str | Path,
    healthcare_network: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build scheduled air links for all mapped cities and medical-air assets."""
    root = Path(repository_root).expanduser().resolve()
    config = _read_json(root, "data/world/national_healthcare_aviation.json")
    atlas = _read_json(root, "data/world/atlas.json")
    cities = [city for city in atlas.get("cities", []) if "x" in city and "y" in city]
    if not cities:
        raise AviationDataError("The national atlas contains no georeferenced cities")
    city_by_id = {city["id"]: city for city in cities}
    if len(city_by_id) != len(cities):
        raise AviationDataError("National city IDs must be unique")

    airport_policy = config["aviation"]["airport_policy"]
    hub_ids = [item for item in config["aviation"]["route_policy"]["primary_hubs"] if item in city_by_id]
    if not hub_ids:
        raise AviationDataError("No configured aviation hub exists in the national atlas")
    airports = []
    airport_by_city = {}
    for index, city in enumerate(cities, start=1):
        if city["id"] in airport_policy["international_hubs"]:
            tier = "international"
        elif city["id"] in hub_ids:
            tier = "national_regional_hub"
        else:
            tier = "regional"
        airport = {
            "id": f"airport_{city['id']}",
            "code": _airport_code(index, city["id"]),
            "name": f"فرودگاه {city['name']}",
            "name_en": f"{city.get('en', city['name'])} Airport",
            "city_id": city["id"],
            "province_id": city.get("province"),
            "tier": tier,
            "x": float(city["x"]), "y": float(city["y"]),
            "runways": 2 if tier == "international" else 1,
            "services": [
                "passenger_terminal", "flight_information", "weather_service",
                "rescue_and_fire", "medical_first_response", "baggage",
                "accessible_terminal_wayfinding"
            ],
            "cargo_terminal": tier != "regional",
            "control_tower": True,
            "status": "planned_airport_at_city_anchor",
        }
        airports.append(airport)
        airport_by_city[city["id"]] = airport

    airlines = config["aviation"]["airlines"]
    routes = []
    route_pairs = set()

    def add_route(origin_id: str, destination_id: str, route_type: str = "domestic") -> None:
        if origin_id == destination_id:
            return
        pair = tuple(sorted((origin_id, destination_id)))
        if pair in route_pairs:
            return
        route_pairs.add(pair)
        origin, destination = city_by_id[origin_id], city_by_id[destination_id]
        distance = _distance(origin, destination)
        if distance <= 0:
            raise AviationDataError(f"Invalid route distance for {origin_id} and {destination_id}")
        hub_pair = origin_id in hub_ids and destination_id in hub_ids
        weekly = config["aviation"]["route_policy"]["minimum_weekly_frequencies"]
        frequency = weekly["international_hub_pair"] if hub_pair and (
            origin_id in airport_policy["international_hubs"] and destination_id in airport_policy["international_hubs"]
        ) else weekly["national_trunk"] if hub_pair else weekly["regional"]
        airline = airlines[(len(routes) * 3 + 1) % len(airlines)]
        cruise = 780.0
        routes.append({
            "id": f"air_route_{len(routes) + 1:04d}",
            "origin_airport_id": airport_by_city[origin_id]["id"],
            "destination_airport_id": airport_by_city[destination_id]["id"],
            "origin_city_id": origin_id,
            "destination_city_id": destination_id,
            "airline_id": airline["id"],
            "route_type": route_type,
            "distance_km": round(distance, 2),
            "estimated_block_minutes": round(distance / cruise * 60 + config["aviation"]["route_policy"]["flight_time_buffer_minutes"]),
            "minimum_flights_per_week": frequency,
            "status": "planned_service_corridor",
        })

    # Connect the hub triangle first, then assign every other city to its nearest hub.
    for index, origin_id in enumerate(hub_ids):
        for destination_id in hub_ids[index + 1:]:
            add_route(origin_id, destination_id, "national_trunk")
    for city in cities:
        if city["id"] in hub_ids:
            continue
        nearest_hub = min(hub_ids, key=lambda hub_id: _distance(city, city_by_id[hub_id]))
        add_route(nearest_hub, city["id"], "regional")

    islands = []
    island_routes = []
    for island in atlas.get("islands", []):
        try:
            x, y = float(island["x"]), float(island["y"])
        except (KeyError, TypeError, ValueError) as exc:
            raise AviationDataError(f"Island {island.get('id')} has no coordinates") from exc
        island_node = {
            "id": f"island_air_node_{island['id']}",
            "island_id": island["id"],
            "name": island.get("name", island["id"]),
            "x": x, "y": y,
            "landing_types": ["helicopter", "seaplane"],
            "medical_rescue": True,
            "status": "planned_island_landing_anchor",
        }
        islands.append(island_node)
        nearest_hub = min(hub_ids, key=lambda hub_id: math.hypot(x - city_by_id[hub_id]["x"], y - city_by_id[hub_id]["y"]))
        distance = math.hypot(x - city_by_id[nearest_hub]["x"], y - city_by_id[nearest_hub]["y"])
        island_routes.append({
            "id": f"island_air_route_{len(island_routes) + 1:03d}",
            "origin_airport_id": airport_by_city[nearest_hub]["id"],
            "destination_island_node_id": island_node["id"],
            "service_modes": ["medical_helicopter", "seaplane"],
            "distance_km": round(distance, 2),
            "minimum_services_per_week": config["aviation"]["route_policy"]["minimum_weekly_frequencies"]["island"],
            "status": "planned_island_access_corridor",
        })

    health = healthcare_network or {"hospitals": []}
    helipads = []
    for hospital in health.get("hospitals", []):
        helipads.append({
            "id": f"helipad_{hospital['id']}",
            "hospital_id": hospital["id"],
            "name": f"پد بالگرد {hospital['name']}",
            "x": float(hospital["x"]), "y": float(hospital["y"]),
            "night_lighting": hospital.get("facility_type") == "general_hospital",
            "medical_transfer": True,
            "status": "planned_hospital_helipad",
        })

    medical_bases = []
    for city in cities:
        medical_bases.append({
            "id": f"air_ambulance_base_{city['id']}",
            "city_id": city["id"],
            "airport_id": airport_by_city[city["id"]]["id"],
            "helicopter_units": 1 if city["id"] not in hub_ids else 2,
            "fixed_wing_medical_units": 1 if city["id"] in hub_ids else 0,
            "dispatch_hours": "24/7_subject_to_weather_and_aircraft_status",
        })

    aircraft_types = config["aviation"]["aircraft_types"]
    fleet_total = sum(int(item["fleet_units"]) for item in aircraft_types)
    return {
        "schema_version": 1,
        "world_id": atlas["world_id"],
        "airports": airports,
        "airlines": airlines,
        "aircraft_types": aircraft_types,
        "fleet_unit_total": fleet_total,
        "routes": routes,
        "island_landing_nodes": islands,
        "island_routes": island_routes,
        "hospital_helipads": helipads,
        "medical_air_bases": medical_bases,
        "coverage": {
            "major_cities_with_airports": len(airports),
            "major_cities_in_atlas": len(cities),
            "islands_with_air_access": len(islands),
            "hospitals_with_helipads": len(helipads),
        },
        "routing_note": "Air distances are planning estimates over fictional atlas coordinates, not certified flight paths or live operational data.",
    }
