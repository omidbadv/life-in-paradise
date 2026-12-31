"""Section E: Coaches & Staff (``coaches.py``).

Covers NPC coaches, specialty, experience, coaching license tier, ``Decimal`` salary,
hiring, contracts, training sessions, performance evaluation, work schedule,
career promotion, and multi-coach collaboration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from .models import (
    D,
    apply_delta,
    compute_delta,
    from_decimal_str,
    new_id,
    to_decimal_str,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)


class LicenseTier(str, Enum):
    LEVEL_C = "level_c"
    LEVEL_B = "level_b"
    LEVEL_A = "level_a"
    PRO_LICENSE = "pro_license"
    MASTER = "master"


_TIER_ORDER = [
    LicenseTier.LEVEL_C,
    LicenseTier.LEVEL_B,
    LicenseTier.LEVEL_A,
    LicenseTier.PRO_LICENSE,
    LicenseTier.MASTER,
]

_TIER_MULTIPLIER = {
    LicenseTier.LEVEL_C: 1.05,
    LicenseTier.LEVEL_B: 1.15,
    LicenseTier.LEVEL_A: 1.25,
    LicenseTier.PRO_LICENSE: 1.40,
    LicenseTier.MASTER: 1.55,
}


@dataclass
class CoachContract:
    contract_id: str
    employer_name: str
    monthly_salary: Decimal
    start_date: str
    months_duration: int
    active: bool = True

    def __post_init__(self) -> None:
        self.monthly_salary = D(self.monthly_salary)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "employer_name": self.employer_name,
            "monthly_salary": to_decimal_str(self.monthly_salary),
            "start_date": self.start_date,
            "months_duration": self.months_duration,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CoachContract":
        return cls(
            contract_id=str(data["contract_id"]),
            employer_name=str(data["employer_name"]),
            monthly_salary=from_decimal_str(data["monthly_salary"]),
            start_date=str(data["start_date"]),
            months_duration=int(data["months_duration"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class CoachEvaluation:
    date: str
    rating: float
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return {"date": self.date, "rating": round(self.rating, 2), "notes": self.notes}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CoachEvaluation":
        return cls(
            date=str(data["date"]),
            rating=float(data["rating"]),
            notes=str(data.get("notes", "")),
        )


@dataclass
class Coach:
    """NPC or former-athlete coach profile with contracts and evaluations."""

    name: str
    specialty: str
    experience_years: int
    license_tier: LicenseTier
    monthly_salary: Decimal
    coach_id: str = field(default_factory=lambda: new_id("coach"))
    is_blind: bool = False  # Sighted by default
    work_schedule: list[str] = field(
        default_factory=lambda: ["Mon 09:00-17:00", "Wed 09:00-17:00", "Fri 09:00-17:00"]
    )
    contract: CoachContract | None = None
    sessions_conducted: list[dict[str, str]] = field(default_factory=list)
    evaluations: list[CoachEvaluation] = field(default_factory=list)
    collaborator_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.monthly_salary = D(self.monthly_salary)

    def hire(self, employer_name: str, months_duration: int = 12, salary: Decimal | str | None = None) -> CoachContract:
        pay = D(salary) if salary is not None else self.monthly_salary
        self.monthly_salary = pay
        self.contract = CoachContract(
            contract_id=new_id("ccontract"),
            employer_name=employer_name,
            monthly_salary=pay,
            start_date=today_iso(),
            months_duration=months_duration,
            active=True,
        )
        return self.contract

    def log_session(self, athlete_id: str, topic: str, date_str: str | None = None) -> None:
        self.sessions_conducted.append(
            {"date": date_str or today_iso(), "athlete_id": athlete_id, "topic": topic}
        )

    def evaluate(self, rating: float, notes: str = "") -> CoachEvaluation:
        clamped = max(1.0, min(5.0, float(rating)))
        ev = CoachEvaluation(date=today_iso(), rating=clamped, notes=notes)
        self.evaluations.append(ev)
        return ev

    def average_rating(self) -> float:
        if not self.evaluations:
            return 0.0
        return round(sum(e.rating for e in self.evaluations) / len(self.evaluations), 2)

    def training_effectiveness_multiplier(self) -> float:
        base = _TIER_MULTIPLIER[self.license_tier]
        exp_bonus = min(0.25, self.experience_years * 0.01)
        collab_bonus = min(0.15, len(self.collaborator_ids) * 0.05)
        return round(base + exp_bonus + collab_bonus, 2)

    def promote(self, salary_bump_percent: Decimal | str = "15.00") -> dict[str, Any]:
        idx = _TIER_ORDER.index(self.license_tier)
        if idx < len(_TIER_ORDER) - 1:
            self.license_tier = _TIER_ORDER[idx + 1]
        factor = Decimal("1.00") + (D(salary_bump_percent) / Decimal("100.00"))
        self.monthly_salary = D(self.monthly_salary * factor)
        if self.contract:
            self.contract.monthly_salary = self.monthly_salary
        return {
            "coach_id": self.coach_id,
            "new_tier": self.license_tier.value,
            "new_salary": self.monthly_salary,
        }

    def collaborate_with(self, other_coach: "Coach") -> None:
        if other_coach.coach_id != self.coach_id:
            if other_coach.coach_id not in self.collaborator_ids:
                self.collaborator_ids.append(other_coach.coach_id)
            if self.coach_id not in other_coach.collaborator_ids:
                other_coach.collaborator_ids.append(self.coach_id)

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "coach_id": self.coach_id,
                "name": self.name,
                "specialty": self.specialty,
                "experience_years": self.experience_years,
                "license_tier": self.license_tier.value,
                "monthly_salary": to_decimal_str(self.monthly_salary),
                "is_blind": self.is_blind,
                "work_schedule": list(self.work_schedule),
                "contract": self.contract.to_dict() if self.contract else None,
                "sessions_conducted": list(self.sessions_conducted),
                "evaluations": [e.to_dict() for e in self.evaluations],
                "collaborator_ids": list(self.collaborator_ids),
            },
            entity_type="coach",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "Coach":
        data = unwrap_envelope(envelope, expected_type="coach")
        c_data = data.get("contract")
        return cls(
            coach_id=str(data["coach_id"]),
            name=str(data["name"]),
            specialty=str(data["specialty"]),
            experience_years=int(data["experience_years"]),
            license_tier=LicenseTier(data["license_tier"]),
            monthly_salary=from_decimal_str(data["monthly_salary"]),
            is_blind=bool(data.get("is_blind", False)),
            work_schedule=list(data.get("work_schedule", [])),
            contract=CoachContract.from_dict(c_data) if c_data else None,
            sessions_conducted=list(data.get("sessions_conducted", [])),
            evaluations=[CoachEvaluation.from_dict(e) for e in data.get("evaluations", [])],
            collaborator_ids=list(data.get("collaborator_ids", [])),
        )

    def diff_from(self, previous: "Coach") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(cls, base: "Coach", delta: Mapping[str, Any]) -> "Coach":
        return cls.from_dict(apply_delta(base.to_dict(), delta))


def build_default_staff() -> list[Coach]:
    """Return a starter roster of licensed NPC coaches."""
    return [
        Coach(
            coach_id="coach_01",
            name="Coach Reza Moradi",
            specialty="football",
            experience_years=10,
            license_tier=LicenseTier.LEVEL_A,
            monthly_salary=D("4500.00"),
        ),
        Coach(
            coach_id="coach_02",
            name="Coach Sara Kamali",
            specialty="athletics",
            experience_years=8,
            license_tier=LicenseTier.LEVEL_B,
            monthly_salary=D("3600.00"),
        ),
        Coach(
            coach_id="coach_03",
            name="Coach Daniel Brooks",
            specialty="strength_and_conditioning",
            experience_years=14,
            license_tier=LicenseTier.PRO_LICENSE,
            monthly_salary=D("5800.00"),
        ),
    ]
