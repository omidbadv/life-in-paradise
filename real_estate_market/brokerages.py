"""Section E: Real Estate Brokerages (offices, multi-branch, NPC agents, listings, agreements, commissions, player-founded)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter
from .models import ZERO, clamp_decimal, decimal_to_str, quantize_money, quantize_rate, rate_to_str, utc_now_iso


@dataclass
class BrokerageAgent:
    agent_id: str
    name: str
    office_id: str
    commission_split_rate: Decimal = Decimal("0.5000")
    rating: Decimal = Decimal("4.5000")
    deals_closed: int = 0
    is_blind: bool = False  # sighted by default

    def __post_init__(self) -> None:
        self.commission_split_rate = quantize_rate(self.commission_split_rate)
        self.rating = clamp_decimal(quantize_rate(self.rating), Decimal("1.0000"), Decimal("5.0000"))

    def record_deal(self, client_score: Decimal | None = None) -> None:
        self.deals_closed += 1
        if client_score is not None:
            score = clamp_decimal(quantize_rate(client_score), Decimal("1.0000"), Decimal("5.0000"))
            self.rating = quantize_rate((self.rating * Decimal("0.8000")) + (score * Decimal("0.2000")))

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "office_id": self.office_id,
            "commission_split_rate": rate_to_str(self.commission_split_rate),
            "rating": rate_to_str(self.rating),
            "deals_closed": self.deals_closed,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BrokerageAgent":
        return cls(
            agent_id=str(data["agent_id"]),
            name=str(data["name"]),
            office_id=str(data["office_id"]),
            commission_split_rate=quantize_rate(data.get("commission_split_rate", "0.5000")),
            rating=quantize_rate(data.get("rating", "4.5000")),
            deals_closed=int(data.get("deals_closed", 0)),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class BrokerageAgreement:
    agreement_id: str
    office_id: str
    agent_id: str
    property_id: str
    client_id: str
    agreement_type: str  # sale, rental
    commission_rate: Decimal
    exclusive: bool = True
    status: str = "active"
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.commission_rate = quantize_rate(self.commission_rate)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agreement_id": self.agreement_id,
            "office_id": self.office_id,
            "agent_id": self.agent_id,
            "property_id": self.property_id,
            "client_id": self.client_id,
            "agreement_type": self.agreement_type,
            "commission_rate": rate_to_str(self.commission_rate),
            "exclusive": self.exclusive,
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BrokerageAgreement":
        return cls(
            agreement_id=str(data["agreement_id"]),
            office_id=str(data["office_id"]),
            agent_id=str(data["agent_id"]),
            property_id=str(data["property_id"]),
            client_id=str(data["client_id"]),
            agreement_type=str(data["agreement_type"]),
            commission_rate=quantize_rate(data["commission_rate"]),
            exclusive=bool(data.get("exclusive", True)),
            status=str(data.get("status", "active")),
            created_at=str(data.get("created_at", utc_now_iso())),
        )


@dataclass
class BrokerageOffice:
    office_id: str
    name: str
    owner_id: str
    headquarters_city: str
    branches: list[str] = field(default_factory=list)
    sale_listings: list[str] = field(default_factory=list)
    rental_listings: list[str] = field(default_factory=list)
    clients: dict[str, dict[str, str]] = field(default_factory=dict)
    total_commission_earned: Decimal = ZERO
    is_player_founded: bool = False

    def __post_init__(self) -> None:
        self.total_commission_earned = quantize_money(self.total_commission_earned)

    def to_dict(self) -> dict[str, Any]:
        return {
            "office_id": self.office_id,
            "name": self.name,
            "owner_id": self.owner_id,
            "headquarters_city": self.headquarters_city,
            "branches": list(self.branches),
            "sale_listings": list(self.sale_listings),
            "rental_listings": list(self.rental_listings),
            "clients": dict(self.clients),
            "total_commission_earned": decimal_to_str(self.total_commission_earned),
            "is_player_founded": self.is_player_founded,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BrokerageOffice":
        return cls(
            office_id=str(data["office_id"]),
            name=str(data["name"]),
            owner_id=str(data["owner_id"]),
            headquarters_city=str(data["headquarters_city"]),
            branches=list(data.get("branches", [])),
            sale_listings=list(data.get("sale_listings", [])),
            rental_listings=list(data.get("rental_listings", [])),
            clients=dict(data.get("clients", {})),
            total_commission_earned=quantize_money(data.get("total_commission_earned", "0.00")),
            is_player_founded=bool(data.get("is_player_founded", False)),
        )


class BrokerageManager:
    """Manages real estate brokerage offices, agents, multi-branch expansion, agreements, and commissions."""

    LICENSING_AUTHORITY = "city_licensing_bureau"

    def __init__(self, ledger: BankingLedgerAdapter) -> None:
        self.ledger = ledger
        self.offices: dict[str, BrokerageOffice] = {}
        self.agents: dict[str, BrokerageAgent] = {}
        self.agreements: dict[str, BrokerageAgreement] = {}
        self.viewing_schedule: list[dict[str, str]] = []
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:05d}"

    def create_office(
        self,
        name: str,
        owner_id: str,
        headquarters_city: str,
        is_player_founded: bool = False,
        founding_fee: Decimal | int | str = ZERO,
    ) -> BrokerageOffice:
        fee = quantize_money(founding_fee)
        office_id = self._next_id("BRK")
        if fee > ZERO:
            self.ledger.transfer(
                from_account=owner_id,
                to_account=self.LICENSING_AUTHORITY,
                amount=fee,
                category="brokerage_license_fee",
                reference_id=office_id,
                description=f"License fee for founding brokerage {name}",
            )
        office = BrokerageOffice(
            office_id=office_id,
            name=name,
            owner_id=owner_id,
            headquarters_city=headquarters_city,
            branches=[headquarters_city],
            is_player_founded=is_player_founded,
        )
        self.offices[office_id] = office
        self.ledger.ensure_account(office_id, ZERO)
        return office

    def found_player_brokerage(
        self,
        player_id: str,
        name: str,
        city: str,
        license_fee: Decimal | int | str = Decimal("15000.00"),
    ) -> BrokerageOffice:
        return self.create_office(
            name=name,
            owner_id=player_id,
            headquarters_city=city,
            is_player_founded=True,
            founding_fee=license_fee,
        )

    def add_branch(self, office_id: str, branch_location: str) -> BrokerageOffice:
        office = self.offices[office_id]
        if branch_location not in office.branches:
            office.branches.append(branch_location)
        return office

    def hire_agent(
        self,
        office_id: str,
        name: str,
        commission_split_rate: Decimal | str = Decimal("0.5000"),
        is_blind: bool = False,
    ) -> BrokerageAgent:
        if office_id not in self.offices:
            raise KeyError(f"Brokerage office not found: {office_id}")
        agent = BrokerageAgent(
            agent_id=self._next_id("AGT"),
            name=name,
            office_id=office_id,
            commission_split_rate=quantize_rate(commission_split_rate),
            is_blind=is_blind,
        )
        self.agents[agent.agent_id] = agent
        self.ledger.ensure_account(agent.agent_id, ZERO)
        return agent

    def register_client(self, office_id: str, client_id: str, role: str, preferred_district: str = "") -> None:
        office = self.offices[office_id]
        office.clients[client_id] = {"role": role, "preferred_district": preferred_district}

    def add_listing(self, office_id: str, property_id: str, listing_type: str = "sale") -> None:
        office = self.offices[office_id]
        target = office.sale_listings if listing_type == "sale" else office.rental_listings
        if property_id not in target:
            target.append(property_id)

    def schedule_viewing(self, office_id: str, agent_id: str, property_id: str, client_id: str, when: str) -> dict[str, str]:
        entry = {
            "viewing_id": self._next_id("BVW"),
            "office_id": office_id,
            "agent_id": agent_id,
            "property_id": property_id,
            "client_id": client_id,
            "scheduled_at": when,
        }
        self.viewing_schedule.append(entry)
        return entry

    def sign_agreement(
        self,
        office_id: str,
        agent_id: str,
        property_id: str,
        client_id: str,
        agreement_type: str = "sale",
        commission_rate: Decimal | str = Decimal("0.0250"),
        exclusive: bool = True,
    ) -> BrokerageAgreement:
        agreement = BrokerageAgreement(
            agreement_id=self._next_id("BAG"),
            office_id=office_id,
            agent_id=agent_id,
            property_id=property_id,
            client_id=client_id,
            agreement_type=agreement_type,
            commission_rate=quantize_rate(commission_rate),
            exclusive=exclusive,
        )
        self.agreements[agreement.agreement_id] = agreement
        self.add_listing(office_id, property_id, agreement_type)
        return agreement

    def settle_commission(
        self,
        agreement_id: str,
        transaction_amount: Decimal | int | str,
        payer_id: str,
        client_rating: Decimal | None = Decimal("4.8000"),
    ) -> dict[str, Decimal]:
        agreement = self.agreements[agreement_id]
        office = self.offices[agreement.office_id]
        agent = self.agents[agreement.agent_id]
        tx_amt = quantize_money(transaction_amount)
        total_commission = quantize_money(tx_amt * agreement.commission_rate)
        agent_share = quantize_money(total_commission * agent.commission_split_rate)
        office_share = quantize_money(total_commission - agent_share)

        if agent_share > ZERO:
            self.ledger.transfer(
                from_account=payer_id,
                to_account=agent.agent_id,
                amount=agent_share,
                category="agent_commission",
                reference_id=agreement_id,
                description=f"Agent commission for {agreement.property_id}",
                allow_overdraft=True,
            )
        if office_share > ZERO:
            self.ledger.transfer(
                from_account=payer_id,
                to_account=office.office_id,
                amount=office_share,
                category="brokerage_commission",
                reference_id=agreement_id,
                description=f"Brokerage share for {agreement.property_id}",
                allow_overdraft=True,
            )

        office.total_commission_earned = quantize_money(office.total_commission_earned + total_commission)
        agent.record_deal(client_rating)
        agreement.status = "completed"
        return {
            "total_commission": total_commission,
            "agent_share": agent_share,
            "office_share": office_share,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "offices": {k: v.to_dict() for k, v in self.offices.items()},
            "agents": {k: v.to_dict() for k, v in self.agents.items()},
            "agreements": {k: v.to_dict() for k, v in self.agreements.items()},
            "viewing_schedule": list(self.viewing_schedule),
            "seq": self._seq,
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.offices = {k: BrokerageOffice.from_dict(v) for k, v in data.get("offices", {}).items()}
        self.agents = {k: BrokerageAgent.from_dict(v) for k, v in data.get("agents", {}).items()}
        self.agreements = {k: BrokerageAgreement.from_dict(v) for k, v in data.get("agreements", {}).items()}
        self.viewing_schedule = list(data.get("viewing_schedule", []))
        self._seq = int(data.get("seq", 0))
