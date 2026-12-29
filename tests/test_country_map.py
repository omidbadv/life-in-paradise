"""Unit tests for the ``country_map`` package (pytest-compatible)."""

from __future__ import annotations

import json

from country_map import (
    ClimateZone,
    CountryRouter,
    FacilityType,
    TransportMode,
    export_geojson_dict,
    export_summary_dict,
    generate_country_map,
    list_cities,
    list_provinces,
    list_routes,
    nearest_facility_from_node,
    search_by_name_or_address,
)


def test_deterministic_generation() -> None:
    map_a = generate_country_map(seed=123)
    map_b = generate_country_map(seed=123)
    assert map_a.to_dict() == map_b.to_dict()

    map_c = generate_country_map(seed=999)
    assert map_a.settlements["city_paradise"].coords != map_c.settlements["city_paradise"].coords


def test_all_climate_zones_and_metrobus_lines() -> None:
    country = generate_country_map(seed=42)
    zones = {p.climate_zone for p in country.provinces.values()}
    assert zones == {
        ClimateZone.URBAN_CORE,
        ClimateZone.COASTAL,
        ClimateZone.MOUNTAIN_NORTH,
        ClimateZone.DESERT_EAST,
        ClimateZone.DEFAULT,
    }
    expected_metb = {f"METB{i:02d}" for i in range(1, 13)}
    assert set(country.metrobus_lines.keys()) == expected_metb


def test_all_facility_types_present() -> None:
    country = generate_country_map(seed=42)
    present_types = {f.facility_type for f in country.facilities.values()}
    assert present_types == set(FacilityType)


def test_full_nationwide_graph_connectivity() -> None:
    country = generate_country_map(seed=42)
    router = CountryRouter(country)
    reachable = router.reachable_nodes_from("city_paradise")
    all_nodes = set(country.all_node_ids())
    assert reachable == all_nodes


def test_multimodal_and_single_mode_routing() -> None:
    country = generate_country_map(seed=42)
    router = CountryRouter(country)

    # Intercity car route
    car_plan = router.find_route("city_paradise", "city_azure_port", modes=[TransportMode.CAR])
    assert car_plan is not None
    assert car_plan.total_distance_km > 100
    assert TransportMode.CAR in car_plan.modes_used
    fa_cues = car_plan.accessible_instructions("fa")
    en_cues = car_plan.accessible_instructions("en")
    assert len(fa_cues) >= 2 and "مسیر محاسبه شد" in fa_cues[0]
    assert len(en_cues) >= 2 and "Route calculated" in en_cues[0]

    # Air route between airports
    air_plan = router.find_route(
        "fac_city_paradise_airport",
        "fac_city_sun_oasis_airport",
        modes=[TransportMode.AIR],
    )
    assert air_plan is not None
    assert TransportMode.AIR in air_plan.modes_used

    # Rail route between provinces
    rail_plan = router.find_route("city_paradise", "city_alborz_view", modes=[TransportMode.RAIL])
    assert rail_plan is not None
    assert TransportMode.RAIL in rail_plan.modes_used

    # Metrobus METB01 route
    metb_plan = router.find_route(
        "fac_city_paradise_hub",
        "fac_city_paradise_metb01",
        modes=[TransportMode.METROBUS],
    )
    assert metb_plan is not None
    assert any(s.line_code == "METB01" for s in metb_plan.steps)

    # Bicycle & Motorcycle routes
    moto_plan = router.find_route("city_paradise", "town_mehr", modes=[TransportMode.MOTORCYCLE])
    bike_plan = router.find_route("city_paradise", "town_mehr", modes=[TransportMode.BICYCLE])
    assert moto_plan is not None and bike_plan is not None
    assert moto_plan.estimated_minutes < bike_plan.estimated_minutes

    # Full multimodal route
    multi_plan = router.find_route("city_azure_port", "city_sun_oasis", modes=None, optimize="time")
    assert multi_plan is not None
    assert multi_plan.total_distance_km > 0


def test_spatial_queries_and_exports() -> None:
    country = generate_country_map(seed=42)
    provs = list_provinces(country, lang="fa")
    assert len(provs) == 5

    coastal_cities = list_cities(country, climate_zone=ClimateZone.COASTAL, lang="en")
    assert len(coastal_cities) == 3

    metb_routes = list_routes(country, mode=TransportMode.METROBUS, line_code="METB05")
    assert len(metb_routes) >= 1

    hospitals = nearest_facility_from_node(country, "city_paradise", FacilityType.HOSPITAL, limit=2)
    assert len(hospitals) == 2
    assert hospitals[0][0].province_id == "prov_capital"

    fa_hits = search_by_name_or_address(country, "بهشت", lang="fa")
    en_hits = search_by_name_or_address(country, "METB12")
    assert len(fa_hits) >= 1
    assert any(h["id"] == "METB12" for h in en_hits)

    summary = export_summary_dict(country)
    assert summary["counts"]["provinces"] == 5
    assert summary["counts"]["metrobus_lines"] == 12
    assert len(json.dumps(summary, ensure_ascii=False)) > 50

    geojson = export_geojson_dict(country)
    assert geojson["type"] == "FeatureCollection"
    geom_types = {f["geometry"]["type"] for f in geojson["features"]}
    assert geom_types == {"Point", "LineString"}
