"""Section A: Foreign Trade Structure.

Models foreign trade organizations, Ministry of Commerce, import/export departments,
international trade offices, order registration system, goods categories,
origin/destination tracking, target markets, annual trade statistics,
Decimal trade balances (exports - imports), and country trade reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .goods_market import CATEGORY_KEYS
from .models import D, ZERO, dec_to_str, make_id, q_money, q_qty


@dataclass
class TradeOffice:
    office_id: str
    country_id: str
    name: str
    city: str
    office_type: str  # "ministry", "import_export_dept", "foreign_trade_org", "intl_office"
    target_markets: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "office_id": self.office_id,
            "country_id": self.country_id,
            "name": self.name,
            "city": self.city,
            "office_type": self.office_type,
            "target_markets": list(self.target_markets),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TradeOffice":
        return cls(
            office_id=str(data["office_id"]),
            country_id=str(data["country_id"]),
            name=str(data["name"]),
            city=str(data["city"]),
            office_type=str(data["office_type"]),
            target_markets=[str(x) for x in data.get("target_markets", [])],  # type: ignore[union-attr]
        )


@dataclass
class OrderRegistration:
    reg_id: str
    country_id: str
    origin_country_id: str
    destination_country_id: str
    good_id: str
    category: str
    direction: str  # "import" or "export"
    quantity: Decimal
    declared_value: Decimal
    currency: str
    day: int
    status: str = "registered"  # registered | approved | rejected | completed

    def to_dict(self) -> Dict[str, object]:
        return {
            "reg_id": self.reg_id,
            "country_id": self.country_id,
            "origin_country_id": self.origin_country_id,
            "destination_country_id": self.destination_country_id,
            "good_id": self.good_id,
            "category": self.category,
            "direction": self.direction,
            "quantity": dec_to_str(self.quantity),
            "declared_value": dec_to_str(self.declared_value),
            "currency": self.currency,
            "day": self.day,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "OrderRegistration":
        return cls(
            reg_id=str(data["reg_id"]),
            country_id=str(data["country_id"]),
            origin_country_id=str(data["origin_country_id"]),
            destination_country_id=str(data["destination_country_id"]),
            good_id=str(data["good_id"]),
            category=str(data["category"]),
            direction=str(data["direction"]),
            quantity=q_qty(data["quantity"]),
            declared_value=q_money(data["declared_value"]),
            currency=str(data["currency"]),
            day=int(data["day"]),
            status=str(data.get("status", "registered")),
        )


@dataclass
class CountryTradeStats:
    country_id: str
    year: int
    exports_total: Decimal = ZERO
    imports_total: Decimal = ZERO
    shipments_in: int = 0
    shipments_out: int = 0
    by_category_exports: Dict[str, Decimal] = field(default_factory=dict)
    by_category_imports: Dict[str, Decimal] = field(default_factory=dict)
    partner_volumes: Dict[str, Decimal] = field(default_factory=dict)

    @property
    def trade_balance(self) -> Decimal:
        """Trade balance = exports - imports (Decimal)."""
        return q_money(self.exports_total - self.imports_total)

    def to_dict(self) -> Dict[str, object]:
        return {
            "country_id": self.country_id,
            "year": self.year,
            "exports_total": dec_to_str(self.exports_total),
            "imports_total": dec_to_str(self.imports_total),
            "trade_balance": dec_to_str(self.trade_balance),
            "shipments_in": self.shipments_in,
            "shipments_out": self.shipments_out,
            "by_category_exports": {k: dec_to_str(v) for k, v in sorted(self.by_category_exports.items())},
            "by_category_imports": {k: dec_to_str(v) for k, v in sorted(self.by_category_imports.items())},
            "partner_volumes": {k: dec_to_str(v) for k, v in sorted(self.partner_volumes.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CountryTradeStats":
        return cls(
            country_id=str(data["country_id"]),
            year=int(data["year"]),
            exports_total=q_money(data["exports_total"]),
            imports_total=q_money(data["imports_total"]),
            shipments_in=int(data.get("shipments_in", 0)),
            shipments_out=int(data.get("shipments_out", 0)),
            by_category_exports={k: q_money(v) for k, v in data.get("by_category_exports", {}).items()},  # type: ignore[union-attr]
            by_category_imports={k: q_money(v) for k, v in data.get("by_category_imports", {}).items()},  # type: ignore[union-attr]
            partner_volumes={k: q_money(v) for k, v in data.get("partner_volumes", {}).items()},  # type: ignore[union-attr]
        )


class ForeignTradeStructure:
    """Institutional trade structure, order registry, and annual trade statistics."""

    def __init__(self, current_year: int = 2026) -> None:
        self.current_year = current_year
        self.offices: Dict[str, TradeOffice] = {}
        self.registrations: Dict[str, OrderRegistration] = {}
        self.annual_stats: Dict[str, CountryTradeStats] = {}
        self.goods_categories: List[str] = list(CATEGORY_KEYS)
        self._reg_counter = 0

    def _stats_key(self, country_id: str, year: Optional[int] = None) -> str:
        return f"{country_id}:{year or self.current_year}"

    def ensure_country_stats(self, country_id: str, year: Optional[int] = None) -> CountryTradeStats:
        yr = year or self.current_year
        key = self._stats_key(country_id, yr)
        if key not in self.annual_stats:
            self.annual_stats[key] = CountryTradeStats(country_id=country_id, year=yr)
        return self.annual_stats[key]

    def register_office(self, office: TradeOffice) -> TradeOffice:
        self.offices[office.office_id] = office
        return office

    def seed_default_offices(self) -> None:
        defaults = [
            TradeOffice("OFF-ARI-MIN", "ARI", "Ministry of Commerce - Ariana", "Ariana Capital", "ministry", ["VEL", "SOL", "NOR"]),
            TradeOffice("OFF-ARI-FTO", "ARI", "Ariana Foreign Trade Organization", "Ariana Capital", "foreign_trade_org", ["VEL", "SOL"]),
            TradeOffice("OFF-VEL-DEP", "VEL", "Veloria Import/Export Department", "Port Veloria", "import_export_dept", ["ARI", "SOL", "NOR"]),
            TradeOffice("OFF-SOL-INT", "SOL", "Solis International Trade Office", "Solis Harbor", "intl_office", ["ARI", "VEL", "NOR"]),
            TradeOffice("OFF-NOR-MIN", "NOR", "Ministry of Commerce - Nordhaven", "Nordhaven City", "ministry", ["ARI", "VEL", "SOL"]),
        ]
        for o in defaults:
            self.register_office(o)

    def register_order(
        self,
        country_id: str,
        origin_country_id: str,
        destination_country_id: str,
        good_id: str,
        category: str,
        direction: str,
        quantity: Decimal,
        declared_value: Decimal,
        currency: str,
        day: int,
    ) -> OrderRegistration:
        self._reg_counter += 1
        reg = OrderRegistration(
            reg_id=make_id("REG", self._reg_counter),
            country_id=country_id,
            origin_country_id=origin_country_id,
            destination_country_id=destination_country_id,
            good_id=good_id,
            category=category,
            direction=direction,
            quantity=q_qty(quantity),
            declared_value=q_money(declared_value),
            currency=currency,
            day=day,
        )
        self.registrations[reg.reg_id] = reg
        return reg

    def approve_order(self, reg_id: str) -> OrderRegistration:
        reg = self.registrations[reg_id]
        reg.status = "approved"
        return reg

    def complete_order(self, reg_id: str) -> OrderRegistration:
        reg = self.registrations[reg_id]
        reg.status = "completed"
        return reg

    def record_export(
        self,
        country_id: str,
        partner_country_id: str,
        category: str,
        value: Decimal,
        year: Optional[int] = None,
    ) -> CountryTradeStats:
        stats = self.ensure_country_stats(country_id, year)
        amt = q_money(value)
        stats.exports_total = q_money(stats.exports_total + amt)
        stats.shipments_out += 1
        stats.by_category_exports[category] = q_money(stats.by_category_exports.get(category, ZERO) + amt)
        stats.partner_volumes[partner_country_id] = q_money(stats.partner_volumes.get(partner_country_id, ZERO) + amt)
        return stats

    def record_import(
        self,
        country_id: str,
        partner_country_id: str,
        category: str,
        value: Decimal,
        year: Optional[int] = None,
    ) -> CountryTradeStats:
        stats = self.ensure_country_stats(country_id, year)
        amt = q_money(value)
        stats.imports_total = q_money(stats.imports_total + amt)
        stats.shipments_in += 1
        stats.by_category_imports[category] = q_money(stats.by_category_imports.get(category, ZERO) + amt)
        stats.partner_volumes[partner_country_id] = q_money(stats.partner_volumes.get(partner_country_id, ZERO) + amt)
        return stats

    def country_trade_report(self, country_id: str, year: Optional[int] = None) -> Dict[str, object]:
        stats = self.ensure_country_stats(country_id, year)
        offices = [o.to_dict() for o in self.offices.values() if o.country_id == country_id]
        return {
            "country_id": country_id,
            "year": stats.year,
            "offices": offices,
            "exports_total": dec_to_str(stats.exports_total),
            "imports_total": dec_to_str(stats.imports_total),
            "trade_balance": dec_to_str(stats.trade_balance),
            "shipments_in": stats.shipments_in,
            "shipments_out": stats.shipments_out,
            "by_category_exports": {k: dec_to_str(v) for k, v in sorted(stats.by_category_exports.items())},
            "by_category_imports": {k: dec_to_str(v) for k, v in sorted(stats.by_category_imports.items())},
            "partner_volumes": {k: dec_to_str(v) for k, v in sorted(stats.partner_volumes.items())},
        }

    def to_dict(self) -> Dict[str, object]:
        return {
            "current_year": self.current_year,
            "reg_counter": self._reg_counter,
            "offices": {k: v.to_dict() for k, v in sorted(self.offices.items())},
            "registrations": {k: v.to_dict() for k, v in sorted(self.registrations.items())},
            "annual_stats": {k: v.to_dict() for k, v in sorted(self.annual_stats.items())},
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self.current_year = int(data.get("current_year", 2026))
        self._reg_counter = int(data.get("reg_counter", 0))
        self.offices = {k: TradeOffice.from_dict(v) for k, v in data.get("offices", {}).items()}  # type: ignore[union-attr]
        self.registrations = {k: OrderRegistration.from_dict(v) for k, v in data.get("registrations", {}).items()}  # type: ignore[union-attr]
        self.annual_stats = {k: CountryTradeStats.from_dict(v) for k, v in data.get("annual_stats", {}).items()}  # type: ignore[union-attr]
