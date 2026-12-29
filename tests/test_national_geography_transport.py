from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import pytest

from life_in_paradise.world.national_geography_transport import (
    NationalGeographyTransportError,
    build_city_gateways,
    build_settlement_access_route,
    expand_territory_settlement_hierarchy,
    load_national_geography_and_transport,
)
from life_in_paradise.world.national_admin_map import expand_metropolitan_localities

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def national_network():
    return load_national_geography_and_transport(ROOT)


def _inside(x: float, y: float, polygon: list[list[float]]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def test_national_administrative_and_settlement_scale_is_preserved(national_network):
    summary = national_network["summary"]
    assert summary["province_count"] == 500
    assert summary["state_count"] == 500
    assert summary["territory_count"] == 1000
    assert summary["major_city_count"] == 17031
    assert summary["pardis_internal_major_city_count"] == 50
    assert summary["pardis_satellite_city_count"] == 2000
    assert summary["pardis_township_count"] == 3500
    assert summary["pardis_village_count"] == 10500
    assert summary["pardis_settlement_access_edge_count"] == 16000
    assert summary["city_gateway_count"] == 17031 * 4
    assert summary["city_gateway_access_edge_count"] == 17031 * 4
    assert summary["settlement_feeder_service_count"] >= 16000
    assert summary["small_city_count"] == national_network["administrative_map"]["totals"]["small_cities"]
    assert summary["on_demand_satellite_city_count"] == 67885
    assert summary["township_count"] == national_network["administrative_map"]["totals"]["townships"]
    assert summary["on_demand_township_count"] == 67884
    assert summary["village_count"] == national_network["administrative_map"]["totals"]["villages"]
    assert summary["on_demand_village_count"] == 186690


def test_all_territories_have_positioned_landscape_profiles(national_network):
    territories = national_network["territories"]
    assert len(territories) == 1000
    for territory in territories:
        assert territory["hub_city_id"] in territory["major_city_ids"]
        assert territory["area_km2"] > 0
        assert territory["terrain_profile"]["biome"]
        assert len(territory["local_geographic_features"]) >= 2
        polygon = territory["polygon_km"]
        for feature in territory["local_geographic_features"]:
            x, y = feature["geometry"]["coordinates_km"]
            assert _inside(x, y, polygon), (territory["id"], feature["id"], x, y)


def test_every_major_city_has_nonduplicate_position_and_road_access(national_network):
    cities = national_network["city_nodes"]
    assert len(cities) == 17031
    coordinates = {(round(city["x"], 3), round(city["y"], 3)) for city in cities}
    assert len(coordinates) == len(cities)
    road_nodes = {
        endpoint
        for road in national_network["roads"]
        for endpoint in (road["from"], road["to"])
    }
    assert {city["id"] for city in cities} <= road_nodes
    assert national_network["summary"]["road_graph_land_components"] == 2
    assert national_network["summary"]["all_major_cities_have_intercity_road_access"] is True


def test_rail_bus_air_and_urban_transit_cover_the_country(national_network):
    summary = national_network["summary"]
    assert summary["intercity_rail_segment_count"] >= 17000
    assert summary["domestic_air_service_count"] >= 900
    assert summary["intercity_bus_service_count"] == summary["roads_count"]
    assert summary["urban_transit_plan_count"] == 17031
    assert summary["all_major_cities_have_rail_access"] is True
    assert len(national_network["airports"]) == 1000
    assert any(segment["mode"] == "rail_ferry" for segment in national_network["intercity_rail_segments"])


def test_land_continents_are_not_falsely_joined_by_roads(national_network):
    cities = {city["id"]: city for city in national_network["city_nodes"]}
    assert {city["landmass_id"] for city in cities.values()} == {
        "western_province_landmass", "eastern_state_landmass"
    }
    for road in national_network["roads"]:
        assert cities[road["from"]]["landmass_id"] == cities[road["to"]]["landmass_id"]
    ferry = next(
        route for route in national_network["national_ferry_routes"]
        if route["id"] == "ferry_miyaneh_national"
    )
    assert ferry["sea_id"] == "sea_miyaneh"
    assert ferry["stop_ids"][0] in cities
    assert ferry["stop_ids"][-1] in cities
    assert cities[ferry["stop_ids"][0]]["landmass_id"] != cities[ferry["stop_ids"][-1]]["landmass_id"]


def test_existing_islands_are_preserved_and_new_islands_are_added(national_network):
    summary = national_network["summary"]
    assert summary["existing_island_count"] == 30
    assert summary["new_island_count"] == 18
    assert summary["total_island_count"] == 48
    assert len(national_network["islands"]) == 48
    assert len({island["id"] for island in national_network["islands"]}) == 48
    assert {water["id"] for water in national_network["master"]["water_bodies"]} >= {
        "sea_lajvard", "sea_miyaneh", "sea_shomalgah", "sea_janub"
    }
    assert summary["named_mountain_range_count"] == 12
    assert summary["named_forest_count"] == 10
    assert summary["named_river_count"] == 16
    assert summary["named_lake_count"] == 14
    assert summary["wetland_count"] == 6


def test_pardis_province_is_outside_the_main_city_and_its_sources_are_kept(national_network):
    check = national_network["pardis_capital_separation"]
    assert check["administrative_capital_city_id"] == "city_paradise"
    assert check["capital_is_physically_inside_province"] is False
    assert check["physical_major_city_count"] == 50
    assert check["administrative_major_city_count_including_external_capital_reference"] == 51
    assert len(national_network["pardis_zone_features"]) == 5
    assert len(national_network["pardis_settlement_access_edges"]) == 16000
    edge_types = defaultdict(int)
    for edge in national_network["pardis_settlement_access_edges"]:
        edge_types[edge["edge_type"]] += 1
        assert edge["settlement_entry"]["direction"] in {"north", "east", "south", "west"}
    assert edge_types["settlement_access_road"] == 16000
    for edge in national_network["pardis_settlement_access_edges"]:
        assert edge["feeder_service"]["from"] == edge["from"]
        assert edge["feeder_service"]["to"] == edge["to"]
        assert edge["feeder_service"]["mode"] in {
            "regional_bus", "minibus", "demand_responsive_minibus"
        }


def test_city_gateways_and_generated_settlement_access_are_deterministic(national_network):
    city = national_network["city_nodes"][0]
    gateways_a = build_city_gateways(city)
    gateways_b = build_city_gateways(city)
    assert gateways_a == gateways_b
    assert len(gateways_a) == 4
    assert {gate["direction"] for gate in gateways_a} == {"north", "east", "south", "west"}

    settlement = {
        "id": "test_village_01",
        "name": "روستای آزمون",
        "centroid_km": {"x": city["x"] + 3, "y": city["y"] + 4},
    }
    edge_a = build_settlement_access_route(settlement, city)
    edge_b = build_settlement_access_route(settlement, city)
    assert edge_a == edge_b
    assert math.isclose(edge_a["distance_km"], 5.0, abs_tol=0.001)
    assert edge_a["settlement_entry"]["id"] == "gate_test_village_01"

    generated = expand_metropolitan_localities({
        "id": "test_metropolis",
        "name": "آزمون‌شهر",
        "x": 100.0,
        "y": 200.0,
        "locality_radius_km": 3.0,
        "locality_profile": {"small_cities": 2, "satellite_townships": 3, "villages": 4},
    })
    assert len(generated["small_cities"]) == 2
    assert len(generated["satellite_townships"]) == 3
    assert len(generated["villages"]) == 4
    assert generated == expand_metropolitan_localities({
        "id": "test_metropolis",
        "name": "آزمون‌شهر",
        "x": 100.0,
        "y": 200.0,
        "locality_radius_km": 3.0,
        "locality_profile": {"small_cities": 2, "satellite_townships": 3, "villages": 4},
    })


def test_every_city_gateway_is_connected_by_its_own_access_edge(national_network):
    gateways = national_network["city_gateways"]
    access_edges = national_network["city_gateway_access_edges"]
    assert len(gateways) == 17031 * 4
    assert len(access_edges) == len(gateways)
    by_id = {edge["to"]: edge for edge in access_edges}
    cities = {city["id"]: city for city in national_network["city_nodes"]}
    for gate in gateways:
        edge = by_id[gate["id"]]
        assert edge["from"] == gate["city_id"]
        assert edge["edge_type"] == "city_gateway_access"
        assert edge["distance_km"] > 0
        assert cities[gate["city_id"]]["name"] == edge["from_name"]
        assert len(edge["geometry"]["coordinates_km"]) == 2


def test_roadside_service_spacing_is_never_more_than_70_km(national_network):
    by_road = defaultdict(list)
    for facility in national_network["roadside_facilities"]:
        by_road[facility["road_id"]].append(facility["chainage_km"])
    roads = {road["id"]: road for road in national_network["roads"]}
    assert national_network["summary"]["maximum_roadside_service_spacing_km"] == 70
    assert len(national_network["fuel_stations"]) == len(national_network["roadside_facilities"])
    eligible_classes = {"national_motorway", "national_highway", "regional_highway", "strategic_remote_corridor"}
    for road in roads.values():
        if road["road_class"] in eligible_classes and road["distance_km"] > 70:
            assert road["id"] in by_road
    for road_id, chainages in by_road.items():
        distance = roads[road_id]["distance_km"]
        positions = [0.0, *sorted(chainages), distance]
        gaps = [positions[index + 1] - positions[index] for index in range(len(positions) - 1)]
        assert max(gaps) <= 70.001, (road_id, distance, max(gaps))
    if national_network["fuel_stations"]:
        station = national_network["fuel_stations"][0]
        assert {"petrol", "diesel", "cng_or_lpg"} <= set(station["fuel_types"])
        assert station["ev_fast_charging"] is True



def test_non_pardis_settlements_are_generated_as_a_nested_sized_hierarchy(national_network):
    selected = None
    for territory in national_network["territories"]:
        for city in territory["cities"]:
            if city.get("locality_profile"):
                selected = (territory, city)
                break
        if selected:
            break
    assert selected is not None
    territory, city = selected
    hierarchy = expand_territory_settlement_hierarchy(city, territory["polygon_km"])
    assert hierarchy["counts"]["satellite_cities"] == city["locality_profile"]["small_cities"]
    assert hierarchy["counts"]["townships"] == city["locality_profile"]["satellite_townships"]
    assert hierarchy["counts"]["villages"] == city["locality_profile"]["villages"]
    assert hierarchy["counts"]["access_edges"] == (
        hierarchy["counts"]["satellite_cities"]
        + hierarchy["counts"]["townships"]
        + hierarchy["counts"]["villages"]
    )
    satellite_ids = {row["id"] for row in hierarchy["satellite_cities"]}
    township_by_id = {row["id"]: row for row in hierarchy["townships"]}
    all_ids = [
        row["id"]
        for group in ("satellite_cities", "townships", "villages")
        for row in hierarchy[group]
    ]
    assert len(all_ids) == len(set(all_ids))
    for settlement in hierarchy["satellite_cities"]:
        assert settlement["parent_major_city_id"] == city["id"]
        assert 5000 <= settlement["population_target"] <= 90000
        assert 8 <= settlement["area_km2"] <= 55.99
    for settlement in hierarchy["townships"]:
        assert settlement["parent_satellite_city_id"] in satellite_ids
        assert settlement["parent_major_city_id"] == city["id"]
        assert 800 <= settlement["population_target"] <= 12000
        assert 0.8 <= settlement["area_km2"] <= 5.2
    for settlement in hierarchy["villages"]:
        parent = township_by_id[settlement["parent_township_id"]]
        assert parent["parent_satellite_city_id"] == settlement["parent_satellite_city_id"]
        assert settlement["parent_satellite_city_id"] in satellite_ids
        assert 100 <= settlement["population_target"] <= 2500
        assert 0.1 <= settlement["area_km2"] <= 1.29
    for edge in hierarchy["access_edges"]:
        assert edge["settlement_entry"]["id"].startswith("gate_")
        assert edge["edge_type"] == "settlement_access_road"
    for group in ("satellite_cities", "townships", "villages"):
        for settlement in hierarchy[group]:
            x, y = settlement["centroid_km"]["x"], settlement["centroid_km"]["y"]
            assert _inside(x, y, territory["polygon_km"])
