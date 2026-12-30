"""Build a stable registry of Paradise buildings and facility sites.

The registry joins the 1,000 preserved central places with the 16,939
procedurally generated capital facilities. Every record receives a stable
facility identifier and a schematic street-frontage access point. Parks,
transit stops, and utility sites are typed as sites rather than being falsely
described as walk-in buildings.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .capital_facilities import load_paradise_capital_facilities
from .facility_access import (
    FacilityAccessError,
    FacilityAccessPoint,
    connect_facility_access_to_network,
    load_paradise_facility_access_points,
)
from .local_streets import load_paradise_local_street_network
from .street_network import find_shortest_path, load_paradise_street_network


class BuildingRegistryError(ValueError):
    """Raised when a building or facility registry cannot be validated."""


CORE_STREET_GRAPH_FILE = Path("data/world/cities/paradise_street_graph.json")
MASTERPLAN_FILE = Path("data/world/cities/paradise_metropolis_masterplan.json")

_GROUP_TO_FUNCTIONAL_TYPE = {
    "government_and_diplomacy": "administrative",
    "justice_safety_emergency": "safety_emergency",
    "healthcare": "healthcare",
    "education_research": "education_research",
    "culture_media_worship": "culture_media_worship",
    "sport_and_open_space": "recreation",
    "commerce_finance": "commercial",
    "mobility_and_logistics": "transport_logistics",
    "urban_utilities_environment": "utilities_environment",
    "tourism_and_social_support": "hospitality_social_support",
    "nightlife_and_social_life": "nightlife_social",
}

_LEGACY_CATEGORY_GROUP = {
    "government": "government_and_diplomacy",
    "public_service": "government_and_diplomacy",
    "police": "justice_safety_emergency",
    "emergency_service": "justice_safety_emergency",
    "healthcare": "healthcare",
    "pharmacy": "healthcare",
    "veterinary": "healthcare",
    "care": "healthcare",
    "school": "education_research",
    "childcare": "education_research",
    "library": "culture_media_worship",
    "culture": "culture_media_worship",
    "place_of_worship": "culture_media_worship",
    "sports": "sport_and_open_space",
    "park": "sport_and_open_space",
    "bank": "commerce_finance",
    "market": "commerce_finance",
    "shopping": "commerce_finance",
    "grocery": "commerce_finance",
    "bakery": "commerce_finance",
    "restaurant": "commerce_finance",
    "cafe": "commerce_finance",
    "workshop": "commerce_finance",
    "post_office": "commerce_finance",
    "taxi": "mobility_and_logistics",
    "transit": "mobility_and_logistics",
    "hotel": "tourism_and_social_support",
    "social_service": "tourism_and_social_support",
}

_OPEN_SPACE_CATEGORIES = {
    "public_park", "waterfront_park", "botanical_garden",
    "public_civic_square", "cemetery", "park",
}
_TRANSIT_NODE_CATEGORIES = {"city_bus_stop", "taxi_stand", "transit", "taxi"}
_INFRASTRUCTURE_SITE_CATEGORIES = {
    "water_treatment_plant", "wastewater_treatment_plant",
    "electricity_substation", "district_energy_plant",
    "waste_transfer_station", "waste_processing_plant",
    "data_center", "telecommunications_exchange",
    "water_reservoir_pump_station", "stormwater_pump_station",
    "emergency_supply_depot", "disaster_response_depot",
    "freight_logistics_depot", "intermodal_cargo_center",
    "electric_vehicle_service_yard", "municipal_bus_depot",
    "taxi_fleet_depot",
}
_INDOOR_TEMPLATE_BY_CATEGORY = {
    "residential": "home",
    "general_hospital": "hospital",
    "specialist_hospital": "hospital",
    "trauma_emergency_center": "hospital",
    "healthcare": "hospital",
    "shopping_mall": "shopping_mall",
    "commercial_center": "shopping_mall",
    "shopping": "shopping_mall",
    "government": "office",
    "public_service": "office",
    "municipal_district_hall": "office",
    "citizen_service_center": "office",
    "ministry_headquarters": "office",
    "national_agency": "office",
    "police": "office",
    "police_station": "office",
}


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BuildingRegistryError(f"Unable to read building-registry data: {path}") from exc
    if not isinstance(value, dict):
        raise BuildingRegistryError(f"Expected a JSON object in {path}")
    return value


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BuildingRegistryError(f"{field} must be a non-empty string")
    return value.strip()


def _site_kind(category: str, functional_type: str) -> str:
    if category in _OPEN_SPACE_CATEGORIES:
        return "open_space"
    if category in _TRANSIT_NODE_CATEGORIES:
        return "transit_node"
    if category in _INFRASTRUCTURE_SITE_CATEGORIES:
        return "infrastructure_site"
    if functional_type == "recreation" and category in {"public_park", "waterfront_park"}:
        return "open_space"
    return "building"


def _functional_type(category: str, category_group: str | None) -> str:
    if category_group:
        result = _GROUP_TO_FUNCTIONAL_TYPE.get(category_group)
        if result is None:
            raise BuildingRegistryError(f"Unknown facility category group: {category_group}")
        return result
    legacy_group = _LEGACY_CATEGORY_GROUP.get(category)
    if legacy_group is not None:
        return _GROUP_TO_FUNCTIONAL_TYPE[legacy_group]
    return "other_services"


def _accessibility_status(*, is_generated_design: bool) -> str:
    return (
        "design_requirement_not_a_physical_audit"
        if is_generated_design
        else "source_design_flag_not_a_physical_audit"
    )


@dataclass(frozen=True)
class BuildingRecord:
    """One addressable facility, building, open space, or infrastructure site."""

    record_id: str
    facility_id: str
    source_catalog: str
    name_fa: str
    name_en: str
    category: str
    category_group: str
    functional_type: str
    asset_kind: str
    indoor_template_type: str | None
    indoor_template_status: str
    municipal_district_id: str
    municipal_district_name: str
    neighborhood_district_id: str | None
    neighborhood_district_name: str | None
    urban_side: str | None
    block_id: str
    street_id: str
    street_name_fa: str
    street_name_en: str
    building_number: int
    postal_code: str
    operating_profile: str
    public_access: bool
    step_free_entrance_design: bool
    accessible_restroom_design: bool
    tactile_wayfinding_design: bool
    audio_wayfinding_design: bool
    screen_reader_information_design: bool
    emergency_audio_alerts_design: bool
    accessibility_status: str
    service_capacity_value: int | float | None
    service_capacity_unit: str | None
    nearest_transit_station_id: str | None
    nearest_transit_service: str | None
    nearest_transit_distance_km: float | None
    district_bus_interchange_id: str | None
    route_access: FacilityAccessPoint

    @property
    def building_id(self) -> str | None:
        """Return a building ID only for actual building assets."""
        return self.record_id if self.asset_kind == "building" else None

    @property
    def route_node_id(self) -> str:
        return self.route_access.route_node_id

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible record with its separate street-access model."""
        data = asdict(self)
        data["building_id"] = self.building_id
        data["route_node_id"] = self.route_node_id
        return data


