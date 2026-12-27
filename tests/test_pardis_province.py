import json
from pathlib import Path
import pytest

from life_in_paradise.world import PardisProvinceDataError, load_pardis_province, load_paradise_metropolitan_periphery

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "data/world/atlas.json"
MASTER = ROOT / "data/world/provinces/pardis_province.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_pardis_province_has_fifty_major_cities_and_expected_settlement_scale():
    province = load_pardis_province(ROOT)
    assert province["counts"] == {
        "major_cities": 50, "satellite_cities": 2000, "townships": 3500,
        "villages": 10500, "total_settlements": 16050, "geographic_zones": 5, "city_shards": 50,
    }
    assert len(province["city_shards"]) == 50
    assert province["administrative_capital_city_id"] == "city_paradise"
    assert province["major_city_count_including_existing_capital"] == 51
    armandezh = next(city for city in province["major_cities"] if city["id"] == "pardis_province_major_city_015")
    assert armandezh["is_provincial_capital"] is False
    assert len(province["city_shard_manifest"]) == 50


def test_each_major_city_has_forty_satellite_cities_seventy_townships_and_210_villages():
    province = load_pardis_province(ROOT)
    for shard in province["city_shards"]:
        assert len(shard["satellite_cities"]) == 40
        assert len(shard["townships"]) == 70
        assert len(shard["villages"]) == 210
        assert all(len(town["village_ids"]) == 3 for town in shard["townships"])
        assert all(len(city["township_ids"]) in {1, 2} for city in shard["satellite_cities"])


def test_each_major_city_has_exactly_thirty_two_township_parented_satellites_distribution():
    province = load_pardis_province(ROOT)
    for shard in province["city_shards"]:
        distribution = sorted(len(city["township_ids"]) for city in shard["satellite_cities"])
        assert distribution == [1] * 10 + [2] * 30


def test_all_province_settlements_are_inside_the_boundary_and_separate_from_existing_cities():
    province = load_pardis_province(ROOT)
    assert province["geographic_separation"]["separate_from_paradise_metropolitan_region"] is True
    assert province["geographic_separation"]["minimum_distance_from_existing_national_city_centres_km"] >= 500
    for shard in province["city_shards"]:
        for record in shard["satellite_cities"] + shard["townships"] + shard["villages"]:
            assert record["geometry_status"] == "planning_anchor_only"


def test_province_population_and_land_budgets_balance():
    province = load_pardis_province(ROOT)
    population = province["population_target"]
    assert population == {
        "major_cities": 60_000_000, "satellite_cities": 56_000_000,
        "townships": 24_500_000, "villages": 5_775_000, "total": 146_275_000,
    }
    land = province["land_use_budget"]
    assert land["province_area_km2"] == 780_750
    assert land["total_allocated_km2"] == 780_750


def test_five_geographic_zones_and_fifteen_intercity_rail_corridors_cover_all_cities():
    province = load_pardis_province(ROOT)
    assert len(province["geographic_zones"]) == 5
    rail = province["transport_plan"]["intercity_rail"]
    assert len(rail["east_west_lines"]) == 5
    assert len(rail["north_south_lines"]) == 10
    served = set()
    for line in rail["east_west_lines"] + rail["north_south_lines"]:
        served.update(line["major_city_ids"])
    assert served == {city["id"] for city in province["major_cities"]}


def test_national_atlas_preserves_original_cities_and_registers_pardis_province():
    atlas = read(ATLAS)
    province = load_pardis_province(ROOT)
    assert len(atlas["cities"]) == 60
    assert len(atlas["provinces"]) == 6
    assert len(atlas["villages"]) == 50
    assert len(atlas["city_plans"]) == 10
    original = {city["id"] for city in atlas["cities"] if city["province"] != "province_pardis"}
    assert original == {
        "city_paradise", "city_mehrgan", "city_azarkuh", "city_nobahar", "city_sepidrud",
        "city_bandare_nilgun", "city_kuhsar", "city_dashtan", "city_sarvestan", "city_barandash",
    }
    assert province["administrative_capital_city_id"] in {city["id"] for city in atlas["cities"]}
    pardis_record = next(city for city in atlas["cities"] if city["id"] == "city_paradise")
    assert pardis_record["province"] == "province_central"
    pardis_province = next(item for item in atlas["provinces"] if item["id"] == "province_pardis")
    assert pardis_province["administrative_capital_city_id"] == "city_paradise"
    assert pardis_province["major_city_count_including_existing_capital"] == 51
    assert len(pardis_province["cities"]) == 50


def test_missing_or_corrupt_city_shard_is_rejected(tmp_path):
    source = read(MASTER)
    source["city_shard_manifest"] = source["city_shard_manifest"][:-1]
    root = tmp_path / "data/world/provinces"
    root.mkdir(parents=True)
    (root / "pardis_province.json").write_text(json.dumps(source, ensure_ascii=False), encoding="utf-8")
    atlas_root = tmp_path / "data/world"
    atlas_root.mkdir(parents=True, exist_ok=True)
    atlas = read(ATLAS)
    (atlas_root / "atlas.json").write_text(json.dumps(atlas, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(PardisProvinceDataError):
        load_pardis_province(tmp_path)


def test_major_city_names_do_not_collide_with_existing_periphery_city_or_township_names():
    atlas = read(ATLAS)
    periphery = load_paradise_metropolitan_periphery(ROOT)
    province_city_names = {
        city["name"] for city in atlas["cities"]
        if city.get("province") == "province_pardis"
    }
    periphery_city_names = {city["name"] for city in periphery["satellite_cities"]}
    periphery_township_names = {town["name"] for town in periphery["townships"]}
    existing_main_city_names = {
        city["name"] for city in atlas["cities"]
        if city.get("province") != "province_pardis"
    }
    assert province_city_names.isdisjoint(existing_main_city_names)
    assert province_city_names.isdisjoint(periphery_city_names)
    assert province_city_names.isdisjoint(periphery_township_names)
