"""Section B — Festival Management: end-to-end festival lifecycle and operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .models import (
    ArtistContract,
    HallReservation,
    LocalizedText,
    PerformanceSlot,
    TicketRecord,
    d_to_str,
    money,
)


@dataclass(slots=True)
class Festival:
    """Comprehensive festival record with Decimal financial tracking."""

    festival_id: str
    title: LocalizedText
    organizer: str
    host_city: str
    venue_id: str
    start_date: str
    end_date: str
    budget: Decimal
    capacity: int
    sponsors: dict[str, Decimal] = field(default_factory=dict)
    contracts: list[ArtistContract] = field(default_factory=list)
    reservations: list[HallReservation] = field(default_factory=list)
    schedule: list[PerformanceSlot] = field(default_factory=list)
    tickets_sold: list[TicketRecord] = field(default_factory=list)
    marketing_channels: list[str] = field(default_factory=list)
    audience_ids: set[str] = field(default_factory=set)
    # Supplemental revenues (Decimal)
    booth_revenue: Decimal = Decimal("0.00")
    product_sales_revenue: Decimal = Decimal("0.00")
    ad_contract_revenue: Decimal = Decimal("0.00")
    # Supplemental expenses (Decimal)
    venue_rent_cost: Decimal = Decimal("0.00")
    staff_cost: Decimal = Decimal("0.00")
    production_cost: Decimal = Decimal("0.00")
    marketing_cost: Decimal = Decimal("0.00")
    active: bool = True

    def __post_init__(self) -> None:
        self.budget = money(self.budget)
        self.booth_revenue = money(self.booth_revenue)
        self.product_sales_revenue = money(self.product_sales_revenue)
        self.ad_contract_revenue = money(self.ad_contract_revenue)
        self.venue_rent_cost = money(self.venue_rent_cost)
        self.staff_cost = money(self.staff_cost)
        self.production_cost = money(self.production_cost)
        self.marketing_cost = money(self.marketing_cost)
        self.sponsors = {k: money(v) for k, v in self.sponsors.items()}

    @property
    def total_tickets_sold(self) -> int:
        return sum(t.quantity for t in self.tickets_sold)

    @property
    def remaining_capacity(self) -> int:
        return max(0, self.capacity - self.total_tickets_sold)

    @property
    def ticket_revenue(self) -> Decimal:
        return money(sum((t.total_price for t in self.tickets_sold), Decimal("0.00")))

    @property
    def sponsorship_revenue(self) -> Decimal:
        return money(sum(self.sponsors.values(), Decimal("0.00")))

    @property
    def artist_fees_total(self) -> Decimal:
        return money(sum((c.fee for c in self.contracts if c.signed), Decimal("0.00")))

    @property
    def total_revenue(self) -> Decimal:
        return money(
            self.ticket_revenue
            + self.sponsorship_revenue
            + self.booth_revenue
            + self.product_sales_revenue
            + self.ad_contract_revenue
        )

    @property
    def total_expenses(self) -> Decimal:
        return money(
            self.venue_rent_cost
            + self.staff_cost
            + self.production_cost
            + self.marketing_cost
            + self.artist_fees_total
        )

    @property
    def profit_loss(self) -> Decimal:
        return money(self.total_revenue - self.total_expenses)

    def add_sponsor(self, name: str, amount: Decimal) -> None:
        self.sponsors[name] = money(self.sponsors.get(name, Decimal("0.00")) + money(amount))

    def book_artist(
        self,
        contract_id: str,
        artist_id: str,
        artist_name: str,
        fee: Decimal,
        performance_slot: str,
        royalty_rate: Decimal = Decimal("0.05"),
    ) -> ArtistContract:
        contract = ArtistContract(
            contract_id=contract_id,
            artist_id=artist_id,
            artist_name=artist_name,
            festival_id=self.festival_id,
            fee=fee,
            performance_slot=performance_slot,
            signed=True,
            royalty_rate=royalty_rate,
        )
        self.contracts.append(contract)
        return contract

    def reserve_hall(self, reservation: HallReservation) -> None:
        self.reservations.append(reservation)
        self.venue_rent_cost = money(self.venue_rent_cost + reservation.rent_cost)

    def add_schedule_slot(self, slot: PerformanceSlot) -> None:
        self.schedule.append(slot)

    def sell_ticket(
        self,
        ticket_id: str,
        event_id: str,
        buyer_npc_id: str,
        unit_price: Decimal,
        quantity: int = 1,
        tier: str = "standard",
        purchased_on: str = "2026-11-01",
        bundle_id: str | None = None,
    ) -> TicketRecord:
        if quantity <= 0:
            raise ValueError("Ticket quantity must be positive.")
        if quantity > self.remaining_capacity:
            raise ValueError(
                f"Insufficient capacity for {self.festival_id}: requested {quantity}, remaining {self.remaining_capacity}."
            )
        ticket = TicketRecord(
            ticket_id=ticket_id,
            event_id=event_id,
            festival_id=self.festival_id,
            buyer_npc_id=buyer_npc_id,
            tier=tier,
            unit_price=unit_price,
            quantity=quantity,
            purchased_on=purchased_on,
            bundle_id=bundle_id,
        )
        self.tickets_sold.append(ticket)
        self.audience_ids.add(buyer_npc_id)
        return ticket

    def final_report(self) -> dict[str, Any]:
        return {
            "festival_id": self.festival_id,
            "title": self.title.to_dict(),
            "organizer": self.organizer,
            "host_city": self.host_city,
            "venue_id": self.venue_id,
            "dates": f"{self.start_date} to {self.end_date}",
            "budget": d_to_str(self.budget),
            "capacity": self.capacity,
            "tickets_sold": self.total_tickets_sold,
            "remaining_capacity": self.remaining_capacity,
            "occupancy_pct": str(
                money((Decimal(self.total_tickets_sold) / Decimal(self.capacity)) * Decimal("100"))
                if self.capacity > 0
                else Decimal("0.00")
            ),
            "sponsors_count": len(self.sponsors),
            "artists_booked": len(self.contracts),
            "schedule_slots": len(self.schedule),
            "unique_audience": len(self.audience_ids),
            "ticket_revenue": d_to_str(self.ticket_revenue),
            "sponsorship_revenue": d_to_str(self.sponsorship_revenue),
            "booth_revenue": d_to_str(self.booth_revenue),
            "product_sales_revenue": d_to_str(self.product_sales_revenue),
            "ad_contract_revenue": d_to_str(self.ad_contract_revenue),
            "total_revenue": d_to_str(self.total_revenue),
            "artist_fees_total": d_to_str(self.artist_fees_total),
            "venue_rent_cost": d_to_str(self.venue_rent_cost),
            "staff_cost": d_to_str(self.staff_cost),
            "production_cost": d_to_str(self.production_cost),
            "marketing_cost": d_to_str(self.marketing_cost),
            "total_expenses": d_to_str(self.total_expenses),
            "profit_loss": d_to_str(self.profit_loss),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "festival_id": self.festival_id,
            "title": self.title.to_dict(),
            "organizer": self.organizer,
            "host_city": self.host_city,
            "venue_id": self.venue_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "budget": d_to_str(self.budget),
            "capacity": self.capacity,
            "sponsors": {k: d_to_str(v) for k, v in self.sponsors.items()},
            "contracts": [c.to_dict() for c in self.contracts],
            "reservations": [r.to_dict() for r in self.reservations],
            "schedule": [s.to_dict() for s in self.schedule],
            "tickets_sold": [t.to_dict() for t in self.tickets_sold],
            "marketing_channels": list(self.marketing_channels),
            "audience_ids": sorted(self.audience_ids),
            "booth_revenue": d_to_str(self.booth_revenue),
            "product_sales_revenue": d_to_str(self.product_sales_revenue),
            "ad_contract_revenue": d_to_str(self.ad_contract_revenue),
            "venue_rent_cost": d_to_str(self.venue_rent_cost),
            "staff_cost": d_to_str(self.staff_cost),
            "production_cost": d_to_str(self.production_cost),
            "marketing_cost": d_to_str(self.marketing_cost),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Festival":
        return cls(
            festival_id=data["festival_id"],
            title=LocalizedText.from_dict(data["title"]),
            organizer=data["organizer"],
            host_city=data["host_city"],
            venue_id=data["venue_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            budget=money(data.get("budget", "0")),
            capacity=int(data.get("capacity", 100)),
            sponsors={k: money(v) for k, v in data.get("sponsors", {}).items()},
            contracts=[ArtistContract.from_dict(c) for c in data.get("contracts", [])],
            reservations=[HallReservation.from_dict(r) for r in data.get("reservations", [])],
            schedule=[PerformanceSlot.from_dict(s) for s in data.get("schedule", [])],
            tickets_sold=[TicketRecord.from_dict(t) for t in data.get("tickets_sold", [])],
            marketing_channels=list(data.get("marketing_channels", [])),
            audience_ids=set(data.get("audience_ids", [])),
            booth_revenue=money(data.get("booth_revenue", "0")),
            product_sales_revenue=money(data.get("product_sales_revenue", "0")),
            ad_contract_revenue=money(data.get("ad_contract_revenue", "0")),
            venue_rent_cost=money(data.get("venue_rent_cost", "0")),
            staff_cost=money(data.get("staff_cost", "0")),
            production_cost=money(data.get("production_cost", "0")),
            marketing_cost=money(data.get("marketing_cost", "0")),
            active=bool(data.get("active", True)),
        )


class FestivalManager:
    """Manages multiple festivals, ticketing, contracts, and reporting."""

    def __init__(self) -> None:
        self._festivals: dict[str, Festival] = {}

    def create_festival(self, festival: Festival) -> Festival:
        self._festivals[festival.festival_id] = festival
        return festival

    def get(self, festival_id: str) -> Festival | None:
        return self._festivals.get(festival_id)

    def all_festivals(self) -> list[Festival]:
        return list(self._festivals.values())

    def active_festivals(self) -> list[Festival]:
        return [f for f in self._festivals.values() if f.active]

    def total_tickets_sold(self) -> int:
        return sum(f.total_tickets_sold for f in self._festivals.values())

    def total_revenue(self) -> Decimal:
        return money(sum((f.total_revenue for f in self._festivals.values()), Decimal("0.00")))

    def total_expenses(self) -> Decimal:
        return money(sum((f.total_expenses for f in self._festivals.values()), Decimal("0.00")))

    def to_dict(self) -> dict[str, Any]:
        return {fid: f.to_dict() for fid, f in self._festivals.items()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FestivalManager":
        mgr = cls()
        for fdata in data.values():
            mgr.create_festival(Festival.from_dict(fdata))
        return mgr
