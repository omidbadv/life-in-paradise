import json
import math
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data/world/cities/paradise_metropolis_masterplan.json"
CITY_GRAPH = ROOT / "data/world/cities/paradise_metropolitan_street_graph.json"
CORE_GRAPH = ROOT / "data/world/cities/paradise_street_graph.json"
TRANSPORT = ROOT / "data/world/cities/paradise_transport_masterplan.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def connected(nodes, edges):
    adjacency = defaultdict(set)
    for edge in edges:
        adjacency[edge["from"]].add(edge["to"])
        adjacency[edge["to"]].add(edge["from"])
    start = next(iter(nodes))
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbour in adjacency[current] - seen:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return seen


def polygon_area(points):
    return abs(sum(
        points[i][0] * points[(i + 1) % len(points)][1]
        - points[(i + 1) % len(points)][0] * points[i][1]
        for i in range(len(points))
    ) / 2)


def test_irregular_district_polygons_total_exact_city_area():
    master = load(MASTER)
    districts = master["municipal_districts"]
    assert len(districts) == 48
    assert sum(d["side"] == "western_bank" for d in districts) == 24
    assert sum(d["side"] == "eastern_bank" for d in districts) == 24
    polygon_total = sum(polygon_area(d["polygon_km"]) for d in districts)
    recorded_total = sum(d["area_km2"] for d in districts)
    assert math.isclose(polygon_total, 1800, abs_tol=0.002)
    assert math.isclose(recorded_total, 1800, abs_tol=0.002)
    assert all(len(d["polygon_km"]) == 4 for d in districts)
    assert all(d["area_km2"] > 20 for d in districts)


def test_citywide_backbone_contains_all_hubs_and_is_connected():
    graph = load(CITY_GRAPH)
    nodes = {node["id"] for node in graph["junctions"]}
    assert len(nodes) == 60
    assert len(graph["district_hubs"]) == 48
    assert len(graph["road_segments"]) == 94
    assert len(graph["cross_strait_crossings"]) == 6
    assert len({node["district_id"] for node in graph["district_hubs"]}) == 48
    assert connected(nodes, graph["road_segments"]) == nodes
    assert all(edge["from"] in nodes and edge["to"] in nodes for edge in graph["road_segments"])
    assert all(edge["length_km"] > 0 for edge in graph["road_segments"])


def test_six_water_crossings_are_explicit_and_mode_restricted():
    graph = load(CITY_GRAPH)
    crossings = graph["cross_strait_crossings"]
    water_edges = [edge for edge in graph["road_segments"] if edge["water_crossing"]]
    assert len(crossings) == 6
    assert len(water_edges) == 6
    crossing_ids = {crossing["crossing_id"] for crossing in crossings}
    assert {edge["crossing_id"] for edge in water_edges} == crossing_ids
    assert all(edge["allowed_modes"] for edge in water_edges)
    assert all(edge["link_type"] in {"bridge_span", "rail_tunnel", "road_tunnel"} for edge in water_edges)


def test_same_bank_arterials_do_not_cross_the_waterway():
    graph = load(CITY_GRAPH)
    hubs = {node["id"]: node for node in graph["district_hubs"]}
    for edge in graph["road_segments"]:
        if edge["link_type"] == "urban_arterial":
            start, end = hubs[edge["from"]], hubs[edge["to"]]
            assert start["side"] == end["side"]
            assert not edge["water_crossing"]


def test_detailed_core_is_georeferenced_to_citywide_network():
    master = load(MASTER)
    core = load(CORE_GRAPH)
    city = load(CITY_GRAPH)
    transform = master["central_core"]["frame_transform"]["transform"]
    connectors = city["core_access_connectors"]
    assert len(connectors) == 2
    core_ids = {node["id"] for node in core["junctions"]}
    city_ids = {node["id"] for node in city["junctions"]}
    for connector in connectors:
        assert connector["core_junction_id"] in core_ids
        assert connector["citywide_hub_id"] in city_ids
        local = connector["core_local_coordinates_km"]
        global_point = connector["transformed_metropolitan_coordinates_km"]
        assert math.isclose(global_point["x"], local["x"] * transform["scale"] + transform["translate_x_km"], abs_tol=0.001)
        assert math.isclose(global_point["y"], local["y"] * transform["scale"] + transform["translate_y_km"], abs_tol=0.001)
        assert connector["distance_km"] > 0


def test_fifty_core_neighborhoods_are_preserved_under_two_host_districts():
    master = load(MASTER)
    core = load(CORE_GRAPH)
    mapping = master["central_core"]["mapping"]
    assert len(mapping) == 50
    assert {m["neighborhood_id"] for m in mapping} == {d["id"] for d in core["districts"]}
    hosts = set(master["central_core"]["host_municipal_district_ids"])
    assert len(hosts) == 2
    assert {m["municipal_district_id"] for m in mapping} == hosts


def test_ferry_piers_have_geographic_anchors_and_bus_hubs_cover_every_district():
    transport = load(TRANSPORT)
    piers = transport["systems"]["vapur"]["piers"]
    coverage = transport["systems"]["city_bus"]["district_coverage"]
    assert len(piers) == 20
    assert len(coverage) == 48
    assert len({item["district_id"] for item in coverage}) == 48
    for pier in piers:
        assert "coordinates_km" in pier
        assert pier["coordinates_status"] in {"district_hub_anchor", "schematic_island_anchor"}
