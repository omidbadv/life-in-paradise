"""Adapter interfaces for sibling Life-in-Paradise packages.

Provides clean duck-typed compatibility with:
- global_world_countries/
- global_trade_customs/ (FX rates & supply chain)
- global_travel_immigration/ (international hiring/relocation)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional, Protocol

from .core import D, rate, money


class WorldCountriesAdapter(Protocol):
    """Protocol for integrating with global_world_countries/."""

    def get_country_currency(self, country_code: str) -> str: ...
    def get_country_economic_index(self, country_code: str) -> Decimal: ...
    def get_corporate_tax_rate(self, country_code: str) -> Decimal: ...


class TradeCustomsAdapter(Protocol):
    """Protocol for integrating with global_trade_customs/."""

    def get_fx_rate(self, base_currency: str, quote_currency: str) -> Decimal: ...
    def estimate_logistics_and_tariff(
        self,
        origin_country: str,
        destination_country: str,
        declared_value: Decimal,
    ) -> Decimal: ...


class TravelImmigrationAdapter(Protocol):
    """Protocol for integrating with global_travel_immigration/."""

    def check_work_permit_eligible(
        self,
        candidate_nationality: str,
        destination_country: str,
        role_level: str,
    ) -> bool: ...
    def record_relocation(
        self,
        employee_id: str,
        origin_country: str,
        destination_country: str,
    ) -> Dict[str, Any]: ...


class BankingHookAdapter(Protocol):
    """Optional hook for external/in-world banking modules."""

    def on_cross_border_transfer(self, transfer_record: Dict[str, Any]) -> bool: ...


@dataclass
class DefaultWorldCountriesAdapter:
    """Self-contained fallback adapter for standalone simulation and tests."""

    country_currencies: Dict[str, str] = field(
        default_factory=lambda: {
            "US": "USD",
            "DE": "EUR",
            "JP": "JPY",
            "IR": "IRR",
            "AE": "AED",
            "GB": "GBP",
            "SG": "SGD",
            "CA": "CAD",
        }
    )
    economic_indices: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "US": Decimal("1.10"),
            "DE": Decimal("1.02"),
            "JP": Decimal("0.98"),
            "IR": Decimal("0.72"),
            "AE": Decimal("1.05"),
            "GB": Decimal("1.00"),
            "SG": Decimal("1.12"),
            "CA": Decimal("0.99"),
        }
    )
    tax_rates: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "US": Decimal("0.21"),
            "DE": Decimal("0.29"),
            "JP": Decimal("0.23"),
            "IR": Decimal("0.25"),
            "AE": Decimal("0.09"),
            "GB": Decimal("0.25"),
            "SG": Decimal("0.17"),
            "CA": Decimal("0.26"),
        }
    )

    def get_country_currency(self, country_code: str) -> str:
        return self.country_currencies.get(country_code.upper(), "USD")

    def get_country_economic_index(self, country_code: str) -> Decimal:
        return D(self.economic_indices.get(country_code.upper(), Decimal("0.85")))

    def get_corporate_tax_rate(self, country_code: str) -> Decimal:
        return D(self.tax_rates.get(country_code.upper(), Decimal("0.22")))


@dataclass
class DefaultTradeCustomsAdapter:
    """Self-contained FX & supply-chain adapter."""

    usd_rates: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "USD": Decimal("1.000000"),
            "EUR": Decimal("0.920000"),
            "GBP": Decimal("0.790000"),
            "JPY": Decimal("150.000000"),
            "AED": Decimal("3.672500"),
            "SGD": Decimal("1.340000"),
            "CAD": Decimal("1.360000"),
            "IRR": Decimal("42000.000000"),
        }
    )

    def get_fx_rate(self, base_currency: str, quote_currency: str) -> Decimal:
        base = base_currency.upper()
        quote = quote_currency.upper()
        if base == quote:
            return rate("1")
        if base not in self.usd_rates or quote not in self.usd_rates:
            raise ValueError(f"Unsupported FX pair: {base}/{quote}")
        return rate(D(self.usd_rates[quote]) / D(self.usd_rates[base]))

    def estimate_logistics_and_tariff(
        self,
        origin_country: str,
        destination_country: str,
        declared_value: Decimal,
    ) -> Decimal:
        val = D(declared_value)
        if origin_country.upper() == destination_country.upper():
            return money(val * Decimal("0.02"))
        return money(val * Decimal("0.08") + Decimal("150.00"))


@dataclass
class DefaultTravelImmigrationAdapter:
    """Self-contained international hiring/relocation adapter."""

    restricted_pairs: Dict[str, str] = field(default_factory=dict)
    relocation_log: list = field(default_factory=list)

    def check_work_permit_eligible(
        self,
        candidate_nationality: str,
        destination_country: str,
        role_level: str,
    ) -> bool:
        pair = f"{candidate_nationality.upper()}->{destination_country.upper()}"
        if pair in self.restricted_pairs:
            return False
        return role_level.lower() in {"specialist", "senior", "manager", "executive", "engineer", "analyst"}

    def record_relocation(
        self,
        employee_id: str,
        origin_country: str,
        destination_country: str,
    ) -> Dict[str, Any]:
        entry = {
            "employee_id": employee_id,
            "origin_country": origin_country.upper(),
            "destination_country": destination_country.upper(),
            "status": "relocated",
        }
        self.relocation_log.append(entry)
        return entry


@dataclass
class NoOpBankingHook:
    """Default banking adapter hook that records transfer confirmations."""

    confirmed_ids: list = field(default_factory=list)

    def on_cross_border_transfer(self, transfer_record: Dict[str, Any]) -> bool:
        self.confirmed_ids.append(transfer_record.get("transfer_id", ""))
        return True
