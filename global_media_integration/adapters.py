"""Typed adapter bridges linking Global Packages 01-05 without hard external dependencies.

Bridges:
- Package 01: global_world_countries
- Package 02: global_diplomacy
- Package 03: global_trade_customs
- Package 04: global_travel_immigration
- Package 05: global_multinationals_finance
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable

from .models import fx_rate, money, validate_id, validate_non_negative


@dataclass
class CountrySnapshot:
    code: str
    name_en: str
    name_fa: str
    capital: str
    timezone_name: str
    utc_offset_hours: int
    language: str
    currency: str
    population: int
    gdp_usd: Decimal
    price_index: Decimal = Decimal("100.00")
    tourism_index: Decimal = Decimal("100.00")
    cultural_openness: Decimal = Decimal("0.50")

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "capital": self.capital,
            "timezone_name": self.timezone_name,
            "utc_offset_hours": self.utc_offset_hours,
            "language": self.language,
            "currency": self.currency,
            "population": self.population,
            "gdp_usd": str(self.gdp_usd),
            "price_index": str(self.price_index),
            "tourism_index": str(self.tourism_index),
            "cultural_openness": str(self.cultural_openness),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CountrySnapshot":
        return cls(
            code=str(data["code"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            capital=str(data["capital"]),
            timezone_name=str(data["timezone_name"]),
            utc_offset_hours=int(data["utc_offset_hours"]),
            language=str(data["language"]),
            currency=str(data["currency"]),
            population=int(data["population"]),
            gdp_usd=money(data["gdp_usd"], field_name="gdp_usd"),
            price_index=money(data.get("price_index", "100.00"), field_name="price_index"),
            tourism_index=money(data.get("tourism_index", "100.00"), field_name="tourism_index"),
            cultural_openness=money(data.get("cultural_openness", "0.50"), field_name="cultural_openness"),
        )


@dataclass
class DiplomaticRelationRecord:
    relation_id: str
    country_a: str
    country_b: str
    status: str  # "friendly", "neutral", "embassy_open", "tense"
    trust_score: Decimal = Decimal("50.00")
    embassy_open: bool = False
    agreements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "relation_id": self.relation_id,
            "country_a": self.country_a,
            "country_b": self.country_b,
            "status": self.status,
            "trust_score": str(self.trust_score),
            "embassy_open": self.embassy_open,
            "agreements": list(self.agreements),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DiplomaticRelationRecord":
        return cls(
            relation_id=str(data["relation_id"]),
            country_a=str(data["country_a"]),
            country_b=str(data["country_b"]),
            status=str(data["status"]),
            trust_score=money(data.get("trust_score", "50.00"), field_name="trust_score"),
            embassy_open=bool(data.get("embassy_open", False)),
            agreements=list(data.get("agreements", [])),
        )


@dataclass
class TradeShipmentRecord:
    shipment_id: str
    exporter_country: str
    importer_country: str
    seller_company_id: str
    buyer_company_id: str
    commodity: str
    quantity: Decimal
    unit_price_currency: str
    total_value: Decimal
    status: str = "dispatched"  # "dispatched", "arrived", "settled"
    tariff_rate: Decimal = Decimal("0.05")

    def to_dict(self) -> dict[str, Any]:
        return {
            "shipment_id": self.shipment_id,
            "exporter_country": self.exporter_country,
            "importer_country": self.importer_country,
            "seller_company_id": self.seller_company_id,
            "buyer_company_id": self.buyer_company_id,
            "commodity": self.commodity,
            "quantity": str(self.quantity),
            "unit_price_currency": self.unit_price_currency,
            "total_value": str(self.total_value),
            "status": self.status,
            "tariff_rate": str(self.tariff_rate),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TradeShipmentRecord":
        return cls(
            shipment_id=str(data["shipment_id"]),
            exporter_country=str(data["exporter_country"]),
            importer_country=str(data["importer_country"]),
            seller_company_id=str(data["seller_company_id"]),
            buyer_company_id=str(data["buyer_company_id"]),
            commodity=str(data["commodity"]),
            quantity=money(data["quantity"], field_name="quantity"),
            unit_price_currency=str(data["unit_price_currency"]),
            total_value=money(data["total_value"], field_name="total_value"),
            status=str(data.get("status", "dispatched")),
            tariff_rate=money(data.get("tariff_rate", "0.05"), field_name="tariff_rate"),
        )


@dataclass
class TravelMigrationRecord:
    record_id: str
    npc_id: str
    from_country: str
    to_country: str
    record_type: str  # "travel", "study_abroad", "work_migration", "permanent_residency"
    visa_status: str
    tick: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "npc_id": self.npc_id,
            "from_country": self.from_country,
            "to_country": self.to_country,
            "record_type": self.record_type,
            "visa_status": self.visa_status,
            "tick": self.tick,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TravelMigrationRecord":
        return cls(
            record_id=str(data["record_id"]),
            npc_id=str(data["npc_id"]),
            from_country=str(data["from_country"]),
            to_country=str(data["to_country"]),
            record_type=str(data["record_type"]),
            visa_status=str(data["visa_status"]),
            tick=int(data["tick"]),
        )


@dataclass
class MultinationalCompanyRecord:
    company_id: str
    name: str
    hq_country: str
    operating_countries: list[str]
    currency: str
    cash_balance: Decimal
    revenue_total: Decimal = Decimal("0.00")
    employees: int = 50
    owner_npc_id: str = "system"

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "hq_country": self.hq_country,
            "operating_countries": list(self.operating_countries),
            "currency": self.currency,
            "cash_balance": str(self.cash_balance),
            "revenue_total": str(self.revenue_total),
            "employees": self.employees,
            "owner_npc_id": self.owner_npc_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MultinationalCompanyRecord":
        return cls(
            company_id=str(data["company_id"]),
            name=str(data["name"]),
            hq_country=str(data["hq_country"]),
            operating_countries=list(data.get("operating_countries", [])),
            currency=str(data["currency"]),
            cash_balance=money(data["cash_balance"], field_name="cash_balance"),
            revenue_total=money(data.get("revenue_total", "0.00"), field_name="revenue_total"),
            employees=int(data.get("employees", 50)),
            owner_npc_id=str(data.get("owner_npc_id", "system")),
        )


# Typed Protocols for Packages 01-05
@runtime_checkable
class WorldCountriesPort(Protocol):
    def get_country(self, code: str) -> CountrySnapshot | None: ...
    def list_countries(self) -> list[CountrySnapshot]: ...
    def upsert_country(self, country: CountrySnapshot) -> None: ...


@runtime_checkable
class DiplomacyPort(Protocol):
    def get_relation(self, country_a: str, country_b: str) -> DiplomaticRelationRecord | None: ...
    def establish_relation(self, country_a: str, country_b: str, status: str, embassy_open: bool = True) -> DiplomaticRelationRecord: ...
    def sign_agreement(self, country_a: str, country_b: str, agreement_id: str, title: str) -> DiplomaticRelationRecord: ...
    def list_relations(self) -> list[DiplomaticRelationRecord]: ...


@runtime_checkable
class TradeCustomsPort(Protocol):
    def create_shipment(self, shipment: TradeShipmentRecord) -> TradeShipmentRecord: ...
    def mark_arrived(self, shipment_id: str) -> TradeShipmentRecord: ...
    def mark_settled(self, shipment_id: str) -> TradeShipmentRecord: ...
    def list_shipments(self) -> list[TradeShipmentRecord]: ...


@runtime_checkable
class TravelImmigrationPort(Protocol):
    def record_movement(self, record: TravelMigrationRecord) -> TravelMigrationRecord: ...
    def list_movements(self, npc_id: str | None = None) -> list[TravelMigrationRecord]: ...


@runtime_checkable
class MultinationalsFinancePort(Protocol):
    def register_company(self, company: MultinationalCompanyRecord) -> MultinationalCompanyRecord: ...
    def get_company(self, company_id: str) -> MultinationalCompanyRecord | None: ...
    def list_companies(self) -> list[MultinationalCompanyRecord]: ...
    def set_fx_rate(self, base_currency: str, quote_currency: str, rate: Decimal) -> Decimal: ...
    def get_fx_rate(self, base_currency: str, quote_currency: str) -> Decimal: ...
    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal: ...
    def settle_payment(self, payer_company_id: str, payee_company_id: str, amount: Decimal, currency: str) -> dict[str, str]: ...


# Reference in-memory adapters implementing Packages 01-05
class InMemoryWorldCountriesAdapter:
    """Adapter for Package 01: global_world_countries."""

    def __init__(self) -> None:
        self._countries: dict[str, CountrySnapshot] = {}

    def get_country(self, code: str) -> CountrySnapshot | None:
        return self._countries.get(code.upper())

    def list_countries(self) -> list[CountrySnapshot]:
        return list(self._countries.values())

    def upsert_country(self, country: CountrySnapshot) -> None:
        validate_id(country.code, field_name="country_code")
        self._countries[country.code.upper()] = country


class InMemoryDiplomacyAdapter:
    """Adapter for Package 02: global_diplomacy."""

    def __init__(self) -> None:
        self._relations: dict[tuple[str, str], DiplomaticRelationRecord] = {}
        self.agreement_titles: dict[str, str] = {}

    @staticmethod
    def _pair(a: str, b: str) -> tuple[str, str]:
        return tuple(sorted((a.upper(), b.upper())))  # type: ignore[return-value]

    def get_relation(self, country_a: str, country_b: str) -> DiplomaticRelationRecord | None:
        return self._relations.get(self._pair(country_a, country_b))

    def establish_relation(
        self,
        country_a: str,
        country_b: str,
        status: str,
        embassy_open: bool = True,
    ) -> DiplomaticRelationRecord:
        a, b = self._pair(country_a, country_b)
        rel_id = f"REL-{a}-{b}"
        rec = DiplomaticRelationRecord(
            relation_id=rel_id,
            country_a=a,
            country_b=b,
            status=status,
            trust_score=Decimal("70.00") if embassy_open else Decimal("50.00"),
            embassy_open=embassy_open,
        )
        self._relations[(a, b)] = rec
        return rec

    def sign_agreement(
        self,
        country_a: str,
        country_b: str,
        agreement_id: str,
        title: str,
    ) -> DiplomaticRelationRecord:
        validate_id(agreement_id, field_name="agreement_id")
        rel = self.get_relation(country_a, country_b)
        if rel is None:
            rel = self.establish_relation(country_a, country_b, status="embassy_open", embassy_open=True)
        if agreement_id not in rel.agreements:
            rel.agreements.append(agreement_id)
        rel.trust_score = min(Decimal("100.00"), rel.trust_score + Decimal("10.00"))
        self.agreement_titles[agreement_id] = title
        return rel

    def list_relations(self) -> list[DiplomaticRelationRecord]:
        return list(self._relations.values())


class InMemoryTradeCustomsAdapter:
    """Adapter for Package 03: global_trade_customs."""

    def __init__(self) -> None:
        self._shipments: dict[str, TradeShipmentRecord] = {}

    def create_shipment(self, shipment: TradeShipmentRecord) -> TradeShipmentRecord:
        validate_id(shipment.shipment_id, field_name="shipment_id")
        shipment.total_value = money(shipment.total_value, field_name="total_value")
        validate_non_negative(shipment.total_value, field_name="total_value")
        self._shipments[shipment.shipment_id] = shipment
        return shipment

    def mark_arrived(self, shipment_id: str) -> TradeShipmentRecord:
        shipment = self._shipments[shipment_id]
        shipment.status = "arrived"
        return shipment

    def mark_settled(self, shipment_id: str) -> TradeShipmentRecord:
        shipment = self._shipments[shipment_id]
        shipment.status = "settled"
        return shipment

    def list_shipments(self) -> list[TradeShipmentRecord]:
        return list(self._shipments.values())


class InMemoryTravelImmigrationAdapter:
    """Adapter for Package 04: global_travel_immigration."""

    def __init__(self) -> None:
        self._records: list[TravelMigrationRecord] = []

    def record_movement(self, record: TravelMigrationRecord) -> TravelMigrationRecord:
        validate_id(record.record_id, field_name="record_id")
        validate_id(record.npc_id, field_name="npc_id")
        self._records.append(record)
        return record

    def list_movements(self, npc_id: str | None = None) -> list[TravelMigrationRecord]:
        if npc_id is None:
            return list(self._records)
        return [r for r in self._records if r.npc_id == npc_id]


class InMemoryMultinationalsFinanceAdapter:
    """Adapter for Package 05: global_multinationals_finance."""

    def __init__(self) -> None:
        self._companies: dict[str, MultinationalCompanyRecord] = {}
        self._fx: dict[tuple[str, str], Decimal] = {}

    def register_company(self, company: MultinationalCompanyRecord) -> MultinationalCompanyRecord:
        validate_id(company.company_id, field_name="company_id")
        company.cash_balance = money(company.cash_balance, field_name="cash_balance")
        validate_non_negative(company.cash_balance, field_name="cash_balance")
        self._companies[company.company_id] = company
        return company

    def get_company(self, company_id: str) -> MultinationalCompanyRecord | None:
        return self._companies.get(company_id)

    def list_companies(self) -> list[MultinationalCompanyRecord]:
        return list(self._companies.values())

    def set_fx_rate(self, base_currency: str, quote_currency: str, rate: Decimal) -> Decimal:
        b, q = base_currency.upper(), quote_currency.upper()
        quant = fx_rate(rate)
        self._fx[(b, q)] = quant
        if b != q:
            self._fx[(q, b)] = fx_rate(Decimal("1") / quant)
        return quant

    def get_fx_rate(self, base_currency: str, quote_currency: str) -> Decimal:
        b, q = base_currency.upper(), quote_currency.upper()
        if b == q:
            return Decimal("1.000000")
        if (b, q) in self._fx:
            return self._fx[(b, q)]
        # Try USD pivot if available
        if (b, "USD") in self._fx and ("USD", q) in self._fx:
            return fx_rate(self._fx[(b, "USD")] * self._fx[("USD", q)])
        raise KeyError(f"FX rate not found for {b}/{q}")

    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        amt = money(amount, field_name="amount")
        rate = self.get_fx_rate(from_currency, to_currency)
        return money(amt * rate, field_name="converted_amount")

    def settle_payment(
        self,
        payer_company_id: str,
        payee_company_id: str,
        amount: Decimal,
        currency: str,
    ) -> dict[str, str]:
        payer = self._companies[payer_company_id]
        payee = self._companies[payee_company_id]
        amt = money(amount, field_name="settlement_amount")
        validate_non_negative(amt, field_name="settlement_amount")

        debit = self.convert(amt, currency, payer.currency)
        credit = self.convert(amt, currency, payee.currency)
        if payer.cash_balance < debit:
            raise ValueError(f"Insufficient balance for {payer_company_id}: {payer.cash_balance} < {debit}")
        payer.cash_balance = money(payer.cash_balance - debit)
        payee.cash_balance = money(payee.cash_balance + credit)
        payee.revenue_total = money(payee.revenue_total + credit)
        return {
            "payer_id": payer_company_id,
            "payee_id": payee_company_id,
            "invoice_amount": str(amt),
            "invoice_currency": currency.upper(),
            "debited_amount": str(debit),
            "debited_currency": payer.currency,
            "credited_amount": str(credit),
            "credited_currency": payee.currency,
        }

    def list_fx_rates(self) -> dict[str, str]:
        return {f"{b}/{q}": str(r) for (b, q), r in sorted(self._fx.items())}


@dataclass
class GlobalPackageAdapters:
    """Bundle of typed adapter bridges for Global Packages 01-05."""

    world_countries: WorldCountriesPort = field(default_factory=InMemoryWorldCountriesAdapter)
    diplomacy: DiplomacyPort = field(default_factory=InMemoryDiplomacyAdapter)
    trade_customs: TradeCustomsPort = field(default_factory=InMemoryTradeCustomsAdapter)
    travel_immigration: TravelImmigrationPort = field(default_factory=InMemoryTravelImmigrationAdapter)
    multinationals_finance: MultinationalsFinancePort = field(default_factory=InMemoryMultinationalsFinanceAdapter)
