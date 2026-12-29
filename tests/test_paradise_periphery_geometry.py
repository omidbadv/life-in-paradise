import json
from collections import defaultdict, deque
from pathlib import Path

import pytest

from life_in_paradise.world import load_paradise_periphery_geometry

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def geometry():
    return load_paradise_periphery_geometry(ROOT)


def polygon_area(points):
    return abs(sum(
        points[i][0] * points[(i + 1) % len(points)][1]
        - points[(i + 1) % len(points)][0] * points[i][1]
        for i in range(len(points))
    ) / 2)


def point_inside(point, polygon):
    x, y = point
    hit = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def test_all_765_settlements_receive_detailed_geometry(geometry):
    counts = geometry["settlement_counts"]
    assert counts == {
        "satellite_cities": 60,
        "townships": 100,
        "new_villages": 600,
        "legacy_villages": 5,
        "total": 765,
    }
    assert len(geometry["settlements"]) == 765
    assert len(geometry["settlement_core_polygons"]) == 765
    assert len({row["settlement_id"] for row in geometry["settlements"]}) == 765
    assert geometry["summary"]["all_settlement_cores_non_overlapping"] is True
    assert geometry["summary"]["overlapping_settlement_cores"] == 0


def test_exact_local_grid_counts_and_geometry_profiles(geometry):
    assert len(geometry["junctions"]) == 24530
    assert len(geometry["road_segments"]) == 40855
    assert len(geometry["access_connectors"]) == 765
    assert len(geometry["blocks"]) == 17090
    assert len(geometry["parcels"]) == 92460
    assert len(geometry["buildings"]) == 92460
    assert geometry["summary"]["facility_site_count"] == 20867
    assert geometry["summary"]["facility_building_count"] == 20867


def test_each_local_settlement_grid_is_connected_and_has_a_regional_access_link(geometry):
    nodes_by_settlement = defaultdict(set)
    roads_by_settlement = defaultdict(list)
    for node in geometry["junctions"]:
        nodes_by_settlement[node["settlement_id"]].add(node["id"])
    for road in geometry["road_segments"]:
        roads_by_settlement[road["settlement_id"]].append(road)

    access_by_settlement = {row["settlement_id"]: row for row in geometry["access_connectors"]}
    assert len(access_by_settlement) == 765
    for settlement_id, nodes in nodes_by_settlement.items():
        adjacency = defaultdict(set)
        for road in roads_by_settlement[settlement_id]:
            assert road["from"] in nodes and road["to"] in nodes
            adjacency[road["from"]].add(road["to"])
            adjacency[road["to"]].add(road["from"])
        start = next(iter(nodes))
        seen, queue = {start}, deque([start])
        while queue:
            current = queue.popleft()
            for neighbour in adjacency[current] - seen:
                seen.add(neighbour)
                queue.append(neighbour)
        assert seen == nodes, settlement_id
        connector = access_by_settlement[settlement_id]
        assert connector["to_node_id"] in nodes
        assert connector["from_node_id"]
        assert connector["length_km"] > 0


def test_roads_blocks_parcels_and_building_footprints_are_geometrically_valid(geometry):
    road_ids = {row["id"] for row in geometry["road_segments"]}
    block_by_id = {row["id"]: row for row in geometry["blocks"]}
    parcel_by_id = {row["id"]: row for row in geometry["parcels"]}
    building_by_id = {row["id"]: row for row in geometry["buildings"]}

    for block in geometry["blocks"]:
        assert len(block["polygon"]) == 4
        assert block["area_km2"] > 0
        assert len(block["frontages"]) == 4
        assert set(block["frontages"].values()) <= road_ids

    for parcel in geometry["parcels"]:
        assert parcel["block_id"] in block_by_id
        assert len(parcel["polygon"]) == 4
        assert parcel["area_m2"] > 0
        assert parcel["frontage_road_id"] in road_ids
        assert parcel["address"]["street_name"]
        assert parcel["address"]["house_number"] > 0

    for building in geometry["buildings"]:
        assert building["parcel_id"] in parcel_by_id
        parcel = parcel_by_id[building["parcel_id"]]
        assert parcel["building_id"] == building["id"]
        assert len(building["footprint_polygon"]) == 4
        assert building["footprint_area_m2"] > 0
        assert building["storeys"] >= 1
        for corner in building["footprint_polygon"]:
            assert point_inside(corner, parcel["polygon"]) or any(
                abs(corner[axis] - vertex[axis]) < 1e-6
                for vertex in parcel["polygon"] for axis in (0, 1)
            )


def test_every_facility_is_assigned_to_one_named_building_and_address(geometry):
    facilities = geometry["facilities"]
    sites = geometry["facility_sites"]
    assert len(facilities) == len(sites) == 20867
    site_by_id = {row["facility_id"]: row for row in sites}
    assert len(site_by_id) == 20867
    for facility in facilities:
        geometry_ref = facility["geometry"]
        site = site_by_id[facility["id"]]
        assert geometry_ref["building_id"] == site["building_id"]
        assert geometry_ref["parcel_id"] == site["parcel_id"]
        assert geometry_ref["street_name"]
        assert geometry_ref["house_number"] > 0
        assert site["access_road_segment_id"]


def test_addresses_are_unique_per_street_frontage(geometry):
    addresses = [
        (row["frontage_road_id"], row["address"]["house_number"])
        for row in geometry["parcels"]
    ]
    assert len(addresses) == len(set(addresses))


