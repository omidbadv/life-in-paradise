import json
from pathlib import Path

import pytest

from life_in_paradise.world import (
    BuildingRegistryError,
    connect_facility_access_to_network,
    find_paradise_route_to_building,
    load_paradise_building_registry,
)
from life_in_paradise.world.street_network import load_paradise_street_network


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def registry():
    return load_paradise_building_registry(ROOT)


def test_registry_combines_legacy_and_generated_catalogues_without_losing_records(registry):
    summary = registry.summary()

    assert len(registry) == 17939
    assert summary["total_records"] == 17939
    assert summary["source_catalogs"] == {
        "capital_facilities": 16939,
        "legacy_core_places": 1000,
    }
    assert summary["municipal_district_count"] == 48
    assert summary["building_count"] == len(registry.buildings)
    assert summary["site_count"] == len(registry.sites)
    assert summary["building_count"] + summary["site_count"] == 17939
    assert len({item.facility_id for item in registry}) == 17939
    assert len({item.record_id for item in registry}) == 17939


def test_registry_has_stable_lookups_and_json_compatible_records(registry):
    record = registry.get("paradise_capital_facility_000001")

    assert registry.get(record.record_id) is record
    assert record.facility_id == "paradise_capital_facility_000001"
    assert record.record_id.startswith("paradise_")
    json.dumps(record.to_dict(), ensure_ascii=False)


def test_all_generated_records_have_a_route_anchor_in_the_citywide_graph(registry):
    generated = [item for item in registry if item.source_catalog == "capital_facilities"]

    assert len(generated) == 16939
    assert all(item.route_access.placement_quality == "schematic_estimate_not_surveyed" for item in generated)
    assert all(item.route_access.fraction_along_segment == pytest.approx(0.5) for item in generated)
    assert all(item.route_access.segment_id for item in generated)
    assert all(item.route_node_id == f"facility_access_{item.facility_id}" for item in generated)


def test_generated_local_and_central_facilities_use_their_own_street_graph_layers(registry):
    local = next(
        item for item in registry
        if item.source_catalog == "capital_facilities"
        and item.route_access.position_method == "generated_local_facility_frontage_midpoint_schematic"
    )
    central = next(
        item for item in registry
        if item.source_catalog == "capital_facilities"
        and item.route_access.position_method == "generated_central_facility_frontage_midpoint_schematic"
    )

    assert local.route_access.segment_id.startswith("paradise_local_rs_")
    assert local.route_access.source_coordinate_system == "paradise_metropolitan_street_graph_km"
    assert local.municipal_district_id not in {
        "paradise_municipal_district_15",
        "paradise_municipal_district_16",
    }
    assert central.route_access.segment_id.startswith("paradise_rs_")
    assert central.route_access.source_coordinate_system == "paradise_street_graph_local_km"
    assert central.municipal_district_id in {
        "paradise_municipal_district_15",
        "paradise_municipal_district_16",
    }


def test_residential_buildings_are_private_assets_not_public_facilities(registry):
    home = registry.search(category="residential", limit=1)[0]

    assert home.asset_kind == "building"
    assert home.functional_type == "residential"
    assert home.indoor_template_type == "home"
    assert home.public_access is False


def test_registry_does_not_misclassify_parks_or_transit_stops_as_buildings(registry):
    park = registry.search(category="public_park", limit=1)[0]
    bus_stop = registry.search(category="city_bus_stop", limit=1)[0]
    legacy_park = registry.search(category="park", limit=1)[0]
    legacy_taxi = registry.search(category="taxi", limit=1)[0]

    assert park.asset_kind == "open_space"
    assert bus_stop.asset_kind == "transit_node"
    assert legacy_park.asset_kind == "open_space"
    assert legacy_taxi.asset_kind == "transit_node"
    assert park.building_id is None
    assert bus_stop.building_id is None


def test_indoor_templates_are_only_assigned_to_supported_sample_building_types(registry):
    home = registry.search(category="residential", indoor_template_type="home", limit=1)[0]
    hospital = registry.search(category="general_hospital", indoor_template_type="hospital", limit=1)[0]
    mall = registry.search(category="shopping_mall", indoor_template_type="shopping_mall", limit=1)[0]
    office = registry.search(category="municipal_district_hall", indoor_template_type="office", limit=1)[0]

    assert home.indoor_template_status == "sample_template_available"
    assert hospital.indoor_template_status == "sample_template_available"
    assert mall.indoor_template_status == "sample_template_available"
    assert office.indoor_template_status == "sample_template_available"

    unsupported = next(item for item in registry if item.category == "primary_school")
    assert unsupported.indoor_template_type is None
    assert unsupported.indoor_template_status == "not_yet_assigned"


def test_registry_search_is_deterministic_and_public_only_excludes_restricted_sites(registry):
    public_detention = registry.search(category="detention_and_rehabilitation_center", public_only=True)
    all_detention = registry.search(category="detention_and_rehabilitation_center")

    assert public_detention == []
    assert len(all_detention) == 8
    assert all(not item.public_access for item in all_detention)
    assert registry.search(query="پارک", limit=10) == registry.search(query="پارک", limit=10)
    with pytest.raises(BuildingRegistryError, match="between 1 and 1000"):
        registry.search(limit=0)


def test_registry_routes_to_local_and_central_generated_facilities(registry):
    network = load_paradise_street_network(ROOT)
    records = [
        next(
            item for item in registry
            if item.source_catalog == "capital_facilities"
            and item.route_access.position_method == method
            and item.asset_kind == "building"
        )
        for method in (
            "generated_local_facility_frontage_midpoint_schematic",
            "generated_central_facility_frontage_midpoint_schematic",
        )
    ]

    for record in records:
        routed = connect_facility_access_to_network(network, record.route_access)
        route = find_paradise_route_to_building(
            ROOT,
            record.route_access.segment_from_node,
            record.facility_id,
            registry=registry,
            network=network,
        )
        assert routed["nodes"][-1]["id"] == record.route_node_id
        assert route["node_ids"][-1] == record.route_node_id
        assert route["destination"]["facility_id"] == record.facility_id
        assert route["access_geometry_status"] == "schematic_estimate_not_surveyed"


def test_registry_has_complete_functional_type_and_asset_kind_counts(registry):
    summary = registry.summary()

    assert summary["functional_types"]
    assert summary["asset_kinds"]["building"] > 0
    assert summary["asset_kinds"]["open_space"] > 0
    assert summary["asset_kinds"]["transit_node"] > 0
    assert summary["asset_kinds"]["infrastructure_site"] > 0
    assert summary["indoor_templates"]["unassigned"] > 0
