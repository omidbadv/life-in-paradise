"""Resolve central Paradise facilities to their schematic street-frontage access points.

The legacy places catalogue stores each facility's block ID and street address.
This module joins those records to the matching block frontage and road segment,
then creates a temporary virtual routing node on that segment. The result is a
planning-level frontage anchor, not a surveyed building-door coordinate.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping

from .street_network import find_shortest_path, load_paradise_street_network


class FacilityAccessError(ValueError):
    """Raised when a facility cannot be resolved to one valid street frontage."""


PLACES_FILE = Path("data/world/cities/paradise_places.json")
CORE_STREET_GRAPH_FILE = Path("data/world/cities/paradise_street_graph.json")
MASTERPLAN_FILE = Path("data/world/cities/paradise_metropolis_masterplan.json")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FacilityAccessError(f"Unable to read facility-access data: {path}") from exc
    if not isinstance(value, dict):
        raise FacilityAccessError(f"Expected a JSON object in {path}")
    return value


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FacilityAccessError(f"{field} must be a non-empty string")
    return value.strip()


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FacilityAccessError(f"{field} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise FacilityAccessError(f"{field} must be a finite number")
    return result


@dataclass(frozen=True)
class FacilityAccessPoint:
    """A virtual route destination on the road frontage assigned to a facility.

    Coordinates are supplied in both the detailed core's local frame and the
    metropolitan frame used by the unified street graph. The location is
    intentionally marked schematic because source POI coordinates are block
    centroids, not surveyed building entrances.
    """

    facility_id: str
    name_fa: str
    name_en: str
    category: str
    district_id: str
    block_id: str
    street_id: str
    street_name_fa: str
    street_name_en: str
    building_number: int
    postal_code: str
    frontage_side: str
    frontage_number_from: int | None
    frontage_number_to: int | None
    building_number_in_frontage_range: bool
    position_method: str
    placement_quality: str
    source_coordinate_system: str
    source_x_km: float
    source_y_km: float
    coordinate_system: str
    metropolitan_x_km: float
    metropolitan_y_km: float

    @property
    def local_coordinate_system(self) -> str:
        """Compatibility alias for the coordinate frame of source_x/source_y."""
        return self.source_coordinate_system

    @property
    def core_x_km(self) -> float:
        """Compatibility alias retained for the original central-core resolver."""
        return self.source_x_km

    @property
    def core_y_km(self) -> float:
        """Compatibility alias retained for the original central-core resolver."""
        return self.source_y_km
    segment_id: str
    segment_from_node: str
    segment_to_node: str
    segment_length_km: float
    fraction_along_segment: float
    step_free_entrance_design: bool
    accessibility_status: str

    @property
    def route_node_id(self) -> str:
        """Stable virtual node ID used when splitting the road graph."""
        return f"facility_access_{self.facility_id}"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation, including stable compatibility keys."""
        return {
            **asdict(self),
            "local_coordinate_system": self.source_coordinate_system,
            "core_x_km": self.source_x_km,
            "core_y_km": self.source_y_km,
            "route_node_id": self.route_node_id,
        }


