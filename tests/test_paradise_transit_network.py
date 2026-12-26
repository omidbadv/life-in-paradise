import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NETWORK = ROOT / "data/world/cities/paradise_transit_network.json"
MASTER = ROOT / "data/world/cities/paradise_metropolis_masterplan.json"
TRANSPORT = ROOT / "data/world/cities/paradise_transport_masterplan.json"
STREET_GRAPH = ROOT / "data/world/cities/paradise_metropolitan_street_graph.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_every_high_capacity_line_has_a_connected_georeferenced_path():
    network = load(NETWORK)
    street = load(STREET_GRAPH)
    nodes = {node["id"] for node in street["junctions"]}
    edges = {edge["id"]: edge for edge in street["road_segments"]}
    hubs = {hub["district_id"]: hub["id"] for hub in street["district_hubs"]}
    routes = network["high_capacity_routes"]
    assert len(routes) == 38
    for route in routes:
        assert route["node_path"][0] == hubs[route["from_district_id"]]
        assert route["node_path"][-1] == hubs[route["to_district_id"]]
        assert all(node_id in nodes for node_id in route["node_path"])
        assert all(edge_id in edges for edge_id in route["edge_path"])
        assert len(route["edge_path"]) == len(route["node_path"]) - 1
        assert route["station_count"] == len(route["station_ids"])
        assert route["computed_length_km"] > 0


def test_station_registry_is_unique_ordered_and_accessible():
    network = load(NETWORK)
    stations = network["station_registry"]
    assert len(stations) >= 400
    ids = [station["id"] for station in stations]
    assert len(ids) == len(set(ids))
    for station in stations:
        assert station["district_id"].startswith("paradise_municipal_district_")
        assert -22 <= station["x"] <= 22
        assert -23 <= station["y"] <= 23
        assert station["access_design"]["step_free_platform_access"] is True
        assert station["access_design"]["audible_stop_and_destination_announcements"] is True
        assert station["access_design"]["tactile_wayfinding"] is True
        assert station["access_design"]["screen_reader_service_information"] is True


def test_cross_bank_transit_lines_use_only_permitted_crossings():
    network = load(NETWORK)
    street = load(STREET_GRAPH)
    master = load(MASTER)
    edges = {edge["id"]: edge for edge in street["road_segments"]}
    sides = {district["id"]: district["side"] for district in master["municipal_districts"]}
    modes = {"M": "metro", "T": "tram", "B": "brt", "R": "commuter_rail"}
    for route in network["high_capacity_routes"]:
        mode = modes[route["id"][0]]
        crossings = [edges[eid] for eid in route["edge_path"] if edges[eid]["water_crossing"]]
        if sides[route["from_district_id"]] != sides[route["to_district_id"]]:
            assert len(crossings) == 1
            assert mode in crossings[0]["allowed_modes"]
            assert route["crossing_ids"] == [crossings[0]["crossing_id"]]
        else:
            assert len(crossings) == 0


def test_vapur_routes_reference_georeferenced_piers():
    network = load(NETWORK)
    transport = load(TRANSPORT)
    piers = {pier["id"] for pier in transport["systems"]["vapur"]["piers"]}
    assert len(network["vapur_routes"]) == 14
    for route in network["vapur_routes"]:
        assert len(route["pier_sequence"]) >= 3
        assert set(route["pier_sequence"]) <= piers


def test_every_district_has_an_accessible_bus_interchange_anchor():
    network = load(NETWORK)
    master = load(MASTER)
    interchanges = network["bus_district_interchanges"]
    assert len(interchanges) == 48
    assert {i["district_id"] for i in interchanges} == {d["id"] for d in master["municipal_districts"]}
    assert all(i["access_design"]["step_free_boarding"] for i in interchanges)
    assert all(i["access_design"]["audible_route_announcements"] for i in interchanges)
