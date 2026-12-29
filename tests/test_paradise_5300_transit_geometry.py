from pathlib import Path

import pytest

from life_in_paradise.world import (
    find_paradise_multimodal_route,
    load_paradise_5300_transit_geometry,
    load_paradise_integrated_multimodal_network,
    load_paradise_street_network,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def expansion_geometry():
    return load_paradise_5300_transit_geometry(ROOT)


@pytest.fixture(scope="module")
def street_network():
    return load_paradise_street_network(ROOT)


@pytest.fixture(scope="module")
def multimodal():
    return load_paradise_integrated_multimodal_network(ROOT)


def test_sixteen_new_district_hubs_extend_the_preserved_street_graph(expansion_geometry, street_network):
    assert len(expansion_geometry["district_hubs"]) == 16
    assert len(expansion_geometry["district_access_connectors"]) == 16
    nodes = {row["id"]: row for row in street_network["nodes"]}
    roads = {row["id"]: row for row in street_network["road_segments"]}
    for index, hub in enumerate(expansion_geometry["district_hubs"], start=49):
        assert hub["id"] == f"paradise_hub_{index:02d}"
        assert hub["district_id"] == f"paradise_municipal_district_{index}"
        assert hub["id"] in nodes
        assert {"step_free_access", "audible_wayfinding", "tactile_wayfinding",
                "screen_reader_information"} <= set(hub["accessibility"])
        edge = roads[f"paradise_5300_district_access_{index:02d}"]
        assert edge["from"] in nodes and edge["to"] == hub["id"]
        assert {"road", "bus", "walk"} <= set(edge["allowed_modes"])
        assert edge["length_km"] > 0


def test_all_twenty_four_new_mode_lines_have_connected_road_corridors_and_snapped_stations(
    expansion_geometry, street_network
):
    lines = expansion_geometry["high_capacity_routes"]
    stations = expansion_geometry["station_registry"]
    road_ids = {row["id"] for row in street_network["road_segments"]}
    node_ids = {row["id"] for row in street_network["nodes"]}
    assert len(lines) == 24
    assert len(stations) == 424
    assert expansion_geometry["summary"]["mode_line_counts"] == {
        "metrobus": 12, "lrt": 8, "monorail": 4
    }
    assert len({row["id"] for row in stations}) == len(stations)

    station_by_id = {row["id"]: row for row in stations}
    for line in lines:
        assert line["mode"] in {"metrobus", "lrt", "monorail"}
        assert line["geometry_status"] == "connected_schematic_corridor_on_integrated_city_street_graph"
        assert len(line["station_ids"]) == line["station_count"]
        assert len(line["node_path"]) == len(line["edge_path"]) + 1
        assert all(node_id in node_ids for node_id in line["node_path"])
        assert all(edge_id in road_ids for edge_id in line["edge_path"])
        length_bands = {"metrobus": (28, 46), "lrt": (26, 38), "monorail": (24, 36)}
        low, high = length_bands[line["mode"]]
        assert low <= line["route_length_km"] <= high
        assert line["schedule"]["peak_fleet_total"] >= line["schedule"]["peak_vehicles_in_service"] >= 1
        assert line["schedule"]["headway_min"]["peak"] == line["schedule"]["peak_headway_min"]
        assert line["schedule"]["average_operating_speed_kmh"] > 0
        for station_id in line["station_ids"]:
            station = station_by_id[station_id]
            assert station["line_id"] == line["id"]
            assert station["source_segment_id"] in road_ids
            assert 0 <= station["segment_fraction"] <= 1
            assert station["geometry_status"] == "schematic_station_snapped_to_connected_city_arterial"
            assert station["access_design"]["step_free_access"] is True
            assert station["access_design"]["audible_wayfinding"] is True
            assert station["access_design"]["screen_reader_information"] is True


def test_new_modes_are_present_in_the_integrated_passenger_graph_and_route_end_to_end(multimodal):
    summary = multimodal["summary"]
    assert summary["urban_high_capacity_station_count"] == 722
    assert summary["expansion_high_capacity_station_count"] == 424
    assert summary["total_high_capacity_station_count"] == 1146
    assert summary["urban_high_capacity_line_count"] == 38
    assert summary["expansion_high_capacity_line_count"] == 24
    assert summary["total_high_capacity_line_count"] == 62
    assert summary["expansion_district_hub_count"] == 16

    expected_lines = {f"METB{i:02d}" for i in range(1, 13)} | {f"LRT{i:02d}" for i in range(1, 9)} | {f"MR{i:02d}" for i in range(1, 5)}
    assert expected_lines <= set(multimodal["service_line_ids"])
    for line_id in expected_lines:
        stops = multimodal["line_stop_sequences"][line_id]
        assert len([row for row in multimodal["service_edges"] if row["line_id"] == line_id]) == len(stops) - 1

    for line_id in ("METB01", "LRT01", "MR01"):
        stops = multimodal["line_stop_sequences"][line_id]
        assert len(stops) >= 14
        line_edges = [row for row in multimodal["service_edges"] if row["line_id"] == line_id]
        assert len(line_edges) == len(stops) - 1
        assert all(row["from"] in multimodal["node_by_id"] and row["to"] in multimodal["node_by_id"]
                   for row in line_edges)
        assert all(row["mode"] == line_edges[0]["mode"] for row in line_edges)
        for station_id in stops:
            assert station_id in multimodal["node_by_id"]
            assert any(station_id in {edge["from"], edge["to"]} for edge in multimodal["access_edges"])
        route = find_paradise_multimodal_route(multimodal, stops[0], stops[-1])
        assert route["route_status"] == "connected_multimodal_route"
        assert route["line_ids"]
        assert route["boardings"] >= 1
        assert route["screen_reader_ready"] is True