def _resolve_one_facility(
    facility: Mapping[str, Any],
    blocks: Mapping[str, Mapping[str, Any]],
    junctions: Mapping[str, Mapping[str, Any]],
    roads: list[Mapping[str, Any]],
    streets: Mapping[str, Mapping[str, Any]],
    transform: Mapping[str, Any],
) -> FacilityAccessPoint:
    facility_id = _required_text(facility.get("id"), "facility.id")
    name_fa = _required_text(facility.get("name"), f"{facility_id}.name")
    name_en = _required_text(facility.get("en"), f"{facility_id}.en")
    category = _required_text(facility.get("category"), f"{facility_id}.category")
    district_id = _required_text(facility.get("district_id"), f"{facility_id}.district_id")
    block_id = _required_text(facility.get("block_id"), f"{facility_id}.block_id")

    address = facility.get("address")
    if not isinstance(address, Mapping):
        raise FacilityAccessError(f"{facility_id} has no structured street address")
    street_id = _required_text(address.get("street_id"), f"{facility_id}.address.street_id")
    street_record = streets.get(street_id)
    if street_record is None:
        raise FacilityAccessError(f"{facility_id} refers to unknown street {street_id!r}")

    block = blocks.get(block_id)
    if block is None:
        raise FacilityAccessError(f"{facility_id} refers to unknown block {block_id!r}")
    corner_ids = block.get("corner_junctions")
    frontages = block.get("frontages")
    if not isinstance(corner_ids, list) or len(corner_ids) != 4:
        raise FacilityAccessError(f"Block {block_id} must have exactly four corner junctions")
    if not isinstance(frontages, list):
        raise FacilityAccessError(f"Block {block_id} has no frontage list")

    matching_frontages = [
        frontage for frontage in frontages
        if isinstance(frontage, Mapping) and frontage.get("street_id") == street_id
    ]
    if len(matching_frontages) != 1:
        raise FacilityAccessError(
            f"{facility_id} must match exactly one frontage for {street_id}; "
            f"found {len(matching_frontages)}"
        )
    frontage = matching_frontages[0]
    side = _required_text(frontage.get("side"), f"{facility_id}.frontage.side")
    if side not in {"north", "south", "east", "west"}:
        raise FacilityAccessError(f"{facility_id} has unsupported frontage side {side!r}")

    matching_roads = [
        road for road in roads
        if road.get("street_id") == street_id
        and road.get("from") in corner_ids
        and road.get("to") in corner_ids
    ]
    if len(matching_roads) != 1:
        raise FacilityAccessError(
            f"{facility_id} must match exactly one road segment on {street_id}; "
            f"found {len(matching_roads)}"
        )
    road = matching_roads[0]
    segment_id = _required_text(road.get("id"), f"{facility_id}.segment.id")
    road_from = _required_text(road.get("from"), f"{segment_id}.from")
    road_to = _required_text(road.get("to"), f"{segment_id}.to")
    segment_length = _finite_number(road.get("length_km"), f"{segment_id}.length_km")
    if segment_length <= 0:
        raise FacilityAccessError(f"{segment_id} must have positive length")

    try:
        endpoint_records = [junctions[node_id] for node_id in corner_ids]
    except KeyError as exc:
        raise FacilityAccessError(
            f"Block {block_id} refers to an unknown corner junction {exc.args[0]!r}"
        ) from exc

    axis = "x" if side in {"north", "south"} else "y"
    fixed_axis = "y" if axis == "x" else "x"
    fixed_values = [float(record[fixed_axis]) for record in endpoint_records]
    boundary_value = max(fixed_values) if side in {"north", "east"} else min(fixed_values)
    frontage_endpoints = [
        record for record in endpoint_records
        if math.isclose(float(record[fixed_axis]), boundary_value, abs_tol=1e-7)
    ]
    if len(frontage_endpoints) != 2:
        raise FacilityAccessError(
            f"Could not identify exactly two {side} frontage endpoints for {block_id}"
        )

    low_endpoint, high_endpoint = sorted(
        frontage_endpoints,
        key=lambda record: float(record[axis]),
    )
    low_id = _required_text(low_endpoint.get("id"), f"{block_id}.frontage.low_node")
    high_id = _required_text(high_endpoint.get("id"), f"{block_id}.frontage.high_node")
    if {road_from, road_to} != {low_id, high_id}:
        raise FacilityAccessError(
            f"Road {segment_id} does not connect the two endpoints of "
            f"{facility_id}'s {side} frontage"
        )

    building_number = address.get("building_number")
    if type(building_number) is not int or building_number < 0:
        raise FacilityAccessError(f"{facility_id}.address.building_number must be a non-negative integer")
    number_from = frontage.get("from_number")
    number_to = frontage.get("to_number")
    if type(number_from) is not int or type(number_to) is not int or number_to <= number_from:
        raise FacilityAccessError(f"{facility_id} has an invalid frontage number range")

    number_matches = number_from <= building_number <= number_to
    if number_matches:
        fraction_low_to_high = (building_number - number_from) / (number_to - number_from)
        position_method = "address_range_interpolation_schematic"
    else:
        # Many legacy POI building numbers do not match the later reserved
        # frontage ranges. Do not extrapolate outside the block: use its centre.
        fraction_low_to_high = 0.5
        position_method = "frontage_midpoint_fallback_schematic"

    low_value = float(low_endpoint[axis])
    high_value = float(high_endpoint[axis])
    x_km = (
        low_value + (high_value - low_value) * fraction_low_to_high
        if axis == "x"
        else float(low_endpoint["x"])
    )
    y_km = (
        low_value + (high_value - low_value) * fraction_low_to_high
        if axis == "y"
        else float(low_endpoint["y"])
    )
    fraction_along_segment = (
        fraction_low_to_high
        if road_from == low_id
        else 1.0 - fraction_low_to_high
    )

    scale = _finite_number(transform.get("scale"), "central_core.frame_transform.scale")
    translate_x = _finite_number(
        transform.get("translate_x_km"),
        "central_core.frame_transform.translate_x_km",
    )
    translate_y = _finite_number(
        transform.get("translate_y_km"),
        "central_core.frame_transform.translate_y_km",
    )
    metropolitan_x = x_km * scale + translate_x
    metropolitan_y = y_km * scale + translate_y

    access_design = facility.get("access_design")
    if not isinstance(access_design, Mapping):
        access_design = {}
    step_free_design = access_design.get("step_free_entrance") is True
    return FacilityAccessPoint(
        facility_id=facility_id,
        name_fa=name_fa,
        name_en=name_en,
        category=category,
        district_id=district_id,
        block_id=block_id,
        street_id=street_id,
        street_name_fa=str(address.get("street_name") or street_record.get("name") or street_id),
        street_name_en=str(street_record.get("en") or street_id),
        building_number=building_number,
        postal_code=str(address.get("postal_code") or ""),
        frontage_side=side,
        frontage_number_from=number_from,
        frontage_number_to=number_to,
        building_number_in_frontage_range=number_matches,
        position_method=position_method,
        placement_quality="schematic_estimate_not_surveyed",
        source_coordinate_system="paradise_street_graph_local_km",
        source_x_km=x_km,
        source_y_km=y_km,
        coordinate_system="paradise_metropolitan_street_graph_km",
        metropolitan_x_km=metropolitan_x,
        metropolitan_y_km=metropolitan_y,
        segment_id=segment_id,
        segment_from_node=road_from,
        segment_to_node=road_to,
        segment_length_km=segment_length,
        fraction_along_segment=fraction_along_segment,
        step_free_entrance_design=step_free_design,
        accessibility_status="design_requirement_not_a_physical_audit",
    )


