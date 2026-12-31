"""Core data models, Decimal helpers, and enums for Package 06.

All entities are strictly fictional / in-world, and all monetary amounts use
exact Decimal arithmetic quantized to 2 decimal places.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

MONEY_Q = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Any) -> Decimal:
    """Convert numeric or string value into a quantized Decimal currency amount."""
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, float):
        d = Decimal(str(value))
    else:
        d = Decimal(value)
    return d.quantize(MONEY_Q, rounding=ROUND_HALF_UP)


class NewsType(str, Enum):
    """The 12 supported dynamic sports news types."""

    TRANSFER = "transfer"
    NEW_CONTRACT = "new_contract"
    STADIUM_OPENING = "stadium_opening"
    CHAMPIONSHIP = "championship"
    RECORD = "record"
    CLUB_FOUNDING = "club_founding"
    COACH_HIRING = "coach_hiring"
    MATCH_EVENT = "match_event"
    LEAGUE_TABLE_SHIFT = "league_table_shift"
    EVENT_WEATHER_CLOSURE = "event_weather_closure"
    PRODUCT_LAUNCH = "product_launch"
    ACADEMY_OPENING = "academy_opening"


class MajorEventType(str, Enum):
    """The 13 supported major fictional sports event types."""

    CITY_MULTI_SPORT_GAMES = "city_multi_sport_games"
    NATIONAL_OLYMPIAD = "national_olympiad"
    NATIONAL_CHAMPIONSHIPS = "national_championships"
    INTERNATIONAL_CUP = "international_cup"
    ATHLETICS_CHAMPIONSHIPS = "athletics_championships"
    PUBLIC_SPORTS_FESTIVAL = "public_sports_festival"
    EQUESTRIAN_CHAMPIONSHIPS = "equestrian_championships"
    WATER_SPORTS_CHAMPIONSHIPS = "water_sports_championships"
    CYCLING_TOUR = "cycling_tour"
    WINTER_SPORTS_FESTIVAL = "winter_sports_festival"
    UNIVERSITY_GAMES = "university_games"
    YOUTH_GAMES = "youth_games"
    INTERNATIONAL_CLUB_CHAMPIONSHIP = "international_club_championship"


@dataclass
class StadiumSpec:
    stadium_id: str
    name: str
    city: str
    capacity: int
    sports_supported: List[str]
    transit_line: str
    transit_station: str
    map_coordinates: Tuple[Decimal, Decimal]
    opened_date: str


@dataclass
class TrainingCenterSpec:
    center_id: str
    name: str
    city: str
    focus_sports: List[str]
    daily_capacity: int
    equipment_grade: str


@dataclass
class SportsBusiness:
    business_id: str
    name: str
    category: str  # apparel, equipment, media, academy, hospitality, analytics
    annual_revenue: Decimal = ZERO
    sponsorship_spend: Decimal = ZERO

    def __post_init__(self) -> None:
        self.annual_revenue = money(self.annual_revenue)
        self.sponsorship_spend = money(self.sponsorship_spend)


@dataclass
class CharacterMemory:
    memory_id: str
    character_id: str
    event_id: str
    summary_en: str
    summary_fa: str
    recorded_date: str


@dataclass
class AthleteState:
    athlete_id: str
    name: str
    sport: str
    age: int
    skill: Decimal
    stamina: Decimal = Decimal("80.00")
    health: Decimal = Decimal("95.00")
    club_id: Optional[str] = None
    team_id: Optional[str] = None
    is_player: bool = False
    is_blind: bool = False  # Sighted by default per specification
    retired: bool = False
    training_sessions: int = 0
    career_history: List[str] = field(default_factory=list)
    memories: List[CharacterMemory] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.skill = money(self.skill)
        self.stamina = money(self.stamina)
        self.health = money(self.health)


@dataclass
class CoachState:
    coach_id: str
    name: str
    sport: str
    club_id: Optional[str]
    daily_schedule: List[str] = field(default_factory=list)


@dataclass
class ClubMembership:
    membership_id: str
    athlete_id: str
    club_id: str
    tier: str  # amateur, academy, pro
    monthly_fee: Decimal
    active: bool = True
    joined_date: str = "2026-01-01"

    def __post_init__(self) -> None:
        self.monthly_fee = money(self.monthly_fee)


@dataclass
class Contract:
    contract_id: str
    athlete_id: str
    club_id: str
    team_id: str
    salary: Decimal
    signing_bonus: Decimal
    term_months: int
    start_date: str
    status: str = "active"  # active, expired, terminated
    legal_ref: str = ""

    def __post_init__(self) -> None:
        self.salary = money(self.salary)
        self.signing_bonus = money(self.signing_bonus)


@dataclass
class SponsorDeal:
    deal_id: str
    sponsor_business_id: str
    target_club_id: str
    amount: Decimal
    start_date: str
    duration_months: int
    active: bool = True

    def __post_init__(self) -> None:
        self.amount = money(self.amount)


@dataclass
class TeamState:
    team_id: str
    name: str
    club_id: str
    sport: str
    league_id: Optional[str] = None
    is_pro: bool = True
    roster_ids: List[str] = field(default_factory=list)


@dataclass
class ClubState:
    club_id: str
    name: str
    city: str
    sport: str
    founded_date: str
    stadium_id: Optional[str] = None
    cash_balance: Decimal = ZERO
    ticket_revenue: Decimal = ZERO
    sponsorship_revenue: Decimal = ZERO
    membership_revenue: Decimal = ZERO
    payroll_expense: Decimal = ZERO
    operating_expense: Decimal = ZERO
    npc_founded: bool = False
    fan_base: int = 1000
    coach_ids: List[str] = field(default_factory=list)
    team_ids: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cash_balance = money(self.cash_balance)
        self.ticket_revenue = money(self.ticket_revenue)
        self.sponsorship_revenue = money(self.sponsorship_revenue)
        self.membership_revenue = money(self.membership_revenue)
        self.payroll_expense = money(self.payroll_expense)
        self.operating_expense = money(self.operating_expense)

    @property
    def total_revenue(self) -> Decimal:
        return money(self.ticket_revenue + self.sponsorship_revenue + self.membership_revenue)

    @property
    def total_expense(self) -> Decimal:
        return money(self.payroll_expense + self.operating_expense)

    @property
    def net_profit(self) -> Decimal:
        return money(self.total_revenue - self.total_expense)


@dataclass
class LeagueStanding:
    team_id: str
    team_name: str
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against


@dataclass
class LeagueState:
    league_id: str
    name: str
    sport: str
    season: str
    team_ids: List[str] = field(default_factory=list)
    standings: Dict[str, LeagueStanding] = field(default_factory=dict)


@dataclass
class MatchRecord:
    match_id: str
    league_id: Optional[str]
    event_id: str
    sport: str
    home_team_id: str
    away_team_id: str
    home_score: int
    away_score: int
    stadium_id: str
    date: str
    attendance: int = 0
    ticket_revenue: Decimal = ZERO
    is_player_involved: bool = False

    def __post_init__(self) -> None:
        self.ticket_revenue = money(self.ticket_revenue)

    def fingerprint(self) -> Tuple[str, str, str, str, int, int]:
        return (
            self.date,
            self.sport,
            self.home_team_id,
            self.away_team_id,
            self.home_score,
            self.away_score,
        )


@dataclass
class WorldRecord:
    record_id: str
    sport: str
    category: str
    athlete_id: str
    value: Decimal
    unit: str
    achieved_date: str
    event_id: str

    def __post_init__(self) -> None:
        self.value = money(self.value)


@dataclass
class WorldEventRecord:
    """Authoritative simulation event ledger entry used to verify all news."""

    event_id: str
    event_type: NewsType
    date: str
    summary: str
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NewsItem:
    news_id: str
    news_type: NewsType
    source_event_id: str
    headline_en: str
    headline_fa: str
    body_en: str
    body_fa: str
    agency_name: str
    journalist_name: str
    published_date: str
    verified: bool = True


@dataclass
class EventResultEntry:
    entry_id: str
    discipline: str
    participant_id: str
    participant_name: str
    team_or_nation: str
    rank: int
    score_display: str
    medal: Optional[str] = None  # gold, silver, bronze


@dataclass
class EventEconomicReport:
    event_id: str
    ticket_revenue: Decimal = ZERO
    sponsorship_revenue: Decimal = ZERO
    broadcast_revenue: Decimal = ZERO
    lodging_spend: Decimal = ZERO
    transit_spend: Decimal = ZERO
    staffing_cost: Decimal = ZERO
    officiating_cost: Decimal = ZERO
    venue_cost: Decimal = ZERO

    def __post_init__(self) -> None:
        self.ticket_revenue = money(self.ticket_revenue)
        self.sponsorship_revenue = money(self.sponsorship_revenue)
        self.broadcast_revenue = money(self.broadcast_revenue)
        self.lodging_spend = money(self.lodging_spend)
        self.transit_spend = money(self.transit_spend)
        self.staffing_cost = money(self.staffing_cost)
        self.officiating_cost = money(self.officiating_cost)
        self.venue_cost = money(self.venue_cost)

    @property
    def total_revenue(self) -> Decimal:
        return money(self.ticket_revenue + self.sponsorship_revenue + self.broadcast_revenue)

    @property
    def total_expense(self) -> Decimal:
        return money(
            self.lodging_spend
            + self.transit_spend
            + self.staffing_cost
            + self.officiating_cost
            + self.venue_cost
        )

    @property
    def net_profit(self) -> Decimal:
        return money(self.total_revenue - self.total_expense)


@dataclass
class MajorEvent:
    event_id: str
    name: str
    event_type: MajorEventType
    sport_scope: str
    host_city: str
    stadium_id: str
    start_date: str
    end_date: str
    capacity: int
    ruleset: str
    budget: Decimal
    ticket_price: Decimal
    lodging_rate_per_person: Decimal
    transit_cost_per_person: Decimal
    participants: List[str] = field(default_factory=list)
    teams: List[str] = field(default_factory=list)
    officials: List[str] = field(default_factory=list)
    staff: List[str] = field(default_factory=list)
    tickets_sold: int = 0
    results: List[EventResultEntry] = field(default_factory=list)
    medal_table: Dict[str, Dict[str, int]] = field(default_factory=dict)
    economic_report: Optional[EventEconomicReport] = None
    archived: bool = False
    weather_closed: bool = False

    def __post_init__(self) -> None:
        self.budget = money(self.budget)
        self.ticket_price = money(self.ticket_price)
        self.lodging_rate_per_person = money(self.lodging_rate_per_person)
        self.transit_cost_per_person = money(self.transit_cost_per_person)


@dataclass
class EventArchiveEntry:
    event_id: str
    name: str
    event_type: str
    host_city: str
    start_date: str
    end_date: str
    tickets_sold: int
    participants_count: int
    net_profit: Decimal
    champion: str

    def __post_init__(self) -> None:
        self.net_profit = money(self.net_profit)


@dataclass
class SimulationWorld:
    """Integrated in-world state spanning all sports packages and Package 06."""

    schema_version: int = 1
    current_date: str = "2026-06-01"
    active_sports: Set[str] = field(default_factory=set)
    stadiums: Dict[str, StadiumSpec] = field(default_factory=dict)
    training_centers: Dict[str, TrainingCenterSpec] = field(default_factory=dict)
    businesses: Dict[str, SportsBusiness] = field(default_factory=dict)
    clubs: Dict[str, ClubState] = field(default_factory=dict)
    teams: Dict[str, TeamState] = field(default_factory=dict)
    athletes: Dict[str, AthleteState] = field(default_factory=dict)
    coaches: Dict[str, CoachState] = field(default_factory=dict)
    memberships: Dict[str, ClubMembership] = field(default_factory=dict)
    contracts: Dict[str, Contract] = field(default_factory=dict)
    sponsor_deals: Dict[str, SponsorDeal] = field(default_factory=dict)
    leagues: Dict[str, LeagueState] = field(default_factory=dict)
    matches: Dict[str, MatchRecord] = field(default_factory=dict)
    records: Dict[str, WorldRecord] = field(default_factory=dict)
    major_events: Dict[str, MajorEvent] = field(default_factory=dict)
    event_archive: Dict[str, EventArchiveEntry] = field(default_factory=dict)
    event_ledger: Dict[str, WorldEventRecord] = field(default_factory=dict)
    news_items: List[NewsItem] = field(default_factory=list)
    equipment_market_sales: Decimal = ZERO
    sports_investment_total: Decimal = ZERO

    def __post_init__(self) -> None:
        self.equipment_market_sales = money(self.equipment_market_sales)
        self.sports_investment_total = money(self.sports_investment_total)

    def record_event(
        self,
        event_id: str,
        event_type: NewsType,
        summary: str,
        payload: Optional[Dict[str, Any]] = None,
        date: Optional[str] = None,
    ) -> WorldEventRecord:
        rec = WorldEventRecord(
            event_id=event_id,
            event_type=event_type,
            date=date or self.current_date,
            summary=summary,
            payload=dict(payload or {}),
        )
        self.event_ledger[event_id] = rec
        return rec