class BuildingRegistry:
    """Indexed, deterministic collection of all known Paradise facility records."""

    def __init__(self, records: Iterable[BuildingRecord]) -> None:
        ordered = tuple(sorted(records, key=lambda item: item.facility_id))
        by_facility: dict[str, BuildingRecord] = {}
        by_record: dict[str, BuildingRecord] = {}
        for record in ordered:
            if record.facility_id in by_facility:
                raise BuildingRegistryError(f"Duplicate facility ID: {record.facility_id}")
            if record.record_id in by_record:
                raise BuildingRegistryError(f"Duplicate registry record ID: {record.record_id}")
            by_facility[record.facility_id] = record
            by_record[record.record_id] = record
        self.records = ordered
        self._by_facility_id = by_facility
        self._by_record_id = by_record

    def __len__(self) -> int:
        return len(self.records)

    def __iter__(self):
        return iter(self.records)

    @property
    def buildings(self) -> tuple[BuildingRecord, ...]:
        """Return only records whose asset kind is an actual building."""
        return tuple(item for item in self.records if item.asset_kind == "building")

    @property
    def sites(self) -> tuple[BuildingRecord, ...]:
        """Return open spaces, transit nodes, and infrastructure sites."""
        return tuple(item for item in self.records if item.asset_kind != "building")

    def get(self, identifier: str) -> BuildingRecord:
        """Look up by source facility ID or generated registry record ID."""
        key = _required_text(identifier, "identifier")
        record = self._by_facility_id.get(key) or self._by_record_id.get(key)
        if record is None:
            raise BuildingRegistryError(f"Unknown Paradise building/facility ID: {key}")
        return record

    def search(
        self,
        *,
        query: str | None = None,
        category: str | None = None,
        functional_type: str | None = None,
        municipal_district_id: str | None = None,
        asset_kind: str | None = None,
        indoor_template_type: str | None = None,
        public_only: bool = False,
        limit: int = 50,
    ) -> list[BuildingRecord]:
        """Filter records deterministically without fuzzy or ambiguous ID matching."""
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise BuildingRegistryError("limit must be an integer between 1 and 1000")
        folded_query = query.strip().casefold() if query else None
        if query is not None and not folded_query:
            raise BuildingRegistryError("query must not be empty")
        filters = {
            "category": category,
            "functional_type": functional_type,
            "municipal_district_id": municipal_district_id,
            "asset_kind": asset_kind,
            "indoor_template_type": indoor_template_type,
        }
        for field, value in filters.items():
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise BuildingRegistryError(f"{field} must be a non-empty string")
        results = []
        for record in self.records:
            if category is not None and record.category != category:
                continue
            if functional_type is not None and record.functional_type != functional_type:
                continue
            if municipal_district_id is not None and record.municipal_district_id != municipal_district_id:
                continue
            if asset_kind is not None and record.asset_kind != asset_kind:
                continue
            if indoor_template_type is not None and record.indoor_template_type != indoor_template_type:
                continue
            if public_only and not record.public_access:
                continue
            if folded_query is not None:
                haystack = " ".join((
                    record.facility_id,
                    record.name_fa,
                    record.name_en,
                    record.category,
                    record.street_name_fa,
                    record.municipal_district_name,
                )).casefold()
                if folded_query not in haystack:
                    continue
            results.append(record)
            if len(results) == limit:
                break
        return results

    def summary(self) -> dict[str, Any]:
        """Return exact counts by source, asset type, template and functional group."""
        sources = Counter(item.source_catalog for item in self.records)
        assets = Counter(item.asset_kind for item in self.records)
        templates = Counter(item.indoor_template_type or "unassigned" for item in self.records)
        functional_types = Counter(item.functional_type for item in self.records)
        districts = {item.municipal_district_id for item in self.records}
        return {
            "total_records": len(self.records),
            "building_count": sum(1 for item in self.records if item.asset_kind == "building"),
            "site_count": sum(1 for item in self.records if item.asset_kind != "building"),
            "source_catalogs": dict(sorted(sources.items())),
            "asset_kinds": dict(sorted(assets.items())),
            "indoor_templates": dict(sorted(templates.items())),
            "functional_types": dict(sorted(functional_types.items())),
            "municipal_district_count": len(districts),
        }


