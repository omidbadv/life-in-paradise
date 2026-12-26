import json
from collections import deque
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ATLAS_PATH = ROOT / "data" / "world" / "atlas.json"
PARADISE_GRAPH_PATH = ROOT / "data" / "world" / "cities" / "paradise_street_graph.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_initial_country_atlas_counts_and_references():
    atlas = load_json(ATLAS_PATH)
    assert len(atlas["cities"]) == 60
    assert len(atlas["villages"]) == 50
    assert len(atlas["islands"]) == 30
    assert len(atlas["city_plans"]) == 10
    assert len(atlas["provinces"]) == 6
    assert any(province["id"] == "province_pardis" for province in atlas["provinces"])
    city_ids = {city["id"] for city in atlas["cities"]}
    assert len(city_ids) == 60
    assert all(village["parent_city_id"] in city_ids for village in atlas["villages"])


def test_paradise_street_graph_has_expected_scale():
    graph = load_json(PARADISE_GRAPH_PATH)
    assert len(graph["districts"]) == 50
    assert len(graph["blocks"]) == 192
    assert len(graph["junctions"]) == 221
    assert len(graph["road_segments"]) == 412
    assert len(graph["street_registry"]) == 30
    assert len(graph["public_squares"]) == 50
    assert all(node["name"] and node["name_en"] for node in graph["junctions"])
    assert len({node["name"] for node in graph["junctions"]}) == 221


def test_paradise_district_grid_and_block_membership():
    graph = load_json(PARADISE_GRAPH_PATH)
    districts = {d["id"]: d for d in graph["districts"]}
    assert len(districts) == 50
    assert len({d["name"] for d in graph["districts"]}) == 50
    assert len({d["en"] for d in graph["districts"]}) == 50
    assert {d["grid"]["row"] for d in graph["districts"]} == set(range(5))
    assert {d["grid"]["column"] for d in graph["districts"]} == set(range(10))
    block_ids = set()
    for district in graph["districts"]:
        assert district["area_km2"] == 1.152
        assert len(district["block_ids"]) >= 1
        for block_id in district["block_ids"]:
            assert block_id not in block_ids
            block_ids.add(block_id)
    assert len(block_ids) == 192
    assert {b["district_id"] for b in graph["blocks"]} == set(districts)
    for block in graph["blocks"]:
        assert block["id"] in districts[block["district_id"]]["block_ids"]


def test_paradise_graph_references_and_degrees_are_valid():
    graph = load_json(PARADISE_GRAPH_PATH)
    nodes = {node["id"]: node for node in graph["junctions"]}
    assert len(nodes) == len(graph["junctions"])
    segment_ids = {segment["id"] for segment in graph["road_segments"]}
    assert len(segment_ids) == len(graph["road_segments"])
    degree = {node_id: 0 for node_id in nodes}
    adjacency = {node_id: set() for node_id in nodes}
    for segment in graph["road_segments"]:
        start, end = segment["from"], segment["to"]
        assert start in nodes and end in nodes and start != end
        degree[start] += 1
        degree[end] += 1
        adjacency[start].add(end)
        adjacency[end].add(start)
    for node_id, node in nodes.items():
        assert degree[node_id] == node["degree"] == len(node["arms"])
        assert 2 <= node["degree"] <= 4
        assert node["district_ids"]
        assert set(node["district_ids"]) <= set(d["id"] for d in graph["districts"])
    visited = {next(iter(nodes))}
    queue = deque(visited)
    while queue:
        current = queue.popleft()
        for neighbour in adjacency[current] - visited:
            visited.add(neighbour)
            queue.append(neighbour)
    assert visited == set(nodes)


def test_paradise_blocks_have_four_valid_corners_and_known_frontages():
    graph = load_json(PARADISE_GRAPH_PATH)
    node_ids = {node["id"] for node in graph["junctions"]}
    street_ids = {street["id"] for street in graph["street_registry"]}
    block_ids = {block["id"] for block in graph["blocks"]}
    assert len(block_ids) == len(graph["blocks"])
    for block in graph["blocks"]:
        assert len(block["corner_junctions"]) == 4
        assert set(block["corner_junctions"]) <= node_ids
        assert len(block["frontages"]) == 4
        for frontage in block["frontages"]:
            assert frontage["street_id"] in street_ids
            assert frontage["from_number"] <= frontage["to_number"]
            assert frontage["parity"] in {"odd", "even"}
