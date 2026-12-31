"""Section G: Fans, Memberships, Ticket & Merch Sales (Decimal), Travel & Rivalries.

Includes screen-reader-ready cheer descriptors in English (en) and Persian (fa).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Tuple

from .clubs import Club
from .core import (
    SCHEMA_VERSION,
    StadiumVenueAdapter,
    clamp_float,
    clamp_int,
    decimal_to_str,
    make_aria_event,
    to_decimal,
)


@dataclass
class FanEcosystem:
    """Tracks club fan bases, memberships, rivalries, multi-city reputation, and Decimal sales."""

    memberships: Dict[str, int] = field(default_factory=dict)
    rivalries: Dict[str, float] = field(default_factory=dict)  # "clubA::clubB" -> 0..100 healthy index
    city_reputation: Dict[str, Dict[str, float]] = field(default_factory=dict)  # club_id -> {city: 0..100}
    total_ticket_revenue: Dict[str, Decimal] = field(default_factory=dict)
    total_merch_revenue: Dict[str, Decimal] = field(default_factory=dict)

    @staticmethod
    def _rivalry_key(club_a_id: str, club_b_id: str) -> str:
        pair = sorted((club_a_id, club_b_id))
        return f"{pair[0]}::{pair[1]}"

    def set_rivalry(self, club_a_id: str, club_b_id: str, intensity: float) -> float:
        key = self._rivalry_key(club_a_id, club_b_id)
        val = round(clamp_float(intensity, 0.0, 100.0), 2)
        self.rivalries[key] = val
        return val

    def get_rivalry(self, club_a_id: str, club_b_id: str) -> float:
        return float(self.rivalries.get(self._rivalry_key(club_a_id, club_b_id), 25.0))

    def bump_rivalry(self, club_a_id: str, club_b_id: str, delta: float = 3.0) -> float:
        current = self.get_rivalry(club_a_id, club_b_id)
        return self.set_rivalry(club_a_id, club_b_id, current + delta)

    def register_members(self, club: Club, count: int, fee_per_member: Decimal = Decimal("45.00")) -> Decimal:
        count = max(0, int(count))
        self.memberships[club.club_id] = self.memberships.get(club.club_id, 0) + count
        revenue = to_decimal(to_decimal(fee_per_member) * Decimal(count))
        if revenue > Decimal("0.00"):
            club.record_revenue(revenue, f"Fan memberships ({count} members)")
        return revenue

    def update_city_reputation(self, club_id: str, city: str, delta: float) -> float:
        city_map = self.city_reputation.setdefault(club_id, {})
        current = city_map.get(city, 40.0)
        updated = round(clamp_float(current + delta, 1.0, 100.0), 2)
        city_map[city] = updated
        return updated

    def simulate_matchday_economics(
        self,
        home_club: Club,
        away_club: Club,
        venue_adapter: StadiumVenueAdapter,
        ticket_price: Decimal = Decimal("28.00"),
        merch_unit_price: Decimal = Decimal("18.50"),
    ) -> Dict[str, object]:
        """Compute attendance, away fan travel, ticket sales, and club merch sales in Decimal."""
        capacity = venue_adapter.get_venue_capacity(home_club.stadium_id)
        rivalry = self.get_rivalry(home_club.club_id, away_club.club_id)
        rep_factor = (home_club.reputation + away_club.reputation) / 200.0  # ~0.35..1.0
        rivalry_boost = 0.08 * (rivalry / 100.0)
        fill_rate = clamp_float(0.42 + rep_factor * 0.48 + rivalry_boost, 0.25, 1.0)
        total_attendance = clamp_int(int(capacity * fill_rate), 500, capacity)

        # Away fan travel depends on away club fan base, rivalry, and reputation in host city.
        away_city_rep = self.city_reputation.get(away_club.club_id, {}).get(home_club.host_city, 35.0)
        away_share = clamp_float(0.04 + (away_city_rep / 1000.0) + rivalry_boost * 0.5, 0.03, 0.18)
        away_fans = clamp_int(int(total_attendance * away_share), 50, int(total_attendance * 0.22))
        home_fans = total_attendance - away_fans

        t_price = to_decimal(ticket_price)
        m_price = to_decimal(merch_unit_price)

        ticket_rev = to_decimal(t_price * Decimal(total_attendance))
        home_merch_buyers = int(home_fans * clamp_float(0.10 + home_club.reputation / 450.0, 0.08, 0.35))
        away_merch_buyers = int(away_fans * clamp_float(0.08 + away_club.reputation / 500.0, 0.06, 0.30))
        home_merch_rev = to_decimal(m_price * Decimal(home_merch_buyers))
        away_merch_rev = to_decimal(m_price * Decimal(away_merch_buyers))

        home_club.record_revenue(ticket_rev, f"Matchday tickets vs {away_club.name}")
        home_club.record_revenue(home_merch_rev, f"Home merchandise vs {away_club.name}")
        if away_merch_rev > Decimal("0.00"):
            away_club.record_revenue(away_merch_rev, f"Away merchandise at {home_club.name}")

        self.total_ticket_revenue[home_club.club_id] = to_decimal(
            self.total_ticket_revenue.get(home_club.club_id, Decimal("0.00")) + ticket_rev
        )
        self.total_merch_revenue[home_club.club_id] = to_decimal(
            self.total_merch_revenue.get(home_club.club_id, Decimal("0.00")) + home_merch_rev
        )
        self.total_merch_revenue[away_club.club_id] = to_decimal(
            self.total_merch_revenue.get(away_club.club_id, Decimal("0.00")) + away_merch_rev
        )

        # Gentle reputation spread across host city
        self.update_city_reputation(away_club.club_id, home_club.host_city, 0.8)
        self.update_city_reputation(home_club.club_id, home_club.host_city, 0.4)

        return {
            "capacity": capacity,
            "total_attendance": total_attendance,
            "home_fans": home_fans,
            "away_fans_traveling": away_fans,
            "ticket_revenue": decimal_to_str(ticket_rev),
            "home_merch_revenue": decimal_to_str(home_merch_rev),
            "away_merch_revenue": decimal_to_str(away_merch_rev),
            "rivalry_index": rivalry,
        }

    def describe_crowd_cheer(
        self,
        club: Club,
        intensity: str = "high",
        locale: str = "en",
    ) -> Dict[str, object]:
        """Return text/audio-ready cheer descriptor with aria-live metadata."""
        if intensity == "goal":
            en = f"Roaring stadium cheer from {club.name} supporters with rhythmic drums and scarves raised."
            fa = f"فریاد پرشور هواداران {club.name_fa} همراه با طبل ریتمیک و بالا رفتن شال‌های باشگاه در ورزشگاه."
            pol = "assertive"
        elif intensity == "tense":
            en = f"Hushed anticipation and steady clapping from {club.name} fans in the stands."
            fa = f"سکوت پرهیجان و تشویق یکنواخت هواداران {club.name_fa} روی سکوها."
            pol = "polite"
        else:
            en = f"Upbeat chanting and melodic horns supporting {club.name}."
            fa = f"تشویق هماهنگ و شعارهای شاد هواداران در حمایت از {club.name_fa}."
            pol = "polite"
        return make_aria_event(en, fa, locale=locale, politeness=pol, category="crowd_cheer")

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "memberships": dict(sorted(self.memberships.items())),
            "rivalries": dict(sorted(self.rivalries.items())),
            "city_reputation": {
                cid: dict(sorted(cmap.items())) for cid, cmap in sorted(self.city_reputation.items())
            },
            "total_ticket_revenue": {
                cid: decimal_to_str(val) for cid, val in sorted(self.total_ticket_revenue.items())
            },
            "total_merch_revenue": {
                cid: decimal_to_str(val) for cid, val in sorted(self.total_merch_revenue.items())
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "FanEcosystem":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Unsupported FanEcosystem schema_version")
        return cls(
            memberships={k: int(v) for k, v in data.get("memberships", {}).items()},  # type: ignore[union-attr]
            rivalries={k: float(v) for k, v in data.get("rivalries", {}).items()},  # type: ignore[union-attr]
            city_reputation={
                cid: {city: float(val) for city, val in cmap.items()}
                for cid, cmap in data.get("city_reputation", {}).items()  # type: ignore[union-attr]
            },
            total_ticket_revenue={
                cid: to_decimal(val) for cid, val in data.get("total_ticket_revenue", {}).items()  # type: ignore[union-attr]
            },
            total_merch_revenue={
                cid: to_decimal(val) for cid, val in data.get("total_merch_revenue", {}).items()  # type: ignore[union-attr]
            },
        )