def load_paradise_facility_access_points(
    repository_root: str | Path,
) -> list[FacilityAccessPoint]:
    """Resolve every legacy central-city place to its block's street frontage.

    The current places catalogue contains 1,000 facilities in the detailed
    central core. All coordinates are schematic. Facility source coordinates
    are block centroids; entrance anchors are derived from block frontages and
    street addresses, never presented as surveyed door coordinates.
    """
    root = Path(repository_root).expanduser().resolve()
    places = _read_json(root / PLACES_FILE)
    core = _read_json(root / CORE_STREET_GRAPH_FILE)
    master = _read_json(root / MASTERPLAN_FILE)

    facilities = places.get("facilities")
    if not isinstance(facilities, list):
        raise FacilityAccessError("The places catalogue must contain a facilities list")

    blocks_list = core.get("blocks")
    junctions_list = core.get("junctions")
    roads = core.get("road_segments")
    streets_list = core.get("street_registry")
    if not all(isinstance(value, list) for value in (blocks_list, junctions_list, roads, streets_list)):
        raise FacilityAccessError("The central street graph is missing blocks, junctions, roads, or streets")

    blocks = {item.get("id"): item for item in blocks_list if isinstance(item, Mapping)}
    junctions = {item.get("id"): item for item in junctions_list if isinstance(item, Mapping)}
    streets = {item.get("id"): item for item in streets_list if isinstance(item, Mapping)}
    transform_root = master.get("central_core", {}).get("frame_transform", {})
    transform = transform_root.get("transform") if isinstance(transform_root, Mapping) else None
    if not isinstance(transform, Mapping):
        raise FacilityAccessError("Masterplan is missing the central-core coordinate transform")

    results = [
        _resolve_one_facility(
            facility, blocks, junctions, roads, streets, transform
        )
        for facility in facilities
        if isinstance(facility, Mapping)
    ]
    if len(results) != len(facilities):
        raise FacilityAccessError("The places catalogue contains a malformed facility record")
    if len({item.facility_id for item in results}) != len(results):
        raise FacilityAccessError("The places catalogue contains duplicate facility IDs")
    return sorted(results, key=lambda item: item.facility_id)


def resolve_paradise_facility_access_point(
    repository_root: str | Path,
    facility_id: str,
) -> FacilityAccessPoint:
    """Resolve one facility by its stable POI ID."""
    key = _required_text(facility_id, "facility_id")
    for item in load_paradise_facility_access_points(repository_root):
        if item.facility_id == key:
            return item
    raise FacilityAccessError(f"Unknown central-city facility ID: {key}")


