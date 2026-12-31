"""Section G: Diplomatic Careers — 12 roles, hiring, training, language checks, Decimal salary, postings, shifts, and promotion ladder."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .common import DiplomaticCharacter, LocalizedText, SCHEMA_VERSION, decimal_to_str, to_decimal, utc_now_iso


@dataclass(frozen=True)
class CareerRoleDefinition:
    """Immutable specification of one of the 12 diplomatic career roles."""

    role_id: str
    title: LocalizedText
    grade: int  # 1..5
    base_monthly_salary: Decimal
    language_requirements: dict[str, int]
    training_modules: tuple[str, ...]
    default_shift: str
    next_role_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "role_id": self.role_id,
            "title": self.title.to_dict(),
            "grade": self.grade,
            "base_monthly_salary": decimal_to_str(self.base_monthly_salary),
            "language_requirements": dict(sorted(self.language_requirements.items())),
            "training_modules": list(self.training_modules),
            "default_shift": self.default_shift,
            "next_role_id": self.next_role_id,
        }


CAREER_ROLES: dict[str, CareerRoleDefinition] = {
    "mfa_clerk": CareerRoleDefinition(
        role_id="mfa_clerk",
        title=LocalizedText(en="MFA Clerk", fa="کارمند وزارت امور خارجه"),
        grade=1,
        base_monthly_salary=Decimal("3200.00"),
        language_requirements={"en": 2},
        training_modules=("diplomatic_correspondence", "records_management"),
        default_shift="08:00-16:00",
        next_role_id="foreign_relations_specialist",
    ),
    "foreign_relations_specialist": CareerRoleDefinition(
        role_id="foreign_relations_specialist",
        title=LocalizedText(en="Foreign Relations Specialist", fa="کارشناس روابط خارجی"),
        grade=2,
        base_monthly_salary=Decimal("4600.00"),
        language_requirements={"en": 3, "fa": 2},
        training_modules=("bilateral_analysis", "protocol_basics"),
        default_shift="08:30-16:30",
        next_role_id="diplomat",
    ),
    "diplomat": CareerRoleDefinition(
        role_id="diplomat",
        title=LocalizedText(en="Diplomat", fa="دیپلمات"),
        grade=3,
        base_monthly_salary=Decimal("6800.00"),
        language_requirements={"en": 4, "fa": 3},
        training_modules=("negotiation_tactics", "international_law", "crisis_briefing"),
        default_shift="09:00-17:30",
        next_role_id="ambassador",
    ),
    "ambassador": CareerRoleDefinition(
        role_id="ambassador",
        title=LocalizedText(en="Ambassador", fa="سفیر"),
        grade=5,
        base_monthly_salary=Decimal("12500.00"),
        language_requirements={"en": 5, "fa": 4},
        training_modules=("head_of_mission_command", "strategic_treaty_negotiation"),
        default_shift="flexible_executive",
        next_role_id=None,
    ),
    "economic_attache": CareerRoleDefinition(
        role_id="economic_attache",
        title=LocalizedText(en="Economic Attaché", fa="وابسته اقتصادی"),
        grade=3,
        base_monthly_salary=Decimal("7400.00"),
        language_requirements={"en": 4},
        training_modules=("trade_policy", "tariff_modeling"),
        default_shift="09:00-17:00",
        next_role_id="ambassador",
    ),
    "cultural_attache": CareerRoleDefinition(
        role_id="cultural_attache",
        title=LocalizedText(en="Cultural Attaché", fa="وابسته فرهنگی"),
        grade=3,
        base_monthly_salary=Decimal("6100.00"),
        language_requirements={"en": 3, "fa": 3},
        training_modules=("cultural_diplomacy", "public_exchanges"),
        default_shift="09:30-17:30",
        next_role_id="international_office_manager",
    ),
    "consulate_director": CareerRoleDefinition(
        role_id="consulate_director",
        title=LocalizedText(en="Consulate Director", fa="مدیر کنسولگری"),
        grade=4,
        base_monthly_salary=Decimal("8900.00"),
        language_requirements={"en": 4, "fa": 3},
        training_modules=("consular_law", "citizen_protection"),
        default_shift="08:30-16:30",
        next_role_id="ambassador",
    ),
    "international_org_specialist": CareerRoleDefinition(
        role_id="international_org_specialist",
        title=LocalizedText(en="International Organization Specialist", fa="کارشناس سازمان‌های بین‌المللی"),
        grade=3,
        base_monthly_salary=Decimal("6700.00"),
        language_requirements={"en": 4},
        training_modules=("multilateral_governance", "budget_oversight"),
        default_shift="09:00-17:00",
        next_role_id="international_office_manager",
    ),
    "official_translator": CareerRoleDefinition(
        role_id="official_translator",
        title=LocalizedText(en="Official Translator", fa="مترجم رسمی"),
        grade=2,
        base_monthly_salary=Decimal("5200.00"),
        language_requirements={"en": 5, "fa": 5},
        training_modules=("simultaneous_interpretation", "treaty_terminology"),
        default_shift="08:30-16:30",
        next_role_id="protocol_officer",
    ),
    "protocol_officer": CareerRoleDefinition(
        role_id="protocol_officer",
        title=LocalizedText(en="Protocol Officer", fa="مسئول تشریفات"),
        grade=3,
        base_monthly_salary=Decimal("5800.00"),
        language_requirements={"en": 4, "fa": 3},
        training_modules=("state_ceremony", "summit_logistics"),
        default_shift="08:00-17:00",
        next_role_id="international_office_manager",
    ),
    "international_office_manager": CareerRoleDefinition(
        role_id="international_office_manager",
        title=LocalizedText(en="International Office Manager", fa="مدیر دفتر امور بین‌الملل"),
        grade=4,
        base_monthly_salary=Decimal("9400.00"),
        language_requirements={"en": 4, "fa": 3},
        training_modules=("office_leadership", "cross_border_operations"),
        default_shift="08:30-17:00",
        next_role_id="ambassador",
    ),
    "scientific_cooperation_specialist": CareerRoleDefinition(
        role_id="scientific_cooperation_specialist",
        title=LocalizedText(en="Scientific Cooperation Specialist", fa="کارشناس همکاری‌های علمی"),
        grade=3,
        base_monthly_salary=Decimal("6900.00"),
        language_requirements={"en": 4},
        training_modules=("research_agreements", "academic_mobility"),
        default_shift="09:00-17:00",
        next_role_id="international_office_manager",
    ),
}

assert len(CAREER_ROLES) == 12


@dataclass
class CareerRecord:
    """Active diplomatic career record for a character or player."""

    character_id: str
    role_id: str
    posting_location: LocalizedText
    shift: str
    monthly_salary: Decimal
    completed_training: list[str] = field(default_factory=list)
    completed_missions: list[str] = field(default_factory=list)
    commendations: int = 0
    history: list[dict[str, str]] = field(default_factory=list)
    hired_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if self.role_id not in CAREER_ROLES:
            raise ValueError(f"Unknown role_id: {self.role_id}")
        self.monthly_salary = to_decimal(self.monthly_salary)

    def complete_training(self, module_name: str) -> None:
        if module_name not in self.completed_training:
            self.completed_training.append(module_name)

    def log_mission_completion(self, mission_code: str, note: str, commendation: bool = True) -> None:
        if mission_code not in self.completed_missions:
            self.completed_missions.append(mission_code)
        if commendation:
            self.commendations += 1
        self.history.append({"event": "mission_completed", "detail": f"{mission_code}: {note}", "at": utc_now_iso()})

    def can_promote(self, character: DiplomaticCharacter) -> tuple[bool, str]:
        role = CAREER_ROLES[self.role_id]
        if role.next_role_id is None:
            return False, "Already at highest diplomatic rank."
        target = CAREER_ROLES[role.next_role_id]
        if not character.meets_language_requirements(target.language_requirements):
            return False, f"Missing language requirements for {target.role_id}."
        missing_training = [m for m in role.training_modules if m not in self.completed_training]
        if missing_training:
            return False, f"Missing training modules: {', '.join(missing_training)}"
        return True, target.role_id

    def promote(self, character: DiplomaticCharacter) -> CareerRoleDefinition:
        ok, info = self.can_promote(character)
        if not ok:
            raise ValueError(info)
        old_role = self.role_id
        target = CAREER_ROLES[info]
        self.role_id = target.role_id
        self.monthly_salary = target.base_monthly_salary
        self.shift = target.default_shift
        self.history.append(
            {
                "event": "promoted",
                "detail": f"{old_role} -> {target.role_id}",
                "at": utc_now_iso(),
            }
        )
        return target

    def to_dict(self) -> dict[str, Any]:
        return {
            "character_id": self.character_id,
            "role_id": self.role_id,
            "posting_location": self.posting_location.to_dict(),
            "shift": self.shift,
            "monthly_salary": decimal_to_str(self.monthly_salary),
            "completed_training": list(self.completed_training),
            "completed_missions": list(self.completed_missions),
            "commendations": int(self.commendations),
            "history": list(self.history),
            "hired_at": self.hired_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CareerRecord":
        return cls(
            character_id=str(data["character_id"]),
            role_id=str(data["role_id"]),
            posting_location=LocalizedText.from_dict(data["posting_location"]),
            shift=str(data["shift"]),
            monthly_salary=to_decimal(data["monthly_salary"]),
            completed_training=[str(x) for x in data.get("completed_training", [])],
            completed_missions=[str(x) for x in data.get("completed_missions", [])],
            commendations=int(data.get("commendations", 0)),
            history=[dict(h) for h in data.get("history", [])],
            hired_at=str(data.get("hired_at", utc_now_iso())),
        )


def hire_for_role(
    character: DiplomaticCharacter,
    role_id: str,
    posting_location: LocalizedText,
    shift_override: str | None = None,
) -> CareerRecord:
    """Hire a character into a diplomatic role after verifying language requirements."""
    if role_id not in CAREER_ROLES:
        raise ValueError(f"Unknown diplomatic role: {role_id}")
    spec = CAREER_ROLES[role_id]
    if not character.meets_language_requirements(spec.language_requirements):
        raise ValueError(
            f"Character {character.character_id} does not meet language requirements for {role_id}: "
            f"{spec.language_requirements}"
        )
    return CareerRecord(
        character_id=character.character_id,
        role_id=role_id,
        posting_location=posting_location,
        shift=shift_override or spec.default_shift,
        monthly_salary=spec.base_monthly_salary,
        history=[{"event": "hired", "detail": f"Hired as {role_id}", "at": utc_now_iso()}],
    )


class CareersRegistry:
    """Registry storing active diplomatic career records."""

    def __init__(self) -> None:
        self.records: dict[str, CareerRecord] = {}

    def register(self, record: CareerRecord) -> None:
        self.records[record.character_id] = record

    def get(self, character_id: str) -> CareerRecord:
        if character_id not in self.records:
            raise KeyError(f"No career record for character_id={character_id}")
        return self.records[character_id]

    def role_catalog(self) -> list[CareerRoleDefinition]:
        return list(CAREER_ROLES.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "roles_count": len(CAREER_ROLES),
            "records": {cid: r.to_dict() for cid, r in sorted(self.records.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CareersRegistry":
        reg = cls()
        for rdata in data.get("records", {}).values():
            reg.register(CareerRecord.from_dict(rdata))
        return reg