def _legacy_record(
    facility: Mapping[str, Any],
    access: FacilityAccessPoint,
    municipal_districts: Mapping[str, Mapping[str, Any]],
) -> BuildingRecord:
    facility_id = _required_text(facility.get("id"), "legacy facility.id")
    category = _required_text(facility.get("category"), f"{facility_id}.category")
    category_group = _LEGACY_CATEGORY_GROUP.get(category, "tourism_and_social_support")
    functional_type = _functional_type(category, category_group)
    asset_kind = _site_kind(category, functional_type)
    neighborhood_id = _required_text(facility.get("district_id"), f"{facility_id}.district_id")
    address = facility.get("address")
    if not isinstance(address, Mapping):
        raise BuildingRegistryError(f"{facility_id} has no address")
    core_district = municipal_districts.get(neighborhood_id)
    if core_district is None:
        raise BuildingRegistryError(f"{facility_id} refers to an unknown central neighbourhood")
    municipal_id = _required_text(
        core_district.get("municipal_district_id"),
        f"{neighborhood_id}.municipal_district_id",
    )
    template = _INDOOR_TEMPLATE_BY_CATEGORY.get(category)
    access_design = facility.get("access_design")
    if not isinstance(access_design, Mapping):
        access_design = {}
    return BuildingRecord(
        record_id=f"paradise_{'building' if asset_kind == 'building' else 'site'}_{facility_id}",
        facility_id=facility_id,
        source_catalog="legacy_core_places",
        name_fa=_required_text(facility.get("name"), f"{facility_id}.name"),
        name_en=_required_text(facility.get("en"), f"{facility_id}.en"),
        category=category,
        category_group=category_group,
        functional_type=functional_type,
        asset_kind=asset_kind,
        indoor_template_type=template,
        indoor_template_status="sample_template_available" if template else "not_yet_assigned",
        municipal_district_id=municipal_id,
        municipal_district_name=str(core_district.get("municipal_district_name") or municipal_id),
        neighborhood_district_id=neighborhood_id,
        neighborhood_district_name=str(address.get("district") or neighborhood_id),
        urban_side=str(core_district.get("side") or "") or None,
        block_id=_required_text(facility.get("block_id"), f"{facility_id}.block_id"),
        street_id=access.street_id,
        street_name_fa=access.street_name_fa,
        street_name_en=access.street_name_en,
        building_number=access.building_number,
        postal_code=access.postal_code,
        operating_profile=str(facility.get("operating_profile") or "unspecified"),
        public_access=facility.get("public_access", True) is True,
        step_free_entrance_design=access.step_free_entrance_design,
        accessible_restroom_design=access_design.get("accessible_restroom") is True,
        tactile_wayfinding_design=access_design.get("tactile_wayfinding") in {"planned", True},
        audio_wayfinding_design=access_design.get("audio_beacon") in {"planned", True},
        screen_reader_information_design=access_design.get("screen_reader_information") is True,
        emergency_audio_alerts_design=access_design.get("emergency_audio_alerts") is True,
        accessibility_status=_accessibility_status(is_generated_design=False),
        service_capacity_value=None,
        service_capacity_unit=None,
        nearest_transit_station_id=None,
        nearest_transit_service=None,
        nearest_transit_distance_km=None,
        district_bus_interchange_id=None,
        route_access=access,
    )


