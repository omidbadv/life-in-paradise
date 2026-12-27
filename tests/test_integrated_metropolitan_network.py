import json
from pathlib import Path

import pytest

from life_in_paradise.world import (
    find_paradise_destination_by_address,
    find_paradise_route_to_destination,
    load_paradise_integrated_metropolitan_network,
)

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def network():
    return load_paradise_integrated_metropolitan_network(ROOT)


def test_integrated_graph_contains_all_sources_and_preserves_the_plan(network):
    summary = network["summary"]
    assert summary["settlement_count"] == 765
    assert summary["satellite_city_count"] == 60
    assert summary["township_count"] == 100
    assert summary["new_village_count"] == 600
    assert summary["legacy_village_count"] == 5
    assert summary["settlement_access_connector_count"] == 765
    assert summary["regional_corridor_edge_count"] == 828
    assert summary["local_settlement_junction_count"] == 24530
    assert summary["local_settlement_road_segment_count"] == 40855
    assert summary["regional_transit_line_count"] == 216
    assert summary["road_connected_component_count"] == 1
    assert summary["non_road_transit_node_count"] == 2
    assert set(summary["non_road_transit_node_ids"]) == {
        "paradise_portal_3_west",
        "paradise_portal_3_east",
    }
    assert summary["metropolitan_area_km2_preserved"] == 5300
    assert summary["outer_periphery_area_km2_preserved"] == 3500
    assert summary["main_city_area_km2_preserved"] == 1800
    assert summary["municipal_district_count_preserved"] == 48
    assert summary["central_neighbourhood_count_preserved"] == 50
    assert network["preservation"]["capital_street_graph_modified"] is False
    assert network["preservation"]["metropolitan_area_increased"] is False


def test_eight_existing_capital_hubs_are_reused_not_duplicated(network):
    assert network["summary"]["shared_existing_capital_hub_count"] == 8
    assert len(network["node_by_id"]) == network["summary"]["total_node_count"]
    for node_id in (
        "paradise_hub_21",
        "paradise_hub_45",
        "paradise_hub_48",
        "paradise_hub_40",
        "paradise_hub_28",
        "paradise_hub_04",
        "paradise_hub_01",
        "paradise_hub_13",
    ):
        assert node_id in network["node_by_id"]


def test_all_765_local_grid_entrances_are_attached(network):
    connectors = network["access_connectors_by_settlement"]
    road_ids = set(network["road_by_id"])
    node_ids = set(network["node_by_id"])
    assert len(connectors) == 765
    for settlement_id, connector in connectors.items():
        assert connector["to_node_id"] in node_ids
        assert connector["from_node_id"] in node_ids
        assert connector["id"] in road_ids
        assert connector["length_km"] > 0
        settlement = network["settlements_by_id"][settlement_id]
        assert connector["to_node_id"] == settlement["gateway_node_id"]


def test_every_regional_transit_leg_uses_a_preserved_stop_node(network):
    node_ids = set(network["node_by_id"])
    assert len(network["transit_lines"]) == 216
    assert network["summary"]["all_216_transit_services_have_stop_to_stop_legs"] is True
    assert network["transit_legs"]
    for line in network["transit_lines"]:
        assert len(line["stop_ids"]) >= 2
        assert all(stop_id in node_ids for stop_id in line["stop_ids"])
        assert len(line["leg_ids"]) == len(line["stop_ids"]) - 1
    assert any(row["mode"] == "commuter_rail" for row in network["transit_lines"])
    assert any(row["mode"] == "rural_minibus" for row in network["transit_lines"])


def test_city_to_all_four_settlement_types_is_routable(network):
    origin = "paradise_hub_03"
    groups = {
        "satellite_city": next(row for row in network["settlements"] if row["settlement_tier"] == "satellite_city"),
        "township": next(row for row in network["settlements"] if row["settlement_tier"] == "township"),
        "village": next(row for row in network["settlements"] if row["settlement_tier"] == "village"),
        "legacy_village": next(row for row in network["settlements"] if row["legacy"]),
    }
    for settlement in groups.values():
        route = find_paradise_route_to_destination(
            network, origin, settlement["gateway_node_id"], mode="road"
        )
        assert route["route_status"] == "connected"
        assert route["node_ids"][0] == origin
        assert route["node_ids"][-1] == settlement["gateway_node_id"]
        assert route["distance_km"] > 0
        assert len(route["edge_ids"]) == len(route["node_ids"]) - 1


