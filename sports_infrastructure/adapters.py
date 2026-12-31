"""Clean typed adapter hooks connecting sports_infrastructure to external systems.

These protocols allow integration with locations/places, economy/banking, jobs,
and sports_integration_qa without duplicating unrelated simulation systems.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from .models import Coordinates, money


@dataclass
class TransactionReceipt:
    success: bool
    transaction_id: str
    amount: Decimal
    message: str = ""


@runtime_checkable
class LocationsAdapter(Protocol):
    """Hook for resolving city/district metadata and geographic coordinates."""

    def resolve_coordinates(self, city: str, district: str) -> Optional[Coordinates]:
        ...

    def register_place(self, place_id: str, name: str, city: str, district: str, coords: Coordinates) -> bool:
        ...


@runtime_checkable
class EconomyAdapter(Protocol):
    """Hook for charging fees/tuition and recording revenue/salaries."""

    def charge(self, account_id: str, amount: Decimal, reason: str) -> TransactionReceipt:
        ...

    def credit(self, account_id: str, amount: Decimal, reason: str) -> TransactionReceipt:
        ...


@runtime_checkable
class JobsAdapter(Protocol):
    """Hook for registering sports roles/positions and payroll linkage."""

    def register_position(self, staff_id: str, unit_id: str, role: str, salary: Decimal) -> bool:
        ...

    def remove_position(self, staff_id: str, unit_id: str) -> bool:
        ...


@runtime_checkable
class SportsIntegrationQAAdapter(Protocol):
    """Hook for reporting state changes or QA events to sports_integration_qa."""

    def emit_event(self, event_name: str, payload: Dict[str, Any]) -> None:
        ...


class NullLocationsAdapter:
    """Default standalone in-memory LocationsAdapter."""

    def __init__(self) -> None:
        self.places: Dict[str, Dict[str, Any]] = {}

    def resolve_coordinates(self, city: str, district: str) -> Optional[Coordinates]:
        for place in self.places.values():
            if place["city"] == city and place["district"] == district:
                return place["coords"]
        return None

    def register_place(self, place_id: str, name: str, city: str, district: str, coords: Coordinates) -> bool:
        self.places[place_id] = {
            "name": name,
            "city": city,
            "district": district,
            "coords": coords,
        }
        return True


class NullEconomyAdapter:
    """Default standalone in-memory EconomyAdapter using Decimal ledger."""

    def __init__(self) -> None:
        self._counter = 0
        self.ledger: List[Dict[str, Any]] = []

    def charge(self, account_id: str, amount: Decimal, reason: str) -> TransactionReceipt:
        self._counter += 1
        amt = money(amount)
        tx_id = f"TX-CHG-{self._counter:05d}"
        self.ledger.append({"tx_id": tx_id, "type": "charge", "account_id": account_id, "amount": amt, "reason": reason})
        return TransactionReceipt(success=True, transaction_id=tx_id, amount=amt, message="ok")

    def credit(self, account_id: str, amount: Decimal, reason: str) -> TransactionReceipt:
        self._counter += 1
        amt = money(amount)
        tx_id = f"TX-CRD-{self._counter:05d}"
        self.ledger.append({"tx_id": tx_id, "type": "credit", "account_id": account_id, "amount": amt, "reason": reason})
        return TransactionReceipt(success=True, transaction_id=tx_id, amount=amt, message="ok")


class NullJobsAdapter:
    """Default standalone in-memory JobsAdapter."""

    def __init__(self) -> None:
        self.positions: Dict[str, Dict[str, Any]] = {}

    def register_position(self, staff_id: str, unit_id: str, role: str, salary: Decimal) -> bool:
        self.positions[f"{unit_id}:{staff_id}"] = {
            "staff_id": staff_id,
            "unit_id": unit_id,
            "role": role,
            "salary": money(salary),
        }
        return True

    def remove_position(self, staff_id: str, unit_id: str) -> bool:
        return self.positions.pop(f"{unit_id}:{staff_id}", None) is not None


class NullSportsIntegrationQAAdapter:
    """Default standalone in-memory QA event recorder."""

    def __init__(self) -> None:
        self.events: List[Dict[str, Any]] = []

    def emit_event(self, event_name: str, payload: Dict[str, Any]) -> None:
        self.events.append({"event_name": event_name, "payload": payload})


@dataclass
class SportsAdapters:
    """Bundle of optional integration adapters."""

    locations: LocationsAdapter
    economy: EconomyAdapter
    jobs: JobsAdapter
    qa: SportsIntegrationQAAdapter

    @classmethod
    def default(cls) -> "SportsAdapters":
        return cls(
            locations=NullLocationsAdapter(),
            economy=NullEconomyAdapter(),
            jobs=NullJobsAdapter(),
            qa=NullSportsIntegrationQAAdapter(),
        )