def _derive_local_frontage_side(
    road: Mapping[str, Any],
    block: Mapping[str, Any],
    node_map: Mapping[str, Mapping[str, Any]],
) -> str:
    first = node_map.get(str(road.get("from")))
    second = node_map.get(str(road.get("to")))
    if first is None or second is None:
        raise BuildingRegistryError(f"Unknown endpoint on local frontage {road.get('id')}")
    x_mid = (float(first["x"]) + float(second["x"])) / 2
    y_mid = (float(first["y"]) + float(second["y"])) / 2
    center_x = float(block["centroid_x"])
    center_y = float(block["centroid_y"])
    dx = abs(float(first["x"]) - float(second["x"]))
    dy = abs(float(first["y"]) - float(second["y"]))
    if dx >= dy:
        return "north" if y_mid > center_y else "south"
    return "east" if x_mid > center_x else "west"


def _generated_access_point(
    facility: Mapping[str, Any],
    *,
    core_blocks: Mapping[str, Mapping[str, Any]],
    core_junctions: Mapping[str, Mapping[str, Any]],
    core_roads: list[Mapping[str, Any]],
    core_streets: Mapping[str, Mapping[str, Any]],
    local_blocks: Mapping[str, Mapping[str, Any]],
    local_roads: Mapping[str, Mapping[str, Any]],
    local_streets: Mapping[str, Mapping[str, Any]],
    local_junctions: Mapping[str, Mapping[str, Any]],
    metropolitan_nodes: Mapping[str, Mapping[str, Any]],
    transform: Mapping[str, Any],
) -> FacilityAccessPoint:
    facility_id = _required_text(facility.get("id"), "generated facility.id")
    name_fa = _required_text(facility.get("name"), f"{facility_id}.name")
    name_en = _required_text(facility.get("en"), f"{facility_id}.en")
    category = _required_text(facility.get("category"), f"{facility_id}.category")
    municipal_id = _required_text(
        facility.get("municipal_district_id"),
        f"{facility_id}.municipal_district_id",
    )
    block_id = _required_text(facility.get("block_id"), f"{facility_id}.block_id")
    address = facility.get("address")
    access = facility.get("access")
    if not isinstance(address, Mapping) or not isinstance(access, Mapping):
        raise BuildingRegistryError(f"{facility_id} has incomplete address/access data")
    street_id = _required_text(address.get("street_id"), f"{facility_id}.address.street_id")
    building_number = address.get("building_number")
    if type(building_number) is not int or building_number < 0:
        raise BuildingRegistryError(f"{facility_id} has an invalid building number")

    is_core = facility.get("location_source") == "central_core_block_frame_transform"
    if is_core:
        block = core_blocks.get(block_id)
        if block is None:
            raise BuildingRegistryError(f"{facility_id} refers to unknown central block {block_id}")
        corners = block.get("corner_junctions")
        frontages = block.get("frontages")
        if not isinstance(corners, list) or len(corners) != 4 or not isinstance(frontages, list):
            raise BuildingRegistryError(f"Central block {block_id} has invalid frontage data")
        matching_frontages = [
            frontage for frontage in frontages
            if isinstance(frontage, Mapping) and frontage.get("street_id") == street_id
        ]
        if len(matching_frontages) != 1:
            raise BuildingRegistryError(
                f"{facility_id} must resolve to exactly one central frontage; "
                f"found {len(matching_frontages)}"
            )
        frontage = matching_frontages[0]
        matching_roads = [
            road for road in core_roads
            if road.get("street_id") == street_id
            and road.get("from") in corners and road.get("to") in corners
        ]
        if len(matching_roads) != 1:
            raise BuildingRegistryError(
                f"{facility_id} must resolve to exactly one central frontage segment; "
                f"found {len(matching_roads)}"
            )
        road = matching_roads[0]
        first = core_junctions.get(str(road["from"]))
        second = core_junctions.get(str(road["to"]))
        street = core_streets.get(street_id)
        if first is None or second is None or street is None:
            raise BuildingRegistryError(f"{facility_id} has incomplete central street data")
        source_x = (float(first["x"]) + float(second["x"])) / 2
        source_y = (float(first["y"]) + float(second["y"])) / 2
        scale = float(transform["scale"])
        metropolitan_x = source_x * scale + float(transform["translate_x_km"])
        metropolitan_y = source_y * scale + float(transform["translate_y_km"])
        frontage_side = str(frontage["side"])
        number_from = frontage.get("from_number")
        number_to = frontage.get("to_number")
        source_coordinate_system = "paradise_street_graph_local_km"
        position_method = "generated_central_facility_frontage_midpoint_schematic"
        segment_source = "central_core"
    else:
        block = local_blocks.get(block_id)
        if block is None:
            raise BuildingRegistryError(f"{facility_id} refers to unknown local block {block_id}")
        frontage_ids = block.get("frontages")
        if not isinstance(frontage_ids, list):
            raise BuildingRegistryError(f"Local block {block_id} has no frontage segment IDs")
        requested_segment = access.get("road_segment_id")
        candidates = [
            local_roads[segment_id]
            for segment_id in frontage_ids
            if segment_id in local_roads
            and local_roads[segment_id].get("street_id") == street_id
        ]
        if requested_segment:
            candidates = [item for item in candidates if item.get("id") == requested_segment]
        if len(candidates) != 1:
            raise BuildingRegistryError(
                f"{facility_id} must resolve to exactly one local frontage segment; "
                f"found {len(candidates)}"
            )
        road = candidates[0]
        first = local_junctions.get(str(road["from"]))
        second = local_junctions.get(str(road["to"]))
        street = local_streets.get(street_id)
        if first is None or second is None or street is None:
            raise BuildingRegistryError(f"{facility_id} has incomplete local street data")
        source_x = (float(first["x"]) + float(second["x"])) / 2
        source_y = (float(first["y"]) + float(second["y"])) / 2
        metropolitan_x, metropolitan_y = source_x, source_y
        frontage_side = _derive_local_frontage_side(road, block, local_junctions)
        number_from = None
        number_to = None
        source_coordinate_system = "paradise_metropolitan_street_graph_km"
        position_method = "generated_local_facility_frontage_midpoint_schematic"
        segment_source = "local_streets"

    segment_id = _required_text(road.get("id"), f"{facility_id}.frontage_segment.id")
    from_id = _required_text(road.get("from"), f"{segment_id}.from")
    to_id = _required_text(road.get("to"), f"{segment_id}.to")
    segment_length = float(road.get("length_km"))
    if segment_length <= 0:
        raise BuildingRegistryError(f"{segment_id} has a non-positive length")
    if from_id not in metropolitan_nodes or to_id not in metropolitan_nodes:
        raise BuildingRegistryError(f"{segment_id} is absent from the unified metropolitan graph")
    fraction = 0.5
    design = facility.get("accessibility")
    if not isinstance(design, Mapping):
        design = {}
    return FacilityAccessPoint(
        facility_id=facility_id,
        name_fa=name_fa,
        name_en=name_en,
        category=category,
        district_id=municipal_id,
        block_id=block_id,
        street_id=street_id,
        street_name_fa=str(address.get("street_name") or street.get("name") or street_id),
        street_name_en=str(street.get("en") or street_id),
        building_number=building_number,
        postal_code=str(address.get("postal_code") or ""),
        frontage_side=frontage_side,
        frontage_number_from=number_from,
        frontage_number_to=number_to,
        building_number_in_frontage_range=False,
        position_method=position_method,
        placement_quality="schematic_estimate_not_surveyed",
        source_coordinate_system=source_coordinate_system,
        source_x_km=source_x,
        source_y_km=source_y,
        coordinate_system="paradise_metropolitan_street_graph_km",
        metropolitan_x_km=metropolitan_x,
        metropolitan_y_km=metropolitan_y,
        segment_id=segment_id,
        segment_from_node=from_id,
        segment_to_node=to_id,
        segment_length_km=segment_length,
        fraction_along_segment=fraction,
        step_free_entrance_design=design.get("step_free_entrance") is True,
        accessibility_status="design_requirement_not_a_physical_audit",
    )


