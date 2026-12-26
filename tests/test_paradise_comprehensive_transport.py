import json
from pathlib import Path

import pytest

from life_in_paradise.world import load_paradise_comprehensive_transport

ROOT = Path(__file__).resolve().parents[1]
URBAN_ROADS = ROOT / "data/world/cities/paradise_metropolitan_street_graph.json"
PERIPHERY_ROADS = ROOT / "data/world/cities/paradise_periphery_network.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def transport():
    return load_paradise_comprehensive_transport(ROOT)


def test_transport_plan_preserves_city_scale_and_administrative_structure(transport):
    assert transport["metropolitan_area"]["city_built_up_km2"] == 1800
    assert transport["metropolitan_area"]["periphery_planning_area_km2"] == 3500
    assert transport["metropolitan_area"]["total_metropolitan_area_km2"] == 5300
    assert transport["preservation"]["municipal_districts"] == 48
    assert transport["preservation"]["central_neighborhoods"] == 50
    assert transport["preservation"]["capital_destinations"] == 17939
    assert transport["preservation"]["capital_facility_categories"] == 158
    assert transport["preservation"]["periphery_settlements"] == 760
    assert transport["metropolitan_area"]["area_expansion_required"] is False if "area_expansion_required" in transport["metropolitan_area"] else True


def test_all_existing_urban_high_capacity_stations_are_retained_and_named(transport):
    stations = transport["urban_high_capacity"]["station_registry"]
    assert len(stations) == 722
    assert len({station["id"] for station in stations}) == 722
    assert all(station["name"] and station["name_en"] for station in stations)
    assert all(station["public_station_code"] for station in stations)
    assert all(station["access_design"]["step_free_platform_access"] for station in stations)
    assert all(station["access_design"]["audible_stop_and_destination_announcements"] for station in stations)


def test_city_bus_routes_use_and_cover_the_existing_2600_named_stops(transport):
    buses = transport["city_bus"]
    assert buses["route_count"] == 300
    assert buses["stop_count"] == 2600
    assert buses["served_stop_count"] == 2600
    assert buses["districts_covered"] == 48
    route_ids = [route["id"] for route in buses["routes"]]
    assert route_ids == [f"PB{i:03d}" for i in range(1, 301)]
    stop_ids = {stop["id"] for stop in buses["stops"]}
    served = {stop_id for route in buses["routes"] for stop_id in route["stop_ids"] if stop_id in stop_ids}
    assert served == stop_ids
    assert all(route["route_length_km"] >= 0 for route in buses["routes"])
    assert all(route["node_path"] and route["arterial_road_segment_ids"] for route in buses["routes"])


def test_periphery_rail_serves_all_satellite_cities_and_all_eight_sectors(transport):
    rail = transport["regional_rail"]
    assert rail["radial_line_count"] == 8
    assert rail["orbital_line_count"] == 2
    assert len(rail["radial_routes"]) == 8
    assert sum(len(route["settlement_stop_ids"]) - 1 for route in rail["radial_routes"]) == 60
    assert all(route["station_count"] >= 8 for route in rail["radial_routes"])
    assert len(rail["orbital_routes"][0]["station_ids"]) == 8
    assert len(rail["orbital_routes"][1]["station_ids"]) == 8
    assert len({station["id"] for station in rail["station_registry"]}) == 76
    assert all(station["name"] and station["name_en"] for station in rail["station_registry"])


def test_urban_expressways_and_regional_roads_reuse_existing_road_segments(transport):
    urban = read(URBAN_ROADS)
    periphery = read(PERIPHERY_ROADS)
    urban_ids = {edge["id"] for edge in urban["road_segments"]}
    regional_ids = {edge["id"] for edge in periphery["road_edges"]}
    roads = transport["road_system"]
    assert len(roads["urban_expressway_rings"]) == 3
    assert len(roads["urban_radial_expressways"]) == 8
    assert len(roads["regional_highways"]) == 8
    for ring in roads["urban_expressway_rings"]:
        assert ring["route_length_km"] > 0
        assert set(ring["road_segment_ids"]) <= urban_ids
    for radial in roads["urban_radial_expressways"]:
        assert radial["route_length_km"] > 0
        assert set(radial["city_road_segment_ids"]) <= urban_ids
        assert radial["gateway_road_edge_id"] in regional_ids
    for corridor in roads["regional_highways"]:
        assert corridor["road_edge_count"] > 0
        assert set(corridor["road_edge_ids"]) <= regional_ids
    assert len(roads["outer_orbital_road"]["road_edge_ids"]) == 8


def test_settlement_areas_are_varied_and_preserve_existing_land_budgets(transport):
    rows = transport["settlement_areas"]
    assert len(rows) == 760
    assert len({row["id"] for row in rows}) == 760
    summary = transport["settlement_area_summary"]
    assert summary["satellite_cities_km2"] == 900
    assert summary["townships_km2"] == 300
    assert summary["villages_km2"] == 180
    assert summary["combined_km2"] == 1380
    for kind, low, high in (
        ("satellite_city", 12.0, 18.0),
        ("township", 2.0, 4.0),
        ("village", 0.2, 0.4),
    ):
        values = [row["built_up_area_km2"] for row in rows if row["settlement_class"] == kind]
        assert values and min(values) >= low and max(values) <= high
        assert len(set(values)) > 1


def test_every_suburban_city_township_and_village_has_a_named_access_gate(transport):
    gates = transport["settlement_access_gates"]
    assert len(gates) == 765
    assert len({gate["id"] for gate in gates}) == 765
    classes = {}
    for gate in gates:
        classes[gate["settlement_class"]] = classes.get(gate["settlement_class"], 0) + 1
        assert gate["name"] and gate["name_en"]
        assert isinstance(gate["x"], (int, float))
        assert isinstance(gate["y"], (int, float))
    assert classes == {
        "satellite_city": 60,
        "township": 100,
        "village": 600,
        "legacy_village": 5,
    }


def test_electric_bus_minibus_and_tourist_bus_services_are_complete(transport):
    assert transport["electric_bus"]["route_count"] == 36
    assert transport["urban_minibus"]["route_count"] == 48
    assert transport["tourist_bus"]["route_count"] == 12
    assert len(transport["regional_bus"]["express_routes"]) == 8
    assert len(transport["regional_bus"]["township_feeders"]) == 100
    assert len(transport["regional_bus"]["village_minibuses"]) == 100
    assert all(route["stop_ids"] for route in transport["electric_bus"]["routes"])
    assert all(route["stop_ids"] for route in transport["urban_minibus"]["routes"])
    assert all(route["poi_facility_ids"] for route in transport["tourist_bus"]["routes"])


def test_fuel_ev_charging_and_electric_bus_depot_inventory(transport):
    sites = transport["fuel_and_charging"]
    assert len(sites["city_fuel_stations"]) == 180
    assert len(sites["regional_fuel_stations"]) == 80
    assert len(sites["city_ev_charging_hubs"]) == 240
    assert len(sites["regional_ev_charging_hubs"]) == 40
    assert len(sites["city_bus_depots"]) == 48
    assert len(sites["regional_bus_depots"]) == 8
    ids = [
        row["id"]
        for key in (
            "city_fuel_stations", "regional_fuel_stations",
            "city_ev_charging_hubs", "regional_ev_charging_hubs",
            "city_bus_depots", "regional_bus_depots",
        )
        for row in sites[key]
    ]
    assert len(ids) == len(set(ids))
    assert all(row.get("location") for key in ("city_fuel_stations", "city_ev_charging_hubs") for row in sites[key])
