"""Section A: Geographic parcel structure, subdivision, geometry, and ownership history."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from .geography import GeoHierarchyRef
from .models import SCHEMA_VERSION, dec_str, to_decimal


class OwnershipStatus(str, Enum):
    PRIVATE = "private"
    PUBLIC = "public"
    FOR_SALE = "for_sale"
    LEASED = "leased"
    PROTECTED = "protected"
    MORTGAGED = "mortgaged"


@dataclass(frozen=True)
class Point2D:
    x: Decimal
    y: Decimal

    def to_dict(self) -> Dict[str, str]:
        return {"x": dec_str(self.x), "y": dec_str(self.y)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Point2D":
        return cls(x=to_decimal(data["x"]), y=to_decimal(data["y"]))


@dataclass(frozen=True)
class BoundingBox:
    min_x: Decimal
    min_y: Decimal
    max_x: Decimal
    max_y: Decimal

    def width(self) -> Decimal:
        return to_decimal(self.max_x - self.min_x)

    def height(self) -> Decimal:
        return to_decimal(self.max_y - self.min_y)

    def to_dict(self) -> Dict[str, str]:
        return {
            "min_x": dec_str(self.min_x),
            "min_y": dec_str(self.min_y),
            "max_x": dec_str(self.max_x),
            "max_y": dec_str(self.max_y),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BoundingBox":
        return cls(
            min_x=to_decimal(data["min_x"]),
            min_y=to_decimal(data["min_y"]),
            max_x=to_decimal(data["max_x"]),
            max_y=to_decimal(data["max_y"]),
        )


def compute_polygon_area(polygon: List[Point2D]) -> Decimal:
    """Shoelace formula returning positive area in square meters as Decimal."""
    if len(polygon) < 3:
        return Decimal("0.00")
    total = Decimal("0")
    n = len(polygon)
    for i in range(n):
        p1 = polygon[i]
        p2 = polygon[(i + 1) % n]
        total += (p1.x * p2.y) - (p2.x * p1.y)
    return to_decimal(abs(total) / Decimal("2"))


def compute_bbox(polygon: List[Point2D]) -> BoundingBox:
    xs = [p.x for p in polygon]
    ys = [p.y for p in polygon]
    return BoundingBox(
        min_x=min(xs),
        min_y=min(ys),
        max_x=max(xs),
        max_y=max(ys),
    )


def rect_polygon(min_x: Any, min_y: Any, max_x: Any, max_y: Any) -> List[Point2D]:
    x0, y0 = to_decimal(min_x), to_decimal(min_y)
    x1, y1 = to_decimal(max_x), to_decimal(max_y)
    return [
        Point2D(x0, y0),
        Point2D(x1, y0),
        Point2D(x1, y1),
        Point2D(x0, y1),
    ]


@dataclass
class OwnershipRecord:
    from_owner: str
    to_owner: str
    price: Decimal
    status_after: OwnershipStatus
    timestamp: str
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "from_owner": self.from_owner,
            "to_owner": self.to_owner,
            "price": dec_str(self.price),
            "status_after": self.status_after.value,
            "timestamp": self.timestamp,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OwnershipRecord":
        return cls(
            from_owner=data["from_owner"],
            to_owner=data["to_owner"],
            price=to_decimal(data["price"]),
            status_after=OwnershipStatus(data["status_after"]),
            timestamp=data["timestamp"],
            note=data.get("note", ""),
        )


@dataclass
class Parcel:
    """Geographic land parcel with geometry, ownership log, network coordinates, and flags."""

    parcel_id: str
    geo: GeoHierarchyRef
    polygon: List[Point2D]
    owner_id: str
    ownership_status: OwnershipStatus
    base_value: Decimal
    zone_type: Optional[str] = None
    overlay_id: Optional[str] = None
    block_id: Optional[str] = None
    road_connections: List[str] = field(default_factory=list)
    service_access_scores: Dict[str, Decimal] = field(default_factory=dict)
    buildable: bool = True
    restrictions: List[str] = field(default_factory=list)
    ownership_history: List[OwnershipRecord] = field(default_factory=list)
    adjacent_parcel_ids: List[str] = field(default_factory=list)
    asking_price: Optional[Decimal] = None
    parent_parcel_id: Optional[str] = None
    description_en: str = ""
    description_fa: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def area_sqm(self) -> Decimal:
        return compute_polygon_area(self.polygon)

    @property
    def bounding_box(self) -> BoundingBox:
        return compute_bbox(self.polygon)

    @property
    def network_center(self) -> Point2D:
        bb = self.bounding_box
        return Point2D(
            x=to_decimal((bb.min_x + bb.max_x) / Decimal("2")),
            y=to_decimal((bb.min_y + bb.max_y) / Decimal("2")),
        )

    def average_service_score(self) -> Decimal:
        if not self.service_access_scores:
            return Decimal("0.00")
        total = sum(self.service_access_scores.values(), Decimal("0.00"))
        return to_decimal(total / Decimal(str(len(self.service_access_scores))))

    def transfer_ownership(
        self,
        new_owner_id: str,
        price: Any,
        new_status: OwnershipStatus = OwnershipStatus.PRIVATE,
        note: str = "",
        timestamp: Optional[str] = None,
    ) -> OwnershipRecord:
        if self.ownership_status == OwnershipStatus.PROTECTED and new_status != OwnershipStatus.PROTECTED:
            raise ValueError(f"Protected parcel {self.parcel_id} cannot change ownership status.")
        ts = timestamp or datetime.now(timezone.utc).isoformat()
        rec = OwnershipRecord(
            from_owner=self.owner_id,
            to_owner=new_owner_id,
            price=to_decimal(price),
            status_after=new_status,
            timestamp=ts,
            note=note,
        )
        self.owner_id = new_owner_id
        self.ownership_status = new_status
        if new_status != OwnershipStatus.FOR_SALE:
            self.asking_price = None
        self.ownership_history.append(rec)
        return rec

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "parcel_id": self.parcel_id,
            "geo": self.geo.to_dict(),
            "polygon": [p.to_dict() for p in self.polygon],
            "area_sqm": dec_str(self.area_sqm),
            "bounding_box": self.bounding_box.to_dict(),
            "network_center": self.network_center.to_dict(),
            "owner_id": self.owner_id,
            "ownership_status": self.ownership_status.value,
            "base_value": dec_str(self.base_value),
            "asking_price": dec_str(self.asking_price) if self.asking_price is not None else None,
            "zone_type": self.zone_type,
            "overlay_id": self.overlay_id,
            "block_id": self.block_id,
            "road_connections": list(self.road_connections),
            "service_access_scores": {k: dec_str(v) for k, v in self.service_access_scores.items()},
            "buildable": self.buildable,
            "restrictions": list(self.restrictions),
            "ownership_history": [r.to_dict() for r in self.ownership_history],
            "adjacent_parcel_ids": list(self.adjacent_parcel_ids),
            "parent_parcel_id": self.parent_parcel_id,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Parcel":
        return cls(
            parcel_id=data["parcel_id"],
            geo=GeoHierarchyRef.from_dict(data["geo"]),
            polygon=[Point2D.from_dict(p) for p in data["polygon"]],
            owner_id=data["owner_id"],
            ownership_status=OwnershipStatus(data["ownership_status"]),
            base_value=to_decimal(data["base_value"]),
            asking_price=to_decimal(data["asking_price"]) if data.get("asking_price") is not None else None,
            zone_type=data.get("zone_type"),
            overlay_id=data.get("overlay_id"),
            block_id=data.get("block_id"),
            road_connections=list(data.get("road_connections", [])),
            service_access_scores={
                k: to_decimal(v) for k, v in data.get("service_access_scores", {}).items()
            },
            buildable=bool(data.get("buildable", True)),
            restrictions=list(data.get("restrictions", [])),
            ownership_history=[OwnershipRecord.from_dict(r) for r in data.get("ownership_history", [])],
            adjacent_parcel_ids=list(data.get("adjacent_parcel_ids", [])),
            parent_parcel_id=data.get("parent_parcel_id"),
            description_en=data.get("description_en", ""),
            description_fa=data.get("description_fa", ""),
            metadata=copy.deepcopy(data.get("metadata", {})),
        )


def subdivide_parcel(
    parcel: Parcel,
    parts: int = 2,
    axis: str = "x",
    id_prefix: Optional[str] = None,
) -> Tuple[Parcel, ...]:
    """Subdivide a parcel along its bounding-box axis into ``parts`` child parcels.

    Preserves ownership, zoning, restrictions, road connections, and computes
    proportional Decimal base values. Raises ValueError for protected parcels
    or parcels carrying the ``no_subdivision`` restriction.
    """
    if parts < 2:
        raise ValueError("parts must be >= 2")
    if axis not in ("x", "y"):
        raise ValueError("axis must be 'x' or 'y'")
    if parcel.ownership_status == OwnershipStatus.PROTECTED or "no_subdivision" in parcel.restrictions:
        raise ValueError(f"Parcel {parcel.parcel_id} cannot be subdivided due to protection restrictions.")

    bb = parcel.bounding_box
    prefix = id_prefix or f"{parcel.parcel_id}-S"
    children: List[Parcel] = []

    span = bb.width() if axis == "x" else bb.height()
    step = span / Decimal(str(parts))
    allocated_value = Decimal("0.00")

    for i in range(parts):
        if axis == "x":
            x0 = to_decimal(bb.min_x + step * i)
            x1 = bb.max_x if i == parts - 1 else to_decimal(bb.min_x + step * (i + 1))
            poly = rect_polygon(x0, bb.min_y, x1, bb.max_y)
        else:
            y0 = to_decimal(bb.min_y + step * i)
            y1 = bb.max_y if i == parts - 1 else to_decimal(bb.min_y + step * (i + 1))
            poly = rect_polygon(bb.min_x, y0, bb.max_x, y1)

        if i == parts - 1:
            child_val = to_decimal(parcel.base_value - allocated_value)
        else:
            child_val = to_decimal(parcel.base_value / Decimal(str(parts)))
            allocated_value += child_val

        child_id = f"{prefix}{i + 1:02d}"
        child = Parcel(
            parcel_id=child_id,
            geo=parcel.geo,
            polygon=poly,
            owner_id=parcel.owner_id,
            ownership_status=parcel.ownership_status,
            base_value=child_val,
            asking_price=to_decimal(parcel.asking_price / Decimal(str(parts))) if parcel.asking_price is not None else None,
            zone_type=parcel.zone_type,
            overlay_id=parcel.overlay_id,
            block_id=parcel.block_id,
            road_connections=list(parcel.road_connections),
            service_access_scores=dict(parcel.service_access_scores),
            buildable=parcel.buildable,
            restrictions=list(parcel.restrictions),
            ownership_history=copy.deepcopy(parcel.ownership_history),
            parent_parcel_id=parcel.parcel_id,
            description_en=f"Subdivision {i + 1} of {parcel.parcel_id}",
            description_fa=f"تفکیک {i + 1} از {parcel.parcel_id}",
            metadata=copy.deepcopy(parcel.metadata),
        )
        children.append(child)

    # Link adjacent sibling parcels
    for idx in range(len(children)):
        if idx > 0:
            children[idx].adjacent_parcel_ids.append(children[idx - 1].parcel_id)
        if idx < len(children) - 1:
            children[idx].adjacent_parcel_ids.append(children[idx + 1].parcel_id)

    return tuple(children)