def _generated_record(
    facility: Mapping[str, Any],
    access_point: FacilityAccessPoint,
) -> BuildingRecord:
    facility_id = _required_text(facility.get("id"), "generated facility.id")
    category = _required_text(facility.get("category"), f"{facility_id}.category")
    category_group = _required_text(
        facility.get("category_group"),
        f"{facility_id}.category_group",
    )
    functional_type = _functional_type(category, category_group)
    asset_kind = _site_kind(category, functional_type)
    address = facility["address"]
    accessibility = facility.get("accessibility")
    if not isinstance(accessibility, Mapping):
        accessibility = {}
    capacity = facility.get("service_capacity")
    if not isinstance(capacity, Mapping):
        capacity = {}
    access = facility.get("access")
    if not isinstance(access, Mapping):
        access = {}
    municipal_name = _required_text(
        facility.get("municipal_district_name"),
        f"{facility_id}.municipal_district_name",
    )
    template = _INDOOR_TEMPLATE_BY_CATEGORY.get(category)
    return BuildingRecord(
        record_id=f"paradise_{'building' if asset_kind == 'building' else 'site'}_{facility_id}",
        facility_id=facility_id,
        source_catalog="capital_facilities",
        name_fa=_required_text(facility.get("name"), f"{facility_id}.name"),
        name_en=_required_text(facility.get("en"), f"{facility_id}.en"),
        category=category,
        category_group=category_group,
        functional_type=functional_type,
        asset_kind=asset_kind,
        indoor_template_type=template,
        indoor_template_status="sample_template_available" if template else "not_yet_assigned",
        municipal_district_id=_required_text(
            facility.get("municipal_district_id"),
            f"{facility_id}.municipal_district_id",
        ),
        municipal_district_name=municipal_name,
        neighborhood_district_id=None,
        neighborhood_district_name=None,
        urban_side=str(facility.get("urban_side") or "") or None,
        block_id=_required_text(facility.get("block_id"), f"{facility_id}.block_id"),
        street_id=access_point.street_id,
        street_name_fa=access_point.street_name_fa,
        street_name_en=access_point.street_name_en,
        building_number=access_point.building_number,
        postal_code=access_point.postal_code,
        operating_profile=str(facility.get("operating_profile") or "unspecified"),
        public_access=facility.get("public_access") is True,
        step_free_entrance_design=accessibility.get("step_free_entrance") is True,
        accessible_restroom_design=accessibility.get("accessible_restroom") is True,
        tactile_wayfinding_design=accessibility.get("tactile_wayfinding") is True,
        audio_wayfinding_design=accessibility.get("audio_wayfinding") is True,
        screen_reader_information_design=accessibility.get("screen_reader_information") is True,
        emergency_audio_alerts_design=accessibility.get("emergency_audio_alerts") is True,
        accessibility_status=_accessibility_status(is_generated_design=True),
        service_capacity_value=capacity.get("value"),
        service_capacity_unit=str(capacity.get("unit") or "") or None,
        nearest_transit_station_id=str(access.get("nearest_transit_station_id") or "") or None,
        nearest_transit_service=str(access.get("nearest_transit_service") or "") or None,
        nearest_transit_distance_km=(
            float(access["nearest_transit_distance_km"])
            if access.get("nearest_transit_distance_km") is not None else None
        ),
        district_bus_interchange_id=str(access.get("district_bus_interchange_id") or "") or None,
        route_access=access_point,
    )


