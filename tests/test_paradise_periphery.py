import json
from pathlib import Path
import pytest
from life_in_paradise.world import MetropolitanPeripheryDataError, load_paradise_metropolitan_periphery, load_paradise_metropolitan_periphery_network
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/world/cities/paradise_metropolitan_periphery.json"
ATLAS=ROOT/"data/world/atlas.json"
MASTER=ROOT/"data/world/cities/paradise_metropolis_masterplan.json"
def read(path): return json.loads(path.read_text(encoding="utf-8"))
def test_counts_and_hierarchy():
 d=load_paradise_metropolitan_periphery(ROOT)
 assert len(d["satellite_cities"])==60 and len(d["townships"])==100 and len(d["villages"])==600
 assert d["settlement_counts"]["total_villages_associated_with_paradise"]==605
 assert len({x["id"] for k in ("satellite_cities","townships","villages") for x in d[k]})==760
 assert all(len(x["village_ids"])==6 for x in d["townships"])
 assert all(x["township_ids"] for x in d["satellite_cities"])
def test_anchor_bounds():
 d=load_paradise_metropolitan_periphery(ROOT); b=d["spatial_policy"]["main_city_exclusion_envelope_km"]; r=d["regional_scale"]["approximate_metropolitan_radius_km"]
 for x in d["satellite_cities"]+d["townships"]+d["villages"]:
  px,py=x["centroid_km"]["x"],x["centroid_km"]["y"]
  assert not (b["min_x"]<=px<=b["max_x"] and b["min_y"]<=py<=b["max_y"])
  assert (px*px+py*py)**.5<=r
def test_area_and_population_budgets():
 d=load_paradise_metropolitan_periphery(ROOT); p=d["population_allocation"]; a=d["land_area_budget"]
 assert sum(v for k,v in p.items() if k!="total_metropolitan_target")==17_000_000
 assert a["outer_periphery_budget_total_km2"]==3500 and a["total_metropolitan_region_accounted_km2"]==5300
def test_sectors_cover_all_settlements():
 d=load_paradise_metropolitan_periphery(ROOT)
 assert len(d["sectors"])==8
 assert sum(x["counts"]["satellite_cities"] for x in d["sectors"])==60
 assert sum(x["counts"]["townships"] for x in d["sectors"])==100
 assert sum(x["counts"]["villages"] for x in d["sectors"])==600
def test_existing_world_atlas_and_core_are_preserved():
 a=read(ATLAS); m=read(MASTER)
 assert len(a["cities"])==60 and len(a["villages"])==50
 original_ids = {city["id"] for city in a["cities"] if city["province"] != "province_pardis"}
 assert original_ids == {"city_paradise", "city_mehrgan", "city_azarkuh", "city_nobahar", "city_sepidrud", "city_bandare_nilgun", "city_kuhsar", "city_dashtan", "city_sarvestan", "city_barandash"}
 assert len(a["city_plans"])==10
 assert m["scale"]["built_up_urban_area_km2"]==1800 and m["scale"]["metropolitan_region_area_km2"]==5300
 assert m["scale"]["municipal_district_count"]==48 and m["scale"]["central_neighborhood_count"]==50
def test_invalid_parent_is_rejected(tmp_path):
 d=read(DATA); d["villages"][0]["parent_township_id"]="unknown"
 target=tmp_path/"data/world/cities"; target.mkdir(parents=True)
 (target/DATA.name).write_text(json.dumps(d,ensure_ascii=False),encoding="utf-8")
 with pytest.raises(MetropolitanPeripheryDataError): load_paradise_metropolitan_periphery(tmp_path)


def test_regional_network_is_connected_and_routes_have_road_access():
    network = load_paradise_metropolitan_periphery_network(ROOT)
    assert len(network["node_registry"]) == 776
    assert len(network["road_edges"]) == 828
    assert len(network["transit_routes"]) == 216
    modes = [route["mode"] for route in network["transit_routes"]]
    assert modes.count("commuter_rail") == 8
    assert modes.count("express_regional_bus") == 8
    assert modes.count("regional_bus") == 100
    assert modes.count("rural_minibus") == 100
    assert network["network_summary"]["connected_components"] == 1
    assert all(route["status"] == "planned_not_operational" for route in network["transit_routes"])


def test_periphery_names_do_not_duplicate_the_ten_main_cities_or_each_other():
    atlas = read(ATLAS)
    data = load_paradise_metropolitan_periphery(ROOT)
    main_names = {city["name"] for city in atlas["cities"] if city["province"] != "province_pardis"}
    satellite_names = {city["name"] for city in data["satellite_cities"]}
    township_names = {town["name"] for town in data["townships"]}
    assert satellite_names.isdisjoint(main_names)
    assert township_names.isdisjoint(main_names)
    assert satellite_names.isdisjoint(township_names)
    assert "نوبهار" in main_names
    assert "سپیدرود" in main_names
    assert "نیک‌شهر" in satellite_names
    assert "هیرادشهر" in satellite_names
    assert "سبزینه‌دشت" in township_names
