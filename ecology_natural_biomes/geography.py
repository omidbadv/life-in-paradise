"""Section A: Natural Geography — landforms, coordinates, adjacency graph, and hierarchy links."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Any, Dict, List, Optional, Tuple

from .adapters import CityMapAdapter, HierarchyRef
from .models import LocalizedText


class GeoFeatureType(str, Enum):
    MOUNTAIN = "mountain"
    FOREST = "forest"
    PLAIN = "plain"
    DESERT = "desert"
    MEADOW = "meadow"
    LAKE = "lake"
    RIVER = "river"
    WETLAND = "wetland"
    COAST = "coast"
    ISLAND = "island"
    PROTECTED_FOREST_ZONE = "protected_forest_zone"
    NATURE_TOURISM_AREA = "nature_tourism_area"
    WATERFALL = "waterfall"
    NATURAL_CAVE = "natural_cave"
    SPRING = "spring"


@dataclass
class GeoCoordinate:
    latitude: float
    longitude: float
    elevation_m: float = 0.0

    def distance_to(self, other: "GeoCoordinate") -> float:
        dlat = (self.latitude - other.latitude) * 111.0
        dlon = (self.longitude - other.longitude) * 90.0
        return round(math.sqrt(dlat * dlat + dlon * dlon), 3)

    def to_dict(self) -> Dict[str, float]:
        return {
            "latitude": round(self.latitude, 5),
            "longitude": round(self.longitude, 5),
            "elevation_m": round(self.elevation_m, 1),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeoCoordinate":
        return cls(
            latitude=float(data["latitude"]),
            longitude=float(data["longitude"]),
            elevation_m=float(data.get("elevation_m", 0.0)),
        )


@dataclass
class NaturalFeature:
    """A single natural geography feature inside the world hierarchy."""

    feature_id: str
    feature_type: GeoFeatureType
    name: LocalizedText
    coordinate: GeoCoordinate
    hierarchy: HierarchyRef
    area_sq_km: float
    biome_id: Optional[str] = None
    is_protected: bool = False
    neighbors: List[str] = field(default_factory=list)
    city_node_id: Optional[str] = None
    description: LocalizedText = field(
        default_factory=lambda: LocalizedText(en="", fa="")
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "feature_id": self.feature_id,
            "feature_type": self.feature_type.value,
            "name": self.name.to_dict(),
            "coordinate": self.coordinate.to_dict(),
            "hierarchy": self.hierarchy.to_dict(),
            "area_sq_km": round(self.area_sq_km, 2),
            "biome_id": self.biome_id,
            "is_protected": self.is_protected,
            "neighbors": list(self.neighbors),
            "city_node_id": self.city_node_id,
            "description": self.description.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NaturalFeature":
        return cls(
            feature_id=str(data["feature_id"]),
            feature_type=GeoFeatureType(data["feature_type"]),
            name=LocalizedText.from_dict(data["name"]),
            coordinate=GeoCoordinate.from_dict(data["coordinate"]),
            hierarchy=HierarchyRef.from_dict(data["hierarchy"]),
            area_sq_km=float(data["area_sq_km"]),
            biome_id=data.get("biome_id"),
            is_protected=bool(data.get("is_protected", False)),
            neighbors=list(data.get("neighbors", [])),
            city_node_id=data.get("city_node_id"),
            description=LocalizedText.from_dict(data.get("description", {})),
        )


class NaturalGeographyGraph:
    """Graph of natural geography features with bidirectional adjacency and search."""

    def __init__(self) -> None:
        self.features: Dict[str, NaturalFeature] = {}

    def add_feature(
        self,
        feature: NaturalFeature,
        city_adapter: Optional[CityMapAdapter] = None,
    ) -> None:
        self.features[feature.feature_id] = feature
        if city_adapter and feature.city_node_id:
            city_adapter.link_feature_to_city(feature.feature_id, feature.city_node_id)

    def connect(self, feature_a_id: str, feature_b_id: str) -> None:
        if feature_a_id not in self.features or feature_b_id not in self.features:
            raise KeyError(f"Unknown feature in edge ({feature_a_id}, {feature_b_id})")
        feat_a = self.features[feature_a_id]
        feat_b = self.features[feature_b_id]
        if feature_b_id not in feat_a.neighbors:
            feat_a.neighbors.append(feature_b_id)
        if feature_a_id not in feat_b.neighbors:
            feat_b.neighbors.append(feature_a_id)

    def get_neighbors(self, feature_id: str) -> List[NaturalFeature]:
        feat = self.features.get(feature_id)
        if not feat:
            return []
        return [self.features[nid] for nid in feat.neighbors if nid in self.features]

    def search(self, query: str, lang: str = "en") -> List[NaturalFeature]:
        q = query.strip().lower()
        if not q:
            return list(self.features.values())
        hits: List[NaturalFeature] = []
        for feat in self.features.values():
            haystack = " ".join(
                [
                    feat.feature_id,
                    feat.feature_type.value,
                    feat.name.en,
                    feat.name.fa,
                    feat.description.en,
                    feat.description.fa,
                    feat.hierarchy.province_id,
                    feat.hierarchy.state_id,
                    feat.biome_id or "",
                ]
            ).lower()
            if q in haystack:
                hits.append(feat)
        return hits

    def by_type(self, feature_type: GeoFeatureType) -> List[NaturalFeature]:
        return [f for f in self.features.values() if f.feature_type == feature_type]

    def shortest_path(self, start_id: str, goal_id: str) -> List[str]:
        if start_id not in self.features or goal_id not in self.features:
            return []
        if start_id == goal_id:
            return [start_id]
        queue: List[Tuple[str, List[str]]] = [(start_id, [start_id])]
        visited = {start_id}
        while queue:
            curr, path = queue.pop(0)
            for nxt in self.features[curr].neighbors:
                if nxt == goal_id:
                    return path + [nxt]
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, path + [nxt]))
        return []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "features": {fid: feat.to_dict() for fid, feat in sorted(self.features.items())}
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NaturalGeographyGraph":
        graph = cls()
        for fid, fdata in data.get("features", {}).items():
            graph.features[fid] = NaturalFeature.from_dict(fdata)
        return graph
