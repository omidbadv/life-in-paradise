import math
from pathlib import Path

from life_in_paradise.world.paradise_5300_city_services import (
    load_paradise_5300_city_services_expansion,
)

ROOT = Path(__file__).resolve().parents[1]


def test_expansion_adds_16_districts_and_150_neighborhoods_without_replacing_old_counts():
    data = load_paradise_5300_city_services_expansion(ROOT)
    assert data["config"]["compatibility"]["base_district_count"] == 48
    assert data["config"]["compatibility"]["target_district_count"] == 64
    assert len(data["districts"]) == 16
    assert len(data["neighborhoods"]) == 150
    assert len({row["id"] for row in data["districts"] + data["neighborhoods"]}) == 166


def test_expansion_adds_the_declared_transit_capacity_with_unique_ids_and_schedules():
    transport = load_paradise_5300_city_services_expansion(ROOT)["transport"]
    lines = transport["high_capacity_lines"]
    assert len(lines) == 44
    assert sum(row["mode"] == "metro" for row in lines) == 4
    assert sum(row["mode"] == "tram" for row in lines) == 4
    assert sum(row["mode"] == "brt" for row in lines) == 8
    assert sum(row["mode"] == "commuter_rail" for row in lines) == 4
    assert len({row["id"] for row in lines}) == 44
    assert sum(row["mode"] == "metrobus" for row in lines) == 12
    assert sum(row["mode"] == "lrt" for row in lines) == 8
    assert sum(row["mode"] == "monorail" for row in lines) == 4
    assert {row["id"] for row in lines if row["mode"] == "metrobus"} == {f"METB{i:02d}" for i in range(1, 13)}
    assert {row["id"] for row in lines if row["mode"] == "lrt"} == {f"LRT{i:02d}" for i in range(1, 9)}
    assert {row["id"] for row in lines if row["mode"] == "monorail"} == {f"MR{i:02d}" for i in range(1, 5)}
    assert {row["id"] for row in lines if row["mode"] == "tram"} == {"T09", "T10", "T11", "T12"}
    assert {row["id"] for row in lines if row["mode"] == "commuter_rail"} == {"CR07", "CR08", "CR09", "CR10"}
    assert len(transport["high_capacity_station_registry"]) == sum(row["station_count"] for row in lines)
    assert all(row["schedule"]["peak_fleet_total"] >= row["schedule"]["peak_vehicles_in_service"] >= 1 for row in lines)


def test_expansion_adds_120_bus_routes_24_interchanges_and_road_targets():
    transport = load_paradise_5300_city_services_expansion(ROOT)["transport"]
    assert len(transport["city_bus_routes"]) == 120
    assert [row["id"] for row in transport["city_bus_routes"]] == [f"PB{i:03d}" for i in range(301, 421)]
    assert len(transport["city_bus_stops"]) == 120 * 18
    assert len(transport["interchange_hubs"]) == 24
    assert all({"metrobus", "lrt", "monorail"}.issubset(set(hub["modes"])) for hub in transport["interchange_hubs"])
    assert transport["road_network_targets"] == {
        "urban_rings": 3, "radial_arterial_corridors": 12, "cross_city_avenues": 16,
        "regional_highways": 10, "outer_orbital_corridors": 2,
    }
    assert all(row["schedule"]["cycle_time_min"] > 0 for row in transport["city_bus_routes"])


def test_expansion_adds_accessible_civic_and_neighborhood_facilities():
    community = load_paradise_5300_city_services_expansion(ROOT)["community"]
    assert len(community["district_facilities"]) == 16 * 10
    assert len(community["neighborhood_facilities"]) == 150 * 4
    assert len({row["id"] for row in community["district_facilities"] + community["neighborhood_facilities"]}) == 760
    assert all(row["accessibility"]["audio_wayfinding"] for row in community["district_facilities"] + community["neighborhood_facilities"])
    assert all(row["planning_status"].startswith("planned_") for row in community["district_facilities"] + community["neighborhood_facilities"])


