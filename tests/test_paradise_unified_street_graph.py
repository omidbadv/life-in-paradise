from collections import defaultdict, deque
from pathlib import Path

from life_in_paradise.world.street_network import (
    find_shortest_path,
    load_paradise_street_network,
)

ROOT = Path(__file__).resolve().parents[1]


def test_unified_graph_includes_all_three_geographic_layers():
    graph = load_paradise_street_network(ROOT)
    assert graph["sources"] == {
        "metropolitan_backbone": 94,
        "local_streets": 22_440,
        "central_core": 412,
        "paradise_5300_expansion_access": 16,
    }
    assert graph["district_access_connectors"] == 62
    assert graph["central_core_connectors"] == 2
    assert len(graph["nodes"]) == 11_699
    assert len(graph["road_segments"]) == 23_010


def test_unified_metropolitan_graph_is_connected():
    graph = load_paradise_street_network(ROOT)
    node_ids = {node["id"] for node in graph["nodes"]}
    adjacency = defaultdict(set)
    for edge in graph["road_segments"]:
        adjacency[edge["from"]].add(edge["to"])
        adjacency[edge["to"]].add(edge["from"])
    start = next(iter(node_ids))
    seen, queue = {start}, deque([start])
    while queue:
        current = queue.popleft()
        for neighbour in adjacency[current] - seen:
            seen.add(neighbour)
            queue.append(neighbour)
    assert seen == node_ids


def test_walk_route_can_cross_between_banks_on_a_pedestrian_bridge():
    graph = load_paradise_street_network(ROOT)
    route = find_shortest_path(graph, "paradise_hub_01", "paradise_hub_25", mode="walk")
    assert route["distance_km"] > 0
    edges = {edge["id"]: edge for edge in graph["road_segments"]}
    crossing_edges = [edges[edge_id] for edge_id in route["edge_ids"] if edges[edge_id].get("water_crossing")]
    assert crossing_edges
    assert all("pedestrian" in edge["allowed_modes"] or "walk" in edge["allowed_modes"] for edge in crossing_edges)


def test_local_access_links_and_central_core_links_are_in_shortest_path_graph():
    graph = load_paradise_street_network(ROOT)
    edges = {edge["id"]: edge for edge in graph["road_segments"]}
    assert "paradise_local_access_01_edge" in edges
    assert "paradise_core_connector_west_edge" in edges
    assert "paradise_core_connector_east_edge" in edges