def test_city_township_and_village_area_budgets_remain_unchanged(geometry):
    reserve = geometry["summary"]["reserved_growth_area_km2_by_tier"]
    core = geometry["summary"]["detailed_core_area_km2_by_tier"]
    assert core["satellite_city"] == 60.0
    assert core["township"] == 26.04
    assert core["village"] == 7.2
    assert core["legacy_village"] == 0.06
    assert reserve == {
        "satellite_city": 840.0,
        "township": 273.96,
        "village": 172.8,
    }
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    assert source["land_area_budget"]["outer_periphery_budget_total_km2"] == 3500
    assert source["land_area_budget"]["total_metropolitan_region_accounted_km2"] == 5300


def test_original_settlement_ids_names_centroids_parentage_and_legacy_villages_are_preserved(geometry):
    source = read(ROOT / "data/world/cities/paradise_metropolitan_periphery.json")
    atlas = read(ROOT / "data/world/atlas.json")
    originals = {
        row["id"]: row for key in ("satellite_cities", "townships", "villages")
        for row in source[key]
    }
    generated = {row["settlement_id"]: row for row in geometry["settlements"]}
    assert set(originals) <= set(generated)
    for settlement_id, row in originals.items():
        actual = generated[settlement_id]
        assert actual["name"] == row["name"]
        assert actual["preserved_centroid_km"] == row["centroid_km"]
        assert actual["parent_satellite_city_id"] == row.get("parent_satellite_city_id")
        assert actual["parent_township_id"] == row.get("parent_township_id")
        assert actual["sector_id"] == row.get("sector_id")

    legacy_names = {
        row["id"]: row["name"] for row in atlas["villages"]
        if row["id"] in {f"village_0{i}" for i in range(1, 6)}
    }
    generated_legacy = {
        row["settlement_id"]: row["name"] for row in geometry["settlements"] if row["legacy"]
    }
    assert generated_legacy == legacy_names
    assert len(atlas["villages"]) == 50


def test_legacy_villages_connect_to_existing_citywide_hubs_without_rewriting_the_city_graph(geometry):
    legacy_ids = {f"village_0{i}" for i in range(1, 6)}
    legacy_connectors = [
        row for row in geometry["access_connectors"]
        if row["settlement_id"] in legacy_ids
    ]
    assert len(legacy_connectors) == 5
    assert all(row["connector_type"] == "legacy_village_to_existing_citywide_hub" for row in legacy_connectors)
    assert all(row["status"] == "planned_schematic_access_connector_not_new_capital_road" for row in legacy_connectors)
    assert all(row["length_km"] > 0 for row in legacy_connectors)
    assert geometry["preservation"]["capital_street_graph_modified"] is False


def test_public_buildings_and_local_roads_are_accessible(geometry):
    assert geometry["accessibility"]["step_free_public_buildings"] is True
    assert geometry["accessibility"]["tactile_wayfinding"] is True
    assert geometry["accessibility"]["audible_crossing_signals"] is True
    public_buildings = [row for row in geometry["buildings"] if row["facility_id"]]
    assert public_buildings
    assert all(row["accessibility"]["step_free_public_entrance"] for row in public_buildings)
    assert all(row["accessibility"]["screen_reader_information"] for row in public_buildings)
    assert all(row["accessible_crossing"] and row["tactile_crossing"] for row in geometry["road_segments"])


def test_local_street_and_block_references_are_unique_and_named(geometry):
    street_ids = [row["id"] for row in geometry["street_registry"]]
    junction_ids = [row["id"] for row in geometry["junctions"]]
    road_ids = [row["id"] for row in geometry["road_segments"]]
    assert len(street_ids) == len(set(street_ids))
    assert len(junction_ids) == len(set(junction_ids))
    assert len(road_ids) == len(set(road_ids))
    assert all(row["name"] and row["name_en"] for row in geometry["street_registry"])
    assert all(row["street_id"] in set(street_ids) for row in geometry["road_segments"])


def test_compact_cores_are_game_routable_but_growth_reserves_are_not_misrepresented_as_mapped(geometry):
    assert geometry["status"] == "generated_routable_local_cores_with_reserved_growth_areas"
    assert geometry["geometry_boundary"]["detailed_geometry_scope"] == (
        "compact_non_overlapping_local_core_for_every_periphery_settlement"
    )
    assert geometry["geometry_boundary"]["survey_status"] == (
        "fictional_game_geometry_not_legal_cadastre_or_construction_survey"
    )
    assert geometry["preservation"]["original_land_area_budgets_modified"] is False


def test_city_and_township_neighbourhoods_cover_core_blocks_parcels_and_buildings(geometry):
    registry = geometry["neighborhood_registry"]
    cities = [row for row in registry if row["settlement_tier"] == "satellite_city"]
    townships = [row for row in registry if row["settlement_tier"] == "township"]
    assert len(cities) == 60 * 24
    assert len(townships) == 100 * 8
    neighbourhood_ids = {row["id"] for row in registry}
    city_township_ids = {
        row["settlement_id"] for row in geometry["settlements"]
        if row["settlement_tier"] in {"satellite_city", "township"}
    }
    blocks = [row for row in geometry["blocks"] if row["settlement_id"] in city_township_ids]
    parcels = [row for row in geometry["parcels"] if row["settlement_id"] in city_township_ids]
    buildings = [row for row in geometry["buildings"] if row["settlement_id"] in city_township_ids]
    assert blocks and parcels and buildings
    assert all(row["local_neighborhood_id"] in neighbourhood_ids for row in blocks)
    assert all(row["address"]["local_neighborhood_id"] in neighbourhood_ids for row in parcels)
    assert all(row["local_neighborhood_id"] in neighbourhood_ids for row in buildings)
    for settlement in geometry["settlements"]:
        if settlement["settlement_tier"] in {"satellite_city", "township"}:
            assert settlement["local_neighborhood_count"] == (24 if settlement["settlement_tier"] == "satellite_city" else 8)