def test_facility_address_lookup_and_end_to_end_route_reach_the_building(network):
    destination = next(
        row for row in network["destinations_by_id"].values()
        if row["destination_type"] == "facility" and row.get("facility_id")
    )
    address = destination["street_address"]
    resolved = find_paradise_destination_by_address(
        network,
        destination["settlement_id"],
        address["street_name"],
        address["house_number"],
    )
    assert resolved["facility_id"] == destination["facility_id"]
    route = find_paradise_route_to_destination(
        network, "paradise_hub_03", destination["destination_id"], mode="road"
    )
    assert route["route_status"] == "connected_to_street_address"
    assert route["destination_id"] == destination["destination_id"]
    assert route["street_address"]["house_number"] > 0
    assert route["distance_km"] > route["street_distance_km"]
    assert route["final_pedestrian_access_m"] >= 0
    assert route["steps"][-1]["kind"] == "final_pedestrian_access"
    assert any(step["source_graph"] == "periphery_corridor_geometry" for step in route["steps"])
    assert any(step["source_graph"] == "periphery_local_street_geometry" for step in route["steps"])


def test_building_parcel_and_facility_ids_resolve_to_routeable_destinations(network):
    summary = network["summary"]
    assert summary["routeable_building_count"] == 196060
    assert summary["routeable_parcel_count"] == 196060
    assert summary["growth_reserve_zone_count"] == 760
    assert summary["growth_reserve_block_count"] == 25900
    assert summary["growth_reserve_road_segment_count"] == 58440
    assert summary["growth_reserve_population_capacity"] > 0
    assert summary["routeable_facility_count"] == 20867
    assert summary["address_lookup_count"] > 90000
    facility = next(
        item for item in network["destinations_by_id"].values()
        if item["destination_type"] == "facility"
    )
    assert facility["building_id"] in network["destinations_by_id"]
    assert facility["parcel_id"] in network["destinations_by_id"]
    assert facility["facility_id"] in network["destinations_by_id"]


def test_source_regional_ids_are_preserved():
    regional = read(ROOT / "data/world/cities/paradise_periphery_network.json")
    assert len({row["id"] for row in regional["node_registry"]}) == 776
    assert len({row["id"] for row in regional["road_edges"]}) == 828
    assert len({row["id"] for row in regional["transit_routes"]}) == 216

def test_growth_reserves_have_complete_unique_street_parcel_building_and_capacity_layers(network):
    growth = network["growth_reserves"]
    assert growth["summary"]["growth_zone_count"] == 760
    assert growth["summary"]["growth_block_count"] == 25900
    assert growth["summary"]["growth_road_segment_count"] == 58440
    assert growth["summary"]["growth_access_connector_count"] == 760
    assert growth["summary"]["growth_parcel_count"] == 103600
    assert growth["summary"]["growth_building_count"] == 103600
    assert growth["summary"]["all_growth_precincts_non_overlapping"] is True
    assert growth["summary"]["all_growth_precincts_connected_to_existing_settlement_graph"] is True
    assert sum(growth["summary"]["reserved_growth_area_km2_by_tier"].values()) == pytest.approx(1286.76)
    assert growth["summary"]["total_additional_residential_population_capacity"] > 0
    assert len({row["id"] for row in growth["parcels"]}) == 103600
    assert len({row["id"] for row in growth["buildings"]}) == 103600
    assert all(row["frontage_road_id"] in network["road_by_id"] for row in growth["buildings"])
    assert all(row["street_address"]["street_name"] for row in growth["buildings"])
    assert all(row["street_address"]["house_number"] > 0 for row in growth["buildings"])
    assert all(row["access_connector_id"] in network["road_by_id"] for row in growth["zones"])
