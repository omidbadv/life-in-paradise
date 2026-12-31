"""Section D: Urban street network, city blocks, access checks, and graph connectivity."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .models import dec_str, load_json, to_decimal
from .parcels import Parcel

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


class RoadType(str, Enum):
    MAIN_STREET = "main_street"
    SECONDARY_STREET = "secondary_street"
    ALLEY = "alley"
    BOULEVARD = "boulevard"
    SQUARE_ROUNDABOUT = "square_roundabout"
    INTERSECTION = "intersection"
    SIDEWALK = "sidewalk"
    BIKE_LANE = "bike_lane"


@dataclass
class RoadNode:
    node_id: str
    name_en: str
    name_fa: str
    node_type: str  # "intersection" | "square_roundabout" | "dead_end" | "gateway"
    x: Decimal
    y: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "node_type": self.node_type,
            "x": dec_str(self.x),
            "y": dec_str(self.y),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RoadNode":
        return cls(
            node_id=data["node_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            node_type=data["node_type"],
            x=to_decimal(data["x"]),
            y=to_decimal(data["y"]),
        )


@dataclass
class RoadSegment:
    segment_id: str
    name_en: str
    name_fa: str
    road_type: RoadType
    start_node_id: str
    end_node_id: str
    width_m: Decimal
    has_sidewalk: bool = True
    has_bike_lane: bool = False
    bidirectional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "road_type": self.road_type.value,
            "start_node_id": self.start_node_id,
            "end_node_id": self.end_node_id,
            "width_m": dec_str(self.width_m),
            "has_sidewalk": self.has_sidewalk,
            "has_bike_lane": self.has_bike_lane,
            "bidirectional": self.bidirectional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RoadSegment":
        return cls(
            segment_id=data["segment_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            road_type=RoadType(data["road_type"]),
            start_node_id=data["start_node_id"],
            end_node_id=data["end_node_id"],
            width_m=to_decimal(data["width_m"]),
            has_sidewalk=bool(data.get("has_sidewalk", True)),
            has_bike_lane=bool(data.get("has_bike_lane", False)),
            bidirectional=bool(data.get("bidirectional", True)),
        )


@dataclass
class CityBlock:
    block_id: str
    name_en: str
    name_fa: str
    neighborhood_id: str
    parcel_ids: List[str] = field(default_factory=list)
    surrounding_segment_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "block_id": self.block_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "neighborhood_id": self.neighborhood_id,
            "parcel_ids": list(self.parcel_ids),
            "surrounding_segment_ids": list(self.surrounding_segment_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CityBlock":
        return cls(
            block_id=data["block_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            neighborhood_id=data["neighborhood_id"],
            parcel_ids=list(data.get("parcel_ids", [])),
            surrounding_segment_ids=list(data.get("surrounding_segment_ids", [])),
        )


class StreetNetwork:
    """Graph-based urban street network with parcel/building access validation."""

    def __init__(self, rules_path: Optional[Path] = None) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        raw = load_json(self.rules_path)
        street_rules = raw.get("street_rules", {})
        self.adequate_access_types: Set[str] = set(
            street_rules.get(
                "adequate_access_road_types",
                ["main_street", "secondary_street", "boulevard", "alley", "square_roundabout"],
            )
        )
        self.default_widths: Dict[str, Decimal] = {
            k: to_decimal(v) for k, v in street_rules.get("road_widths_m", {}).items()
        }
        self.nodes: Dict[str, RoadNode] = {}
        self.segments: Dict[str, RoadSegment] = {}
        self.blocks: Dict[str, CityBlock] = {}
        self.building_entrances: Dict[str, str] = {}  # building_id -> segment_id

    def add_node(self, node: RoadNode) -> None:
        self.nodes[node.node_id] = node

    def add_segment(self, segment: RoadSegment) -> None:
        if segment.width_m <= Decimal("0.00") and segment.road_type.value in self.default_widths:
            segment.width_m = self.default_widths[segment.road_type.value]
        self.segments[segment.segment_id] = segment

    def add_block(self, block: CityBlock) -> None:
        self.blocks[block.block_id] = block

    def link_parcel_to_road(self, parcel: Parcel, segment_id: str) -> None:
        if segment_id not in self.segments:
            raise KeyError(f"Unknown road segment: {segment_id}")
        if segment_id not in parcel.road_connections:
            parcel.road_connections.append(segment_id)

    def link_building_entrance(self, building_id: str, segment_id: str) -> None:
        if segment_id not in self.segments:
            raise KeyError(f"Unknown road segment: {segment_id}")
        self.building_entrances[building_id] = segment_id

    def find_parcels_without_adequate_access(self, parcels: List[Parcel]) -> List[str]:
        lacking: List[str] = []
        for parcel in parcels:
            has_ok = False
            for seg_id in parcel.road_connections:
                seg = self.segments.get(seg_id)
                if seg and seg.road_type.value in self.adequate_access_types:
                    has_ok = True
                    break
            if not has_ok:
                lacking.append(parcel.parcel_id)
        return lacking

    def _adjacency(self) -> Dict[str, Set[str]]:
        adj: Dict[str, Set[str]] = {nid: set() for nid in self.nodes}
        for seg in self.segments.values():
            if seg.start_node_id in adj and seg.end_node_id in adj:
                adj[seg.start_node_id].add(seg.end_node_id)
                if seg.bidirectional:
                    adj[seg.end_node_id].add(seg.start_node_id)
        return adj

    def find_orphan_nodes(self) -> List[str]:
        connected: Set[str] = set()
        for seg in self.segments.values():
            connected.add(seg.start_node_id)
            connected.add(seg.end_node_id)
        return sorted(nid for nid in self.nodes if nid not in connected)

    def find_disconnected_components(self) -> List[List[str]]:
        if not self.nodes:
            return []
        # Build undirected view for reachability check of urban street network
        undirected: Dict[str, Set[str]] = {nid: set() for nid in self.nodes}
        for seg in self.segments.values():
            if seg.start_node_id in undirected and seg.end_node_id in undirected:
                undirected[seg.start_node_id].add(seg.end_node_id)
                undirected[seg.end_node_id].add(seg.start_node_id)

        visited: Set[str] = set()
        components: List[List[str]] = []
        for start in sorted(self.nodes.keys()):
            if start in visited:
                continue
            comp: List[str] = []
            q: deque[str] = deque([start])
            visited.add(start)
            while q:
                curr = q.popleft()
                comp.append(curr)
                for nxt in sorted(undirected[curr]):
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            components.append(comp)
        return components

    def detect_disconnected_routes(self) -> Dict[str, Any]:
        components = self.find_disconnected_components()
        orphans = self.find_orphan_nodes()
        return {
            "is_fully_connected": len(components) <= 1 and len(orphans) == 0,
            "component_count": len(components),
            "components": components,
            "orphan_nodes": orphans,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": {k: v.to_dict() for k, v in self.nodes.items()},
            "segments": {k: v.to_dict() for k, v in self.segments.items()},
            "blocks": {k: v.to_dict() for k, v in self.blocks.items()},
            "building_entrances": dict(self.building_entrances),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], rules_path: Optional[Path] = None) -> "StreetNetwork":
        net = cls(rules_path=rules_path)
        for k, v in data.get("nodes", {}).items():
            net.nodes[k] = RoadNode.from_dict(v)
        for k, v in data.get("segments", {}).items():
            net.segments[k] = RoadSegment.from_dict(v)
        for k, v in data.get("blocks", {}).items():
            net.blocks[k] = CityBlock.from_dict(v)
        net.building_entrances = dict(data.get("building_entrances", {}))
        return net
