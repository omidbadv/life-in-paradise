"""Section C: Sports Academies — 13 Academy Types (``academies.py``).

Covers all 13 requested academy types with ``Decimal`` tuition/revenue tracking
and clean adapter compatibility with ``sports_infrastructure/``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from .models import (
    BilingualLabel,
    D,
    Language,
    ZERO,
    apply_delta,
    compute_delta,
    from_decimal_str,
    new_id,
    to_decimal_str,
    unwrap_envelope,
    wrap_envelope,
)


class AcademyType(str, Enum):
    FOOTBALL = "football"
    BASKETBALL = "basketball"
    VOLLEYBALL = "volleyball"
    SWIMMING = "swimming"
    TENNIS = "tennis"
    MARTIAL_ARTS = "martial_arts"
    ATHLETICS = "athletics"
    GYMNASTICS = "gymnastics"
    EQUESTRIAN = "equestrian"
    WATER_SPORTS = "water_sports"
    TALENT_SCOUTING_CENTER = "talent_scouting_center"
    YOUTH_SPORTS_SCHOOL = "youth_sports_school"
    PROFESSIONAL_ACADEMY = "professional_academy"


@dataclass
class SportsAcademy:
    """Represents a sports training academy or scouting center."""

    academy_id: str
    academy_type: AcademyType
    name_en: str
    name_fa: str
    monthly_tuition: Decimal
    max_capacity: int
    focus_skills: list[str]
    min_age: int = 8
    max_age: int = 45
    enrolled_athlete_ids: list[str] = field(default_factory=list)
    total_revenue: Decimal = field(default_factory=lambda: ZERO)
    founder_athlete_id: str | None = None
    facility_id: str = ""

    def __post_init__(self) -> None:
        self.monthly_tuition = D(self.monthly_tuition)
        self.total_revenue = D(self.total_revenue)
        if not self.facility_id:
            self.facility_id = f"fac_{self.academy_type.value}"

    def label(self, lang: str | Language = Language.EN) -> str:
        return BilingualLabel(self.name_en, self.name_fa).get(lang)

    def has_seat(self) -> bool:
        return len(self.enrolled_athlete_ids) < self.max_capacity

    def enroll_athlete(self, athlete_id: str, age: int, months_prepaid: int = 1) -> Decimal:
        if age < self.min_age or age > self.max_age:
            raise ValueError(
                f"Age {age} is outside academy range [{self.min_age}, {self.max_age}]."
            )
        if athlete_id in self.enrolled_athlete_ids:
            return ZERO
        if not self.has_seat():
            raise ValueError(f"Academy {self.academy_id} is at full capacity ({self.max_capacity}).")
        fee = D(self.monthly_tuition * max(1, months_prepaid))
        self.enrolled_athlete_ids.append(athlete_id)
        self.total_revenue = D(self.total_revenue + fee)
        return fee

    def collect_tuition(self, athlete_id: str, months: int = 1) -> Decimal:
        if athlete_id not in self.enrolled_athlete_ids:
            raise ValueError(f"Athlete {athlete_id} is not enrolled in {self.academy_id}.")
        fee = D(self.monthly_tuition * max(1, months))
        self.total_revenue = D(self.total_revenue + fee)
        return fee

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "academy_id": self.academy_id,
                "academy_type": self.academy_type.value,
                "name_en": self.name_en,
                "name_fa": self.name_fa,
                "monthly_tuition": to_decimal_str(self.monthly_tuition),
                "max_capacity": self.max_capacity,
                "focus_skills": list(self.focus_skills),
                "min_age": self.min_age,
                "max_age": self.max_age,
                "enrolled_athlete_ids": list(self.enrolled_athlete_ids),
                "total_revenue": to_decimal_str(self.total_revenue),
                "founder_athlete_id": self.founder_athlete_id,
                "facility_id": self.facility_id,
            },
            entity_type="sports_academy",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "SportsAcademy":
        data = unwrap_envelope(envelope, expected_type="sports_academy")
        return cls(
            academy_id=str(data["academy_id"]),
            academy_type=AcademyType(data["academy_type"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            monthly_tuition=from_decimal_str(data["monthly_tuition"]),
            max_capacity=int(data["max_capacity"]),
            focus_skills=list(data.get("focus_skills", [])),
            min_age=int(data.get("min_age", 8)),
            max_age=int(data.get("max_age", 45)),
            enrolled_athlete_ids=list(data.get("enrolled_athlete_ids", [])),
            total_revenue=from_decimal_str(data.get("total_revenue", "0.00")),
            founder_athlete_id=data.get("founder_athlete_id"),
            facility_id=str(data.get("facility_id", "")),
        )

    def diff_from(self, previous: "SportsAcademy") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(cls, base: "SportsAcademy", delta: Mapping[str, Any]) -> "SportsAcademy":
        return cls.from_dict(apply_delta(base.to_dict(), delta))


def build_default_academies() -> dict[AcademyType, SportsAcademy]:
    """Return a catalog containing all 13 required sports academy types."""
    specs: list[tuple[AcademyType, str, str, str, int, list[str], int, int]] = [
        (
            AcademyType.FOOTBALL,
            "Paradise Football Academy",
            "آکادمی فوتبال بهشت",
            "350.00",
            40,
            ["endurance", "speed", "motor_coordination", "discipline_specific"],
            8,
            35,
        ),
        (
            AcademyType.BASKETBALL,
            "Horizon Basketball Academy",
            "آکادمی بسکتبال افق",
            "340.00",
            30,
            ["speed", "motor_coordination", "balance", "discipline_specific"],
            9,
            35,
        ),
        (
            AcademyType.VOLLEYBALL,
            "Skyline Volleyball Academy",
            "آکادمی والیبال آسمان‌خط",
            "300.00",
            30,
            ["balance", "flexibility", "motor_coordination", "discipline_specific"],
            9,
            36,
        ),
        (
            AcademyType.SWIMMING,
            "Azure Swimming Academy",
            "آکادمی شنای لاجوردی",
            "320.00",
            28,
            ["endurance", "strength", "flexibility", "discipline_specific"],
            6,
            45,
        ),
        (
            AcademyType.TENNIS,
            "Crown Tennis Academy",
            "آکادمی تنیس تاج",
            "480.00",
            20,
            ["speed", "focus", "motor_coordination", "discipline_specific"],
            7,
            40,
        ),
        (
            AcademyType.MARTIAL_ARTS,
            "Iron Spirit Martial Arts Academy",
            "آکادمی هنرهای رزمی روح آهنین",
            "290.00",
            32,
            ["strength", "balance", "focus", "flexibility"],
            7,
            50,
        ),
        (
            AcademyType.ATHLETICS,
            "Track & Field Athletics Academy",
            "آکادمی دوومیدانی",
            "260.00",
            45,
            ["speed", "endurance", "strength", "match_readiness"],
            8,
            40,
        ),
        (
            AcademyType.GYMNASTICS,
            "Grace Gymnastics Academy",
            "آکادمی ژیمناستیک ظرافت",
            "390.00",
            22,
            ["flexibility", "balance", "motor_coordination", "strength"],
            5,
            28,
        ),
        (
            AcademyType.EQUESTRIAN,
            "Royal Equestrian Academy",
            "آکادمی سوارکاری سلطنتی",
            "650.00",
            16,
            ["balance", "focus", "discipline_specific", "match_readiness"],
            9,
            55,
        ),
        (
            AcademyType.WATER_SPORTS,
            "Wavecrest Water Sports Academy",
            "آکادمی ورزش‌های آبی موج‌خیز",
            "420.00",
            24,
            ["endurance", "balance", "strength", "discipline_specific"],
            10,
            48,
        ),
        (
            AcademyType.TALENT_SCOUTING_CENTER,
            "National Talent Scouting Center",
            "مرکز استعدادیابی ورزشی",
            "180.00",
            60,
            ["focus", "competitive_experience", "match_readiness", "discipline_specific"],
            8,
            24,
        ),
        (
            AcademyType.YOUTH_SPORTS_SCHOOL,
            "Paradise Youth Sports School",
            "مدرسه ورزش کودکان و نوجوانان بهشت",
            "200.00",
            80,
            ["motor_coordination", "balance", "flexibility", "endurance"],
            5,
            17,
        ),
        (
            AcademyType.PROFESSIONAL_ACADEMY,
            "Elite Professional Sports Academy",
            "آکادمی حرفه‌ای ورزشکاران نخبه",
            "750.00",
            25,
            ["discipline_specific", "competitive_experience", "match_readiness", "focus"],
            16,
            40,
        ),
    ]
    catalog: dict[AcademyType, SportsAcademy] = {}
    for idx, (atype, en, fa, tuition, cap, skills, min_a, max_a) in enumerate(specs, start=1):
        catalog[atype] = SportsAcademy(
            academy_id=f"acad_{idx:02d}_{atype.value}",
            academy_type=atype,
            name_en=en,
            name_fa=fa,
            monthly_tuition=D(tuition),
            max_capacity=cap,
            focus_skills=skills,
            min_age=min_a,
            max_age=max_a,
        )
    return catalog


def found_personal_academy(
    founder_athlete_id: str,
    name_en: str,
    name_fa: str,
    academy_type: AcademyType = AcademyType.PROFESSIONAL_ACADEMY,
    monthly_tuition: Decimal | str = "500.00",
    max_capacity: int = 30,
) -> SportsAcademy:
    """Create a personal academy founded by a retiring/senior athlete."""
    return SportsAcademy(
        academy_id=new_id("acad_personal"),
        academy_type=academy_type,
        name_en=name_en,
        name_fa=name_fa,
        monthly_tuition=D(monthly_tuition),
        max_capacity=max_capacity,
        focus_skills=["discipline_specific", "competitive_experience", "match_readiness", "focus"],
        min_age=8,
        max_age=45,
        founder_athlete_id=founder_athlete_id,
    )
