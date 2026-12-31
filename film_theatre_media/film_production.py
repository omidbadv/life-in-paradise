"""Section B: Film Production Lifecycle module.

Supports all 8 genres: drama, comedy, adventure, mystery,
fictional documentary, family, sci-fi, historical.
Handles synopsis, crew/cast assignment, studio booking, expenses (Decimal),
quality evaluation, premiere prep, marketing, distribution rights sale,
box-office & net revenue (Decimal), and crew fame updates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import SCHEMA_VERSION, decimal_str, money, parse_decimal
from .film_industry import FictionalWork, FilmIndustryManager, ProductionStage


class FilmGenre(str, Enum):
    DRAMA = "drama"
    COMEDY = "comedy"
    ADVENTURE = "adventure"
    MYSTERY = "mystery"
    FICTIONAL_DOCUMENTARY = "fictional_documentary"
    FAMILY = "family"
    SCI_FI = "sci_fi"
    HISTORICAL = "historical"


ALL_GENRES: List[FilmGenre] = list(FilmGenre)


@dataclass
class ExpenseLog:
    expense_id: str
    category: str
    description: str
    amount: Decimal
    stage: str
    logged_date: str = "2026-01-10"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "description": self.description,
            "amount": decimal_str(self.amount),
            "stage": self.stage,
            "logged_date": self.logged_date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExpenseLog":
        return cls(
            expense_id=data["expense_id"],
            category=data["category"],
            description=data["description"],
            amount=parse_decimal(data["amount"]),
            stage=data["stage"],
            logged_date=data.get("logged_date", "2026-01-10"),
        )


@dataclass
class MarketingCampaign:
    campaign_id: str
    budget: Decimal
    channels: List[str]
    buzz_score: Decimal = field(default_factory=lambda: Decimal("0.00"))
    reach_estimate: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "campaign_id": self.campaign_id,
            "budget": decimal_str(self.budget),
            "channels": list(self.channels),
            "buzz_score": decimal_str(self.buzz_score),
            "reach_estimate": self.reach_estimate,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketingCampaign":
        return cls(
            campaign_id=data["campaign_id"],
            budget=parse_decimal(data["budget"]),
            channels=list(data.get("channels", [])),
            buzz_score=parse_decimal(data.get("buzz_score", "0.00")),
            reach_estimate=int(data.get("reach_estimate", 0)),
        )


@dataclass
class DistributionDeal:
    deal_id: str
    distributor_name: str
    territory: str
    rights_fee: Decimal
    signed_date: str = "2026-03-01"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "deal_id": self.deal_id,
            "distributor_name": self.distributor_name,
            "territory": self.territory,
            "rights_fee": decimal_str(self.rights_fee),
            "signed_date": self.signed_date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DistributionDeal":
        return cls(
            deal_id=data["deal_id"],
            distributor_name=data["distributor_name"],
            territory=data["territory"],
            rights_fee=parse_decimal(data["rights_fee"]),
            signed_date=data.get("signed_date", "2026-03-01"),
        )


@dataclass
class FilmProject:
    film_id: str
    title: str
    genre: str
    synopsis: str
    company_id: str
    budget: Decimal
    studio_id: Optional[str] = None
    booked_days: int = 0
    producer_id: Optional[str] = None
    director_id: Optional[str] = None
    screenwriter_id: Optional[str] = None
    cast_ids: List[str] = field(default_factory=list)
    crew_ids: List[str] = field(default_factory=list)
    stage: str = ProductionStage.DEVELOPMENT.value
    expenses: List[ExpenseLog] = field(default_factory=list)
    quality_score: Decimal = field(default_factory=lambda: Decimal("0.00"))
    marketing_campaigns: List[MarketingCampaign] = field(default_factory=list)
    distribution_deals: List[DistributionDeal] = field(default_factory=list)
    box_office_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    premiere_date: Optional[str] = None
    copyright_id: Optional[str] = None

    @property
    def total_expenses(self) -> Decimal:
        return money(sum((e.amount for e in self.expenses), Decimal("0.00")))

    @property
    def total_marketing_spend(self) -> Decimal:
        return money(sum((m.budget for m in self.marketing_campaigns), Decimal("0.00")))

    @property
    def total_rights_revenue(self) -> Decimal:
        return money(sum((d.rights_fee for d in self.distribution_deals), Decimal("0.00")))

    @property
    def gross_revenue(self) -> Decimal:
        return money(self.box_office_revenue + self.total_rights_revenue)

    @property
    def net_revenue(self) -> Decimal:
        return money(self.gross_revenue - self.total_expenses - self.total_marketing_spend)

    @property
    def remaining_budget(self) -> Decimal:
        return money(self.budget - self.total_expenses - self.total_marketing_spend)

    def all_assigned_crew(self) -> List[str]:
        ids: List[str] = []
        for cid in [self.producer_id, self.director_id, self.screenwriter_id]:
            if cid and cid not in ids:
                ids.append(cid)
        for cid in self.cast_ids + self.crew_ids:
            if cid and cid not in ids:
                ids.append(cid)
        return ids

    def to_dict(self) -> Dict[str, Any]:
        return {
            "film_id": self.film_id,
            "title": self.title,
            "genre": self.genre,
            "synopsis": self.synopsis,
            "company_id": self.company_id,
            "budget": decimal_str(self.budget),
            "studio_id": self.studio_id,
            "booked_days": self.booked_days,
            "producer_id": self.producer_id,
            "director_id": self.director_id,
            "screenwriter_id": self.screenwriter_id,
            "cast_ids": list(self.cast_ids),
            "crew_ids": list(self.crew_ids),
            "stage": self.stage,
            "expenses": [e.to_dict() for e in self.expenses],
            "quality_score": decimal_str(self.quality_score),
            "marketing_campaigns": [m.to_dict() for m in self.marketing_campaigns],
            "distribution_deals": [d.to_dict() for d in self.distribution_deals],
            "box_office_revenue": decimal_str(self.box_office_revenue),
            "premiere_date": self.premiere_date,
            "copyright_id": self.copyright_id,
            "total_expenses": decimal_str(self.total_expenses),
            "total_marketing_spend": decimal_str(self.total_marketing_spend),
            "total_rights_revenue": decimal_str(self.total_rights_revenue),
            "gross_revenue": decimal_str(self.gross_revenue),
            "net_revenue": decimal_str(self.net_revenue),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmProject":
        return cls(
            film_id=data["film_id"],
            title=data["title"],
            genre=data["genre"],
            synopsis=data["synopsis"],
            company_id=data["company_id"],
            budget=parse_decimal(data["budget"]),
            studio_id=data.get("studio_id"),
            booked_days=int(data.get("booked_days", 0)),
            producer_id=data.get("producer_id"),
            director_id=data.get("director_id"),
            screenwriter_id=data.get("screenwriter_id"),
            cast_ids=list(data.get("cast_ids", [])),
            crew_ids=list(data.get("crew_ids", [])),
            stage=data.get("stage", ProductionStage.DEVELOPMENT.value),
            expenses=[ExpenseLog.from_dict(e) for e in data.get("expenses", [])],
            quality_score=parse_decimal(data.get("quality_score", "0.00")),
            marketing_campaigns=[
                MarketingCampaign.from_dict(m) for m in data.get("marketing_campaigns", [])
            ],
            distribution_deals=[
                DistributionDeal.from_dict(d) for d in data.get("distribution_deals", [])
            ],
            box_office_revenue=parse_decimal(data.get("box_office_revenue", "0.00")),
            premiere_date=data.get("premiere_date"),
            copyright_id=data.get("copyright_id"),
        )


_STAGE_ORDER = [
    ProductionStage.DEVELOPMENT.value,
    ProductionStage.PRE_PRODUCTION.value,
    ProductionStage.PRODUCTION.value,
    ProductionStage.POST_PRODUCTION.value,
    ProductionStage.PREMIERE_PREP.value,
    ProductionStage.RELEASED.value,
    ProductionStage.ARCHIVED.value,
]


class FilmProductionManager:
    """Manages Section B film production lifecycle linked to FilmIndustryManager."""

    def __init__(self, industry: FilmIndustryManager) -> None:
        self.industry = industry
        self.projects: Dict[str, FilmProject] = {}

    def create_project(
        self,
        film_id: str,
        title: str,
        genre: FilmGenre | str,
        synopsis: str,
        company_id: str,
        budget: Decimal | int | float | str,
        producer_id: Optional[str] = None,
        director_id: Optional[str] = None,
        screenwriter_id: Optional[str] = None,
        cast_ids: Optional[List[str]] = None,
        crew_ids: Optional[List[str]] = None,
    ) -> FilmProject:
        genre_val = genre.value if isinstance(genre, FilmGenre) else str(genre)
        valid_genres = {g.value for g in FilmGenre}
        if genre_val not in valid_genres:
            raise ValueError(f"Unsupported film genre '{genre_val}'. Must be one of {sorted(valid_genres)}")
        b_dec = money(budget)
        project = FilmProject(
            film_id=film_id,
            title=title,
            genre=genre_val,
            synopsis=synopsis,
            company_id=company_id,
            budget=b_dec,
            producer_id=producer_id,
            director_id=director_id,
            screenwriter_id=screenwriter_id,
            cast_ids=list(cast_ids or []),
            crew_ids=list(crew_ids or []),
        )
        self.projects[film_id] = project
        self.industry.register_work(
            FictionalWork(
                work_id=film_id,
                title=title,
                work_type="film",
                creator_id=producer_id or company_id,
                synopsis=synopsis,
                is_fictional=True,
                production_budget=b_dec,
                stage=project.stage,
            )
        )
        return project

    def book_studio(
        self,
        film_id: str,
        studio_id: str,
        days: int,
        start_date: str = "2026-01-15",
    ) -> Decimal:
        project = self._get(film_id)
        if studio_id not in self.industry.studios:
            raise KeyError(f"Unknown studio: {studio_id}")
        studio = self.industry.studios[studio_id]
        if start_date in studio.booked_dates:
            raise ValueError(f"Studio {studio_id} already booked on {start_date}")
        cost = money(studio.daily_rate * Decimal(str(days)))
        studio.booked_dates.append(start_date)
        project.studio_id = studio_id
        project.booked_days += days
        self.log_expense(
            film_id,
            f"exp_studio_{film_id}_{len(project.expenses) + 1}",
            category="studio_rental",
            description=f"Studio booking: {studio.name} ({days} days)",
            amount=cost,
            logged_date=start_date,
        )
        return cost

    def log_expense(
        self,
        film_id: str,
        expense_id: str,
        category: str,
        description: str,
        amount: Decimal | int | float | str,
        logged_date: str = "2026-01-15",
    ) -> ExpenseLog:
        project = self._get(film_id)
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Expense amount cannot be negative")
        exp = ExpenseLog(
            expense_id=expense_id,
            category=category,
            description=description,
            amount=amt,
            stage=project.stage,
            logged_date=logged_date,
        )
        project.expenses.append(exp)
        return exp

    def advance_stage(self, film_id: str, target_stage: Optional[ProductionStage | str] = None) -> str:
        project = self._get(film_id)
        if target_stage is None:
            idx = _STAGE_ORDER.index(project.stage)
            if idx + 1 < len(_STAGE_ORDER):
                project.stage = _STAGE_ORDER[idx + 1]
        else:
            val = target_stage.value if isinstance(target_stage, ProductionStage) else str(target_stage)
            if val not in _STAGE_ORDER:
                raise ValueError(f"Unknown production stage: {val}")
            project.stage = val
        if film_id in self.industry.works:
            self.industry.works[film_id].stage = project.stage
        return project.stage

    def evaluate_quality(self, film_id: str) -> Decimal:
        project = self._get(film_id)
        crew_count = len(project.all_assigned_crew())
        base = Decimal("45.00")
        crew_bonus = min(Decimal("25.00"), Decimal(str(crew_count)) * Decimal("3.50"))
        budget_ratio = (
            min(Decimal("1.00"), project.total_expenses / project.budget)
            if project.budget > Decimal("0.00")
            else Decimal("0.00")
        )
        prod_bonus = budget_ratio * Decimal("20.00")
        studio_bonus = Decimal("5.00") if project.studio_id else Decimal("0.00")
        skill_bonus = Decimal("0.00")
        for cid in project.all_assigned_crew():
            member = self.industry.crew.get(cid)
            if member and member.skills:
                skill_bonus += Decimal("0.80")
        skill_bonus = min(Decimal("5.00"), skill_bonus)
        score = min(Decimal("100.00"), money(base + crew_bonus + prod_bonus + studio_bonus + skill_bonus))
        project.quality_score = score
        return score

    def launch_marketing(
        self,
        film_id: str,
        campaign_id: str,
        budget: Decimal | int | float | str,
        channels: List[str],
    ) -> MarketingCampaign:
        project = self._get(film_id)
        b_dec = money(budget)
        channel_mult = Decimal(str(max(1, len(channels))))
        buzz = min(Decimal("100.00"), money((b_dec / Decimal("500.00")) * Decimal("3.00") + channel_mult * Decimal("4.00")))
        reach = int(b_dec * Decimal("12") * channel_mult / Decimal("2"))
        campaign = MarketingCampaign(
            campaign_id=campaign_id,
            budget=b_dec,
            channels=list(channels),
            buzz_score=buzz,
            reach_estimate=reach,
        )
        project.marketing_campaigns.append(campaign)
        return campaign

    def prepare_premiere(self, film_id: str, premiere_date: str) -> str:
        project = self._get(film_id)
        project.premiere_date = premiere_date
        return self.advance_stage(film_id, ProductionStage.PREMIERE_PREP)

    def sell_distribution_rights(
        self,
        film_id: str,
        deal_id: str,
        distributor_name: str,
        territory: str,
        rights_fee: Decimal | int | float | str,
        signed_date: str = "2026-03-01",
    ) -> DistributionDeal:
        project = self._get(film_id)
        deal = DistributionDeal(
            deal_id=deal_id,
            distributor_name=distributor_name,
            territory=territory,
            rights_fee=money(rights_fee),
            signed_date=signed_date,
        )
        project.distribution_deals.append(deal)
        return deal

    def record_box_office(self, film_id: str, amount: Decimal | int | float | str) -> Decimal:
        project = self._get(film_id)
        project.box_office_revenue = money(project.box_office_revenue + money(amount))
        return project.box_office_revenue

    def release_and_update_fame(self, film_id: str) -> Dict[str, Decimal]:
        """Mark film released and update fame for all participating crew."""
        project = self._get(film_id)
        if project.quality_score == Decimal("0.00"):
            self.evaluate_quality(film_id)
        self.advance_stage(film_id, ProductionStage.RELEASED)
        total_buzz = sum((m.buzz_score for m in project.marketing_campaigns), Decimal("0.00"))
        delta = money((project.quality_score * Decimal("0.10")) + (total_buzz * Decimal("0.05")))
        if project.net_revenue > Decimal("0.00"):
            delta = money(delta + Decimal("2.50"))
        updates: Dict[str, Decimal] = {}
        for cid in project.all_assigned_crew():
            member = self.industry.crew.get(cid)
            if member:
                member.fame = money(min(Decimal("100.00"), member.fame + delta))
                updates[cid] = member.fame
        return updates

    def _get(self, film_id: str) -> FilmProject:
        if film_id not in self.projects:
            raise KeyError(f"Unknown film project: {film_id}")
        return self.projects[film_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], industry: FilmIndustryManager) -> "FilmProductionManager":
        mgr = cls(industry)
        mgr.projects = {k: FilmProject.from_dict(v) for k, v in data.get("projects", {}).items()}
        return mgr