def test_metrobus_lrt_and_monorail_have_complete_mode_specific_specs():
    data = load_paradise_5300_city_services_expansion(ROOT)
    config = data["config"]["transport"]
    lines = data["transport"]["high_capacity_lines"]
    stations = data["transport"]["high_capacity_station_registry"]
    expected = {
        "metrobus": {
            "count": 12, "prefix": "METB", "first": 1, "stops": 20,
            "length": (28, 46), "speed": 32, "peak": 3, "offpeak": 5,
            "capacity": 190, "vehicle": "24-metre bi-articulated dedicated-lane metrobus",
            "hours": "04:30-01:45",
        },
        "lrt": {
            "count": 8, "prefix": "LRT", "first": 1, "stops": 16,
            "length": (26, 38), "speed": 28, "peak": 5, "offpeak": 8,
            "capacity": 480, "vehicle": "5-module low-floor light-rail train",
            "hours": "05:00-01:00",
        },
        "monorail": {
            "count": 4, "prefix": "MR", "first": 1, "stops": 14,
            "length": (24, 36), "speed": 38, "peak": 4, "offpeak": 7,
            "capacity": 700, "vehicle": "6-car automated straddle-beam monorail train",
            "hours": "05:00-00:45",
        },
    }

    for mode, spec in expected.items():
        family = next(row for row in config["line_families"] if row["mode"] == mode)
        mode_lines = [row for row in lines if row["mode"] == mode]
        assert family["count"] == spec["count"]
        assert family["id_prefix"] == spec["prefix"]
        assert family["first_number"] == spec["first"]
        assert family["stops_per_line"] == spec["stops"]
        assert tuple(family["route_length_km"]) == spec["length"]
        assert family["average_speed_kmh"] == spec["speed"]
        assert family["peak_headway_min"] == spec["peak"]
        assert family["offpeak_headway_min"] == spec["offpeak"]
        assert family["capacity"] == spec["capacity"]
        assert family["vehicle"] == spec["vehicle"]
        assert family["hours"] == spec["hours"]
        assert len(mode_lines) == spec["count"]
        assert {row["id"] for row in mode_lines} == {
            f'{spec["prefix"]}{number:02d}'
            for number in range(spec["first"], spec["first"] + spec["count"])
        }

        for line in mode_lines:
            assert spec["length"][0] <= line["route_length_km"] <= spec["length"][1]
            assert line["station_count"] == spec["stops"]
            assert len(line["station_ids"]) == spec["stops"]
            assert len(set(line["station_ids"])) == spec["stops"]
            assert line["vehicle_capacity_passengers"] == spec["capacity"]
            assert line["vehicle_type"] == spec["vehicle"]
            assert line["operating_hours"] == spec["hours"]
            assert line["geometry_status"] == "planned_corridor_not_yet_routable"

            line_stations = [row for row in stations if row["line_id"] == line["id"]]
            assert len(line_stations) == spec["stops"]
            assert [row["sequence"] for row in line_stations] == list(range(1, spec["stops"] + 1))
            assert {row["mode"] for row in line_stations} == {mode}
            assert {row["id"] for row in line_stations} == set(line["station_ids"])
            assert all(row["geometry_status"] == "planned_stop_pending_validated_alignment" for row in line_stations)

            schedule = line["schedule"]
            one_way = (
                line["route_length_km"] / spec["speed"] * 60
                + (spec["stops"] - 1) * family["dwell_min"]
            )
            cycle = one_way * 2 + family["terminal_recovery_min"] * 2
            in_service = math.ceil(cycle / spec["peak"])
            reserve = max(1, math.ceil(in_service * config["fleet_policy"]["reserve_ratio"]))
            assert schedule["peak_headway_min"] == spec["peak"]
            assert schedule["offpeak_headway_min"] == spec["offpeak"]
            assert schedule["one_way_running_time_min"] == round(one_way, 1)
            assert schedule["cycle_time_min"] == round(cycle, 1)
            assert schedule["peak_vehicles_in_service"] == in_service
            assert schedule["reserve_vehicles"] == reserve
            assert schedule["peak_fleet_total"] == in_service + reserve


def test_new_mode_station_ids_are_globally_unique_and_interchange_accessible():
    transport = load_paradise_5300_city_services_expansion(ROOT)["transport"]
    lines = transport["high_capacity_lines"]
    stations = transport["high_capacity_station_registry"]
    new_modes = {"metrobus", "lrt", "monorail"}
    new_lines = [row for row in lines if row["mode"] in new_modes]
    new_stations = [row for row in stations if row["mode"] in new_modes]

    assert len(new_lines) == 24
    assert len(new_stations) == 12 * 20 + 8 * 16 + 4 * 14
    assert len({row["id"] for row in new_stations}) == len(new_stations)
    assert all(row["step_free"] and row["audible_wayfinding"] and row["screen_reader_information"]
               for row in transport["interchange_hubs"])
    assert all(new_modes.issubset(set(row["modes"])) for row in transport["interchange_hubs"])
