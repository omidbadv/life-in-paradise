from collections import defaultdict, deque
from pathlib import Path

from life_in_paradise.world.street_network import find_shortest_path
from life_in_paradise.world.multimodal_network import load_paradise_multimodal_network

ROOT = Path(__file__).resolve().parents[1]


def test_all_high_capacity_stations_have_walk_access_and_service_edges():
    graph = load_paradise_multimodal_network(ROOT)
    summary = graph["multimodal_summary"]
    assert summary["station_nodes"] == 722
    assert summary["station_access_connectors"] == 722
    assert summary["high_capacity_service_edges"] == 684
    assert len(graph["station_access_connectors"]) == 722
    assert all(edge["allowed_modes"] == ["walk"] for edge in graph["station_access_connectors"])


def test_nearby_lines_have_walking_transfer_edges():
    graph = load_paradise_multimodal_network(ROOT)
    assert graph["multimodal_summary"]["station_transfer_edges"] > 0
    nodes = {node["id"] for node in graph["nodes"]}
    assert all(edge["from"] in nodes and edge["to"] in nodes for edge in graph["station_transfer_edges"])


def test_metro_trip_uses_only_metro_service_edges():
    graph = load_paradise_multimodal_network(ROOT)
    route = find_shortest_path(graph, "M2_station_001", "M2_station_026", mode="metro")
    edge_map = {edge["id"]: edge for edge in graph["edges"]}
    assert len(route["edge_ids"]) == 25
    assert all(edge_map[edge_id]["line_id"] == "M2" for edge_id in route["edge_ids"])
    assert route["distance_km"] > 0


def test_multimodal_trip_can_walk_to_metro_and_continue_by_train():
    graph = load_paradise_multimodal_network(ROOT)
    route = find_shortest_path(graph, "paradise_local_j_w_010_006", "M1_station_028", mode=["walk", "metro"])
    edge_map = {edge["id"]: edge for edge in graph["edges"]}
    assert any(edge_map[eid].get("link_type") == "transit_service" for eid in route["edge_ids"])
    assert any(edge_map[eid].get("source_graph") == "local_streets" for eid in route["edge_ids"])


def test_vapur_route_connects_piers():
    graph = load_paradise_multimodal_network(ROOT)
    summary = graph["multimodal_summary"]
    assert summary["pier_nodes"] == 20
    assert summary["vapur_service_edges"] > 30
    route = find_shortest_path(graph, "P01", "P07", mode="vapur")
    edge_map = {edge["id"]: edge for edge in graph["edges"]}
    assert route["edge_ids"]
    assert all(edge_map[eid]["service"] == "vapur" for eid in route["edge_ids"])


def test_multimodal_graph_is_connected_when_walking_and_transit_are_available():
    graph = load_paradise_multimodal_network(ROOT)
    node_ids = {node["id"] for node in graph["nodes"]}
    adjacency = defaultdict(set)
    for edge in graph["edges"]:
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
