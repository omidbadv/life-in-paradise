from pathlib import Path
from life_in_paradise.world.national_admin_map import load_national_admin_map_500, expand_metropolitan_localities

ROOT=Path(__file__).resolve().parents[1]
def get_data(): return load_national_admin_map_500(ROOT)

def test_exactly_500_independent_provinces_and_states():
    data=get_data()
    assert len(data["provinces"])==500
    assert len(data["states"])==500
    assert data["totals"]["provinces"]==500
    assert data["totals"]["states"]==500

def test_provinces_and_states_are_separate_non_hierarchical_map_systems():
    data=get_data()
    assert all("state_id" not in p and "state_ids" not in p for p in data["provinces"])
    assert all("province_id" not in s and "province_ids" not in s for s in data["states"])
    p=data["master"]["independent_geographic_regions"]["province_territories"]["bounds"]
    s=data["master"]["independent_geographic_regions"]["state_territories"]["bounds"]
    assert p["max_x"]<s["min_x"]
    assert data["master"]["administrative_relationships"]["province_to_state"] is None
    assert data["master"]["administrative_relationships"]["state_to_province"] is None

def test_every_state_has_at_least_twenty_major_cities():
    data=get_data()
    assert min(s["major_city_count"] for s in data["states"])>=20
    assert max(s["major_city_count"] for s in data["states"])<=35

def test_ten_original_metropolises_are_capitals_of_ten_provinces():
    data=get_data()
    expected={"city_paradise":"پردیس","city_mehrgan":"مهرگان","city_azarkuh":"آذرکوه","city_nobahar":"نوبهار",
      "city_sepidrud":"سپیدرود","city_bandare_nilgun":"بندر نیلگون","city_kuhsar":"کوهسار",
      "city_dashtan":"دشتان","city_sarvestan":"سروستان","city_barandash":"باران‌دشت"}
    got={p["capital_city_id"]:p["capital_city_name"] for p in data["master"]["legacy_capital_provinces"]}
    assert got==expected
    pops=[p["population_target"] for p in data["master"]["legacy_capital_provinces"]]
    assert min(pops)<17_000_000<max(pops)

def test_names_are_unique_in_each_complete_catalogue():
    data=get_data()
    assert len({p["name"] for p in data["provinces"]})==500
    assert len({s["name"] for s in data["states"]})==500
    city_names=[c["name"] for c in data["metropolitan_cities"]]
    assert len(city_names)==len(set(city_names))

def test_existing_pardis_province_is_reused_without_modification():
    data=get_data();p=data["pardis_province"]
    assert p["administrative_capital_city_id"]=="city_paradise"
    assert p["counts"]["major_cities"]==50
    assert p["counts"]["satellite_cities"]==2000
    assert p["counts"]["townships"]==3500
    assert p["counts"]["villages"]==10500
    assert data["master"]["pardis_province_reuse"]["read_only_reference"] is True

def test_minor_settlements_are_unique_and_deterministic():
    data=get_data()
    city=next(c for c in data["metropolitan_cities"] if c.get("locality_profile"))
    one=expand_metropolitan_localities(city);two=expand_metropolitan_localities(city)
    assert one==two
    names=[x["name"] for group in one.values() for x in group]
    ids=[x["id"] for group in one.values() for x in group]
    assert len(names)==len(set(names))
    assert len(ids)==len(set(ids))
    assert len(one["villages"])==city["locality_profile"]["villages"]

def test_state_and_province_major_city_ids_are_disjoint():
    data=get_data()
    province_ids={city_id for p in data["provinces"] if p["id"]!="province_pardis" for city_id in p["major_city_ids"]}
    state_ids={city_id for s in data["states"] for city_id in s["major_city_ids"]}
    assert province_ids.isdisjoint(state_ids)
    assert len(province_ids)+len(state_ids)+51==data["totals"]["major_cities"]
