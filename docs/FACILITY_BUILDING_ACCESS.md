# Paradise Facility Street Access | دسترسی خیابانی به تأسیسات پردیس

## Purpose

The central-city places catalogue contains stable facility IDs, district IDs, block IDs, street IDs, and building numbers. This module resolves each facility to the street frontage assigned to its block and inserts a temporary virtual destination into the unified metropolitan street graph.

The result bridges the existing central POI catalogue and the routable street graph. It is a planning-level street-frontage anchor; it is not a surveyed building entrance or a claim about a constructed doorway.

## Data sources

- `data/world/cities/paradise_places.json`: 1,000 named central facilities and their addresses.
- `data/world/cities/paradise_street_graph.json`: central block corners, frontage assignments, named streets, junctions, and road segments.
- `data/world/cities/paradise_metropolis_masterplan.json`: the transform from the central-core coordinate frame into the metropolitan street-graph coordinate frame.
- `load_paradise_street_network()`: the unified graph that includes the metropolitan backbone, local-street shards, and transformed central core.

## Resolution rules

For each facility, the resolver:

1. Looks up the facility's `block_id` and `address.street_id`.
2. Finds exactly one frontage on that block assigned to the facility's street.
3. Finds exactly one existing road segment connecting the two corner junctions of that frontage.
4. Uses the building number to interpolate along the frontage only when the number falls inside the frontage's reserved range.
5. Falls back to the frontage midpoint when the legacy building number does not fit the reserved frontage range.
6. Transforms the resulting point from the detailed central-core grid into the metropolitan street-graph coordinate system.

The validation snapshot found that all 1,000 legacy places have one matching block, one matching street frontage, and one matching frontage road segment. Only 290 of the 1,000 building numbers fall within the reserved number range of that block frontage. The remaining 710 are therefore placed at the frontage midpoint and carry an explicit fallback status. This avoids extrapolating a mismatched address beyond its block.

All 1,000 source `location` values match their block centroids. They are not treated as exact door coordinates.

## Python API

Load the access-point catalogue:

```python
from pathlib import Path
from life_in_paradise.world import load_paradise_facility_access_points

root = Path(__file__).resolve().parents[1]
access_points = load_paradise_facility_access_points(root)

print(len(access_points))  # 1000
```

Resolve one facility:

```python
from life_in_paradise.world import resolve_paradise_facility_access_point

access = resolve_paradise_facility_access_point(
    root,
    "paradise_poi_04_19",
)

print(access.street_name_fa)
print(access.segment_id)
print(access.position_method)
print(access.route_node_id)
```

Route to that facility through the unified street graph:

```python
from life_in_paradise.world import find_paradise_route_to_facility

route = find_paradise_route_to_facility(
    root,
    start_node_id="paradise_j_023",
    facility_id="paradise_poi_04_19",
    mode="walk",
)

for node_id in route["node_ids"]:
    print(node_id)

print(route["arrival_guidance_fa"])
```

The route helper creates a graph copy and splits the matched road segment into two pieces at the virtual access node. Their lengths sum to the original road segment length; the original one-way or two-way setting and allowed travel modes are preserved. The repository's stored street graph is not mutated.

## Coordinate and accuracy contract

Every `FacilityAccessPoint` includes:

- Original facility, district, block, street, building number, and postal code IDs.
- The matching frontage side and its reserved number range.
- The selected road segment and its endpoint junction IDs.
- The fraction along the original directed road segment.
- Coordinates in both the local central-core and metropolitan coordinate frames.
- `position_method` and `placement_quality`.
- The entrance accessibility design flag and an explicit status that this is a design requirement, not a physical accessibility audit.

`placement_quality` is always `schematic_estimate_not_surveyed`. The frontage point is suitable for planning and route integration tests, but not for real-world pedestrian guidance. The legacy POI coordinates identify block centroids; the data does not yet contain parcel footprints or surveyed door locations.

The unified graph is a schematic game-planning graph. Route results should be described as in-world simulation guidance, not turn-by-turn instructions for real streets.

## Scope boundary

This module resolves the 1,000 central-city facilities already stored in the legacy places catalogue. It does not yet instantiate all 16,939 new citywide capital facilities, assign indoor floor-plan templates to every facility category, persist a player's building session, or add a CLI command for routing to arbitrary facility IDs. Those are follow-on tasks.

The indoor templates in [Indoor Building Navigation](INDOOR_NAVIGATION.md) remain illustrative. A future building-instance layer can bind selected facility categories to templates while keeping the original facility IDs and frontage anchors authoritative.

## Tests

Run:

```bash
pytest -q tests/test_facility_access.py
```

The tests cover full-catalogue resolution, exact address-range interpolation, midpoint fallback, local-to-metropolitan coordinate transforms, graph splitting, one-way edge preservation, invalid snapshots, unknown IDs, and an end-to-end route through the unified metropolitan graph.
