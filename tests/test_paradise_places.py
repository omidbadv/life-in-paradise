import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "data" / "world" / "cities" / "paradise_street_graph.json"
PLACES_PATH = ROOT / "data" / "world" / "cities" / "paradise_places.json"
ATLAS_PATH = ROOT / "data" / "world" / "atlas.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_paradise_registry_has_twenty_destinations_in_each_of_fifty_districts():
    graph = load(GRAPH_PATH)
    places = load(PLACES_PATH)
    assert places["city_id"] == "city_paradise"
    assert places["district_count"] == 50
    assert places["places_per_district"] == 20
    assert places["count"] == 1000
    assert len(places["facilities"]) == 1000
    district_ids = {district["id"] for district in graph["districts"]}
    counts = {district_id: 0 for district_id in district_ids}
    for place in places["facilities"]:
        assert place["district_id"] in district_ids
        counts[place["district_id"]] += 1
    assert set(counts.values()) == {20}


def test_paradise_places_have_valid_blocks_streets_and_unique_addresses():
    graph = load(GRAPH_PATH)
    places = load(PLACES_PATH)
    blocks = {block["id"]: block for block in graph["blocks"]}
    streets = {street["id"] for street in graph["street_registry"]}
    ids, addresses, postal_codes = set(), set(), set()
    for place in places["facilities"]:
        assert place["id"] not in ids
        ids.add(place["id"])
        assert place["block_id"] in blocks
        assert place["district_id"] == blocks[place["block_id"]]["district_id"]
        address = place["address"]
        assert address["street_id"] in streets
        assert address["building_number"] > 0
        assert address["postal_code"].startswith("P-")
        key = (address["street_id"], address["building_number"])
        assert key not in addresses
        addresses.add(key)
        assert address["postal_code"] not in postal_codes
        postal_codes.add(address["postal_code"])
        assert place["name"] and place["en"] and place["category"]
        assert place["access_design"]["step_free_entrance"] is True


def test_atlas_capital_plan_matches_fifty_district_graph():
    atlas = load(ATLAS_PATH)
    graph = load(GRAPH_PATH)
    plan = atlas["capital_city_plan"]
    assert len(plan["districts"]) == 50
    assert {d["id"] for d in plan["districts"]} == {d["id"] for d in graph["districts"]}
    assert plan["place_count"] == 1000
