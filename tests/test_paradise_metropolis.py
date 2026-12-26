import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTERPLAN = ROOT / "data" / "world" / "cities" / "paradise_metropolis_masterplan.json"
TRANSPORT = ROOT / "data" / "world" / "cities" / "paradise_transport_masterplan.json"
ATLAS = ROOT / "data" / "world" / "atlas.json"
GRAPH = ROOT / "data" / "world" / "cities" / "paradise_street_graph.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_paradise_metropolis_has_approved_scale_and_two_banks():
    plan = load(MASTERPLAN)
    scale = plan["scale"]
    assert scale["built_up_urban_area_km2"] == 1800
    assert scale["metropolitan_region_area_km2"] == 5300
    assert scale["population_target"] == 17_000_000
    assert scale["municipal_district_count"] == 48
    assert scale["central_neighborhood_count"] == 50
    districts = plan["municipal_districts"]
    assert len(districts) == 48
    assert len({d["id"] for d in districts}) == 48
    assert len({d["name"] for d in districts}) == 48
    assert len({d["en"] for d in districts}) == 48
    assert sum(d["area_km2"] for d in districts) == 1800
    assert sum(d["side"] == "western_bank" for d in districts) == 24
    assert sum(d["side"] == "eastern_bank" for d in districts) == 24
    assert plan["geography"]["waterway"]["id"] == "paradise_strait"
    assert plan["geography"]["waterway"]["orientation"] == "north_south"
    assert set(plan["geography"]["waterway"]["separates_banks"]) == {"western_bank", "eastern_bank"}


def test_existing_core_neighborhoods_are_preserved_and_mapped():
    plan = load(MASTERPLAN)
    graph = load(GRAPH)
    mapping = plan["central_core"]["mapping"]
    assert len(mapping) == 50
    assert {item["neighborhood_id"] for item in mapping} == {d["id"] for d in graph["districts"]}
    municipal_ids = {d["id"] for d in plan["municipal_districts"]}
    assert {item["municipal_district_id"] for item in mapping} <= municipal_ids
    assert all(d["role"] == "central_neighborhood" for d in graph["districts"])
    assert all(d["municipal_district_id"] in municipal_ids for d in graph["districts"])


def test_atlas_uses_the_new_paradise_metropolis_scale():
    atlas = load(ATLAS)
    city = next(city for city in atlas["cities"] if city["id"] == "city_paradise")
    plan = atlas["capital_city_plan"]
    assert city["area_km2"] == 1800
    assert city["metropolitan_area_km2"] == 5300
    assert city["population_target"] == 17_000_000
    assert plan["municipal_district_count"] == 48
    assert plan["central_neighborhood_count"] == 50


def test_multimodal_transport_masterplan_has_all_required_modes():
    plan = load(TRANSPORT)
    systems = plan["systems"]
    assert len(systems["metro"]["lines"]) == 12
    assert sum(line["corridor_side"] == "cross_bank" for line in systems["metro"]["lines"]) == plan["network_targets"]["metro"]["cross_strait_lines"]
    assert len(systems["tram"]["lines"]) == 8
    assert len(systems["brt"]["lines"]) == 12
    assert len(systems["commuter_rail"]["lines"]) == 6
    assert len(systems["vapur"]["routes"]) == 14
    assert len(systems["vapur"]["piers"]) == 20
    assert systems["city_bus"]["route_count_target"] == 300
    assert systems["city_bus"]["stop_count_target"] == 2600
    pier_ids = {pier["id"] for pier in systems["vapur"]["piers"]}
    for route in systems["vapur"]["routes"]:
        assert len(route["pier_ids"]) >= 3
        assert set(route["pier_ids"]) <= pier_ids
    assert plan["status"] == "planned_network_not_yet_routable"
