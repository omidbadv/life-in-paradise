import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "data" / "world" / "cities" / "paradise_street_graph.json"


def test_paradise_micro_blocks_subdivide_every_parent_block_four_ways():
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    plan = graph["micro_block_plan"]
    micro_blocks = graph["micro_blocks"]
    parents = {block["id"]: block for block in graph["blocks"]}

    assert plan["parent_block_count"] == 192
    assert plan["micro_blocks_per_parent"] == 4
    assert plan["micro_block_count"] == len(micro_blocks) == 768
    assert len({item["id"] for item in micro_blocks}) == 768

    by_parent = {parent_id: [] for parent_id in parents}
    for item in micro_blocks:
        assert item["parent_block_id"] in parents
        assert item["district_id"] == parents[item["parent_block_id"]]["district_id"]
        assert item["dimensions_m"] == {"width": 300, "height": 250}
        assert item["area_km2"] == 0.0375
        assert len(item["frontages"]) == 4
        assert {edge["side"] for edge in item["frontages"]} == {"north", "east", "south", "west"}
        by_parent[item["parent_block_id"]].append(item)
    assert all(len(children) == 4 for children in by_parent.values())


def test_local_street_corridors_are_reserved_and_not_misrepresented_as_built_roads():
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    reservations = graph["local_street_reservations"]
    assert len(reservations) == 384
    assert graph["micro_block_plan"]["local_street_reservation_count"] == 384
    assert all(item["status"] == "planned_not_yet_routable" for item in reservations)
    assert all(item["reserved_width_m"] == 12 for item in reservations)
    assert all(item["parent_block_id"] in {b["id"] for b in graph["blocks"]} for item in reservations)
    assert len({item["id"] for item in reservations}) == 384
