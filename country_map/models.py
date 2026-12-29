"""Core data models for the Paradise nationwide map package.

Pure-Python, zero external dependencies, deterministic serialization, and
screen-reader-friendly bilingual (Persian ``fa`` / English ``en``) metadata.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import math
from typing import Any, Dict, Iterable, List, Optional, Tuple


MAP_SCHEMA_VERSION = 1


class ClimateZone(str, Enum):
    """Regional climate zones aligned with ``weather_time``."""

    URBAN_CORE = "urban_core"
    COASTAL = "coastal"
    MOUNTAIN_NORTH = "mountain_north"
    DESERT_EAST = "desert_east"
    DEFAULT = "default"


class SettlementType(str, Enum):
    """Hierarchical settlement classification."""

    CAPITAL = "capital"
    MAJOR_CITY = "major_city"
    CITY = "city"
    SATELLITE_TOWN = "satellite_town"


class FacilityType(str, Enum):
    """All facility types placed across Paradise."""

    AIRPORT = "airport"
    PORT = "port"
    HOSPITAL = "hospital"
    FIRE_STATION = "fire_station"
    SCHOOL = "school"
    RESTAURANT = "restaurant"
    SHOP = "shop"
    GARAGE = "garage"
    LANDMARK = "landmark"
    TRANSIT_HUB = "transit_hub"
    METROBUS_STATION = "metrobus_station"
    RAIL_STATION = "rail_station"


class TransportMode(str, Enum):
    """Supported routing and transit modes."""

    CAR = "car"
    MOTORCYCLE = "motorcycle"
    BICYCLE = "bicycle"
    WALK = "walk"
    METROBUS = "metrobus"
    METRO = "metro"
    RAIL = "rail"
    INTERCITY_BUS = "intercity_bus"
    AIR = "air"
    FERRY = "ferry"


class RoadClass(str, Enum):
    """Infrastructure class for route segments."""

    HIGHWAY = "highway"
    ARTERIAL = "arterial"
    LOCAL = "local"
    COASTAL_HIGHWAY = "coastal_highway"
    MOUNTAIN_PASS = "mountain_pass"
    DESERT_CORRIDOR = "desert_corridor"
    RAIL_LINE = "rail_line"
    METRO_LINE = "metro_line"
    METROBUS_LINE = "metrobus_line"
    AIR_CORRIDOR = "air_corridor"
    FERRY_LINE = "ferry_line"


@dataclass(frozen=True)
class LocalizedText:
    """Bilingual Persian (``fa``) and English (``en``) display text."""

    fa: str
    en: str

    def get(self, lang: str = "fa") -> str:
        """Return localized text for ``lang`` ('fa' or 'en')."""
        return self.fa if lang.lower().startswith("fa") else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"fa": self.fa, "en": self.en}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(fa=str(data.get("fa", "")), en=str(data.get("en", "")))


@dataclass(frozen=True)
class Coordinates:
    """Planar country coordinates in kilometers plus elevation in meters."""

    x_km: float
    y_km: float
    elevation_m: float = 0.0

    def distance_to(self, other: "Coordinates") -> float:
        """Return 2D Euclidean distance in kilometers rounded to 2 decimals."""
        return round(math.hypot(self.x_km - other.x_km, self.y_km - other.y_km), 2)

    def to_dict(self) -> Dict[str, float]:
        return {
            "x_km": round(self.x_km, 2),
            "y_km": round(self.y_km, 2),
            "elevation_m": round(self.elevation_m, 1),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Coordinates":
        return cls(
            x_km=float(data["x_km"]),
            y_km=float(data["y_km"]),
            elevation_m=float(data.get("elevation_m", 0.0)),
        )


@dataclass
class Facility:
    """A navigable place/service inside a neighborhood or settlement."""

    facility_id: str
    facility_type: FacilityType
    name: LocalizedText
    description: LocalizedText
    address: LocalizedText
    province_id: str
    settlement_id: str
    district_id: str
    neighborhood_id: str
    coords: Coordinates
    accessible_features: List[str] = field(default_factory=list)
    line_codes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "facility_id": self.facility_id,
            "facility_type": self.facility_type.value,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "address": self.address.to_dict(),
            "province_id": self.province_id,
            "settlement_id": self.settlement_id,
            "district_id": self.district_id,
            "neighborhood_id": self.neighborhood_id,
            "coords": self.coords.to_dict(),
            "accessible_features": list(self.accessible_features),
            "line_codes": list(self.line_codes),
        }


@dataclass
class Neighborhood:
    """Lowest administrative area inside a district."""

    neighborhood_id: str
    name: LocalizedText
    description: LocalizedText
    district_id: str
    settlement_id: str
    province_id: str
    coords: Coordinates
    facility_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "neighborhood_id": self.neighborhood_id,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "district_id": self.district_id,
            "settlement_id": self.settlement_id,
            "province_id": self.province_id,
            "coords": self.coords.to_dict(),
            "facility_ids": list(self.facility_ids),
        }


@dataclass
class District:
    """A district inside a city or satellite town."""

    district_id: str
    name: LocalizedText
    description: LocalizedText
    settlement_id: str
    province_id: str
    coords: Coordinates
    neighborhood_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "district_id": self.district_id,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "settlement_id": self.settlement_id,
            "province_id": self.province_id,
            "coords": self.coords.to_dict(),
            "neighborhood_ids": list(self.neighborhood_ids),
        }


@dataclass
class Settlement:
    """A city or satellite town within a province."""

    settlement_id: str
    name: LocalizedText
    description: LocalizedText
    settlement_type: SettlementType
    province_id: str
    climate_zone: ClimateZone
    population: int
    coords: Coordinates
    is_coastal: bool = False
    has_airport: bool = False
    has_port: bool = False
    district_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "settlement_id": self.settlement_id,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "settlement_type": self.settlement_type.value,
            "province_id": self.province_id,
            "climate_zone": self.climate_zone.value,
            "population": self.population,
            "coords": self.coords.to_dict(),
            "is_coastal": self.is_coastal,
            "has_airport": self.has_airport,
            "has_port": self.has_port,
            "district_ids": list(self.district_ids),
        }


@dataclass
class Province:
    """A top-level province/region in the country of Paradise."""

    province_id: str
    name: LocalizedText
    description: LocalizedText
    climate_zone: ClimateZone
    capital_settlement_id: str
    center_coords: Coordinates
    area_km2: float
    settlement_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "climate_zone": self.climate_zone.value,
            "capital_settlement_id": self.capital_settlement_id,
            "center_coords": self.center_coords.to_dict(),
            "area_km2": round(self.area_km2, 1),
            "settlement_ids": list(self.settlement_ids),
        }


@dataclass
class MetrobusLine:
    """Metadata for Metrobus corridor lines ``METB01``–``METB12``."""

    line_code: str
    name: LocalizedText
    description: LocalizedText
    station_ids: List[str] = field(default_factory=list)
    headway_minutes: int = 8
    accessible: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "line_code": self.line_code,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "station_ids": list(self.station_ids),
            "headway_minutes": self.headway_minutes,
            "accessible": self.accessible,
        }


@dataclass
class RouteSegment:
    """A directed or bidirectional graph edge linking two map nodes."""

    segment_id: str
    from_node: str
    to_node: str
    name: LocalizedText
    road_class: RoadClass
    distance_km: float
    speed_limit_kmh: float
    allowed_modes: List[TransportMode]
    bidirectional: bool = True
    line_code: Optional[str] = None
    toll: float = 0.0
    scenic_score: int = 5
    accessibility_note: LocalizedText = field(
        default_factory=lambda: LocalizedText(
            fa="مسیر استاندارد و قابل پیمایش",
            en="Standard accessible route segment",
        )
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "from_node": self.from_node,
            "to_node": self.to_node,
            "name": self.name.to_dict(),
            "road_class": self.road_class.value,
            "distance_km": round(self.distance_km, 2),
            "speed_limit_kmh": round(self.speed_limit_kmh, 1),
            "allowed_modes": [m.value for m in self.allowed_modes],
            "bidirectional": self.bidirectional,
            "line_code": self.line_code,
            "toll": round(self.toll, 2),
            "scenic_score": self.scenic_score,
            "accessibility_note": self.accessibility_note.to_dict(),
        }


@dataclass
class NodeInfo:
    """Unified lookup view of any navigable node (settlement/district/neighborhood/facility)."""

    node_id: str
    node_kind: str
    name: LocalizedText
    province_id: str
    settlement_id: str
    coords: Coordinates
    description: LocalizedText
    climate_zone: ClimateZone


@dataclass
class CountryMap:
    """Full hierarchical country map of Paradise."""

    country_name: LocalizedText
    seed: int
    schema_version: int = MAP_SCHEMA_VERSION
    provinces: Dict[str, Province] = field(default_factory=dict)
    settlements: Dict[str, Settlement] = field(default_factory=dict)
    districts: Dict[str, District] = field(default_factory=dict)
    neighborhoods: Dict[str, Neighborhood] = field(default_factory=dict)
    facilities: Dict[str, Facility] = field(default_factory=dict)
    metrobus_lines: Dict[str, MetrobusLine] = field(default_factory=dict)
    route_segments: List[RouteSegment] = field(default_factory=list)
    _node_cache: Dict[str, NodeInfo] = field(default_factory=dict, repr=False, compare=False)

    def rebuild_node_index(self) -> None:
        """Rebuild internal fast lookup table for all navigable nodes."""
        index: Dict[str, NodeInfo] = {}
        for settlement in self.settlements.values():
            index[settlement.settlement_id] = NodeInfo(
                node_id=settlement.settlement_id,
                node_kind="settlement",
                name=settlement.name,
                province_id=settlement.province_id,
                settlement_id=settlement.settlement_id,
                coords=settlement.coords,
                description=settlement.description,
                climate_zone=settlement.climate_zone,
            )
        for district in self.districts.values():
            settlement = self.settlements[district.settlement_id]
            index[district.district_id] = NodeInfo(
                node_id=district.district_id,
                node_kind="district",
                name=district.name,
                province_id=district.province_id,
                settlement_id=district.settlement_id,
                coords=district.coords,
                description=district.description,
                climate_zone=settlement.climate_zone,
            )
        for neighborhood in self.neighborhoods.values():
            settlement = self.settlements[neighborhood.settlement_id]
            index[neighborhood.neighborhood_id] = NodeInfo(
                node_id=neighborhood.neighborhood_id,
                node_kind="neighborhood",
                name=neighborhood.name,
                province_id=neighborhood.province_id,
                settlement_id=neighborhood.settlement_id,
                coords=neighborhood.coords,
                description=neighborhood.description,
                climate_zone=settlement.climate_zone,
            )
        for facility in self.facilities.values():
            settlement = self.settlements[facility.settlement_id]
            index[facility.facility_id] = NodeInfo(
                node_id=facility.facility_id,
                node_kind="facility",
                name=facility.name,
                province_id=facility.province_id,
                settlement_id=facility.settlement_id,
                coords=facility.coords,
                description=facility.description,
                climate_zone=settlement.climate_zone,
            )
        self._node_cache = index

    def get_node(self, node_id: str) -> NodeInfo:
        """Return unified node metadata for ``node_id``."""
        if not self._node_cache:
            self.rebuild_node_index()
        if node_id not in self._node_cache:
            raise KeyError(f"Unknown map node_id: {node_id}")
        return self._node_cache[node_id]

    def has_node(self, node_id: str) -> bool:
        """Check whether ``node_id`` exists in this country map."""
        if not self._node_cache:
            self.rebuild_node_index()
        return node_id in self._node_cache

    def all_node_ids(self) -> List[str]:
        """Return all navigable node IDs in deterministic order."""
        if not self._node_cache:
            self.rebuild_node_index()
        return sorted(self._node_cache.keys())

    def get_province(self, province_id: str) -> Province:
        return self.provinces[province_id]

    def get_settlement(self, settlement_id: str) -> Settlement:
        return self.settlements[settlement_id]

    def get_facilities_by_type(self, facility_type: FacilityType) -> List[Facility]:
        return [f for f in self.facilities.values() if f.facility_type == facility_type]

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the complete country map to a JSON-safe dictionary."""
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "country_name": self.country_name.to_dict(),
            "provinces": {k: v.to_dict() for k, v in self.provinces.items()},
            "settlements": {k: v.to_dict() for k, v in self.settlements.items()},
            "districts": {k: v.to_dict() for k, v in self.districts.items()},
            "neighborhoods": {k: v.to_dict() for k, v in self.neighborhoods.items()},
            "facilities": {k: v.to_dict() for k, v in self.facilities.items()},
            "metrobus_lines": {k: v.to_dict() for k, v in self.metrobus_lines.items()},
            "route_segments": [seg.to_dict() for seg in self.route_segments],
        }
