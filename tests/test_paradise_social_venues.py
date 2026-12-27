from collections import Counter
from pathlib import Path
import pytest
from life_in_paradise.world.social_venues import load_paradise_social_venues

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope="module")
def data():
    return load_paradise_social_venues(ROOT)

def test_world_venue_network_covers_all_settlement_tiers(data):
    assert data["settlement_class_counts"]=={
        "capital":1,"major_city":59,"satellite_city":2060,"township":3600,"village":11150}
    assert len(data["settlements"])==16870
    assert sum(data["settlement_class_counts"].values())==16870

def test_every_city_and_satellite_city_has_coffee_bars_casinos_mosques_and_churches(data):
    required={"traditional_coffeehouse","cafe_and_social_cafe","bar_and_pub","casino","mosque","church"}
    for settlement in data["settlements"]:
        if settlement["settlement_class"] in {"capital","major_city","satellite_city"}:
            present=set(data["per_settlement_category_counts"][settlement["id"]])
            assert required<=present,(settlement["id"],required-present)

def test_every_township_has_social_places_mosque_and_church_but_not_a_forced_casino(data):
    required={"traditional_coffeehouse","cafe_and_social_cafe","bar_and_pub","mosque","church"}
    for settlement in data["settlements"]:
        if settlement["settlement_class"]=="township":
            present=set(data["per_settlement_category_counts"][settlement["id"]])
            assert required<=present
            assert "casino" not in present

def test_every_village_has_a_tea_house_and_community_worship_hall(data):
    required={"village_tea_house","community_worship_hall"}
    for settlement in data["settlements"]:
        if settlement["settlement_class"]=="village":
            present=set(data["per_settlement_category_counts"][settlement["id"]])
            assert required<=present
            assert "casino" not in present

def test_capital_uses_detailed_social_and_religious_venue_counts(data):
    counts=data["per_settlement_category_counts"]["city_paradise"]
    assert counts["traditional_coffeehouse"]==360
    assert counts["bar_and_pub"]==240
    assert counts["casino"]==36
    assert counts["mosque"]==360
    assert counts["church"]==220
    assert counts["synagogue"]==60
    assert counts["temple_and_shrine"]==80
    assert counts["nightclub"]==80
    assert counts["interfaith_center"]==24
    assert counts["shisha_lounge"]==240
    assert counts["cabaret_live_music_venue"]==48
    assert counts["traditional_restaurant_with_live_music"]==72
    assert counts["live_music_stage"]==60

def test_major_cities_include_other_faith_centres_and_nightclubs(data):
    major=next(x for x in data["settlements"] if x["settlement_class"]=="major_city")
    counts=data["per_settlement_category_counts"][major["id"]]
    assert counts["synagogue"]>=1
    assert counts["temple_and_shrine"]>=1
    assert counts["nightclub"]>=1
    assert counts["interfaith_center"]>=1

def test_worldwide_social_venue_count_and_ids_are_consistent(data):
    venues=data["venues"]
    assert len(venues)==72363
    assert len({x["id"] for x in venues})==len(venues)
    counts=Counter(x["category"] for x in venues)
    assert counts["casino"]>=2000
    assert counts["mosque"]>1000
    assert counts["church"]>1000

def test_noncapital_locations_are_explicitly_planning_anchors(data):
    for venue in data["venues"]:
        if venue.get("source")=="capital_facility_layer":
            continue
        assert venue["location_quality"]=="settlement_centroid_planning_anchor"
        assert venue["planning_status"]=="planned_venue_cluster_no_building_footprint_yet"
        assert venue["accessibility"]["audio_wayfinding"] is True

def test_outer_satellite_and_rural_venues_do_not_borrow_capital_core_street_names(data):
    for venue in data["venues"]:
        if venue.get("settlement_class") in {"satellite_city","township","village"}:
            assert venue["address"]["planned_street_name"] is None

def test_capital_coffeehouses_bars_mosques_and_churches_cover_all_48_districts(data):
    required={"traditional_coffeehouse","bar_and_pub","mosque","church"}
    capital=[x for x in data["venues"] if x.get("settlement_id")=="city_paradise"]
    for category in required:
        districts={x["municipal_district_id"] for x in capital if x["category"]==category}
        assert len(districts)==48, (category,len(districts))


def test_capital_specialist_social_venues_cover_all_municipal_districts(data):
    capital=[x for x in data["venues"] if x.get("settlement_id")=="city_paradise"]
    for category in ("shisha_lounge","cabaret_live_music_venue","traditional_restaurant_with_live_music","live_music_stage"):
        assert any(x["category"]==category for x in capital)
    cabaret_districts={x["municipal_district_id"] for x in capital if x["category"]=="cabaret_live_music_venue"}
    assert len(cabaret_districts)==48
    assert len({x["id"] for x in capital})==len(capital)
