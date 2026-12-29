"""Additive 5,300 km² transport and civic-community planning layer."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


class Paradise5300ServicesError(ValueError):
    """Raised when the expanded city services layer is inconsistent."""


def _read(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Paradise5300ServicesError(f"Unable to read 5,300 km² services data: {path}") from exc
    if not isinstance(value, dict):
        raise Paradise5300ServicesError(f"Expected JSON object: {path}")
    return value


def _fa_digits(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _schedule(line_id: str, length_km: float, speed: float, stops: int,
              dwell: float, recovery: float, peak_headway: int,
              offpeak_headway: int, reserve_ratio: float) -> dict[str, Any]:
    one_way = length_km / speed * 60 + max(0, stops - 1) * dwell
    cycle = one_way * 2 + recovery * 2
    in_service = math.ceil(cycle / peak_headway)
    spare = max(1, math.ceil(in_service * reserve_ratio))
    return {
        "line_id": line_id,
        "one_way_running_time_min": round(one_way, 1),
        "cycle_time_min": round(cycle, 1),
        "peak_headway_min": peak_headway,
        "offpeak_headway_min": offpeak_headway,
        "peak_vehicles_in_service": in_service,
        "reserve_vehicles": spare,
        "peak_fleet_total": in_service + spare,
    }


def load_paradise_5300_city_services_expansion(repository_root: str | Path) -> dict[str, Any]:
    """Generate additive transport, neighborhood and civic-service inventories.

    This layer intentionally uses named planning anchors rather than inventing
    surveyed coordinates or pretending new routes are already street-routable.
    """
    root = Path(repository_root).expanduser().resolve()
    config = _read(root / "data/world/cities/paradise_5300_city_services_expansion.json")
    districts = config["districts"]
    if len(districts) != 16 or len({row["id"] for row in districts}) != 16:
        raise Paradise5300ServicesError("Exactly 16 unique additive districts are required")

    neighborhoods: list[dict[str, Any]] = []
    for district in districts:
        for ordinal in range(1, int(district["neighborhood_count"]) + 1):
            neighborhood_id = f'{config["neighborhood_generation"]["prefix"]}_{district["id"].rsplit("_", 1)[-1]}_{ordinal:02d}'
            neighborhoods.append({
                "id": neighborhood_id,
                "name": f'محلهٔ {district["name"]} {_fa_digits(ordinal)}',
                "en": f'{district["en"]} Neighborhood {ordinal:02d}',
                "district_id": district["id"],
                "sector": district["sector"],
                "bank": district["bank"],
                "planning_status": "named_neighborhood_planning_record_pending_polygon",
            })
    if len(neighborhoods) != 150 or len({row["id"] for row in neighborhoods}) != 150:
        raise Paradise5300ServicesError("New neighborhood inventory must contain 150 unique records")

    transport_cfg = config["transport"]
    high_capacity: list[dict[str, Any]] = []
    station_registry: list[dict[str, Any]] = []
    for family in transport_cfg["line_families"]:
        for offset in range(int(family["count"])):
            number = int(family["first_number"]) + offset
            line_id = f'{family["id_prefix"]}{number:02d}'
            length_low, length_high = family["route_length_km"]
            length = round(length_low + (length_high - length_low) * ((offset + 1) / (family["count"] + 1)), 1)
            district_sequence = [districts[(offset * 3 + step * 5) % len(districts)] for step in range(int(family["stops_per_line"]))]
            station_ids = []
            for sequence, district in enumerate(district_sequence, start=1):
                station_id = f"{line_id}_EXP_station_{sequence:03d}"
                station_ids.append(station_id)
                station_registry.append({
                    "id": station_id,
                    "name": f'ایستگاه {district["name"]}؛ {line_id}، {_fa_digits(sequence)}',
                    "name_en": f'{district["en"]} {line_id} Station {sequence:02d}',
                    "line_id": line_id,
                    "mode": family["mode"],
                    "sequence": sequence,
                    "district_id": district["id"],
                    "planning_anchor": "district_and_neighborhood_corridor",
                    "geometry_status": "planned_stop_pending_validated_alignment",
                })
            schedule = _schedule(
                line_id, length, family["average_speed_kmh"], len(station_ids),
                family["dwell_min"], family["terminal_recovery_min"],
                family["peak_headway_min"], family["offpeak_headway_min"],
                transport_cfg["fleet_policy"]["reserve_ratio"],
            )
            high_capacity.append({
                "id": line_id,
                "name": f'خط توسعهٔ {line_id} پردیس',
                "name_en": f'Paradise Expansion {line_id}',
                "mode": family["mode"],
                "route_length_km": length,
                "station_ids": station_ids,
                "station_count": len(station_ids),
                "district_path": list(dict.fromkeys(row["id"] for row in district_sequence)),
                "geometry_status": "planned_corridor_not_yet_routable",
                "vehicle_type": family["vehicle"],
                "vehicle_capacity_passengers": family["capacity"],
                "operating_hours": family["hours"],
                "schedule": schedule,
            })

    bus_cfg = transport_cfg["bus_routes"]
    bus_routes: list[dict[str, Any]] = []
    bus_stops: list[dict[str, Any]] = []
    for offset in range(int(bus_cfg["count"])):
        number = int(bus_cfg["first_number"]) + offset
        route_id = f'{bus_cfg["id_prefix"]}{number:03d}'
        length_low, length_high = bus_cfg["route_length_km"]
        length = round(length_low + (length_high - length_low) * ((offset % 17) / 16), 1)
        stop_ids = []
        for sequence in range(1, int(bus_cfg["stops_per_route"]) + 1):
            district = districts[(offset + sequence * 3) % len(districts)]
            stop_id = f"{route_id}_EXP_stop_{sequence:02d}"
            stop_ids.append(stop_id)
            bus_stops.append({
                "id": stop_id,
                "name": f'توقفگاه {district["name"]}؛ خط {route_id}، {_fa_digits(sequence)}',
                "name_en": f'{district["en"]} {route_id} Stop {sequence:02d}',
                "route_id": route_id,
                "sequence": sequence,
                "district_id": district["id"],
                "planning_anchor": "new_district_neighborhood",
                "geometry_status": "planned_stop_pending_street_snap",
            })
        schedule = _schedule(
            route_id, length, bus_cfg["average_speed_kmh"], len(stop_ids),
            bus_cfg["dwell_min"], bus_cfg["terminal_recovery_min"],
            bus_cfg["peak_headway_min"], bus_cfg["offpeak_headway_min"],
            transport_cfg["fleet_policy"]["reserve_ratio"],
        )
        bus_routes.append({
            "id": route_id,
            "name": f'اتوبوس توسعهٔ پردیس {number - 300:03d}',
            "name_en": f'Paradise Expansion City Bus {number - 300:03d}',
            "mode": "city_bus",
            "route_length_km": length,
            "stop_ids": stop_ids,
            "stop_count": len(stop_ids),
            "district_path": list(dict.fromkeys(
                districts[(offset + sequence * 3) % len(districts)]["id"]
                for sequence in range(1, int(bus_cfg["stops_per_route"]) + 1)
            )),
            "geometry_status": "planned_corridor_not_yet_routable",
            "vehicle_type": bus_cfg["vehicle"],
            "vehicle_capacity_passengers": bus_cfg["capacity"],
            "operating_hours": bus_cfg["hours"],
            "schedule": schedule,
        })

    hubs = []
    for index in range(int(transport_cfg["added_interchange_hubs"])):
        district = districts[index % len(districts)]
        hubs.append({
            "id": f"paradise_5300_interchange_{index + 1:02d}",
            "name": f'گرهٔ تبادل {district["name"]} {_fa_digits(index + 1)}',
            "name_en": f'{district["en"]} Interchange {index + 1:02d}',
            "district_id": district["id"],
            "modes": ["metro", "tram", "brt", "city_bus", "commuter_rail", "metrobus", "lrt", "monorail", "walk"],
            "step_free": True,
            "audible_wayfinding": True,
            "screen_reader_information": True,
            "geometry_status": "planning_anchor_pending_station_and_street_geometry",
        })

    community_cfg = config["community"]
    district_facilities = []
    for district in districts:
        for category in community_cfg["district_facility_categories"]:
            district_facilities.append({
                "id": f'community_{district["id"]}_{category}',
                "category": category,
                "district_id": district["id"],
                "district_name": district["name"],
                "name": f'{category.replace("_", " ").title()} {district["name"]}',
                "planning_status": "planned_civic_facility_pending_parcel",
                "location_quality": community_cfg["location_quality"],
                "accessibility": dict(community_cfg["accessibility"]),
            })
    neighborhood_facilities = []
    for neighborhood in neighborhoods:
        for category in community_cfg["neighborhood_facility_categories"]:
            neighborhood_facilities.append({
                "id": f'community_{neighborhood["id"]}_{category}',
                "category": category,
                "neighborhood_id": neighborhood["id"],
                "district_id": neighborhood["district_id"],
                "name": f'{category.replace("_", " ").title()} {neighborhood["name"]}',
                "planning_status": "planned_neighborhood_facility_pending_parcel",
                "location_quality": community_cfg["location_quality"],
                "accessibility": dict(community_cfg["accessibility"]),
            })

    return {
        "config": config,
        "districts": districts,
        "neighborhoods": neighborhoods,
        "transport": {
            "high_capacity_lines": high_capacity,
            "high_capacity_station_registry": station_registry,
            "city_bus_routes": bus_routes,
            "city_bus_stops": bus_stops,
            "interchange_hubs": hubs,
            "road_network_targets": transport_cfg["road_targets"],
            "summary": {
                "new_high_capacity_lines": len(high_capacity),
                "new_high_capacity_stations": len(station_registry),
                "new_city_bus_routes": len(bus_routes),
                "new_city_bus_stops": len(bus_stops),
                "new_interchange_hubs": len(hubs),
                "scheduled_line_count": len(high_capacity) + len(bus_routes),
                "peak_fleet_total": sum(row["schedule"]["peak_fleet_total"] for row in high_capacity + bus_routes),
            },
        },
        "community": {
            "district_facilities": district_facilities,
            "neighborhood_facilities": neighborhood_facilities,
            "summary": {
                "new_districts": len(districts),
                "new_neighborhoods": len(neighborhoods),
                "new_district_facilities": len(district_facilities),
                "new_neighborhood_facilities": len(neighborhood_facilities),
                "new_community_facilities_total": len(district_facilities) + len(neighborhood_facilities),
            },
        },
    }
