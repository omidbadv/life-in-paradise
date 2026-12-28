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
    assert {row["id"] for row in lines if row["mode"] == "metrobus"} == {f"MB{i:02d}" for i in range(1, 13)}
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
