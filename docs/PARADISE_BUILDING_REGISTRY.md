# Paradise Building and Facility Registry | رجیستری ساختمان‌ها و تأسیسات پردیس

## Purpose

The registry provides one stable lookup layer over the preserved central-place catalogue and the procedurally generated capital-facility catalogue. It combines:

- 1,000 preserved legacy central places.
- 16,939 deterministic citywide capital facilities.
- 17,939 total facility records across all 48 municipal districts.

A record is not automatically assumed to be a walk-in building. Parks and civic squares are marked as open spaces, bus stops and taxi stands as transit nodes, and utility/depot facilities as infrastructure sites. Actual buildings receive a stable building ID.
Legacy residential apartments are classified as private residential buildings by default; a source-level `public_access` value, when present, overrides that default. This keeps residential access separate from public visitor access.

## Python API

Load the registry:

```python
from pathlib import Path
from life_in_paradise.world import load_paradise_building_registry

root = Path(__file__).resolve().parents[1]
registry = load_paradise_building_registry(root)

print(registry.summary())
```

Look up a source facility ID or its stable registry record ID:

```python
record = registry.get("paradise_capital_facility_000001")
print(record.building_id)
print(record.name_fa)
print(record.street_name_fa, record.building_number)
print(record.indoor_template_type)
```

Search with exact category, district, asset type, supported indoor template, or a case-insensitive substring:

```python
hospitals = registry.search(category="general_hospital", limit=100)
public_shops = registry.search(
    functional_type="commercial",
    municipal_district_id="paradise_municipal_district_15",
    public_only=True,
    limit=100,
)
```

`registry.buildings` contains only walk-in building assets. `registry.sites` contains open spaces, transit nodes and infrastructure sites. `registry.summary()` reports source, asset-kind, functional-type and template counts.

## Street access

Each record carries a `FacilityAccessPoint` with:

- A stable virtual route-node ID based on the source facility ID.
- The block, street, frontage segment and endpoint junction IDs.
- Coordinates in the source coordinate frame and the unified metropolitan frame.
- The original road-segment length and the position fraction along that segment.
- An explicit placement method and accuracy label.
- A design-level step-free entrance flag, clearly distinguished from a physical accessibility audit.

Legacy central places use the resolver described in [Facility-to-street access](FACILITY_BUILDING_ACCESS.md): the 290 addresses that match their reserved frontage number ranges are interpolated along the frontage; the other 710 use a labelled frontage midpoint.

Generated citywide facilities use the road frontage assigned by the generator. For local-street districts, the stored local frontage road-segment ID is checked against the facility's block and street. For the two central-core host districts, the block and street are resolved against the central-core road graph. All 16,939 generated-facility anchors currently use a labelled frontage midpoint; their generated building numbers are not treated as surveyed parcel positions.

The resolver validates every source frontage against the unified road graph. It does not create roads or alter the stored city graph.

## Routing to a registered facility

```python
from life_in_paradise.world import (
    find_paradise_route_to_building,
    load_paradise_building_registry,
)
from life_in_paradise.world.street_network import load_paradise_street_network

registry = load_paradise_building_registry(root)
network = load_paradise_street_network(root)

record = registry.get("paradise_capital_facility_000001")
route = find_paradise_route_to_building(
    root,
    start_node_id="paradise_hub_01",
    building_or_facility_id=record.facility_id,
    registry=registry,
    network=network,
    mode="walk",
)

for node_id in route["node_ids"]:
    print(node_id)
print(route["arrival_guidance_fa"])
```

The route helper creates a copy of the network and splits the destination's frontage segment at the virtual facility node. It preserves the source segment's total length, direction and allowed modes. Pass a previously loaded registry and network from a running game session to avoid rebuilding large static catalogues for every lookup.

## Indoor template assignment

The registry only assigns an indoor template when an existing illustrative template is a reasonable starting point:

| Template | Example categories |
|---|---|
| `home` | residential |
| `hospital` | general hospital, specialist hospital, selected healthcare categories |
| `shopping_mall` | shopping mall, commercial centre, legacy shopping |
| `office` | government, public service, district hall, selected office categories |

All other categories retain `indoor_template_type=None` and `indoor_template_status="not_yet_assigned"`. This avoids pretending that a bus stop, park, stadium, school, or utility plant can use one of the four existing sample floor plans without a dedicated design.

The current templates remain illustrative game layouts, not surveyed interior plans. Registry membership does not by itself instantiate a building interior or start an indoor session.

## Street-to-interior visits

Buildings with a supported template can be connected to the indoor session engine through `BuildingVisitSession`, exported from `life_in_paradise.world`.

The bridge requires a completed outdoor route before entry. The outdoor movement controller plans and traverses the route; it must call `complete_outdoor_route(route, arrived_at_node_id=current_street_node_id)` only after reaching the destination's route node, passing the current node ID reported by the movement controller. The bridge then loads the assigned home, hospital, shopping-mall, or office sample, replaces its template identity with the selected registry record's building identity, and starts an indoor session.

Public buildings allow visitor entry. Private residences require an explicit `authorized=True` decision from the ownership/access-control system. Non-building sites and buildings without an assigned template cannot be entered through this API.

On exit, the player is returned to the same schematic street-access node used for entry. The current model does not yet represent multiple independently surveyed exterior doors, save-game restoration, or actual surveyed indoor geometry. See [Indoor Building Navigation](INDOOR_NAVIGATION.md#street-to-interior-visit-bridge) for the API example and lifecycle.

## Data and accuracy boundaries

- The 1,000 legacy POIs and 16,939 generated facilities retain their original source IDs.
- New registry IDs are deterministic derivatives of those IDs; the source catalogues are not modified.
- Generated facility access points use the road segment already assigned to their block frontage, or the matching core-block frontage for central-core records.
- Every access point is marked `schematic_estimate_not_surveyed`; a frontage point is not a measured building door.
- The generated facility catalogue declares accessibility features as design requirements. The registry does not claim that a physical site has been built or audited.
- Facility and building records are generated in memory from the authoritative source data. This module does not write or overwrite source JSON.
- The registry does not yet create parcel footprints, exact building footprints, indoor floor plans for all 158 categories, persistent player occupancy, NPC populations, or an automatic transition from the street-frontage node into an interior session.

## Tests

Run:

```bash
pytest -q tests/test_building_registry.py tests/test_facility_access.py
```

Tests cover all 17,939 records, unique IDs, 48-district coverage, local and central frontage resolution, asset classification, template assignment, deterministic search, graph integration and facility routing.
