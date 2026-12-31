"""Section D: Electricity Consumers & Decimal Billing (7 Sectors).

Covers residential, commercial, industrial, healthcare/hospitals, universities,
electric transit, and public buildings with daily load curves, seasonal shifts,
Decimal billing, payment history, and demand-side management (DSM).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import WeatherSnapshot
from .types_and_decimal import clamp_decimal, dec_str, q_energy, q_money, q_ratio, to_decimal


class ConsumerSector(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    HEALTHCARE = "healthcare"
    UNIVERSITY = "university"
    ELECTRIC_TRANSIT = "electric_transit"
    PUBLIC_BUILDINGS = "public_buildings"


# Fictional tariff multipliers per sector (relative to base tariff)
SECTOR_TARIFF_MULTIPLIER: Dict[ConsumerSector, Decimal] = {
    ConsumerSector.RESIDENTIAL: Decimal("1.00"),
    ConsumerSector.COMMERCIAL: Decimal("1.18"),
    ConsumerSector.INDUSTRIAL: Decimal("0.92"),
    ConsumerSector.HEALTHCARE: Decimal("0.88"),
    ConsumerSector.UNIVERSITY: Decimal("0.90"),
    ConsumerSector.ELECTRIC_TRANSIT: Decimal("0.85"),
    ConsumerSector.PUBLIC_BUILDINGS: Decimal("0.95"),
}

SEASONAL_MULTIPLIER: Dict[str, Decimal] = {
    "spring": Decimal("0.95"),
    "summer": Decimal("1.28"),
    "autumn": Decimal("0.98"),
    "winter": Decimal("1.22"),
}


def daily_load_factor(sector: ConsumerSector, hour: int) -> Decimal:
    """Return normalized hourly load curve factor (0.35 to 1.45) for a given hour 0..23."""
    h = int(hour) % 24
    if sector == ConsumerSector.RESIDENTIAL:
        if 18 <= h <= 22:
            return Decimal("1.38")
        if 7 <= h <= 9:
            return Decimal("1.15")
        if 0 <= h <= 5:
            return Decimal("0.52")
        return Decimal("0.88")
    if sector == ConsumerSector.COMMERCIAL:
        if 9 <= h <= 18:
            return Decimal("1.32")
        if 19 <= h <= 21:
            return Decimal("1.05")
        return Decimal("0.42")
    if sector == ConsumerSector.INDUSTRIAL:
        if 7 <= h <= 19:
            return Decimal("1.22")
        return Decimal("0.82")
    if sector == ConsumerSector.HEALTHCARE:
        # Hospitals run steady critical loads around the clock
        if 8 <= h <= 20:
            return Decimal("1.08")
        return Decimal("0.94")
    if sector == ConsumerSector.UNIVERSITY:
        if 9 <= h <= 17:
            return Decimal("1.26")
        if 18 <= h <= 21:
            return Decimal("0.86")
        return Decimal("0.48")
    if sector == ConsumerSector.ELECTRIC_TRANSIT:
        if 7 <= h <= 9 or 17 <= h <= 20:
            return Decimal("1.42")
        if 10 <= h <= 16:
            return Decimal("0.95")
        return Decimal("0.38")
    # PUBLIC_BUILDINGS
    if 8 <= h <= 17:
        return Decimal("1.20")
    return Decimal("0.50")


@dataclass
class ElectricityBill:
    bill_id: str
    consumer_id: str
    period_label: str
    consumption_kwh: Decimal
    unit_rate_per_kwh: Decimal
    amount_due: Decimal
    paid: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bill_id": self.bill_id,
            "consumer_id": self.consumer_id,
            "period_label": self.period_label,
            "consumption_kwh": dec_str(self.consumption_kwh),
            "unit_rate_per_kwh": dec_str(self.unit_rate_per_kwh),
            "amount_due": dec_str(self.amount_due),
            "paid": self.paid,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ElectricityBill":
        return cls(
            bill_id=str(data["bill_id"]),
            consumer_id=str(data["consumer_id"]),
            period_label=str(data["period_label"]),
            consumption_kwh=q_energy(data["consumption_kwh"]),
            unit_rate_per_kwh=q_money(data["unit_rate_per_kwh"]),
            amount_due=q_money(data["amount_due"]),
            paid=bool(data.get("paid", False)),
        )


@dataclass
class ConsumerAccount:
    consumer_id: str
    name: str
    sector: ConsumerSector
    base_demand_mw: Decimal
    zone_node_id: Optional[str] = None
    dsm_efficiency_bonus: Decimal = Decimal("0.0000")   # 0.0 to 0.30 permanent reduction
    active_load_shed_ratio: Decimal = Decimal("0.0000") # 0.0 to 0.40 temporary shedding
    bills: List[ElectricityBill] = field(default_factory=list)
    payment_history: List[Dict[str, str]] = field(default_factory=list)

    @property
    def is_critical(self) -> bool:
        return self.sector in (ConsumerSector.HEALTHCARE, ConsumerSector.ELECTRIC_TRANSIT)

    def current_demand_mw(
        self,
        hour: int = 12,
        weather: Optional[WeatherSnapshot] = None,
        surge_multiplier: Any = "1.0",
    ) -> Decimal:
        curve = daily_load_factor(self.sector, hour)
        season_mult = Decimal("1.0")
        temp_mult = Decimal("1.0")
        if weather is not None:
            season_mult = SEASONAL_MULTIPLIER.get(weather.season, Decimal("1.0"))
            temp_mult = weather.temperature_demand_multiplier()
        surge = to_decimal(surge_multiplier)
        dsm_factor = Decimal("1.0") - clamp_decimal(
            self.dsm_efficiency_bonus, Decimal("0"), Decimal("0.30")
        )
        shed_factor = Decimal("1.0") - clamp_decimal(
            self.active_load_shed_ratio, Decimal("0"), Decimal("0.40")
        )
        demand = self.base_demand_mw * curve * season_mult * temp_mult * surge * dsm_factor * shed_factor
        return q_energy(max(Decimal("0.000"), demand))

    def apply_efficiency_upgrade(self, reduction_ratio: Any) -> None:
        new_val = self.dsm_efficiency_bonus + to_decimal(reduction_ratio)
        self.dsm_efficiency_bonus = q_ratio(clamp_decimal(new_val, Decimal("0"), Decimal("0.30")))

    def activate_load_shedding(self, ratio: Any) -> Decimal:
        """Activate temporary DSM load shedding (critical sectors capped at 5%)."""
        cap = Decimal("0.05") if self.is_critical else Decimal("0.35")
        self.active_load_shed_ratio = q_ratio(clamp_decimal(to_decimal(ratio), Decimal("0"), cap))
        return self.active_load_shed_ratio

    def clear_load_shedding(self) -> None:
        self.active_load_shed_ratio = Decimal("0.0000")

    def generate_bill(
        self,
        bill_id: str,
        period_label: str,
        consumption_mwh: Any,
        base_tariff_per_kwh: Any,
    ) -> ElectricityBill:
        kwh = q_energy(to_decimal(consumption_mwh) * Decimal("1000"))
        rate = q_money(to_decimal(base_tariff_per_kwh) * SECTOR_TARIFF_MULTIPLIER[self.sector])
        amount = q_money(kwh * rate)
        bill = ElectricityBill(
            bill_id=bill_id,
            consumer_id=self.consumer_id,
            period_label=period_label,
            consumption_kwh=kwh,
            unit_rate_per_kwh=rate,
            amount_due=amount,
            paid=False,
        )
        self.bills.append(bill)
        return bill

    def pay_bill(self, bill_id: str, payment_date: str = "day-1") -> Decimal:
        for bill in self.bills:
            if bill.bill_id == bill_id:
                if bill.paid:
                    return Decimal("0.00")
                bill.paid = True
                self.payment_history.append(
                    {
                        "bill_id": bill.bill_id,
                        "date": payment_date,
                        "amount_paid": dec_str(bill.amount_due),
                    }
                )
                return bill.amount_due
        raise KeyError(f"Bill not found: {bill_id}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "consumer_id": self.consumer_id,
            "name": self.name,
            "sector": self.sector.value,
            "base_demand_mw": dec_str(self.base_demand_mw),
            "zone_node_id": self.zone_node_id,
            "dsm_efficiency_bonus": dec_str(self.dsm_efficiency_bonus),
            "active_load_shed_ratio": dec_str(self.active_load_shed_ratio),
            "bills": [b.to_dict() for b in self.bills],
            "payment_history": list(self.payment_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConsumerAccount":
        return cls(
            consumer_id=str(data["consumer_id"]),
            name=str(data["name"]),
            sector=ConsumerSector(data["sector"]),
            base_demand_mw=q_energy(data["base_demand_mw"]),
            zone_node_id=data.get("zone_node_id"),
            dsm_efficiency_bonus=q_ratio(data.get("dsm_efficiency_bonus", "0")),
            active_load_shed_ratio=q_ratio(data.get("active_load_shed_ratio", "0")),
            bills=[ElectricityBill.from_dict(b) for b in data.get("bills", [])],
            payment_history=list(data.get("payment_history", [])),
        )
