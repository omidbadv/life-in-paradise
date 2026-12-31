"""Section E: Energy Storage Systems.

Covers grid-scale batteries, residential storage, and commercial storage with MWh capacity,
state of charge (SoC), charge/discharge MW limits, Decimal maintenance cost, solar/wind
intermittency coupling, and peak-shaving grid balance.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .types_and_decimal import clamp_decimal, dec_str, q_energy, q_money, q_ratio, to_decimal


class StorageTier(str, Enum):
    GRID_SCALE = "grid_scale"
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"


@dataclass
class EnergyStorageUnit:
    storage_id: str
    name: str
    tier: StorageTier
    capacity_mwh: Decimal
    stored_mwh: Decimal
    max_charge_mw: Decimal
    max_discharge_mw: Decimal
    round_trip_efficiency: Decimal = Decimal("0.9000")
    maintenance_cost_monthly: Decimal = Decimal("1200.00")

    @property
    def state_of_charge_ratio(self) -> Decimal:
        if self.capacity_mwh <= Decimal("0"):
            return Decimal("0.0000")
        return q_ratio(clamp_decimal(self.stored_mwh / self.capacity_mwh, Decimal("0"), Decimal("1")))

    @property
    def state_of_charge_percent(self) -> Decimal:
        return q_ratio(self.state_of_charge_ratio * Decimal("100"))

    def charge(self, requested_mw: Any, hours: Any = "1.0") -> Decimal:
        """Charge the battery up to max_charge_mw and capacity limit. Returns MW absorbed."""
        req = min(q_energy(requested_mw), self.max_charge_mw)
        if req <= Decimal("0"):
            return Decimal("0.000")
        hrs = to_decimal(hours)
        headroom = max(Decimal("0.000"), self.capacity_mwh - self.stored_mwh)
        effective_added = min(req * hrs * self.round_trip_efficiency, headroom)
        self.stored_mwh = q_energy(self.stored_mwh + effective_added)
        if hrs <= Decimal("0") or self.round_trip_efficiency <= Decimal("0"):
            return Decimal("0.000")
        return q_energy(effective_added / (hrs * self.round_trip_efficiency))

    def discharge(self, requested_mw: Any, hours: Any = "1.0") -> Decimal:
        """Discharge the battery up to max_discharge_mw and available SoC. Returns MW supplied."""
        req = min(q_energy(requested_mw), self.max_discharge_mw)
        if req <= Decimal("0"):
            return Decimal("0.000")
        hrs = to_decimal(hours)
        # Keep a 5% reserve floor to protect battery lifespan
        min_floor = self.capacity_mwh * Decimal("0.05")
        usable_mwh = max(Decimal("0.000"), self.stored_mwh - min_floor)
        delivered_mwh = min(req * hrs, usable_mwh)
        self.stored_mwh = q_energy(self.stored_mwh - delivered_mwh)
        if hrs <= Decimal("0"):
            return Decimal("0.000")
        return q_energy(delivered_mwh / hrs)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "storage_id": self.storage_id,
            "name": self.name,
            "tier": self.tier.value,
            "capacity_mwh": dec_str(self.capacity_mwh),
            "stored_mwh": dec_str(self.stored_mwh),
            "max_charge_mw": dec_str(self.max_charge_mw),
            "max_discharge_mw": dec_str(self.max_discharge_mw),
            "round_trip_efficiency": dec_str(self.round_trip_efficiency),
            "maintenance_cost_monthly": dec_str(self.maintenance_cost_monthly),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnergyStorageUnit":
        return cls(
            storage_id=str(data["storage_id"]),
            name=str(data["name"]),
            tier=StorageTier(data["tier"]),
            capacity_mwh=q_energy(data["capacity_mwh"]),
            stored_mwh=q_energy(data["stored_mwh"]),
            max_charge_mw=q_energy(data["max_charge_mw"]),
            max_discharge_mw=q_energy(data["max_discharge_mw"]),
            round_trip_efficiency=q_ratio(data.get("round_trip_efficiency", "0.9000")),
            maintenance_cost_monthly=q_money(data.get("maintenance_cost_monthly", "1200.00")),
        )


def dispatch_storage_for_peak_shaving(
    units: List[EnergyStorageUnit],
    deficit_mw: Any,
    hours: Any = "1.0",
) -> Decimal:
    """Discharge available storage units (grid-scale first) to cover a peak-demand deficit."""
    remaining = q_energy(max(Decimal("0"), to_decimal(deficit_mw)))
    if remaining <= Decimal("0"):
        return Decimal("0.000")
    order = {
        StorageTier.GRID_SCALE: 0,
        StorageTier.COMMERCIAL: 1,
        StorageTier.RESIDENTIAL: 2,
    }
    supplied = Decimal("0.000")
    for unit in sorted(units, key=lambda u: order.get(u.tier, 9)):
        if remaining <= Decimal("0"):
            break
        discharged = unit.discharge(remaining, hours=hours)
        supplied = q_energy(supplied + discharged)
        remaining = q_energy(max(Decimal("0"), remaining - discharged))
    return supplied


def absorb_renewable_surplus(
    units: List[EnergyStorageUnit],
    surplus_mw: Any,
    hours: Any = "1.0",
) -> Decimal:
    """Store excess solar/wind generation in available batteries."""
    remaining = q_energy(max(Decimal("0"), to_decimal(surplus_mw)))
    absorbed = Decimal("0.000")
    for unit in units:
        if remaining <= Decimal("0"):
            break
        taken = unit.charge(remaining, hours=hours)
        absorbed = q_energy(absorbed + taken)
        remaining = q_energy(max(Decimal("0"), remaining - taken))
    return absorbed
