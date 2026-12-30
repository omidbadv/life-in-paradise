from pathlib import Path
from dataclasses import replace

import pytest

from life_in_paradise.world import (
    FacilityAccessError,
    connect_facility_access_to_network,
    find_paradise_route_to_facility,
    load_paradise_facility_access_points,
    resolve_paradise_facility_access_point,
)
from life_in_paradise.world.street_network import RouteNotFoundError, find_shortest_path


ROOT = Path(__file__).resolve().parents[1]


def test_all_legacy_central_facilities_resolve_to_one_existing_frontage_segment():
    points = load_paradise_facility_access_points(ROOT)

    assert len(points) == 1000
    assert len({point.facility_id for point in points}) == 1000
    assert sum(point.building_number_in_frontage_range for point in points) == 290
    assert sum(not point.building_number_in_frontage_range for point in points) == 710
    assert all(point.segment_id.startswith("paradise_rs_") for point in points)
    assert all(point.placement_quality == "schematic_estimate_not_surveyed" for point in points)
    assert all(point.coordinate_system == "paradise_metropolitan_street_graph_km" for point in points)


def test_address_range_interpolation_creates_a_frontage_anchor_and_transforms_coordinates():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_01_01")

    assert point.street_id == "paradise_street_h_01"
    assert point.frontage_side == "south"
    assert point.building_number_in_frontage_range is True
    assert point.position_method == "address_range_interpolation_schematic"
    assert point.segment_id == "paradise_rs_h_001"
    assert point.fraction_along_segment == 0
    assert point.core_x_km == 0
    assert point.core_y_km == 0
    assert point.metropolitan_x_km == pytest.approx(-11.3)
    assert point.metropolitan_y_km == pytest.approx(0)


def test_inconsistent_legacy_building_number_uses_a_labelled_frontage_midpoint_fallback():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_04_19")

    assert point.building_number == 106
    assert (point.frontage_number_from, point.frontage_number_to) == (22, 40)
    assert point.building_number_in_frontage_range is False
    assert point.position_method == "frontage_midpoint_fallback_schematic"
    assert point.segment_id == "paradise_rs_h_022"
    assert point.core_x_km == pytest.approx(3.3)
    assert point.core_y_km == pytest.approx(0.5)
    assert point.metropolitan_x_km == pytest.approx(-8.0)
    assert point.metropolitan_y_km == pytest.approx(0.5)


def test_facility_routing_splits_the_original_road_without_changing_total_length():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_04_19")
    network = {
        "nodes": [
            {"id": point.segment_from_node},
            {"id": point.segment_to_node},
        ],
        "road_segments": [
            {
                "id": point.segment_id,
                "from": point.segment_from_node,
                "to": point.segment_to_node,
                "length_km": point.segment_length_km,
                "allowed_modes": ["walk", "taxi"],
                "one_way": False,
            }
        ],
    }

    connected = connect_facility_access_to_network(network, point)

    assert len(connected["nodes"]) == 3
    assert all(node["id"] != point.route_node_id for node in network["nodes"])
    assert all(edge["id"] != point.segment_id for edge in connected["road_segments"])
    assert sum(edge["length_km"] for edge in connected["road_segments"]) == pytest.approx(
        point.segment_length_km
    )
    route = find_shortest_path(connected, point.segment_from_node, point.route_node_id)
    assert route["node_ids"][-1] == point.route_node_id
    assert route["distance_km"] == pytest.approx(point.segment_length_km * 0.5)


def test_one_way_frontage_segment_keeps_its_original_direction():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_04_19")
    point = replace(point, fraction_along_segment=0.25)
    network = {
        "nodes": [
            {"id": point.segment_from_node},
            {"id": point.segment_to_node},
        ],
        "road_segments": [
            {
                "id": point.segment_id,
                "from": point.segment_from_node,
                "to": point.segment_to_node,
                "length_km": 1.0,
                "allowed_modes": ["walk"],
                "one_way": True,
            }
        ],
    }

    connected = connect_facility_access_to_network(network, point)

    forward = find_shortest_path(connected, point.segment_from_node, point.route_node_id)
    assert forward["distance_km"] == pytest.approx(0.25)
    with pytest.raises(RouteNotFoundError, match="No route"):
        find_shortest_path(connected, point.segment_to_node, point.route_node_id)


def test_network_edge_must_match_the_resolved_frontage_snapshot():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_04_19")
    network = {
        "nodes": [{"id": point.segment_from_node}, {"id": point.segment_to_node}],
        "road_segments": [
            {
                "id": point.segment_id,
                "from": point.segment_to_node,
                "to": point.segment_from_node,
                "length_km": point.segment_length_km,
                "allowed_modes": ["walk"],
                "one_way": False,
            }
        ],
    }

    with pytest.raises(FacilityAccessError, match="no longer matches"):
        connect_facility_access_to_network(network, point)


def test_unknown_facility_id_is_rejected():
    with pytest.raises(FacilityAccessError, match="Unknown central-city facility ID"):
        resolve_paradise_facility_access_point(ROOT, "unknown_facility")


def test_end_to_end_facility_route_uses_the_unified_metropolitan_graph():
    point = resolve_paradise_facility_access_point(ROOT, "paradise_poi_04_19")

    result = find_paradise_route_to_facility(
        ROOT,
        point.segment_from_node,
        point.facility_id,
        mode="walk",
    )

    assert result["node_ids"][-1] == point.route_node_id
    assert result["destination"]["facility_id"] == point.facility_id
    assert "شماتیک" in result["arrival_guidance_fa"]
    assert result["access_geometry_status"] == "schematic_estimate_not_surveyed"