def load_paradise_building_registry(repository_root: str | Path) -> BuildingRegistry:
    """Load 17,939 addressable central-city facilities into a stable registry.

    This combines the 1,000 preserved legacy central places with the 16,939
    deterministic capital-facility records. Local facilities attach to local
    street-shard edges; central-core generated facilities attach to the
    transformed core frontage edges. All generated access points are schematic
    road-frontage midpoints, never surveyed door coordinates.
    """
    root = Path(repository_root).expanduser().resolve()
    capital = load_paradise_capital_facilities(root)
    legacy_access = load_paradise_facility_access_points(root)
    legacy_by_id = {item.facility_id: item for item in legacy_access}

    core = _read_json(root / CORE_STREET_GRAPH_FILE)
    master = _read_json(root / MASTERPLAN_FILE)
    local = load_paradise_local_street_network(root)
    unified_network = load_paradise_street_network(root)

    core_districts = {item["id"]: item for item in core.get("districts", [])}
    core_blocks = {item["id"]: item for item in core.get("blocks", [])}
    core_junctions = {item["id"]: item for item in core.get("junctions", [])}
    core_roads = core.get("road_segments", [])
    core_streets = {item["id"]: item for item in core.get("street_registry", [])}

    local_blocks = {item["id"]: item for item in local["blocks"]}
    local_junctions = {item["id"]: item for item in local["junctions"]}
    local_roads = {item["id"]: item for item in local["road_segments"]}
    local_streets = {item["id"]: item for item in local["street_registry"]}

    unified_nodes = {item["id"]: item for item in unified_network["nodes"]}
    unified_edges = {item["id"]: item for item in unified_network["road_segments"]}
    transform = master["central_core"]["frame_transform"]["transform"]

    legacy_records = [
        _legacy_record(
            facility,
            legacy_by_id[facility["id"]],
            core_districts,
        )
        for facility in capital["legacy_core_places"]
    ]
    if len(legacy_records) != len(legacy_access):
        raise BuildingRegistryError("Legacy catalogue and access-point counts do not match")

    generated_records: list[BuildingRecord] = []
    for source in capital["facilities"]:
        access_point = _generated_access_point(
            source,
            core_blocks=core_blocks,
            core_junctions=core_junctions,
            core_roads=core_roads,
            core_streets=core_streets,
            local_blocks=local_blocks,
            local_roads=local_roads,
            local_streets=local_streets,
            local_junctions=local_junctions,
            metropolitan_nodes=unified_nodes,
            transform=transform,
        )
        edge = unified_edges.get(access_point.segment_id)
        if edge is None:
            raise BuildingRegistryError(
                f"Generated frontage {access_point.segment_id} is missing from the unified street graph"
            )
        if (
            edge.get("from") != access_point.segment_from_node
            or edge.get("to") != access_point.segment_to_node
            or float(edge.get("length_km", -1)) != access_point.segment_length_km
        ):
            raise BuildingRegistryError(
                f"Generated frontage {access_point.segment_id} does not match the unified graph"
            )
        generated_records.append(_generated_record(source, access_point))

    expected_new = int(capital["master"]["totals"]["new_facilities"])
    if len(generated_records) != expected_new:
        raise BuildingRegistryError(
            f"Generated registry has {len(generated_records)} new facilities; expected {expected_new}"
        )
    return BuildingRegistry([*legacy_records, *generated_records])


