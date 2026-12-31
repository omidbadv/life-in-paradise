"""Adapter hooks for sibling Life in Paradise packages.

These adapters keep `visual_arts_fashion_creative` decoupled and stdlib-only
while providing typed integration points for:
- `cultural_infrastructure/`
- `architecture_interior_home/`
- `global_trade_customs/` (handicraft exports)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional

from .models import dec_str, to_decimal


@dataclass
class AdapterEvent:
    """Recorded cross-package integration event."""

    target_package: str
    event_type: str
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_package": self.target_package,
            "event_type": self.event_type,
            "payload": self.payload,
        }


class CulturalInfrastructureAdapter:
    """Hook into `cultural_infrastructure/` for museums, galleries, festivals."""

    target_package = "cultural_infrastructure"

    def __init__(self, handler: Optional[Callable[[AdapterEvent], Dict[str, Any]]] = None) -> None:
        self._handler = handler
        self.events: List[AdapterEvent] = []

    def register_venue(self, venue_id: str, name: str, venue_type: str, capacity: int) -> Dict[str, Any]:
        event = AdapterEvent(
            target_package=self.target_package,
            event_type="register_venue",
            payload={
                "venue_id": venue_id,
                "name": name,
                "venue_type": venue_type,
                "capacity": capacity,
            },
        )
        self.events.append(event)
        if self._handler:
            return self._handler(event)
        return {"status": "queued", "venue_id": venue_id, "package": self.target_package}

    def publish_event(self, event_id: str, venue_id: str, title: str, ticket_price: Decimal) -> Dict[str, Any]:
        event = AdapterEvent(
            target_package=self.target_package,
            event_type="publish_cultural_event",
            payload={
                "event_id": event_id,
                "venue_id": venue_id,
                "title": title,
                "ticket_price": dec_str(ticket_price),
            },
        )
        self.events.append(event)
        if self._handler:
            return self._handler(event)
        return {"status": "queued", "event_id": event_id, "package": self.target_package}


class ArchitectureInteriorAdapter:
    """Hook into `architecture_interior_home/` for design & construction specs."""

    target_package = "architecture_interior_home"

    def __init__(self, handler: Optional[Callable[[AdapterEvent], Dict[str, Any]]] = None) -> None:
        self._handler = handler
        self.events: List[AdapterEvent] = []

    def submit_design_spec(
        self,
        contract_id: str,
        discipline: str,
        project_name: str,
        estimated_build_cost: Decimal,
    ) -> Dict[str, Any]:
        event = AdapterEvent(
            target_package=self.target_package,
            event_type="submit_design_spec",
            payload={
                "contract_id": contract_id,
                "discipline": discipline,
                "project_name": project_name,
                "estimated_build_cost": dec_str(estimated_build_cost),
            },
        )
        self.events.append(event)
        if self._handler:
            return self._handler(event)
        return {"status": "accepted_stub", "contract_id": contract_id, "package": self.target_package}

    def register_goods_product(
        self,
        product_id: str,
        name: str,
        category: str,
        unit_price: Decimal,
    ) -> Dict[str, Any]:
        event = AdapterEvent(
            target_package=self.target_package,
            event_type="register_goods_product",
            payload={
                "product_id": product_id,
                "name": name,
                "category": category,
                "unit_price": dec_str(unit_price),
            },
        )
        self.events.append(event)
        if self._handler:
            return self._handler(event)
        return {"status": "listed_stub", "product_id": product_id, "package": self.target_package}


class GlobalTradeCustomsAdapter:
    """Hook into `global_trade_customs/` for handicraft & creative goods exports."""

    target_package = "global_trade_customs"

    def __init__(self, handler: Optional[Callable[[AdapterEvent], Dict[str, Any]]] = None) -> None:
        self._handler = handler
        self.events: List[AdapterEvent] = []

    def declare_handicraft_export(
        self,
        shipment_id: str,
        craft_type: str,
        item_name: str,
        quantity: int,
        declared_value: Decimal,
        destination_region: str,
    ) -> Dict[str, Any]:
        event = AdapterEvent(
            target_package=self.target_package,
            event_type="declare_handicraft_export",
            payload={
                "shipment_id": shipment_id,
                "craft_type": craft_type,
                "item_name": item_name,
                "quantity": quantity,
                "declared_value": dec_str(to_decimal(declared_value)),
                "destination_region": destination_region,
            },
        )
        self.events.append(event)
        if self._handler:
            return self._handler(event)
        return {
            "status": "cleared_stub",
            "shipment_id": shipment_id,
            "hs_category": "CREATIVE_HANDICRAFT",
            "package": self.target_package,
        }


@dataclass
class CreativeAdapters:
    """Container bundling all sibling package adapter hooks."""

    cultural_infrastructure: CulturalInfrastructureAdapter = field(
        default_factory=CulturalInfrastructureAdapter
    )
    architecture_interior_home: ArchitectureInteriorAdapter = field(
        default_factory=ArchitectureInteriorAdapter
    )
    global_trade_customs: GlobalTradeCustomsAdapter = field(
        default_factory=GlobalTradeCustomsAdapter
    )
