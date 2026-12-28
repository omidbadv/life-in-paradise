import json
from collections import Counter
from pathlib import Path

from life_in_paradise.world import load_paradise_periphery_facilities

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_all_765_periphery_settlements_receive_complete_blueprints():
    data = load_paradise_periphery_facilities(ROOT)
    assert data["settlement_counts"] == {
        "satellite_cities": 60,
        "townships": 100,
        "new_villages": 600,
        "legacy_paradise_villages": 5,
        "total": 765,
    }
    assert len(data["settlement_blueprints"]) == 765
    assert len({row["settlement_id"] for row in data["settlement_blueprints"]}) == 765
    assert all(row["facility_count"] > 0 for row in data["settlement_blueprints"])


def test_facility_inventory_count_and_ids_are_stable():
    data = load_paradise_periphery_facilities(ROOT)
    assert data["facility_count"] == 20867
    ids = [row["id"] for row in data["facilities"]]
    assert len(ids) == len(set(ids))
    assert sum(data["facility_counts_by_tier"].values()) == 20867


def test_every_satellite_city_has_a_complete_civic_and_service_core():
    data = load_paradise_periphery_facilities(ROOT)
    required = {
        "city_hall", "municipal_service_center", "police_station", "fire_station",
        "ambulance_station", "general_hospital", "community_health_center",
        "primary_school", "secondary_school", "central_market", "bus_terminal",
        "commuter_rail_station", "fuel_station", "ev_charging_hub", "public_park",
    }
    for city in data["settlement_blueprints"]:
        if city["tier"] == "satellite_city":
            present = set(data["per_settlement_category_counts"][city["settlement_id"]])
            assert required <= present, (city["settlement_id"], required - present)


def test_every_township_has_local_services_and_connections_for_six_villages():
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    data = load_paradise_periphery_facilities(ROOT)
    township_blueprints = {
        row["settlement_id"]: row for row in data["settlement_blueprints"]
        if row["tier"] == "township"
    }
    assert len(township_blueprints) == 100
    for township in source["townships"]:
        blueprint = township_blueprints[township["id"]]
        present = set(data["per_settlement_category_counts"][township["id"]])
        assert {
            "township_admin", "primary_school", "health_clinic", "neighborhood_market",
            "community_center", "local_park", "fire_response_point",
            "bus_terminal", "rural_minibus_terminal",
        } <= present
        assert len(township["village_ids"]) == 6
        assert blueprint["parent_satellite_city_id"] == township["parent_satellite_city_id"]


def test_all_new_villages_keep_declared_local_services():
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    data = load_paradise_periphery_facilities(ROOT)
    for village in source["villages"]:
        present = set(data["per_settlement_category_counts"][village["id"]])
        for service in village.get("local_services", []):
            if service in {
                "primary_school", "health_post", "general_store", "community_hall",
                "rural_bus_stop", "agricultural_cooperative",
                "demand_responsive_pickup_point",
            }:
                mapping = read(ROOT / "data/world/cities/paradise_periphery_facilities.json")[
                    "village_local_service_mapping"
                ]
                assert mapping[service] in present


def test_five_legacy_villages_are_included_without_changing_the_atlas():
    atlas = read(ROOT / "data/world/atlas.json")
    data = load_paradise_periphery_facilities(ROOT)
    legacy = {
        row["settlement_id"] for row in data["settlement_blueprints"] if row["legacy"]
    }
    assert legacy == {f"village_0{i}" for i in range(1, 6)}
    assert len(atlas["villages"]) == 50


def test_city_role_specializations_are_generated():
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    data = load_paradise_periphery_facilities(ROOT)
    counts = data["per_settlement_category_counts"]
    for city in source["satellite_cities"]:
        role = city["planning_role"]
        if role == "mountain_tourism":
            assert counts[city["id"]]["mountain_rescue_base"] >= 1
        if role == "technology_services":
            assert counts[city["id"]]["innovation_campus"] >= 1
        if role == "university_city":
            assert counts[city["id"]]["university_campus"] >= 1
        if role == "logistics":
            assert counts[city["id"]]["freight_terminal"] >= 1
        if role == "heritage_city":
            assert counts[city["id"]]["heritage_museum"] >= 1


def test_every_facility_has_stable_parentage_named_address_and_accessibility():
    data = load_paradise_periphery_facilities(ROOT)
    for facility in data["facilities"]:
        assert facility["settlement_id"]
        assert facility["address"]["local_district_id"]
        assert facility["address"]["planned_street_id"]
        assert facility["address"]["block_reference"]
        assert facility["location_quality"] == (
            "deterministic_settlement_cluster_offset_not_surveyed_parcel"
        )
        assert facility["accessibility"]
        assert facility["planning_status"] == "planned_facility_site_no_building_footprint_yet"


def test_transport_access_uses_existing_regional_routes():
    data = load_paradise_periphery_facilities(ROOT)
    for row in data["settlement_blueprints"]:
        if row["tier"] == "satellite_city":
            assert any(route["mode"] == "commuter_rail" for route in row["transit_access"])
        elif row["tier"] == "township":
            assert any(route["mode"] == "regional_bus" for route in row["transit_access"])
        elif row["tier"] == "village" and not row["legacy"]:
            assert any(route["mode"] == "rural_minibus" for route in row["transit_access"])


def test_social_venues_are_referenced_not_duplicated():
    data = load_paradise_periphery_facilities(ROOT)
    categories = {row["category"] for row in data["facilities"]}
    assert "casino" not in categories
    assert "mosque" not in categories
    assert "church" not in categories
    assert data["social_venue_policy_ref"] == "data/world/settlement_social_venues.json"
    assert all(row["social_venues_generated_separately"] for row in data["settlement_blueprints"])


def test_satellite_cities_and_townships_have_named_neighbourhood_hierarchies():
    data = load_paradise_periphery_facilities(ROOT)
    cities = [row for row in data["settlement_blueprints"] if row["tier"] == "satellite_city"]
    townships = [row for row in data["settlement_blueprints"] if row["tier"] == "township"]
    assert len(cities) == 60 and len(townships) == 100
    for city in cities:
        structure = city["local_structure"]
        assert len(structure["districts"]) == 8
        assert len(structure["neighborhoods"]) == 24
        assert len({row["id"] for row in structure["neighborhoods"]}) == 24
        assert all(row["district_id"] in {d["id"] for d in structure["districts"]} for row in structure["neighborhoods"])
    for township in townships:
        structure = township["local_structure"]
        assert len(structure["districts"]) == 4
        assert len(structure["neighborhoods"]) == 8
        assert len({row["id"] for row in structure["neighborhoods"]}) == 8
        assert all(row["district_id"] in {d["id"] for d in structure["districts"]} for row in structure["neighborhoods"])
    assert all(
        facility["address"]["local_neighborhood_id"]
        for facility in data["facilities"]
        if facility["settlement_tier"] in {"satellite_city", "township"}
    )
