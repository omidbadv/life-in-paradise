"""Section C — Event Economics: Decimal P&L and citywide spillover impacts."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .festival_manager import Festival
from .models import d_to_str, money


@dataclass(frozen=True, slots=True)
class SpilloverImpact:
    """Computed indirect economic boost from a festival or live event."""

    hotels: Decimal
    restaurants: Decimal
    transit: Decimal
    neighborhood_economy: Decimal

    @property
    def total_spillover(self) -> Decimal:
        return money(self.hotels + self.restaurants + self.transit + self.neighborhood_economy)

    def to_dict(self) -> dict[str, str]:
        return {
            "hotels": d_to_str(self.hotels),
            "restaurants": d_to_str(self.restaurants),
            "transit": d_to_str(self.transit),
            "neighborhood_economy": d_to_str(self.neighborhood_economy),
            "total_spillover": d_to_str(self.total_spillover),
        }


@dataclass(frozen=True, slots=True)
class FestivalFinancialReport:
    """Full Decimal Profit & Loss plus economic spillover report for a festival."""

    festival_id: str
    ticket_revenue: Decimal
    sponsorship_revenue: Decimal
    booth_revenue: Decimal
    product_sales_revenue: Decimal
    ad_contract_revenue: Decimal
    total_revenue: Decimal
    venue_rent_cost: Decimal
    staff_cost: Decimal
    production_cost: Decimal
    marketing_cost: Decimal
    artist_fees_cost: Decimal
    total_expenses: Decimal
    profit_loss: Decimal
    roi_pct: Decimal
    spillover: SpilloverImpact

    def to_dict(self) -> dict[str, Any]:
        return {
            "festival_id": self.festival_id,
            "ticket_revenue": d_to_str(self.ticket_revenue),
            "sponsorship_revenue": d_to_str(self.sponsorship_revenue),
            "booth_revenue": d_to_str(self.booth_revenue),
            "product_sales_revenue": d_to_str(self.product_sales_revenue),
            "ad_contract_revenue": d_to_str(self.ad_contract_revenue),
            "total_revenue": d_to_str(self.total_revenue),
            "venue_rent_cost": d_to_str(self.venue_rent_cost),
            "staff_cost": d_to_str(self.staff_cost),
            "production_cost": d_to_str(self.production_cost),
            "marketing_cost": d_to_str(self.marketing_cost),
            "artist_fees_cost": d_to_str(self.artist_fees_cost),
            "total_expenses": d_to_str(self.total_expenses),
            "profit_loss": d_to_str(self.profit_loss),
            "roi_pct": d_to_str(self.roi_pct),
            "spillover": self.spillover.to_dict(),
        }


class EventEconomyEngine:
    """Calculates festival P&L and citywide economic spillovers using strict Decimal math."""

    def __init__(
        self,
        hotel_per_attendee: Decimal = Decimal("42.50"),
        restaurant_per_attendee: Decimal = Decimal("18.75"),
        transit_per_attendee: Decimal = Decimal("6.40"),
        neighborhood_multiplier: Decimal = Decimal("0.28"),
    ) -> None:
        self.hotel_per_attendee = money(hotel_per_attendee)
        self.restaurant_per_attendee = money(restaurant_per_attendee)
        self.transit_per_attendee = money(transit_per_attendee)
        self.neighborhood_multiplier = neighborhood_multiplier

    def compute_spillover(
        self,
        attendees: int,
        direct_revenue: Decimal,
        visitor_share: Decimal = Decimal("0.35"),
    ) -> SpilloverImpact:
        att_dec = Decimal(max(0, attendees))
        direct = money(direct_revenue)
        hotels = money(att_dec * visitor_share * self.hotel_per_attendee)
        restaurants = money(att_dec * self.restaurant_per_attendee)
        transit = money(att_dec * self.transit_per_attendee)
        neighborhood = money((direct + hotels + restaurants) * self.neighborhood_multiplier)
        return SpilloverImpact(
            hotels=hotels,
            restaurants=restaurants,
            transit=transit,
            neighborhood_economy=neighborhood,
        )

    def evaluate_festival(
        self,
        festival: Festival,
        visitor_share: Decimal = Decimal("0.35"),
    ) -> FestivalFinancialReport:
        ticket_rev = festival.ticket_revenue
        sponsor_rev = festival.sponsorship_revenue
        booth_rev = festival.booth_revenue
        product_rev = festival.product_sales_revenue
        ad_rev = festival.ad_contract_revenue
        total_rev = festival.total_revenue

        venue_cost = festival.venue_rent_cost
        staff_cost = festival.staff_cost
        prod_cost = festival.production_cost
        mkt_cost = festival.marketing_cost
        artist_cost = festival.artist_fees_total
        total_exp = festival.total_expenses

        pnl = money(total_rev - total_exp)
        roi = money((pnl / total_exp) * Decimal("100")) if total_exp > Decimal("0.00") else Decimal("0.00")
        spillover = self.compute_spillover(
            attendees=festival.total_tickets_sold,
            direct_revenue=total_rev,
            visitor_share=visitor_share,
        )
        return FestivalFinancialReport(
            festival_id=festival.festival_id,
            ticket_revenue=ticket_rev,
            sponsorship_revenue=sponsor_rev,
            booth_revenue=booth_rev,
            product_sales_revenue=product_rev,
            ad_contract_revenue=ad_rev,
            total_revenue=total_rev,
            venue_rent_cost=venue_cost,
            staff_cost=staff_cost,
            production_cost=prod_cost,
            marketing_cost=mkt_cost,
            artist_fees_cost=artist_cost,
            total_expenses=total_exp,
            profit_loss=pnl,
            roi_pct=roi,
            spillover=spillover,
        )
