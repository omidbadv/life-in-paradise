"""Clean adapter hooks connecting sports_business_economy to sibling packages.

Sibling packages:
- sports_infrastructure/
- sports_leagues_pro/
- sports_athlete_dev/
- sports_individual_outdoor/
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable

from .ledger import money


@runtime_checkable
class SportsInfrastructureAdapter(Protocol):
    """Hook for venue maintenance, renovations, stadium construction, and capacity."""

    def book_venue_maintenance(self, venue_id: str, scope: str, cost: Decimal) -> dict[str, Any]: ...
    def commission_stadium(self, project_name: str, capacity: int, budget: Decimal) -> dict[str, Any]: ...
    def get_venue_capacity(self, venue_id: str) -> int: ...


@runtime_checkable
class SportsLeaguesProAdapter(Protocol):
    """Hook for league match hosting, transfers, officiating gear, and competition prizes."""

    def register_match_event(self, match_id: str, club_id: str, venue_id: str, attendance: int) -> dict[str, Any]: ...
    def record_competition_prize(self, athlete_id: str, competition_id: str, amount: Decimal) -> dict[str, Any]: ...
    def get_competition_schedule(self, club_id: str) -> list[dict[str, Any]]: ...


@runtime_checkable
class SportsAthleteDevAdapter(Protocol):
    """Hook for academy investments, coaching plans, and athlete schedules."""

    def fund_academy(self, academy_id: str, amount: Decimal) -> dict[str, Any]: ...
    def link_athlete_schedule(self, athlete_id: str, schedule_id: str) -> dict[str, Any]: ...
    def get_training_load(self, athlete_id: str) -> dict[str, Any]: ...


@runtime_checkable
class SportsIndividualOutdoorAdapter(Protocol):
    """Hook for mountaineering, cycling, swimming, equestrian gear, and outdoor tours."""

    def validate_outdoor_gear(self, category: str, quality_score: int) -> bool: ...
    def register_recreational_tour(self, tour_id: str, discipline: str, participants: int) -> dict[str, Any]: ...


@dataclass
class DefaultInfrastructureAdapter:
    """In-memory fictional stub for sports_infrastructure/."""

    venue_capacities: dict[str, int] = field(default_factory=dict)
    maintenance_log: list[dict[str, Any]] = field(default_factory=list)
    projects: list[dict[str, Any]] = field(default_factory=list)

    def book_venue_maintenance(self, venue_id: str, scope: str, cost: Decimal) -> dict[str, Any]:
        record = {"venue_id": venue_id, "scope": scope, "cost": str(money(cost)), "status": "scheduled"}
        self.maintenance_log.append(record)
        return record

    def commission_stadium(self, project_name: str, capacity: int, budget: Decimal) -> dict[str, Any]:
        venue_id = f"VEN-{len(self.projects) + 1:03d}"
        self.venue_capacities[venue_id] = capacity
        record = {
            "venue_id": venue_id,
            "project_name": project_name,
            "capacity": capacity,
            "budget": str(money(budget)),
            "status": "commissioned",
        }
        self.projects.append(record)
        return record

    def get_venue_capacity(self, venue_id: str) -> int:
        return self.venue_capacities.get(venue_id, 15000)


@dataclass
class DefaultLeaguesProAdapter:
    """In-memory fictional stub for sports_leagues_pro/."""

    matches: list[dict[str, Any]] = field(default_factory=list)
    prizes: list[dict[str, Any]] = field(default_factory=list)

    def register_match_event(self, match_id: str, club_id: str, venue_id: str, attendance: int) -> dict[str, Any]:
        record = {
            "match_id": match_id,
            "club_id": club_id,
            "venue_id": venue_id,
            "attendance": attendance,
            "status": "confirmed",
        }
        self.matches.append(record)
        return record

    def record_competition_prize(self, athlete_id: str, competition_id: str, amount: Decimal) -> dict[str, Any]:
        record = {
            "athlete_id": athlete_id,
            "competition_id": competition_id,
            "amount": str(money(amount)),
            "status": "awarded",
        }
        self.prizes.append(record)
        return record

    def get_competition_schedule(self, club_id: str) -> list[dict[str, Any]]:
        return [m for m in self.matches if m["club_id"] == club_id]


@dataclass
class DefaultAthleteDevAdapter:
    """In-memory fictional stub for sports_athlete_dev/."""

    academy_funding: list[dict[str, Any]] = field(default_factory=list)
    schedule_links: dict[str, str] = field(default_factory=dict)

    def fund_academy(self, academy_id: str, amount: Decimal) -> dict[str, Any]:
        record = {"academy_id": academy_id, "amount": str(money(amount)), "status": "funded"}
        self.academy_funding.append(record)
        return record

    def link_athlete_schedule(self, athlete_id: str, schedule_id: str) -> dict[str, Any]:
        self.schedule_links[athlete_id] = schedule_id
        return {"athlete_id": athlete_id, "schedule_id": schedule_id, "status": "linked"}

    def get_training_load(self, athlete_id: str) -> dict[str, Any]:
        return {
            "athlete_id": athlete_id,
            "schedule_id": self.schedule_links.get(athlete_id, ""),
            "sessions_per_week": 6,
            "recovery_status": "optimal",
        }


@dataclass
class DefaultIndividualOutdoorAdapter:
    """In-memory fictional stub for sports_individual_outdoor/."""

    tours: list[dict[str, Any]] = field(default_factory=list)

    def validate_outdoor_gear(self, category: str, quality_score: int) -> bool:
        return quality_score >= 60

    def register_recreational_tour(self, tour_id: str, discipline: str, participants: int) -> dict[str, Any]:
        record = {
            "tour_id": tour_id,
            "discipline": discipline,
            "participants": participants,
            "status": "registered",
        }
        self.tours.append(record)
        return record


@dataclass
class AdapterHub:
    """Unified container of sibling-package adapters."""

    infrastructure: SportsInfrastructureAdapter = field(default_factory=DefaultInfrastructureAdapter)
    leagues_pro: SportsLeaguesProAdapter = field(default_factory=DefaultLeaguesProAdapter)
    athlete_dev: SportsAthleteDevAdapter = field(default_factory=DefaultAthleteDevAdapter)
    individual_outdoor: SportsIndividualOutdoorAdapter = field(default_factory=DefaultIndividualOutdoorAdapter)
