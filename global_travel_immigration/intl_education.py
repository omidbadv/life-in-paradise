"""Section F: International Education System (strictly fictional in-world)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal


@dataclass
class ScholarshipOffer:
    scholarship_id: str
    title: str
    amount: Decimal
    currency: str
    coverage_type: str  # "merit", "exchange", "need_in_game"

    def __post_init__(self) -> None:
        self.amount = to_decimal(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scholarship_id": self.scholarship_id,
            "title": self.title,
            "amount": dec_str(self.amount),
            "currency": self.currency,
            "coverage_type": self.coverage_type,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ScholarshipOffer":
        return cls(
            scholarship_id=str(data["scholarship_id"]),
            title=str(data["title"]),
            amount=to_decimal(data["amount"]),
            currency=str(data["currency"]),
            coverage_type=str(data["coverage_type"]),
        )


@dataclass
class AcademicEnrollment:
    enrollment_id: str
    citizen_id: str
    university_name: str
    city_id: str
    country_id: str
    degree_program: str
    tuition_fee: Decimal
    scholarship_amount: Decimal = field(default_factory=lambda: Decimal("0.00"))
    dormitory_assigned: Optional[str] = None
    dormitory_monthly_cost: Decimal = field(default_factory=lambda: Decimal("0.00"))
    language_prep_completed: bool = False
    exchange_agreement_used: bool = False
    credits_earned: int = 0
    credits_transferred: int = 0
    status: str = "admitted"  # admitted, onboarded, graduated, post_study_job, returned_home, academic_migration

    def __post_init__(self) -> None:
        self.tuition_fee = to_decimal(self.tuition_fee)
        self.scholarship_amount = to_decimal(self.scholarship_amount)
        self.dormitory_monthly_cost = to_decimal(self.dormitory_monthly_cost)

    def net_tuition(self) -> Decimal:
        return to_decimal(max(Decimal("0.00"), self.tuition_fee - self.scholarship_amount))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enrollment_id": self.enrollment_id,
            "citizen_id": self.citizen_id,
            "university_name": self.university_name,
            "city_id": self.city_id,
            "country_id": self.country_id,
            "degree_program": self.degree_program,
            "tuition_fee": dec_str(self.tuition_fee),
            "scholarship_amount": dec_str(self.scholarship_amount),
            "dormitory_assigned": self.dormitory_assigned,
            "dormitory_monthly_cost": dec_str(self.dormitory_monthly_cost),
            "language_prep_completed": self.language_prep_completed,
            "exchange_agreement_used": self.exchange_agreement_used,
            "credits_earned": self.credits_earned,
            "credits_transferred": self.credits_transferred,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AcademicEnrollment":
        return cls(
            enrollment_id=str(data["enrollment_id"]),
            citizen_id=str(data["citizen_id"]),
            university_name=str(data["university_name"]),
            city_id=str(data["city_id"]),
            country_id=str(data["country_id"]),
            degree_program=str(data["degree_program"]),
            tuition_fee=to_decimal(data["tuition_fee"]),
            scholarship_amount=to_decimal(data.get("scholarship_amount", "0.00")),
            dormitory_assigned=data.get("dormitory_assigned"),
            dormitory_monthly_cost=to_decimal(data.get("dormitory_monthly_cost", "0.00")),
            language_prep_completed=bool(data.get("language_prep_completed", False)),
            exchange_agreement_used=bool(data.get("exchange_agreement_used", False)),
            credits_earned=int(data.get("credits_earned", 0)),
            credits_transferred=int(data.get("credits_transferred", 0)),
            status=str(data.get("status", "admitted")),
        )


class IntlEducationSystem:
    """International university admission, scholarships, dorms, credits, and post-study paths."""

    def __init__(
        self,
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> None:
        self.world = world
        self.diplomacy = diplomacy
        self.enrollments: Dict[str, AcademicEnrollment] = {}
        self.scholarships: List[ScholarshipOffer] = []
        self._seq = 1

    def _next_id(self, prefix: str) -> str:
        val = f"{prefix}-{self._seq:04d}"
        self._seq += 1
        return val

    def admit_student(
        self,
        citizen: CitizenProfile,
        city_id: str,
        university_name: str,
        degree_program: str,
        tuition_fee: Decimal = Decimal("4000.00"),
    ) -> AcademicEnrollment:
        city = self.world.get_city(city_id)
        exchange_ok = self.diplomacy.has_student_exchange(citizen.origin_country_id, city.country_id)
        enrollment = AcademicEnrollment(
            enrollment_id=self._next_id("EDU"),
            citizen_id=citizen.citizen_id,
            university_name=university_name,
            city_id=city_id,
            country_id=city.country_id,
            degree_program=degree_program,
            tuition_fee=to_decimal(tuition_fee),
            exchange_agreement_used=exchange_ok,
        )
        self.enrollments[enrollment.enrollment_id] = enrollment
        return enrollment

    def award_scholarship(
        self,
        enrollment_id: str,
        title: str,
        amount: Decimal,
        coverage_type: str = "merit",
    ) -> ScholarshipOffer:
        enr = self.enrollments[enrollment_id]
        city = self.world.get_city(enr.city_id)
        amt = to_decimal(amount)
        offer = ScholarshipOffer(
            scholarship_id=self._next_id("SCH"),
            title=title,
            amount=amt,
            currency=city.currency,
            coverage_type=coverage_type,
        )
        self.scholarships.append(offer)
        enr.scholarship_amount = to_decimal(enr.scholarship_amount + amt)
        return offer

    def onboard_and_assign_dorm(
        self,
        enrollment_id: str,
        dorm_name: str = "International Scholars Hall",
        monthly_cost: Decimal = Decimal("350.00"),
    ) -> AcademicEnrollment:
        enr = self.enrollments[enrollment_id]
        enr.dormitory_assigned = dorm_name
        enr.dormitory_monthly_cost = to_decimal(monthly_cost)
        enr.status = "onboarded"
        return enr

    def complete_language_prep(self, enrollment_id: str) -> AcademicEnrollment:
        enr = self.enrollments[enrollment_id]
        enr.language_prep_completed = True
        enr.credits_earned += 6
        return enr

    def transfer_credits(self, enrollment_id: str, external_credits: int) -> AcademicEnrollment:
        enr = self.enrollments[enrollment_id]
        ratio = 0.9 if enr.exchange_agreement_used else 0.65
        recognized = int(round(max(0, external_credits) * ratio))
        enr.credits_transferred += recognized
        enr.credits_earned += recognized
        return enr

    def graduate(self, enrollment_id: str, citizen: CitizenProfile, total_credits: int = 120) -> AcademicEnrollment:
        enr = self.enrollments[enrollment_id]
        enr.credits_earned = max(enr.credits_earned, total_credits)
        enr.status = "graduated"
        citizen.education_level = "master" if "master" in enr.degree_program.lower() else "graduate"
        return enr

    def choose_post_study_pathway(self, enrollment_id: str, pathway: str) -> AcademicEnrollment:
        allowed = ("post_study_job", "returned_home", "academic_migration")
        if pathway not in allowed:
            raise ValueError(f"Unsupported post-study pathway: {pathway}")
        enr = self.enrollments[enrollment_id]
        if enr.status != "graduated":
            raise ValueError("Student must graduate before choosing a post-study pathway.")
        enr.status = pathway
        return enr

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "enrollments": {k: v.to_dict() for k, v in self.enrollments.items()},
            "scholarships": [s.to_dict() for s in self.scholarships],
        }

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> "IntlEducationSystem":
        sys = cls(world, diplomacy)
        sys._seq = int(data.get("seq", 1))
        sys.enrollments = {k: AcademicEnrollment.from_dict(v) for k, v in data.get("enrollments", {}).items()}
        sys.scholarships = [ScholarshipOffer.from_dict(s) for s in data.get("scholarships", [])]
        return sys
