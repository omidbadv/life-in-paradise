import json
from collections import defaultdict, deque
from pathlib import Path

from life_in_paradise.world.local_streets import load_paradise_local_street_network

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data/world/cities/paradise_metropolis_masterplan.json"
CORE = ROOT / "data/world/cities/paradise_street_graph.json"
CITY = ROOT / "data/world/cities/paradise_metropolitan_street_graph.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def polygon_area(points):
    return abs(sum(points[i][0] * points[(i + 1) % len(points)][1]
                   - points[(i + 1) % len(points)][0] * points[i][1]
                   for i in range(len(points))) / 2)


def test_local_blocks_cover_all_46_non_core_districts():
    network = load_paradise_local_street_network(ROOT)
    master, core = load(MASTER), load(CORE)
    host_ids = set(master["central_core"]["host_municipal_district_ids"])
    expected = {d["id"] for d in master["municipal_districts"]} - host_ids
    counts = defaultdict(int)
    for block in network["blocks"]:
        counts[block["district_id"]] += 1
        assert len(block["corner_junctions"]) == 4 and len(block["frontages"]) == 4
    assert set(network["district_ids"]) == expected
    assert len(network["shards"]) == 23 and len(network["blocks"]) == 11_040
    assert set(counts) == expected and set(counts.values()) == {240}
    assert len(core["blocks"]) == 192
    assert len(network["blocks"]) + len(core["blocks"]) == 11_232


def test_local_street_edges_and_frontages_are_valid():
    network = load_paradise_local_street_network(ROOT)
    nodes = {n["id"]: n for n in network["junctions"]}
    edges = {e["id"]: e for e in network["road_segments"]}
    assert len(nodes) > 9_000 and len(edges) > 20_000
    for edge in edges.values():
        assert edge["from"] in nodes and edge["to"] in nodes and edge["length_km"] > 0
        assert {"road", "bus", "walk"} <= set(edge["allowed_modes"])
    for block in network["blocks"]:
        assert set(block["corner_junctions"]) <= set(nodes)
        assert all(frontage in edges for frontage in block["frontages"])
        points = [[nodes[nid]["x"], nodes[nid]["y"]] for nid in block["corner_junctions"]]
        assert abs(polygon_area(points) - block["area_km2"]) < 0.002


def test_each_local_shard_is_connected_and_has_city_hub_access():
    network = load_paradise_local_street_network(ROOT)
    hubs = {h["id"] for h in load(CITY)["district_hubs"]}
    for shard in network["shards"]:
        nodes = {n["id"] for n in shard["junctions"]}
        adjacency = defaultdict(set)
        for edge in shard["road_segments"]:
            adjacency[edge["from"]].add(edge["to"])
            adjacency[edge["to"]].add(edge["from"])
        start = next(iter(nodes))
        seen, queue = {start}, deque([start])
        while queue:
            current = queue.popleft()
            for nxt in adjacency[current] - seen:
                seen.add(nxt)
                queue.append(nxt)
        assert seen == nodes
        for connector in shard["district_access_connectors"]:
            assert connector["citywide_hub_id"] in hubs
            assert connector["local_junction_id"] in nodes


def test_shared_boundaries_repeat_identical_junction_and_road_ids():
    network = load_paradise_local_street_network(ROOT)
    occurrences = defaultdict(list)
    for shard in network["shards"]:
        for node in shard["junctions"]:
            occurrences[node["id"]].append(node)
    shared = [items for items in occurrences.values() if len(items) > 1]
    assert len(shared) > 100
    assert all(all(item == items[0] for item in items[1:]) for items in shared)


def test_runtime_loader_merges_and_validates_the_full_network():
    network = load_paradise_local_street_network(ROOT)
    assert len(network["district_ids"]) == 46
    assert len(network["blocks"]) == 11_040
    assert len(network["junctions"]) > 9_000
    assert len(network["road_segments"]) > 20_000
