from pathlib import Path
from life_in_paradise.world.national_admin_map import load_national_admin_map_500, expand_metropolitan_localities

ROOT=Path(__file__).resolve().parents[1]
def get_map(): return load_national_admin_map_500(ROOT)

def test_exactly_500_states_and_provinces():
    data=get_map()
    assert len(data["states"])==500
    assert len(data["provinces"])==499  # The 500th is the unchanged existing Pardis Province.
    assert data["totals"]["provinces"]==500

def test_every_state_has_at_least_twenty_metropolises():
    data=get_map()
    assert min(s["metropolitan_city_count"] for s in data["states"])>=20
    assert all(len(s["metropolitan_city_ids"])>=20 for s in data["states"])

def test_ten_original_metropolises_are_ten_province_capitals():
    data=get_map()
    expected={"city_paradise":"پردیس","city_mehrgan":"مهرگان","city_azarkuh":"آذرکوه","city_nobahar":"نوبهار",
        "city_sepidrud":"سپیدرود","city_bandare_nilgun":"بندر نیلگون","city_kuhsar":"کوهسار",
        "city_dashtan":"دشتان","city_sarvestan":"سروستان","city_barandash":"باران‌دشت"}
    assert {x["capital_city_id"]:x["name"] for x in data["master"]["ten_legacy_metropolitan_province_capitals"]}==expected
    values=[x["population_target"] for x in data["master"]["ten_legacy_metropolitan_province_capitals"]]
    assert min(values)<17_000_000<max(values)

def test_state_province_distribution_and_scale_variety():
    data=get_map();modes=data["state_distribution"]
    assert modes=={"direct_state_administration":100,"one_province":290,"two_provinces":100}
    areas=[p["area_km2"] for p in data["provinces"]]
    assert min(areas)>0 and max(areas)/min(areas)>2

def test_state_province_and_metro_names_are_unique():
    data=get_map()
    sn=[x["name"] for x in data["states"]]
    pn=[data["pardis_province"]["name"],*[x["name"] for x in data["provinces"]]]
    cn=[x["name"] for x in data["metropolitan_cities"]]
    assert len(sn)==len(set(sn))==500
    assert len(pn)==len(set(pn))==500
    assert len(cn)==len(set(cn))

def test_locality_names_expand_uniquely_and_deterministically():
    data=get_map();city=next(x for x in data["metropolitan_cities"] if x.get("locality_profile"))
    first=expand_metropolitan_localities(city);second=expand_metropolitan_localities(city)
    assert first==second
    names=[x["name"] for group in first.values() for x in group]
    ids=[x["id"] for group in first.values() for x in group]
    assert len(names)==len(set(names)) and len(ids)==len(set(ids))
    assert len(first["small_cities"])==city["locality_profile"]["small_cities"]
    assert len(first["satellite_townships"])==city["locality_profile"]["satellite_townships"]
    assert len(first["villages"])==city["locality_profile"]["villages"]

def test_existing_pardis_province_is_reused_without_rewriting_its_catalogue():
    data=get_map();p=data["pardis_province"]
    assert p["administrative_capital_city_id"]=="city_paradise"
    assert p["counts"]["major_cities"]==50
    assert p["counts"]["satellite_cities"]==2000
    assert p["counts"]["townships"]==3500
    assert p["counts"]["villages"]==10500
    assert data["master"]["province_pardis_reuse"]["reuse_without_modification"] is True

def test_all_five_hundred_states_have_nonempty_geometry():
    data=get_map()
    for state in data["states"]:
        assert state["area_km2"]>0
        assert state["geometry"]["type"] in {"Polygon","MultiPolygon"}
        if state["geometry"]["type"]=="Polygon": assert len(state["geometry"]["polygon_km"])>=4
        else: assert len(state["geometry"]["polygons"])>=2