def find_paradise_route_to_building(
    repository_root: str | Path,
    start_node_id: str,
    building_or_facility_id: str,
    *,
    mode: str | list[str] = "walk",
    registry: BuildingRegistry | None = None,
    network: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Route to the street-frontage anchor of a registered building or site.

    Loaded registries and road graphs can be supplied by a game session to avoid
    repeatedly rebuilding large static catalogues and networks.
    """
    current_registry = registry or load_paradise_building_registry(repository_root)
    record = current_registry.get(building_or_facility_id)
    network = network or load_paradise_street_network(repository_root)
    routed_network = connect_facility_access_to_network(network, record.route_access)
    route = find_shortest_path(
        routed_network,
        _required_text(start_node_id, "start_node_id"),
        record.route_node_id,
        mode=mode,
    )
    return {
        **route,
        "destination": record.to_dict(),
        "arrival_guidance_fa": (
            f"به نقطهٔ دسترسی خیابانی {record.name_fa} در {record.street_name_fa} "
            f"رسیدید؛ پلاک {record.building_number}. موقعیت شماتیک است، نه ورودی نقشه‌برداری‌شده."
        ),
        "arrival_guidance_en": (
            f"Reached the schematic street-frontage access point for {record.name_en} "
            f"on {record.street_name_en}, building {record.building_number}. "
            "This is not a surveyed building entrance."
        ),
        "access_geometry_status": record.route_access.placement_quality,
        "asset_kind": record.asset_kind,
        "indoor_template_type": record.indoor_template_type,
    }
