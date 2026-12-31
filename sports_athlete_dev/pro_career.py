"""Section F: Pro Athlete Career (``pro_career.py``).

Covers club contracts, ``Decimal`` base salary, performance bonuses, tournament prizes,
sponsorships, ad endorsements, daily schedule, train/rest balance, inter-club transfers,
competition activity, honors/awards archive, retirement, and post-retirement coaching transition.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .adapters import AdapterRegistry
from .athlete_profile import AthleteProfile
from .coaches import Coach, LicenseTier
from .models import (
    D,
    ZERO,
    apply_delta,
    compute_delta,
    from_decimal_str,
    new_id,
    to_decimal_str,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)


@dataclass
class ClubContract:
    contract_id: str
    club_name: str
    monthly_base_salary: Decimal
    performance_bonus: Decimal
    duration_months: int
    start_date: str = field(default_factory=today_iso)
    active: bool = True

    def __post_init__(self) -> None:
        self.monthly_base_salary = D(self.monthly_base_salary)
        self.performance_bonus = D(self.performance_bonus)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "club_name": self.club_name,
            "monthly_base_salary": to_decimal_str(self.monthly_base_salary),
            "performance_bonus": to_decimal_str(self.performance_bonus),
            "duration_months": self.duration_months,
            "start_date": self.start_date,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ClubContract":
        return cls(
            contract_id=str(data["contract_id"]),
            club_name=str(data["club_name"]),
            monthly_base_salary=from_decimal_str(data["monthly_base_salary"]),
            performance_bonus=from_decimal_str(data["performance_bonus"]),
            duration_months=int(data["duration_months"]),
            start_date=str(data.get("start_date", today_iso())),
            active=bool(data.get("active", True)),
        )


@dataclass
class CommercialDeal:
    deal_id: str
    partner_name: str
    deal_type: str  # "sponsorship" or "ad_endorsement"
    amount: Decimal
    signed_on: str = field(default_factory=today_iso)

    def __post_init__(self) -> None:
        self.amount = D(self.amount)

    def to_dict(self) -> dict[str, Any]:
        return {
            "deal_id": self.deal_id,
            "partner_name": self.partner_name,
            "deal_type": self.deal_type,
            "amount": to_decimal_str(self.amount),
            "signed_on": self.signed_on,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CommercialDeal":
        return cls(
            deal_id=str(data["deal_id"]),
            partner_name=str(data["partner_name"]),
            deal_type=str(data["deal_type"]),
            amount=from_decimal_str(data["amount"]),
            signed_on=str(data.get("signed_on", today_iso())),
        )


@dataclass
class ProCareer:
    """Tracks the full professional career lifecycle and ``Decimal`` finances."""

    athlete_id: str
    active_contract: ClubContract | None = None
    past_contracts: list[ClubContract] = field(default_factory=list)
    commercial_deals: list[CommercialDeal] = field(default_factory=list)
    daily_schedule: dict[str, str] = field(
        default_factory=lambda: {
            "07:00": "Morning conditioning",
            "10:00": "Tactical & skill session",
            "14:00": "General rest & lunch",
            "17:00": "Match simulation / recovery walk",
        }
    )
    train_hours_per_day: float = 4.0
    rest_hours_per_day: float = 8.0
    competitions_log: list[dict[str, Any]] = field(default_factory=list)
    honors_awards: list[dict[str, str]] = field(default_factory=list)
    salary_earned: Decimal = field(default_factory=lambda: ZERO)
    bonuses_earned: Decimal = field(default_factory=lambda: ZERO)
    prizes_earned: Decimal = field(default_factory=lambda: ZERO)
    sponsorships_earned: Decimal = field(default_factory=lambda: ZERO)
    ads_earned: Decimal = field(default_factory=lambda: ZERO)
    retired: bool = False
    retirement_date: str | None = None
    transitioned_to_coach_id: str | None = None

    def __post_init__(self) -> None:
        self.salary_earned = D(self.salary_earned)
        self.bonuses_earned = D(self.bonuses_earned)
        self.prizes_earned = D(self.prizes_earned)
        self.sponsorships_earned = D(self.sponsorships_earned)
        self.ads_earned = D(self.ads_earned)

    def total_career_earnings(self) -> Decimal:
        return D(
            self.salary_earned
            + self.bonuses_earned
            + self.prizes_earned
            + self.sponsorships_earned
            + self.ads_earned
        )

    def sign_contract(
        self,
        athlete: AthleteProfile,
        club_name: str,
        monthly_base_salary: Decimal | str,
        performance_bonus: Decimal | str,
        duration_months: int = 24,
    ) -> ClubContract:
        if self.retired:
            raise ValueError("Cannot sign a playing contract after retirement.")
        if self.active_contract is not None:
            self.active_contract.active = False
            self.past_contracts.append(self.active_contract)
        contract = ClubContract(
            contract_id=new_id("pcontract"),
            club_name=club_name,
            monthly_base_salary=D(monthly_base_salary),
            performance_bonus=D(performance_bonus),
            duration_months=duration_months,
        )
        self.active_contract = contract
        athlete.join_club(club_name)
        athlete.update_reputation(4.0)
        return contract

    def transfer_club(
        self,
        athlete: AthleteProfile,
        new_club_name: str,
        monthly_base_salary: Decimal | str,
        performance_bonus: Decimal | str,
        duration_months: int = 24,
    ) -> ClubContract:
        if self.active_contract is None:
            raise ValueError("No active contract to transfer from.")
        old_club = self.active_contract.club_name
        contract = self.sign_contract(
            athlete=athlete,
            club_name=new_club_name,
            monthly_base_salary=monthly_base_salary,
            performance_bonus=performance_bonus,
            duration_months=duration_months,
        )
        athlete.add_career_event(
            category="transfer",
            description=f"Transferred from {old_club} to {new_club_name}",
            description_fa=f"انتقال از {old_club} به {new_club_name}",
        )
        return contract

    def pay_monthly_salary(self, athlete: AthleteProfile, months: int = 1, include_bonus: bool = False) -> Decimal:
        if self.active_contract is None or not self.active_contract.active:
            raise ValueError("No active contract for salary payout.")
        base = D(self.active_contract.monthly_base_salary * max(1, months))
        self.salary_earned = D(self.salary_earned + base)
        athlete.record_income(base, f"salary:{self.active_contract.club_name}")
        total = base
        if include_bonus:
            bonus = D(self.active_contract.performance_bonus)
            self.bonuses_earned = D(self.bonuses_earned + bonus)
            athlete.record_income(bonus, f"bonus:{self.active_contract.club_name}")
            total = D(total + bonus)
        return total

    def record_competition_result(
        self,
        athlete: AthleteProfile,
        competition_id: str,
        placement: int,
        prize_money: Decimal | str,
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        prize = D(prize_money)
        self.prizes_earned = D(self.prizes_earned + prize)
        athlete.competition_experience += 1
        if prize > ZERO:
            athlete.record_income(prize, f"prize:{competition_id}")
        if placement == 1:
            athlete.update_reputation(6.0)
            self.add_honor(f"Champion — {competition_id}")
        elif placement <= 3:
            athlete.update_reputation(3.0)
            self.add_honor(f"Podium #{placement} — {competition_id}")
        entry = {
            "date": today_iso(),
            "competition_id": competition_id,
            "placement": placement,
            "prize_money": to_decimal_str(prize),
        }
        self.competitions_log.append(entry)
        if adapters is not None and prize > ZERO:
            adapters.leagues_pro.record_tournament_payout(athlete.athlete_id, competition_id, prize)
        return entry

    def sign_sponsorship(self, athlete: AthleteProfile, partner_name: str, amount: Decimal | str) -> CommercialDeal:
        val = D(amount)
        deal = CommercialDeal(
            deal_id=new_id("spons"),
            partner_name=partner_name,
            deal_type="sponsorship",
            amount=val,
        )
        self.commercial_deals.append(deal)
        self.sponsorships_earned = D(self.sponsorships_earned + val)
        athlete.record_income(val, f"sponsorship:{partner_name}")
        athlete.update_reputation(2.0)
        return deal

    def sign_ad_endorsement(self, athlete: AthleteProfile, partner_name: str, amount: Decimal | str) -> CommercialDeal:
        val = D(amount)
        deal = CommercialDeal(
            deal_id=new_id("ad"),
            partner_name=partner_name,
            deal_type="ad_endorsement",
            amount=val,
        )
        self.commercial_deals.append(deal)
        self.ads_earned = D(self.ads_earned + val)
        athlete.record_income(val, f"ad:{partner_name}")
        athlete.update_reputation(1.5)
        return deal

    def train_rest_ratio(self) -> float:
        if self.rest_hours_per_day <= 0:
            return float(self.train_hours_per_day)
        return round(self.train_hours_per_day / self.rest_hours_per_day, 2)

    def add_honor(self, title: str, date_str: str | None = None) -> None:
        self.honors_awards.append({"date": date_str or today_iso(), "title": title})

    def retire(self, athlete: AthleteProfile) -> None:
        if self.active_contract is not None:
            self.active_contract.active = False
            self.past_contracts.append(self.active_contract)
            self.active_contract = None
        self.retired = True
        self.retirement_date = today_iso()
        athlete.add_career_event(
            category="retirement",
            description="Retired from professional playing career",
            description_fa="بازنشستگی از دوران بازیگری حرفه‌ای",
        )

    def transition_to_coaching(
        self,
        athlete: AthleteProfile,
        license_tier: LicenseTier = LicenseTier.LEVEL_A,
        monthly_salary: Decimal | str = "5200.00",
    ) -> Coach:
        if not self.retired:
            self.retire(athlete)
        coach = Coach(
            name=athlete.name,
            specialty=athlete.discipline,
            experience_years=max(3, athlete.competition_experience),
            license_tier=license_tier,
            monthly_salary=D(monthly_salary),
            is_blind=athlete.is_blind,
        )
        self.transitioned_to_coach_id = coach.coach_id
        athlete.add_career_event(
            category="coaching_transition",
            description=f"Transitioned to coaching role ({coach.coach_id})",
            description_fa=f"انتقال به نقش مربیگری ({coach.coach_id})",
        )
        return coach

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "athlete_id": self.athlete_id,
                "active_contract": self.active_contract.to_dict() if self.active_contract else None,
                "past_contracts": [c.to_dict() for c in self.past_contracts],
                "commercial_deals": [d.to_dict() for d in self.commercial_deals],
                "daily_schedule": dict(self.daily_schedule),
                "train_hours_per_day": self.train_hours_per_day,
                "rest_hours_per_day": self.rest_hours_per_day,
                "competitions_log": list(self.competitions_log),
                "honors_awards": list(self.honors_awards),
                "salary_earned": to_decimal_str(self.salary_earned),
                "bonuses_earned": to_decimal_str(self.bonuses_earned),
                "prizes_earned": to_decimal_str(self.prizes_earned),
                "sponsorships_earned": to_decimal_str(self.sponsorships_earned),
                "ads_earned": to_decimal_str(self.ads_earned),
                "retired": self.retired,
                "retirement_date": self.retirement_date,
                "transitioned_to_coach_id": self.transitioned_to_coach_id,
            },
            entity_type="pro_career",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "ProCareer":
        data = unwrap_envelope(envelope, expected_type="pro_career")
        active = data.get("active_contract")
        return cls(
            athlete_id=str(data["athlete_id"]),
            active_contract=ClubContract.from_dict(active) if active else None,
            past_contracts=[ClubContract.from_dict(c) for c in data.get("past_contracts", [])],
            commercial_deals=[CommercialDeal.from_dict(d) for d in data.get("commercial_deals", [])],
            daily_schedule=dict(data.get("daily_schedule", {})),
            train_hours_per_day=float(data.get("train_hours_per_day", 4.0)),
            rest_hours_per_day=float(data.get("rest_hours_per_day", 8.0)),
            competitions_log=list(data.get("competitions_log", [])),
            honors_awards=list(data.get("honors_awards", [])),
            salary_earned=from_decimal_str(data.get("salary_earned", "0.00")),
            bonuses_earned=from_decimal_str(data.get("bonuses_earned", "0.00")),
            prizes_earned=from_decimal_str(data.get("prizes_earned", "0.00")),
            sponsorships_earned=from_decimal_str(data.get("sponsorships_earned", "0.00")),
            ads_earned=from_decimal_str(data.get("ads_earned", "0.00")),
            retired=bool(data.get("retired", False)),
            retirement_date=data.get("retirement_date"),
            transitioned_to_coach_id=data.get("transitioned_to_coach_id"),
        )

    def diff_from(self, previous: "ProCareer") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(cls, base: "ProCareer", delta: Mapping[str, Any]) -> "ProCareer":
        return cls.from_dict(apply_delta(base.to_dict(), delta))
