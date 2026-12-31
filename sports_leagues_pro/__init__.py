"""sports_leagues_pro — Teams, Leagues & Professional Championships (Package 02).

Strictly fictional in-world professional sports simulation for life-in-paradise.
Uses pure Python stdlib and Decimal financial accounting.
"""

from .core import (
    SCHEMA_VERSION,
    SUPPORTED_LOCALES,
    DefaultStadiumVenueAdapter,
    IntegrationQAEventHook,
    StadiumVenueAdapter,
    apply_delta,
    compute_delta,
    get_text_direction,
    load_json,
    make_aria_event,
    save_json,
    to_decimal,
)
from .sports_types import CORE_SPORTS, DEFAULT_SPORT_REGISTRY, SportDefinition, SportRegistry
from .players import CareerRecord, Player, PlayerContract, TransferBid, TransferMarket
from .clubs import Club, FinancialEntry, StaffMember
from .officiating import (
    IncidentReview,
    OfficialMatchReport,
    OrganizingBoard,
    Referee,
    ResultProtest,
    SportRulebook,
)
from .fans import FanEcosystem
from .match_engine import MatchConditions, MatchEngine, MatchResult, PlayerMatchRating
from .leagues import (
    COMPETITION_TYPES,
    ArchivedSeason,
    Competition,
    Fixture,
    StandingRow,
    apply_promotion_relegation,
)
from .demo import build_acceptance_world, run_acceptance_season

__all__ = [
    "SCHEMA_VERSION",
    "SUPPORTED_LOCALES",
    "COMPETITION_TYPES",
    "CORE_SPORTS",
    "DEFAULT_SPORT_REGISTRY",
    "SportDefinition",
    "SportRegistry",
    "Player",
    "PlayerContract",
    "CareerRecord",
    "TransferBid",
    "TransferMarket",
    "Club",
    "StaffMember",
    "FinancialEntry",
    "Referee",
    "SportRulebook",
    "IncidentReview",
    "ResultProtest",
    "OfficialMatchReport",
    "OrganizingBoard",
    "FanEcosystem",
    "MatchConditions",
    "MatchEngine",
    "MatchResult",
    "PlayerMatchRating",
    "Fixture",
    "StandingRow",
    "ArchivedSeason",
    "Competition",
    "apply_promotion_relegation",
    "StadiumVenueAdapter",
    "DefaultStadiumVenueAdapter",
    "IntegrationQAEventHook",
    "compute_delta",
    "apply_delta",
    "save_json",
    "load_json",
    "to_decimal",
    "get_text_direction",
    "make_aria_event",
    "build_acceptance_world",
    "run_acceptance_season",
]
