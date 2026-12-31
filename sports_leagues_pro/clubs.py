"""Section B: Professional Club Structure with staff, Decimal ledger, roster & history.

All clubs, cities, executives, and coaches are strictly fictional / in-world.
All NPC staff default to is_blind=False.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from .core import (
    SCHEMA_VERSION,
    StadiumVenueAdapter,
    clamp_float,
    clamp_int,
    decimal_to_str,
    to_decimal,
)
from .players import Player, PlayerContract


@dataclass
class StaffMember:
    """Club executive, coach, or technical staff member."""

    staff_id: str
    name: str
    role: str  # ceo | sporting_director | head_coach | assistant_coach | technical_staff
    skill: int = 70
    annual_salary: Decimal = Decimal("50000.00")
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.skill = clamp_int(self.skill, 1, 99)
        self.annual_salary = to_decimal(self.annual_salary)

    def to_dict(self) -> Dict[str, object]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role,
            "skill": self.skill,
            "annual_salary": decimal_to_str(self.annual_salary),
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "StaffMember":
        return cls(
            staff_id=str(data["staff_id"]),
            name=str(data["name"]),
            role=str(data["role"]),
            skill=int(data.get("skill", 70)),
            annual_salary=to_decimal(data.get("annual_salary", "50000.00")),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class FinancialEntry:
    """Single immutable Decimal ledger transaction for a club."""

    kind: str  # revenue | expense
    amount: Decimal
    description: str

    def __post_init__(self) -> None:
        self.amount = to_decimal(self.amount)

    def to_dict(self) -> Dict[str, object]:
        return {
            "kind": self.kind,
            "amount": decimal_to_str(self.amount),
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "FinancialEntry":
        return cls(
            kind=str(data["kind"]),
            amount=to_decimal(data["amount"]),
            description=str(data["description"]),
        )


@dataclass
class Club:
    """Full professional club representation with Decimal financials and adapter venue link."""

    club_id: str
    name: str
    name_fa: str
    sport_id: str
    host_city: str
    stadium_id: str
    ceo: StaffMember
    sporting_director: StaffMember
    head_coach: StaffMember
    assistant_coaches: List[StaffMember] = field(default_factory=list)
    technical_staff: List[StaffMember] = field(default_factory=list)
    players: Dict[str, Player] = field(default_factory=dict)
    budget: Decimal = Decimal("2000000.00")
    total_revenue: Decimal = Decimal("0.00")
    total_expenses: Decimal = Decimal("0.00")
    ledger: List[FinancialEntry] = field(default_factory=list)
    history: List[str] = field(default_factory=list)
    fan_base_size: int = 25000
    reputation: float = 65.0  # 0.0 to 100.0
    identity_colors: List[str] = field(default_factory=lambda: ["navy", "gold"])

    def __post_init__(self) -> None:
        self.budget = to_decimal(self.budget)
        self.total_revenue = to_decimal(self.total_revenue)
        self.total_expenses = to_decimal(self.total_expenses)
        self.fan_base_size = max(0, int(self.fan_base_size))
        self.reputation = clamp_float(self.reputation, 1.0, 100.0)

    def add_player(self, player: Player, annual_salary: Optional[Decimal] = None, years: int = 3) -> None:
        if player.contract is None or not player.contract.is_active:
            salary = to_decimal(annual_salary) if annual_salary is not None else to_decimal(player.skill * 1200)
            player.contract = PlayerContract(
                club_id=self.club_id,
                annual_salary=salary,
                years_remaining=years,
                release_clause=to_decimal(player.estimate_market_value() * Decimal("1.50")),
                is_active=True,
            )
        else:
            player.contract.club_id = self.club_id
        self.players[player.player_id] = player

    def remove_player(self, player_id: str) -> Optional[Player]:
        return self.players.pop(player_id, None)

    def active_players(self) -> List[Player]:
        return [p for p in self.players.values() if not p.is_retired]

    def record_revenue(self, amount: Decimal, description: str) -> None:
        dec = to_decimal(amount)
        if dec < Decimal("0.00"):
            raise ValueError("Revenue amount cannot be negative")
        self.budget = to_decimal(self.budget + dec)
        self.total_revenue = to_decimal(self.total_revenue + dec)
        self.ledger.append(FinancialEntry(kind="revenue", amount=dec, description=description))

    def record_expense(self, amount: Decimal, description: str) -> None:
        dec = to_decimal(amount)
        if dec < Decimal("0.00"):
            raise ValueError("Expense amount cannot be negative")
        self.budget = to_decimal(self.budget - dec)
        self.total_expenses = to_decimal(self.total_expenses + dec)
        self.ledger.append(FinancialEntry(kind="expense", amount=dec, description=description))

    def annual_payroll(self) -> Decimal:
        total = Decimal("0.00")
        for p in self.active_players():
            total += p.salary
        total += self.ceo.annual_salary
        total += self.sporting_director.annual_salary
        total += self.head_coach.annual_salary
        for staff in self.assistant_coaches:
            total += staff.annual_salary
        for staff in self.technical_staff:
            total += staff.annual_salary
        return to_decimal(total)

    def process_annual_payroll(self, season_id: str) -> Decimal:
        payroll = self.annual_payroll()
        self.record_expense(payroll, f"Annual payroll for {season_id}")
        return payroll

    def compute_team_strength(self) -> float:
        """Aggregate player skills, fitness, coaching, and technical staff into a strength rating."""
        roster = self.active_players()
        if not roster:
            return 30.0
        avg_skill = sum(p.skill for p in roster) / len(roster)
        avg_fitness = sum(p.fitness for p in roster) / len(roster)
        coach_bonus = (self.head_coach.skill - 50) * 0.12
        assist_bonus = (
            (sum(a.skill for a in self.assistant_coaches) / len(self.assistant_coaches) - 50) * 0.04
            if self.assistant_coaches
            else 0.0
        )
        tech_bonus = (
            (sum(t.skill for t in self.technical_staff) / len(self.technical_staff) - 50) * 0.03
            if self.technical_staff
            else 0.0
        )
        # Strength blends raw skill (70%), fitness (30%), and staff bonuses.
        strength = avg_skill * 0.70 + avg_fitness * 0.30 + coach_bonus + assist_bonus + tech_bonus
        return round(clamp_float(strength, 10.0, 100.0), 2)

    def get_stadium_info(self, venue_adapter: StadiumVenueAdapter) -> Dict[str, object]:
        """Resolve home stadium metadata via the sports_infrastructure/ adapter hook."""
        return dict(venue_adapter.get_venue_info(self.stadium_id))

    def adjust_reputation(self, delta: float) -> None:
        self.reputation = round(clamp_float(self.reputation + delta, 1.0, 100.0), 2)

    def add_history(self, event: str) -> None:
        self.history.append(event)

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "club_id": self.club_id,
            "name": self.name,
            "name_fa": self.name_fa,
            "sport_id": self.sport_id,
            "host_city": self.host_city,
            "stadium_id": self.stadium_id,
            "ceo": self.ceo.to_dict(),
            "sporting_director": self.sporting_director.to_dict(),
            "head_coach": self.head_coach.to_dict(),
            "assistant_coaches": [a.to_dict() for a in self.assistant_coaches],
            "technical_staff": [t.to_dict() for t in self.technical_staff],
            "players": {pid: p.to_dict() for pid, p in sorted(self.players.items())},
            "budget": decimal_to_str(self.budget),
            "total_revenue": decimal_to_str(self.total_revenue),
            "total_expenses": decimal_to_str(self.total_expenses),
            "ledger": [entry.to_dict() for entry in self.ledger],
            "history": list(self.history),
            "fan_base_size": self.fan_base_size,
            "reputation": round(self.reputation, 2),
            "identity_colors": list(self.identity_colors),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Club":
        players_raw = data.get("players", {})
        players = (
            {pid: Player.from_dict(p_data) for pid, p_data in players_raw.items()}
            if isinstance(players_raw, dict)
            else {}
        )
        return cls(
            club_id=str(data["club_id"]),
            name=str(data["name"]),
            name_fa=str(data.get("name_fa", data["name"])),
            sport_id=str(data["sport_id"]),
            host_city=str(data["host_city"]),
            stadium_id=str(data["stadium_id"]),
            ceo=StaffMember.from_dict(data["ceo"]),  # type: ignore[arg-type]
            sporting_director=StaffMember.from_dict(data["sporting_director"]),  # type: ignore[arg-type]
            head_coach=StaffMember.from_dict(data["head_coach"]),  # type: ignore[arg-type]
            assistant_coaches=[StaffMember.from_dict(a) for a in data.get("assistant_coaches", [])],  # type: ignore[union-attr]
            technical_staff=[StaffMember.from_dict(t) for t in data.get("technical_staff", [])],  # type: ignore[union-attr]
            players=players,
            budget=to_decimal(data.get("budget", "0.00")),
            total_revenue=to_decimal(data.get("total_revenue", "0.00")),
            total_expenses=to_decimal(data.get("total_expenses", "0.00")),
            ledger=[FinancialEntry.from_dict(e) for e in data.get("ledger", [])],  # type: ignore[union-attr]
            history=[str(h) for h in data.get("history", [])],  # type: ignore[union-attr]
            fan_base_size=int(data.get("fan_base_size", 25000)),
            reputation=float(data.get("reputation", 65.0)),
            identity_colors=[str(c) for c in data.get("identity_colors", ["navy", "gold"])],  # type: ignore[union-attr]
        )
