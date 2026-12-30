import json
from pathlib import Path

import pytest

from life_in_paradise.indoor_navigation import IndoorNavigationError

from life_in_paradise.world import (
    BuildingVisitSession,
    BuildingVisitSessionError,
    load_paradise_building_registry,
)
from life_in_paradise.world.street_network import load_paradise_street_network


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def registry():
    return load_paradise_building_registry(ROOT)


@pytest.fixture(scope="module")
def network():
    return load_paradise_street_network(ROOT)


def _public_hospital(registry):
    return next(
        record for record in registry
        if record.asset_kind == "building"
        and record.public_access
        and record.indoor_template_type == "hospital"
    )


def _visit_for(record, registry, network, *, language="fa"):
    visit = BuildingVisitSession(
        ROOT,
        record.route_access.segment_from_node,
        language=language,
        registry=registry,
        network=network,
    )
    route = visit.plan_route_to(record.facility_id)
    return visit, route


def test_outdoor_arrival_must_be_confirmed_before_entering(registry, network):
    record = _public_hospital(registry)
    visit, route = _visit_for(record, registry, network)

    with pytest.raises(BuildingVisitSessionError, match="confirm the completed route"):
        visit.enter()

    arrival = visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)

    assert arrival["facility_id"] == record.facility_id
    assert arrival["exterior_node_id"] == record.route_node_id
    assert arrival["access_geometry_status"] == "schematic_estimate_not_surveyed"
    assert visit.current_exterior_node_id == record.route_node_id


def test_movement_controller_must_report_the_exact_arrival_anchor(registry, network):
    record = _public_hospital(registry)
    visit, route = _visit_for(record, registry, network)

    with pytest.raises(BuildingVisitSessionError, match="has not reported arrival"):
        visit.complete_outdoor_route(
            route,
            arrived_at_node_id=route["node_ids"][0],
        )

    arrival = visit.complete_outdoor_route(
        route,
        arrived_at_node_id=record.route_node_id,
    )
    assert arrival["exterior_node_id"] == record.route_node_id


def test_public_building_visit_uses_real_record_identity_and_returns_to_same_anchor(registry, network):
    record = _public_hospital(registry)
    visit, route = _visit_for(record, registry, network)
    visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)

    entered = visit.enter()

    assert visit.is_inside is True
    assert entered["facility_id"] == record.facility_id
    assert entered["building_id"] == record.building_id
    assert entered["building_name"] == record.name_fa
    assert entered["indoor_template_type"] == "hospital"
    assert entered["access_geometry_status"] == "schematic_estimate_not_surveyed"
    assert entered["access_notice_fa"]

    current = visit.look()
    assert current["building_id"] == record.building_id
    assert visit.go_to("laboratory")["destination_node"] == "laboratory"

    with pytest.raises(BuildingVisitSessionError, match="Return to the entrance"):
        visit.exit()

    visit.go_to("main_entrance")
    snapshot = visit.snapshot()
    json.dumps(snapshot, ensure_ascii=False)
    assert snapshot["location_mode"] == "inside"
    assert snapshot["facility_id"] == record.facility_id

    exited = visit.exit()
    assert visit.is_inside is False
    assert exited["facility_id"] == record.facility_id
    assert exited["exterior_node_id"] == record.route_node_id
    assert visit.snapshot()["location_mode"] == "outside"


def test_private_residential_building_requires_explicit_authorization(registry, network):
    home = next(
        record for record in registry
        if record.asset_kind == "building"
        and record.category == "residential"
        and record.indoor_template_type == "home"
        and not record.public_access
    )
    visit, route = _visit_for(home, registry, network)
    visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)

    with pytest.raises(BuildingVisitSessionError, match="is private"):
        visit.enter()

    entered = visit.enter(authorized=True)
    assert entered["indoor_template_type"] == "home"
    assert visit.is_inside is True


def test_visit_bridge_rejects_sites_and_buildings_without_indoor_templates(registry, network):
    park = registry.search(category="public_park", limit=1)[0]
    visit = BuildingVisitSession(
        ROOT,
        park.route_access.segment_from_node,
        registry=registry,
        network=network,
    )
    with pytest.raises(BuildingVisitSessionError, match="not a walk-in building"):
        visit.plan_route_to(park.facility_id)

    unsupported = next(record for record in registry if record.category == "primary_school")
    visit = BuildingVisitSession(
        ROOT,
        unsupported.route_access.segment_from_node,
        registry=registry,
        network=network,
    )
    with pytest.raises(BuildingVisitSessionError, match="No indoor template is assigned"):
        visit.plan_route_to(unsupported.facility_id)


def test_completed_route_must_match_pending_destination_and_path(registry, network):
    first = _public_hospital(registry)
    second = next(
        record for record in registry
        if record.asset_kind == "building"
        and record.public_access
        and record.indoor_template_type == "office"
    )
    visit, route = _visit_for(first, registry, network)

    wrong_route = dict(route)
    wrong_route["destination"] = dict(route["destination"])
    wrong_route["destination"]["facility_id"] = second.facility_id
    with pytest.raises(BuildingVisitSessionError, match="does not match"):
        visit.complete_outdoor_route(wrong_route, arrived_at_node_id=first.route_node_id)

    confirmed = visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)
    assert confirmed["facility_id"] == first.facility_id


def test_pending_route_is_protected_from_caller_mutation(registry, network):
    record = _public_hospital(registry)
    visit, route = _visit_for(record, registry, network)

    route["node_ids"][-2] = "tampered-intermediate-node"
    with pytest.raises(BuildingVisitSessionError, match="does not match"):
        visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)


def test_door_state_and_snapshot_survive_the_indoor_visit(registry, network):
    record = _public_hospital(registry)
    visit, route = _visit_for(record, registry, network)
    visit.complete_outdoor_route(route, arrived_at_node_id=record.route_node_id)
    visit.enter()

    closed = visit.close_door("vestibule")
    assert closed["is_open"] is False
    snapshot = visit.snapshot()
    assert snapshot["closed_doors"] == [["main_entrance", "vestibule"]]
    json.dumps(snapshot, ensure_ascii=False)

    with pytest.raises(IndoorNavigationError):
        visit.go_to("laboratory")

    visit.open_door("vestibule")
    visit.go_to("laboratory")
    visit.go_to("main_entrance")
    visit.exit()
