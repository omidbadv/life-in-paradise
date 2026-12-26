from pathlib import Path
from collections import Counter
from life_in_paradise.world.capital_facilities import load_paradise_capital_facilities
ROOT=Path(__file__).resolve().parents[1]
def data(): return load_paradise_capital_facilities(ROOT)
def test_capital_layer_preserves_original_places_and_adds_complete_facility_inventory():
    d=data()
    assert len(d["legacy_core_places"])==1000
    assert len(d["facilities"])==16939
    assert d["master"]["totals"]["total_named_capital_destinations"]==16643
def test_all_48_municipal_districts_are_covered_on_both_banks():
    d=data()
    assert len(d["district_counts"])==48
    assert all(value>=100 for value in d["district_counts"].values())
    assert sum(d["district_counts"].values())==16939
    assert {f["urban_side"] for f in d["facilities"]}=={"western_bank","eastern_bank"}
def test_facility_category_counts_match_master_catalogue():
    d=data()
    expected={c["category_id"]:c["target_count"] for c in d["master"]["facility_catalog"]}
    assert dict(Counter(f["category"] for f in d["facilities"]))==expected
    assert len(expected)>=90
def test_facility_names_ids_and_postal_codes_are_unique():
    facilities=data()["facilities"]
    assert len({f["id"] for f in facilities})==len(facilities)
    assert len({f["name"] for f in facilities})==len(facilities)
    assert len({f["address"]["postal_code"] for f in facilities})==len(facilities)
def test_facilities_have_spatial_and_transit_references():
    for f in data()["facilities"]:
        assert f["block_id"] and f["address"]["street_id"]
        assert f["access"]["nearest_transit_station_id"]
        assert f["access"]["district_bus_interchange_id"]
        assert f["access"]["nearest_transit_distance_km"]>=0
def test_central_facilities_reuse_the_existing_core_block_frame():
    facilities=data()["facilities"]
    central=[f for f in facilities if f["location_source"]=="central_core_block_frame_transform"]
    assert {f["municipal_district_id"] for f in central}=={
        "paradise_municipal_district_15","paradise_municipal_district_16"}
    assert len(central)>100
def test_public_facilities_are_audio_tactile_and_step_free_by_design():
    for f in data()["facilities"]:
        if f["public_access"]:
            for key in ("step_free_entrance","tactile_wayfinding","audio_wayfinding","screen_reader_information"):
                assert f["accessibility"][key] is True
def test_city_bus_taxi_inventory_and_bus_route_catalogue():
    d=data()
    assert len(d["bus_routes"])==300
    assert d["transit_reference"]["high_capacity_stations"]==722
    assert d["transit_reference"]["vapur_routes"]==14
    assert d["transit_reference"]["district_interchanges"]==48
    assert d["transit_reference"]["bus_stops"]==2600
    assert d["transit_reference"]["taxi_stands"]==450


def test_every_facility_category_has_complete_generation_metadata():
    master=data()["master"]
    specs=master["facility_catalog"]
    required={"category_id","group","target_count","name_prefix_fa","name_prefix_en",
              "capacity_unit","capacity_range","operating_profile","public_access","service_radius_km"}
    assert len(specs)==158
    assert all(required<=set(spec) for spec in specs)
    assert all(isinstance(spec["target_count"],int) and spec["target_count"]>0 for spec in specs)
    assert all(len(spec["capacity_range"])==2 and 0<spec["capacity_range"][0]<=spec["capacity_range"][1] for spec in specs)
    assert sum(spec["target_count"] for spec in specs)==16939
    assert all(not spec.get("one_per_district") or spec["target_count"]==48 for spec in specs)


def test_new_specialist_venues_are_catalogued_and_generated():
    d=data()
    expected={
        "shisha_lounge":240,
        "cabaret_live_music_venue":48,
        "traditional_restaurant_with_live_music":72,
        "live_music_stage":60,
        "domestic_chain_restaurant":120,
        "international_chain_restaurant":120,
        "luxury_restaurant":120,
        "fresh_produce_specialty_market":48,
        "language_academy":240,
        "arts_music_academy":180,
        "culinary_hospitality_academy":48,
    }
    for category,count in expected.items():
        assert d["category_counts"][category]==count
    cabaret_districts={x["municipal_district_id"] for x in d["facilities"] if x["category"]=="cabaret_live_music_venue"}
    produce_market_districts={x["municipal_district_id"] for x in d["facilities"] if x["category"]=="fresh_produce_specialty_market"}
    assert len(cabaret_districts)==48
    assert len(produce_market_districts)==48
