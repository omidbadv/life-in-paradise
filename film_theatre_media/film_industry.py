"""Section A: Film Industry foundation module.

Covers film companies, movie studios, producer, NPC director, screenwriter,
actor, sound recordist, editor, cinematographer, set designer, costume designer,
crew, artistic contracts (Decimal), production budget (Decimal), production
stages, fictional works, and fictional copyright/ownership registration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import CharacterProfile, SCHEMA_VERSION, decimal_str, money, parse_decimal


class CrewRole(str, Enum):
    PRODUCER = "producer"
    DIRECTOR = "director"
    SCREENWRITER = "screenwriter"
    ACTOR = "actor"
    SOUND_RECORDIST = "sound_recordist"
    EDITOR = "editor"
    CINEMATOGRAPHER = "cinematographer"
    SET_DESIGNER = "set_designer"
    COSTUME_DESIGNER = "costume_designer"
    CREW = "crew"


class ProductionStage(str, Enum):
    DEVELOPMENT = "development"
    PRE_PRODUCTION = "pre_production"
    PRODUCTION = "production"
    POST_PRODUCTION = "post_production"
    PREMIERE_PREP = "premiere_prep"
    RELEASED = "released"
    ARCHIVED = "archived"


@dataclass
class FilmCompany:
    company_id: str
    name: str
    city: str
    capital: Decimal = field(default_factory=lambda: Decimal("0.00"))
    reputation: Decimal = field(default_factory=lambda: Decimal("50.00"))
    founded_year: int = 2020

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "city": self.city,
            "capital": decimal_str(self.capital),
            "reputation": decimal_str(self.reputation),
            "founded_year": self.founded_year,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmCompany":
        return cls(
            company_id=data["company_id"],
            name=data["name"],
            city=data["city"],
            capital=parse_decimal(data.get("capital", "0.00")),
            reputation=parse_decimal(data.get("reputation", "50.00")),
            founded_year=int(data.get("founded_year", 2020)),
        )


@dataclass
class MovieStudio:
    studio_id: str
    name: str
    owner_company_id: str
    soundstages: int
    daily_rate: Decimal
    city: str = "Paradise City"
    booked_dates: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "studio_id": self.studio_id,
            "name": self.name,
            "owner_company_id": self.owner_company_id,
            "soundstages": self.soundstages,
            "daily_rate": decimal_str(self.daily_rate),
            "city": self.city,
            "booked_dates": list(self.booked_dates),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MovieStudio":
        return cls(
            studio_id=data["studio_id"],
            name=data["name"],
            owner_company_id=data["owner_company_id"],
            soundstages=int(data["soundstages"]),
            daily_rate=parse_decimal(data["daily_rate"]),
            city=data.get("city", "Paradise City"),
            booked_dates=list(data.get("booked_dates", [])),
        )


@dataclass
class FilmCrewMember(CharacterProfile):
    """Fictional film crew/cast member. Sighted by default (is_blind=False)."""

    is_npc: bool = True

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["is_npc"] = self.is_npc
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmCrewMember":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            role=data["role"],
            is_blind=bool(data.get("is_blind", False)),
            fame=parse_decimal(data.get("fame", "0.00")),
            earnings=parse_decimal(data.get("earnings", "0.00")),
            skills=list(data.get("skills", [])),
            is_npc=bool(data.get("is_npc", True)),
        )


@dataclass
class ArtisticContract:
    contract_id: str
    work_id: str
    crew_id: str
    role: str
    fee: Decimal
    royalty_pct: Decimal = field(default_factory=lambda: Decimal("0.00"))
    signed_date: str = "2026-01-01"
    status: str = "active"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "work_id": self.work_id,
            "crew_id": self.crew_id,
            "role": self.role,
            "fee": decimal_str(self.fee),
            "royalty_pct": decimal_str(self.royalty_pct),
            "signed_date": self.signed_date,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtisticContract":
        return cls(
            contract_id=data["contract_id"],
            work_id=data["work_id"],
            crew_id=data["crew_id"],
            role=data["role"],
            fee=parse_decimal(data["fee"]),
            royalty_pct=parse_decimal(data.get("royalty_pct", "0.00")),
            signed_date=data.get("signed_date", "2026-01-01"),
            status=data.get("status", "active"),
        )


@dataclass
class FictionalWork:
    """Strictly fictional / in-world work record."""

    work_id: str
    title: str
    work_type: str  # film, play, tv_series, podcast, audiobook, radio_drama
    creator_id: str
    synopsis: str
    is_fictional: bool = True
    production_budget: Decimal = field(default_factory=lambda: Decimal("0.00"))
    stage: str = ProductionStage.DEVELOPMENT.value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "work_id": self.work_id,
            "title": self.title,
            "work_type": self.work_type,
            "creator_id": self.creator_id,
            "synopsis": self.synopsis,
            "is_fictional": self.is_fictional,
            "production_budget": decimal_str(self.production_budget),
            "stage": self.stage,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalWork":
        return cls(
            work_id=data["work_id"],
            title=data["title"],
            work_type=data["work_type"],
            creator_id=data["creator_id"],
            synopsis=data["synopsis"],
            is_fictional=bool(data.get("is_fictional", True)),
            production_budget=parse_decimal(data.get("production_budget", "0.00")),
            stage=data.get("stage", ProductionStage.DEVELOPMENT.value),
        )


@dataclass
class CopyrightRegistration:
    """Fictional in-world ownership and copyright registry entry."""

    registration_id: str
    work_id: str
    work_title: str
    owner_id: str
    owner_type: str = "film_company"
    registered_date: str = "2026-01-01"
    territory: str = "Paradise Federation"
    status: str = "registered"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "registration_id": self.registration_id,
            "work_id": self.work_id,
            "work_title": self.work_title,
            "owner_id": self.owner_id,
            "owner_type": self.owner_type,
            "registered_date": self.registered_date,
            "territory": self.territory,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CopyrightRegistration":
        return cls(
            registration_id=data["registration_id"],
            work_id=data["work_id"],
            work_title=data["work_title"],
            owner_id=data["owner_id"],
            owner_type=data.get("owner_type", "film_company"),
            registered_date=data.get("registered_date", "2026-01-01"),
            territory=data.get("territory", "Paradise Federation"),
            status=data.get("status", "registered"),
        )


class FilmIndustryManager:
    """Manages Section A film industry entities and registries."""

    def __init__(self) -> None:
        self.companies: Dict[str, FilmCompany] = {}
        self.studios: Dict[str, MovieStudio] = {}
        self.crew: Dict[str, FilmCrewMember] = {}
        self.contracts: Dict[str, ArtisticContract] = {}
        self.works: Dict[str, FictionalWork] = {}
        self.copyrights: Dict[str, CopyrightRegistration] = {}

    def register_company(self, company: FilmCompany) -> FilmCompany:
        self.companies[company.company_id] = company
        return company

    def register_studio(self, studio: MovieStudio) -> MovieStudio:
        self.studios[studio.studio_id] = studio
        return studio

    def register_crew_member(self, member: FilmCrewMember) -> FilmCrewMember:
        self.crew[member.character_id] = member
        return member

    def register_work(self, work: FictionalWork) -> FictionalWork:
        if not work.is_fictional:
            raise ValueError("All works must be strictly fictional / in-world.")
        self.works[work.work_id] = work
        return work

    def sign_contract(
        self,
        contract_id: str,
        work_id: str,
        crew_id: str,
        role: CrewRole | str,
        fee: Decimal | int | float | str,
        royalty_pct: Decimal | int | float | str = "0.00",
        signed_date: str = "2026-01-01",
    ) -> ArtisticContract:
        if crew_id not in self.crew:
            raise KeyError(f"Unknown crew member: {crew_id}")
        role_val = role.value if isinstance(role, CrewRole) else str(role)
        contract = ArtisticContract(
            contract_id=contract_id,
            work_id=work_id,
            crew_id=crew_id,
            role=role_val,
            fee=money(fee),
            royalty_pct=money(royalty_pct),
            signed_date=signed_date,
        )
        self.contracts[contract_id] = contract
        member = self.crew[crew_id]
        member.earnings = money(member.earnings + contract.fee)
        return contract

    def register_copyright(
        self,
        registration_id: str,
        work_id: str,
        owner_id: str,
        owner_type: str = "film_company",
        registered_date: str = "2026-01-01",
        territory: str = "Paradise Federation",
    ) -> CopyrightRegistration:
        if work_id not in self.works:
            raise KeyError(f"Unknown fictional work: {work_id}")
        work = self.works[work_id]
        reg = CopyrightRegistration(
            registration_id=registration_id,
            work_id=work_id,
            work_title=work.title,
            owner_id=owner_id,
            owner_type=owner_type,
            registered_date=registered_date,
            territory=territory,
        )
        self.copyrights[registration_id] = reg
        return reg

    def total_contract_value(self, work_id: Optional[str] = None) -> Decimal:
        total = Decimal("0.00")
        for c in self.contracts.values():
            if work_id is None or c.work_id == work_id:
                total += c.fee
        return money(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "studios": {k: v.to_dict() for k, v in self.studios.items()},
            "crew": {k: v.to_dict() for k, v in self.crew.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "works": {k: v.to_dict() for k, v in self.works.items()},
            "copyrights": {k: v.to_dict() for k, v in self.copyrights.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmIndustryManager":
        mgr = cls()
        mgr.companies = {k: FilmCompany.from_dict(v) for k, v in data.get("companies", {}).items()}
        mgr.studios = {k: MovieStudio.from_dict(v) for k, v in data.get("studios", {}).items()}
        mgr.crew = {k: FilmCrewMember.from_dict(v) for k, v in data.get("crew", {}).items()}
        mgr.contracts = {k: ArtisticContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        mgr.works = {k: FictionalWork.from_dict(v) for k, v in data.get("works", {}).items()}
        mgr.copyrights = {
            k: CopyrightRegistration.from_dict(v) for k, v in data.get("copyrights", {}).items()
        }
        return mgr
