import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "data" / "world" / "cities" / "paradise_5300_expansion_plan.json"


def test_expansion_plan_redefines_5300_as_main_city_and_balances_region():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    area = plan["area_model"]
    assert area["main_city_area_km2"] == 5300
    assert area["outer_periphery_area_km2"] == 4200
    assert area["total_metropolitan_region_area_km2"] == 9500
    assert area["main_city_area_km2"] + area["outer_periphery_area_km2"] == area["total_metropolitan_region_area_km2"]


def test_expansion_plan_preserves_old_districts_and_adds_new_ones():
    city = json.loads(PLAN.read_text(encoding="utf-8"))["city_expansion"]
    assert city["previous_municipal_district_count"] == 48
    assert city["new_municipal_district_count"] == 16
    assert city["target_municipal_district_count"] == 64
    assert city["district_distribution"] == {"western_bank": 32, "eastern_bank": 32}
    assert city["preserve_existing_50_neighborhoods"] is True
    assert city["target_total_neighborhood_count"] == 200


def test_expansion_plan_satellite_footprints_are_larger_and_balanced():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    periphery = plan["periphery_expansion"]
    counts = periphery["settlement_counts"]
    footprints = periphery["footprints_km2"]
    assert counts == {"satellite_cities": 60, "townships": 100, "new_villages": 600, "legacy_villages": 5}
    assert footprints["satellite_city_each"] > periphery["previous_footprints_km2"]["satellite_city_each"]
    assert footprints["township_each"] > periphery["previous_footprints_km2"]["township_each"]
    assert footprints["new_village_each"] > periphery["previous_footprints_km2"]["new_village_each"]
    budget = periphery["outer_periphery_land_budget_km2"]
    assert sum(value for key, value in budget.items() if key != "total") == budget["total"] == 4200
    assert footprints["satellite_cities_total"] == 60 * footprints["satellite_city_each"]
    assert footprints["townships_total"] == 100 * footprints["township_each"]
    assert footprints["new_villages_total"] == 600 * footprints["new_village_each"]


def test_expansion_plan_requires_full_transport_and_address_migration():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    migration = plan["migration_contract"]
    required = set(migration["required_layers"])
    assert {"capital_street_graph_and_local_street_shards", "capital_facilities_and_address_index",
            "regional_roads_and_corridor_geometry", "transit_routes_stations_timetables_and_fleet",
            "integrated_metropolitan_and_multimodal_routing"} <= required
    assert migration["do_not_overwrite_legacy_data_in_place_before_validation"] is True