def connect_facility_access_to_network(
    network: Mapping[str, Any],
    access_point: FacilityAccessPoint,
) -> dict[str, Any]:
    """Return a network copy with the frontage segment split at a virtual POI node.

    The original road edge is replaced with two segments whose lengths preserve
    its total length and directionality. The new node represents the street
    frontage destination, not a surveyed building doorway.
    """
    if not isinstance(network, Mapping):
        raise FacilityAccessError("network must be a mapping")
    nodes = network.get("nodes")
    roads = network.get("road_segments")
    if not isinstance(nodes, list) or not isinstance(roads, list):
        raise FacilityAccessError("network must contain nodes and road_segments lists")

    virtual_id = access_point.route_node_id
    if any(isinstance(node, Mapping) and node.get("id") == virtual_id for node in nodes):
        raise FacilityAccessError(f"Virtual access node already exists: {virtual_id}")

    matches = [
        edge for edge in roads
        if isinstance(edge, Mapping) and edge.get("id") == access_point.segment_id
    ]
    if len(matches) != 1:
        raise FacilityAccessError(
            f"Expected one network edge for {access_point.segment_id}; found {len(matches)}"
        )
    original = dict(matches[0])
    if (
        original.get("from") != access_point.segment_from_node
        or original.get("to") != access_point.segment_to_node
    ):
        raise FacilityAccessError(
            f"Network edge {access_point.segment_id} no longer matches the access-point snapshot"
        )

    fraction = access_point.fraction_along_segment
    if not 0.0 <= fraction <= 1.0:
        raise FacilityAccessError("fraction_along_segment must be between zero and one")
    length = _finite_number(original.get("length_km"), f"{access_point.segment_id}.length_km")
    first_length = length * fraction
    second_length = length - first_length

    virtual_node = {
        "id": virtual_id,
        "name": f"دسترسی خیابانی {access_point.name_fa}",
        "name_en": f"Street access for {access_point.name_en}",
        "node_type": "facility_frontage_access_point",
        "facility_id": access_point.facility_id,
        "facility_category": access_point.category,
        "street_id": access_point.street_id,
        "building_number": access_point.building_number,
        "x": access_point.metropolitan_x_km,
        "y": access_point.metropolitan_y_km,
        "placement_quality": access_point.placement_quality,
    }
    first_edge = {
        **original,
        "id": f"{access_point.segment_id}__to__{virtual_id}",
        "to": virtual_id,
        "length_km": first_length,
        "source_segment_id": access_point.segment_id,
        "link_type": "facility_frontage_split",
    }
    second_edge = {
        **original,
        "id": f"{virtual_id}__to__{access_point.segment_id}",
        "from": virtual_id,
        "length_km": second_length,
        "source_segment_id": access_point.segment_id,
        "link_type": "facility_frontage_split",
    }

    updated_network = dict(network)
    updated_network["nodes"] = [*nodes, virtual_node]
    updated_network["road_segments"] = [
        dict(edge) for edge in roads if edge.get("id") != access_point.segment_id
    ] + [first_edge, second_edge]
    updated_network["facility_access_point"] = access_point.to_dict()
    return updated_network


def find_paradise_route_to_facility(
    repository_root: str | Path,
    start_node_id: str,
    facility_id: str,
    *,
    mode: str | list[str] = "walk",
) -> dict[str, Any]:
    """Route through the unified street graph to a facility's frontage anchor."""
    access_point = resolve_paradise_facility_access_point(repository_root, facility_id)
    network = load_paradise_street_network(repository_root)
    routed_network = connect_facility_access_to_network(network, access_point)
    route = find_shortest_path(
        routed_network,
        _required_text(start_node_id, "start_node_id"),
        access_point.route_node_id,
        mode=mode,
    )
    return {
        **route,
        "destination": access_point.to_dict(),
        "arrival_guidance_fa": (
            f"به نقطه دسترسی خیابانی {access_point.name_fa} در نمای "
            f"{access_point.street_name_fa}، پلاک {access_point.building_number} رسیدید. "
            "موقعیت ورودی شماتیک است و نقشه‌برداری واقعی نشده است."
        ),
        "arrival_guidance_en": (
            f"Reached the street-frontage access point for {access_point.name_en} "
            f"on {access_point.street_name_en}, building {access_point.building_number}. "
            "This is a schematic access anchor, not a surveyed entrance."
        ),
        "access_geometry_status": access_point.placement_quality,
    }
