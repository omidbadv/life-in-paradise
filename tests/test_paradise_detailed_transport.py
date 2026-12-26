from pathlib import Path

import pytest

from life_in_paradise.world import load_paradise_detailed_transport

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def detailed():
    return load_paradise_detailed_transport(ROOT)


def test_detailed_transport_preserves_original_city_and_transit_inventory(detailed):
    preserved = detailed["preservation"]
    assert preserved["municipal_districts"] == 48
    assert preserved["central_neighborhoods"] == 50
    assert preserved["existing_high_capacity_lines"] == 38
    assert preserved["existing_high_capacity_stations"] == 722
    assert preserved["existing_city_bus_stops"] == 2600
    assert preserved["existing_stop_ids_preserved"] is True
    assert preserved["existing_line_ids_preserved"] is True


def test_all_existing_bus_stops_snap_to_named_street_segments(detailed):
    anchors = detailed["bus_stop_registry"]
    assert len(anchors) == 2600
    assert len({row["facility_id"] for row in anchors}) == 2600
    assert all(row["street_segment_id"] and row["street_name"] for row in anchors)
    assert all(row["walking_access_distance_km"] >= 0 for row in anchors)
    assert detailed["street_graph"]["road_segment_count"] >= 22000


def test_city_bus_routes_have_ordered_stop_to_stop_paths(detailed):
    routes = detailed["city_bus_lines"]
    assert len(routes) == 300
    served = {stop_id for route in routes for stop_id in route["stop_ids"]}
    assert len(served) == 2600
    for route in routes:
        assert len(route["stop_ids"]) >= 2
        assert route["outbound"]["street_traversals"]
        assert route["inbound"]["street_traversals"]
        assert route["outbound"]["geometry_status"] == "street_by_street_path_on_existing_connected_street_graph"
        assert route["outbound"]["route_length_km"] > 0
        assert route["schedule"]["peak_fleet_total"] >= 1


def test_high_capacity_surface_lines_and_rail_have_correct_alignment_types(detailed):
    lines = detailed["high_capacity_lines"]
    assert len(lines) == 38
    by_service = {}
    for row in lines:
        by_service[row["service"]] = by_service.get(row["service"], 0) + 1
        assert row["station_count"] >= 2
        assert row["station_sections"]
        assert row["schedule"]["headway_min"]["peak"] > 0
        if row["service"] in {"tram", "brt"}:
            assert row["alignment_type"] == "surface_street_running_transit"
            assert row["street_segment_ids"]
        else:
            assert row["alignment_type"] == "dedicated_rail_guideway_reference"
    assert by_service == {"metro": 12, "tram": 8, "brt": 12, "commuter_rail": 6}


def test_regional_and_local_service_inventory_has_planned_schedules(detailed):
    assert len(detailed["regional_rail_lines"]) == 10
    assert len(detailed["urban_minibus_lines"]) == 48
    assert len(detailed["tourist_bus_lines"]) == 12
    assert len(detailed["electric_bus_lines"]) == 36
    assert len(detailed["regional_bus_lines"]) == 208
    assert len(detailed["vapur_lines"]) == 14
    for collection in (
        "regional_rail_lines", "urban_minibus_lines", "tourist_bus_lines",
        "electric_bus_lines", "regional_bus_lines", "vapur_lines",
    ):
        assert all(row["schedule"]["peak_fleet_total"] >= 1 for row in detailed[collection])
        assert all(row["schedule"]["cycle_time_min"] > 0 for row in detailed[collection])


def test_every_public_transport_line_has_a_schedule_and_fleet(detailed):
    summary = detailed["operating_plan"]
    assert summary["scheduled_line_count"] == 666
    assert summary["peak_fleet_total"] >= summary["peak_vehicles_in_service"]
    assert summary["reserve_vehicles"] > 0
    assert summary["fleet_by_profile"]
    for key in (
        "high_capacity_lines", "regional_rail_lines", "city_bus_lines",
        "electric_bus_lines", "urban_minibus_lines", "tourist_bus_lines",
        "regional_bus_lines", "vapur_lines",
    ):
        assert all(row["schedule"]["line_id"] == row["id"] for row in detailed[key])


def test_regional_road_and_rail_geometry_is_explicitly_bounded(detailed):
    assert detailed["geometry_boundary"]["engineering_status"].startswith("internal game-world")
    assert all(row["road_edge_ids"] for row in detailed["regional_bus_lines"])
    assert all(row["alignment_type"].startswith("dedicated_") for row in detailed["regional_rail_lines"])
