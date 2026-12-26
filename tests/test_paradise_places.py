import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "data" / "world" / "cities" / "paradise_street_graph.json"
PLACES_PATH = ROOT / "data" / "world" / "cities" / "paradise_places.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_paradise_place_registry_has_five_destinations_per_district():
    graph = load(GRAPH_PATH)
    places = load(PLACES_PATH)
    assert places["city_id"] == "city_paradise"
    assert places["count"] == 60
    assert len(places["facilities"]) == 60
    district_ids = {district["id"] for district in graph["districts"]}
    counts = {district_id: 0 for district_id in district_ids}
    for place in places["facilities"]:
        assert place["district_id"] in district_ids
        counts[place["district_id"]] += 1
    assert set(counts.values()) == {5}


def test_paradise_places_have_valid_blocks_streets_and_unique_addresses():
    graph = load(GRAPH_PATH)
    places = load(PLACES_PATH)
    blocks = {block["id"]: block for block in graph["blocks"]}
    streets = {street["id"] for street in graph["street_registry"]}
    ids = set()
    addresses = set()
    for place in places["facilities"]:
        assert place["id"] not in ids
        ids.add(place["id"])
        assert place["block_id"] in blocks
        assert place["district_id"] == blocks[place["block_id"]]["district_id"]
        address = place["address"]
        assert address["street_id"] in streets
        assert address["building_number"] > 0
        assert address["postal_code"].startswith("P-")
        key = (address["district"], address["street_id"], address["building_number"])
        assert key not in addresses
        addresses.add(key)
        assert place["name"] and place["en"] and place["category"]
        assert place["access_design"]["step_free_entrance"] is True
