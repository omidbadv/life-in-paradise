import json
import math
from collections import defaultdict, deque
from pathlib import Path

import pytest

from life_in_paradise.world import load_paradise_periphery_corridors

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def corridors():
    return load_paradise_periphery_corridors(ROOT)


def distance(first, second):
    return math.hypot(first[0] - second[0], first[1] - second[1])


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def point_inside(point, bounds):
    return (
        bounds["min_x"] - 1e-8 <= point[0] <= bounds["max_x"] + 1e-8
        and bounds["min_y"] - 1e-8 <= point[1] <= bounds["max_y"] + 1e-8
    )


def test_all_regional_roads_and_transit_routes_receive_geometry(corridors):
    assert len(corridors["corridors"]) == 828
    assert len(corridors["transit_routes"]) == 216
    assert corridors["summary"]["road_corridor_count"] == 828
    assert corridors["summary"]["generated_periphery_road_corridor_count"] == 820
    assert corridors["summary"]["existing_capital_gateway_reference_count"] == 8
    assert corridors["summary"]["all_road_corridors_have_geometry"] is True
    assert corridors["summary"]["all_transit_routes_have_geometry"] is True


def test_source_road_ids_endpoints_and_permissions_are_preserved(corridors):
    source = read(ROOT / "data/world/cities/paradise_periphery_network.json")
    output = {row["source_edge_id"]: row for row in corridors["corridors"]}
    assert len(output) == len(source["road_edges"]) == 828
    for edge in source["road_edges"]:
        actual = output[edge["id"]]
        assert actual["from_node_id"] == edge["from"]
        assert actual["to_node_id"] == edge["to"]
        assert actual["road_class"] == edge["road_class"]
        assert actual["edge_type"] == edge["edge_type"]
        assert actual["allowed_modes"] == edge["allowed_modes"]
        assert actual["speed_limit_kmh"] == edge["speed_limit_kmh"]
        assert actual["source_estimated_length_km"] == pytest.approx(
            edge["estimated_road_length_km"], abs=1e-6
        )


def test_every_regional_road_centreline_starts_and_ends_at_its_source_nodes(corridors):
    source = read(ROOT / "data/world/cities/paradise_periphery_network.json")
    nodes = {row["id"]: row for row in source["node_registry"]}
    for row in corridors["corridors"]:
        line = row["centreline_km"]
        assert len(line) >= 2
        start, end = nodes[row["from_node_id"]], nodes[row["to_node_id"]]
        assert line[0] == pytest.approx([start["x"], start["y"]], abs=1e-6)
        assert line[-1] == pytest.approx([end["x"], end["y"]], abs=1e-6)
        if row["alignment_type"] == "regional_road_right_of_way":
            assert row["geometry_length_km"] == pytest.approx(
                row["source_estimated_length_km"], abs=0.01
            )
            assert row["right_of_way_width_m"] > 0
            assert row["roadway_area_km2"] > 0
        else:
            assert row["roadway_area_km2"] == 0


def test_regional_corridors_remain_outside_the_capital_exclusion_envelope(corridors):
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    bounds = source["spatial_policy"]["main_city_exclusion_envelope_km"]
    for row in corridors["corridors"]:
        if row["alignment_type"] == "existing_city_graph_reference":
            continue
        assert not any(point_inside(point, bounds) for point in row["centreline_km"]), row["id"]
        assert row["maximum_radial_extent_km"] <= 41.7


def test_all_216_transit_routes_have_continuous_ordered_stop_geometry(corridors):
    source = read(ROOT / "data/world/cities/paradise_periphery_network.json")
    nodes = {row["id"]: row for row in source["node_registry"]}
    routes = {row["id"]: row for row in source["transit_routes"]}
    output = {row["source_route_id"]: row for row in corridors["transit_routes"]}
    assert set(output) == set(routes)
    for route_id, route in routes.items():
        actual = output[route_id]
        assert actual["stop_ids"] == route["stop_ids"]
        assert len(actual["stop_announcements"]) == len(route["stop_ids"])
        assert len(actual["source_road_edge_ids"]) == len(route["stop_ids"]) - 1
        line = actual["centreline_km"]
        assert line[0] == pytest.approx(
            [nodes[route["stop_ids"][0]]["x"], nodes[route["stop_ids"][0]]["y"]], abs=1e-6
        )
        assert line[-1] == pytest.approx(
            [nodes[route["stop_ids"][-1]]["x"], nodes[route["stop_ids"][-1]]["y"]], abs=1e-6
        )
        assert actual["geometry_length_km"] > 0
        assert actual["accessibility"]["ordered_nonvisual_stop_sequence"] is True
        if route["mode"] == "commuter_rail":
            assert actual["alignment_type"] == "dedicated_rail_guideway"
            assert actual["geometry_length_km"] == pytest.approx(
                route["estimated_length_km"], abs=0.01
            )
        else:
            assert actual["alignment_type"] == "shared_regional_road_corridor"


def test_transit_route_stop_legs_follow_real_network_edges(corridors):
    source = read(ROOT / "data/world/cities/paradise_periphery_network.json")
    edges = {
        frozenset((row["from"], row["to"])): row["id"]
        for row in source["road_edges"]
    }
    for route in corridors["transit_routes"]:
        stop_ids = route["stop_ids"]
        expected = [
            edges[frozenset((first, second))]
            for first, second in zip(stop_ids, stop_ids[1:])
        ]
        assert route["source_road_edge_ids"] == expected


def test_route_names_are_bilingual_and_ids_are_unique(corridors):
    road_ids = [row["id"] for row in corridors["corridors"]]
    route_ids = [row["id"] for row in corridors["transit_routes"]]
    assert len(road_ids) == len(set(road_ids))
    assert len(route_ids) == len(set(route_ids))
    assert all(row["name"] and row["name_en"] for row in corridors["corridors"])
    assert all(row["name"] and row["name_en"] for row in corridors["transit_routes"])


def test_corridor_land_reservation_fits_inside_the_existing_150_km2_budget(corridors):
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    summary = corridors["summary"]
    land = source["land_area_budget"]
    assert land["total_metropolitan_region_accounted_km2"] == 5300
    assert land["outer_periphery_budget_total_km2"] == 3500
    assert land["regional_infrastructure_and_open_space_km2"] == 150
    assert summary["total_transport_corridor_reservation_km2"] < 150
    assert summary["transport_reserve_remaining_km2"] > 0
    assert corridors["land_budget"]["area_budget_changed"] is False


def test_fixed_metropolitan_hierarchy_and_city_graph_are_not_rewritten(corridors):
    preservation = corridors["preservation"]
    assert preservation["metropolitan_area_increased"] is False
    assert preservation["metropolitan_area_km2_preserved"] == 5300
    assert preservation["outer_periphery_budget_km2_preserved"] == 3500
    assert preservation["main_city_area_km2_preserved"] == 1800
    assert preservation["municipal_district_count_preserved"] == 48
    assert preservation["central_neighbourhood_count_preserved"] == 50
    assert preservation["capital_street_graph_modified"] is False
    assert preservation["regional_node_ids_modified"] is False
    assert preservation["regional_road_edge_ids_modified"] is False
    assert preservation["regional_transit_route_ids_modified"] is False
