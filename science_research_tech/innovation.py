"""Section F: Tech & Innovation Ecosystem.

Covers science & technology parks, incubators, accelerators, coworking spaces,
innovation labs, prototyping centers, startups, tech teams, entrepreneurship
events, fundraising, idea evaluation, business plans, startup competitions,
and university-industry partnerships.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, money_from, money_str

FACILITY_TYPES = (
    "science_tech_park",
    "incubator",
    "accelerator",
    "coworking_space",
    "innovation_lab",
    "prototyping_center",
)


@dataclass
class InnovationFacility:
    facility_id: str
    name: str
    facility_type: str
    capacity: int = 20
    resident_ids: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.facility_type not in FACILITY_TYPES:
            raise ValueError(f"Invalid facility_type: {self.facility_type!r}")

    def admit(self, team_or_company_id: str) -> None:
        if team_or_company_id not in self.resident_ids:
            if len(self.resident_ids) >= self.capacity:
                raise ValueError(f"Facility '{self.facility_id}' is at capacity.")
            self.resident_ids.append(team_or_company_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "facility_id": self.facility_id,
            "name": self.name,
            "facility_type": self.facility_type,
            "capacity": self.capacity,
            "resident_ids": list(self.resident_ids),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InnovationFacility":
        return cls(
            facility_id=str(data["facility_id"]),
            name=str(data["name"]),
            facility_type=str(data["facility_type"]),
            capacity=int(data.get("capacity", 20)),
            resident_ids=list(data.get("resident_ids", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class StartupIdea:
    idea_id: str
    title: str
    tech_domain_id: str
    team_ids: List[str]
    business_plan_summary: str
    evaluation_score: Decimal = field(default_factory=lambda: D("0.00"))
    fundraising_target: Decimal = field(default_factory=lambda: D("0.00"))
    fundraising_raised: Decimal = field(default_factory=lambda: D("0.00"))
    stage: str = "ideation"  # ideation, incubated, accelerated, graduated
    is_fictional: bool = True

    def evaluate(self, market_score: Decimal, feasibility_score: Decimal, novelty_score: Decimal) -> Decimal:
        avg = (D(market_score) + D(feasibility_score) + D(novelty_score)) / Decimal("3")
        self.evaluation_score = D(avg)
        return self.evaluation_score

    def record_fundraising(self, amount: Decimal) -> Decimal:
        amt = D(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Fundraising amount must be positive.")
        self.fundraising_raised = D(self.fundraising_raised + amt)
        return self.fundraising_raised

    def to_dict(self) -> Dict[str, Any]:
        return {
            "idea_id": self.idea_id,
            "title": self.title,
            "tech_domain_id": self.tech_domain_id,
            "team_ids": list(self.team_ids),
            "business_plan_summary": self.business_plan_summary,
            "evaluation_score": money_str(self.evaluation_score),
            "fundraising_target": money_str(self.fundraising_target),
            "fundraising_raised": money_str(self.fundraising_raised),
            "stage": self.stage,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StartupIdea":
        return cls(
            idea_id=str(data["idea_id"]),
            title=str(data["title"]),
            tech_domain_id=str(data["tech_domain_id"]),
            team_ids=list(data.get("team_ids", [])),
            business_plan_summary=str(data.get("business_plan_summary", "")),
            evaluation_score=money_from(data.get("evaluation_score", "0.00")),
            fundraising_target=money_from(data.get("fundraising_target", "0.00")),
            fundraising_raised=money_from(data.get("fundraising_raised", "0.00")),
            stage=str(data.get("stage", "ideation")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class UniversityIndustryPartnership:
    partnership_id: str
    title: str
    university_center_id: str
    company_id: str
    investment_amount: Decimal = field(default_factory=lambda: D("0.00"))
    status: str = "active"
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "partnership_id": self.partnership_id,
            "title": self.title,
            "university_center_id": self.university_center_id,
            "company_id": self.company_id,
            "investment_amount": money_str(self.investment_amount),
            "status": self.status,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniversityIndustryPartnership":
        return cls(
            partnership_id=str(data["partnership_id"]),
            title=str(data["title"]),
            university_center_id=str(data["university_center_id"]),
            company_id=str(data["company_id"]),
            investment_amount=money_from(data.get("investment_amount", "0.00")),
            status=str(data.get("status", "active")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class InnovationEcosystem:
    """Manages facilities, startups, entrepreneurship events, competitions, and partnerships."""

    def __init__(self) -> None:
        self.facilities: Dict[str, InnovationFacility] = {}
        self.startups: Dict[str, StartupIdea] = {}
        self.events: List[Dict[str, Any]] = []
        self.competitions: List[Dict[str, Any]] = []
        self.partnerships: Dict[str, UniversityIndustryPartnership] = {}

    def register_facility(self, facility: InnovationFacility) -> InnovationFacility:
        self.facilities[facility.facility_id] = facility
        return facility

    def register_startup(self, startup: StartupIdea) -> StartupIdea:
        self.startups[startup.idea_id] = startup
        return startup

    def add_event(self, title: str, event_type: str = "entrepreneurship_summit") -> Dict[str, Any]:
        ev = {"title": title, "event_type": event_type, "is_fictional": True}
        self.events.append(ev)
        return ev

    def run_competition(self, title: str, entrant_ids: List[str], prize: Decimal) -> Dict[str, Any]:
        candidates = [self.startups[eid] for eid in entrant_ids if eid in self.startups]
        if not candidates:
            raise ValueError("No valid startups entered in competition.")
        winner = max(candidates, key=lambda s: s.evaluation_score)
        record = {
            "title": title,
            "winner_id": winner.idea_id,
            "winner_title": winner.title,
            "prize": money_str(D(prize)),
            "is_fictional": True,
        }
        self.competitions.append(record)
        return record

    def register_partnership(self, partnership: UniversityIndustryPartnership) -> UniversityIndustryPartnership:
        self.partnerships[partnership.partnership_id] = partnership
        return partnership

    def to_dict(self) -> Dict[str, Any]:
        return {
            "facilities": {k: v.to_dict() for k, v in self.facilities.items()},
            "startups": {k: v.to_dict() for k, v in self.startups.items()},
            "events": list(self.events),
            "competitions": list(self.competitions),
            "partnerships": {k: v.to_dict() for k, v in self.partnerships.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InnovationEcosystem":
        eco = cls()
        eco.facilities = {k: InnovationFacility.from_dict(v) for k, v in data.get("facilities", {}).items()}
        eco.startups = {k: StartupIdea.from_dict(v) for k, v in data.get("startups", {}).items()}
        eco.events = list(data.get("events", []))
        eco.competitions = list(data.get("competitions", []))
        eco.partnerships = {
            k: UniversityIndustryPartnership.from_dict(v)
            for k, v in data.get("partnerships", {}).items()
        }
        return eco
