from pathlib import Path

import pytest

from life_in_paradise.world import (
    find_paradise_multimodal_destination_by_address,
    find_paradise_multimodal_route,
    load_paradise_integrated_multimodal_network,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def multimodal():
    return load_paradise_integrated_multimodal_network(ROOT)


def test_multimodal_network_contains_all_existing_city_and_regional_services(multimodal):
    summary = multimodal["summary"]
    assert summary["urban_high_capacity_station_count"] == 722
    assert summary["city_bus_stop_count"] == 2600
    assert summary["vapur_pier_count"] == 20
    assert summary["urban_high_capacity_line_count"] == 38
    assert summary["city_bus_line_count"] == 300
    assert summary["electric_bus_line_count"] == 36
    assert summary["urban_minibus_line_count"] == 48
    assert summary["tourist_bus_line_count"] == 12
    assert summary["regional_transit_line_count"] == 216
    assert summary["vapur_line_count"] == 14
    assert summary["total_transit_service_line_count"] >= 600
    assert summary["all_service_edges_have_valid_endpoints"] is True
    assert summary["transit_service_edge_count"] > 0
    assert summary["walking_access_and_transfer_edge_count"] > 0
    assert summary["regional_gateway_pedestrian_access_count"] == 8


def test_high_capacity_stations_have_walk_access_and_adjacent_service_edges(multimodal):
    line = next(
        row for row in multimodal["service_edges"]
        if row["mode"] in {"metro", "tram", "brt", "commuter_rail"}
    )
    assert line["from"] in multimodal["node_by_id"]
    assert line["to"] in multimodal["node_by_id"]
    assert line["ride_time_min"] > 0
    assert line["expected_wait_min"] > 0


def test_route_between_two_stations_uses_a_named_transit_line(multimodal):
    line_id = next(
        line_id for line_id, stops in multimodal["line_stop_sequences"].items()
        if line_id and len(stops) >= 3
        and next((edge for edge in multimodal["service_edges"] if edge["line_id"] == line_id), None)
        and next((edge["mode"] for edge in multimodal["service_edges"] if edge["line_id"] == line_id), "") == "metro"
    )
    stops = multimodal["line_stop_sequences"][line_id]
    route = find_paradise_multimodal_route(multimodal, stops[0], stops[-1])
    assert route["route_status"] == "connected_multimodal_route"
    assert route["boardings"] >= 1
    assert route["line_ids"]
    assert set(route["line_ids"]) <= set(multimodal["service_line_ids"])
    assert any(step["kind"] == "transit" for step in route["steps"])
    assert route["duration_min"] >= route["in_vehicle_duration_min"]


def test_address_lookup_and_capital_to_growth_building_route_are_screen_reader_ready(multimodal):
    integrated = multimodal["integrated_network"]
    destination = next(
        row for row in integrated["destinations_by_id"].values()
        if row["destination_id"].startswith("growth_building_")
    )
    address = destination["street_address"]
    resolved = find_paradise_multimodal_destination_by_address(
        multimodal,
        destination["settlement_id"],
        address["street_name"],
        address["house_number"],
    )
    assert resolved["destination_id"] == destination["destination_id"]
    route = find_paradise_multimodal_route(
        multimodal, "paradise_hub_03", destination["destination_id"]
    )
    assert route["route_status"] == "connected_multimodal_route"
    assert route["screen_reader_ready"] is True
    assert route["steps"]
    assert route["destination_name"] == destination["name"]
