"""Section C: Mental Health & Wellbeing (Neutral, Non-Stigmatizing, Opt-In, Confidential).

Strictly fictional in-game wellbeing mechanics; NO clinical diagnosis or stigmatizing labels.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .accessibility import ConfidentialityGuard
from .models import AccessContext, AntiStigmaError, LocalizedText, clamp_score


# Blocked stigmatizing terms that must never be attached to wellbeing scores or NPC profiles.
FORBIDDEN_STIGMA_TERMS: Sequence[str] = (
    "crazy",
    "broken",
    "defective",
    "weak-minded",
    "hopeless",
    "unstable",
    "damaged",
    "loser",
    "burden",
    "دیوانه",
    "معیوب",
    "بی‌ارزش",
    "شکست‌خورده",
    "سربار",
    "ضعیف‌نفس",
)


def validate_non_stigmatizing_text(text: str) -> str:
    """Validate that a wellbeing status label or dialogue is neutral and non-stigmatizing."""
    lowered = text.lower()
    for term in FORBIDDEN_STIGMA_TERMS:
        if term in lowered:
            raise AntiStigmaError(
                f"Stigmatizing label blocked by anti-stigmatization guard: '{term}'."
            )
    return text


def neutral_wellbeing_band(score: float) -> LocalizedText:
    """Map a numeric wellbeing index strictly to neutral, respectful phrasing."""
    s = clamp_score(score)
    if s >= 75.0:
        return LocalizedText(en="Steady & Supported", fa="پایدار و دارای پشتیبانی")
    if s >= 55.0:
        return LocalizedText(en="Balanced", fa="متعادل")
    if s >= 35.0:
        return LocalizedText(en="Would Benefit from Rest or Check-in", fa="نیازمند استراحت یا گفت‌وگوی حمایتی")
    return LocalizedText(en="Priority Support Recommended", fa="توصیه به بهره‌مندی از پشتیبانی اختیاری")


@dataclass
class CounselingCenter:
    """In-game voluntary counseling and community wellbeing center."""

    center_id: str
    district_id: str
    name: LocalizedText
    services: List[str] = field(default_factory=lambda: ["counseling_chat", "group_circle", "wellbeing_workshop"])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "district_id": self.district_id,
            "name": self.name.to_dict(),
            "services": list(self.services),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CounselingCenter":
        return cls(
            center_id=str(data["center_id"]),
            district_id=str(data["district_id"]),
            name=LocalizedText.from_dict(data["name"]),
            services=list(data.get("services", [])),
        )


@dataclass
class VoluntaryCounselingVisit:
    """Confidential, voluntary opt-in counseling or group activity record."""

    session_id: str
    character_id: str
    center_id: str
    service_type: str
    day: int
    opt_in_confirmed: bool
    dialogue_summary: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "character_id": self.character_id,
            "center_id": self.center_id,
            "service_type": self.service_type,
            "day": self.day,
            "opt_in_confirmed": self.opt_in_confirmed,
            "dialogue_summary": self.dialogue_summary.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "VoluntaryCounselingVisit":
        return cls(
            session_id=str(data["session_id"]),
            character_id=str(data["character_id"]),
            center_id=str(data["center_id"]),
            service_type=str(data["service_type"]),
            day=int(data["day"]),
            opt_in_confirmed=bool(data["opt_in_confirmed"]),
            dialogue_summary=LocalizedText.from_dict(data["dialogue_summary"]),
        )


@dataclass
class WellbeingProfile:
    """Section C mental health & wellbeing indicators for a character."""

    character_id: str
    life_satisfaction: float = 74.0
    in_game_stress: float = 28.0
    social_belonging: float = 70.0
    relationship_impact: float = 4.0
    loneliness_impact: float = -2.0
    work_pressure_impact: float = -5.0
    leisure_rest_impact: float = 6.0
    support_network_contacts: List[str] = field(default_factory=list)
    active_wellbeing_programs: List[str] = field(default_factory=list)
    opt_in_visits: List[VoluntaryCounselingVisit] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._clamp()

    def _clamp(self) -> None:
        self.life_satisfaction = clamp_score(self.life_satisfaction)
        self.in_game_stress = clamp_score(self.in_game_stress)
        self.social_belonging = clamp_score(self.social_belonging)

    def update_factors(
        self,
        *,
        relationship_impact: float = 0.0,
        loneliness_impact: float = 0.0,
        work_pressure_impact: float = 0.0,
        leisure_rest_impact: float = 0.0,
    ) -> float:
        """Update wellbeing indices from everyday social, work, and leisure events."""
        self.relationship_impact = max(-20.0, min(20.0, float(relationship_impact)))
        self.loneliness_impact = max(-20.0, min(10.0, float(loneliness_impact)))
        self.work_pressure_impact = max(-20.0, min(10.0, float(work_pressure_impact)))
        self.leisure_rest_impact = max(-10.0, min(20.0, float(leisure_rest_impact)))

        net = (
            self.relationship_impact * 0.35
            + self.loneliness_impact * 0.30
            + self.work_pressure_impact * 0.25
            + self.leisure_rest_impact * 0.40
        )
        self.life_satisfaction = clamp_score(self.life_satisfaction + net)
        self.social_belonging = clamp_score(
            self.social_belonging + self.relationship_impact * 0.4 + self.loneliness_impact * 0.35
        )
        self.in_game_stress = clamp_score(
            self.in_game_stress - self.work_pressure_impact * 0.55 - self.leisure_rest_impact * 0.45
        )
        self._clamp()
        return self.life_satisfaction

    def neutral_status_label(self, lang: str = "en") -> str:
        """Return strictly neutral, non-stigmatizing phrasing for current index."""
        text = neutral_wellbeing_band(self.life_satisfaction).get(lang)
        return validate_non_stigmatizing_text(text)

    def set_custom_status_note(self, note: str) -> str:
        """Validate any custom label/note against anti-stigmatization policy."""
        return validate_non_stigmatizing_text(note)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "life_satisfaction": self.life_satisfaction,
            "in_game_stress": self.in_game_stress,
            "social_belonging": self.social_belonging,
            "relationship_impact": self.relationship_impact,
            "loneliness_impact": self.loneliness_impact,
            "work_pressure_impact": self.work_pressure_impact,
            "leisure_rest_impact": self.leisure_rest_impact,
            "support_network_contacts": list(self.support_network_contacts),
            "active_wellbeing_programs": list(self.active_wellbeing_programs),
            "opt_in_visits": [v.to_dict() for v in self.opt_in_visits],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WellbeingProfile":
        return cls(
            character_id=str(data["character_id"]),
            life_satisfaction=float(data.get("life_satisfaction", 74.0)),
            in_game_stress=float(data.get("in_game_stress", 28.0)),
            social_belonging=float(data.get("social_belonging", 70.0)),
            relationship_impact=float(data.get("relationship_impact", 4.0)),
            loneliness_impact=float(data.get("loneliness_impact", -2.0)),
            work_pressure_impact=float(data.get("work_pressure_impact", -5.0)),
            leisure_rest_impact=float(data.get("leisure_rest_impact", 6.0)),
            support_network_contacts=list(data.get("support_network_contacts", [])),
            active_wellbeing_programs=list(data.get("active_wellbeing_programs", [])),
            opt_in_visits=[VoluntaryCounselingVisit.from_dict(v) for v in data.get("opt_in_visits", [])],
        )


class WellbeingService:
    """Manages counseling centers, opt-in visits, neutral dialogues, and confidential reads."""

    NPC_DIALOGUES: Dict[str, LocalizedText] = {
        "counseling_chat": LocalizedText(
            en="Thank you for opting in today. We can go at your pace and focus on practical daily balance.",
            fa="ممنون که امروز داوطلبانه وقت گذاشتید. می‌توانیم با ریتم خودتان پیش برویم و روی تعادل روزمره تمرکز کنیم.",
        ),
        "group_circle": LocalizedText(
            en="Welcome to today's community circle. Sharing everyday routines is optional and confidential.",
            fa="به حلقه گفت‌وگوی امروز خوش آمدید. به‌اشتراک‌گذاری تجربه‌های روزمره اختیاری و محرمانه است.",
        ),
        "wellbeing_workshop": LocalizedText(
            en="This workshop introduces calm leisure pacing and social connection habits for city life.",
            fa="این کارگاه روش‌های ساده استراحت، فراغت و ارتباط اجتماعی در زندگی شهری را مرور می‌کند.",
        ),
    }

    def __init__(self) -> None:
        self.centers: Dict[str, CounselingCenter] = {
            "ctr-central-wellbeing": CounselingCenter(
                center_id="ctr-central-wellbeing",
                district_id="central",
                name=LocalizedText(
                    en="Central Community Wellbeing House",
                    fa="خانه بهزیستی اجتماعی مرکز شهر",
                ),
            ),
            "ctr-harbor-support": CounselingCenter(
                center_id="ctr-harbor-support",
                district_id="harbor",
                name=LocalizedText(
                    en="Harbor Support & Dialogue Center",
                    fa="مرکز گفت‌وگو و پشتیبانی بندر",
                ),
            ),
        }
        self.profiles: Dict[str, WellbeingProfile] = {}
        self._session_seq = 0

    def get_or_create_profile(self, character_id: str) -> WellbeingProfile:
        if character_id not in self.profiles:
            self.profiles[character_id] = WellbeingProfile(character_id=character_id)
        return self.profiles[character_id]

    def record_opt_in_visit(
        self,
        character_id: str,
        center_id: str,
        service_type: str,
        day: int,
        opt_in_confirmed: bool = True,
    ) -> VoluntaryCounselingVisit:
        """Record a voluntary counseling or group wellbeing visit (must be opted in)."""
        if not opt_in_confirmed:
            raise ValueError("Counseling and wellbeing visits are strictly voluntary (opt_in_confirmed must be True).")
        if center_id not in self.centers:
            raise KeyError(f"Unknown counseling center: {center_id}")
        profile = self.get_or_create_profile(character_id)
        self._session_seq += 1
        dialogue = self.NPC_DIALOGUES.get(
            service_type,
            self.NPC_DIALOGUES["counseling_chat"],
        )
        validate_non_stigmatizing_text(dialogue.en)
        validate_non_stigmatizing_text(dialogue.fa)

        visit = VoluntaryCounselingVisit(
            session_id=f"wb-{self._session_seq:04d}",
            character_id=character_id,
            center_id=center_id,
            service_type=service_type,
            day=day,
            opt_in_confirmed=True,
            dialogue_summary=dialogue,
        )
        profile.opt_in_visits.append(visit)
        profile.life_satisfaction = clamp_score(profile.life_satisfaction + 4.5)
        profile.in_game_stress = clamp_score(profile.in_game_stress - 6.0)
        if service_type == "group_circle":
            profile.social_belonging = clamp_score(profile.social_belonging + 5.5)
        return visit

    def join_program(self, character_id: str, program_name: str) -> None:
        validate_non_stigmatizing_text(program_name)
        profile = self.get_or_create_profile(character_id)
        if program_name not in profile.active_wellbeing_programs:
            profile.active_wellbeing_programs.append(program_name)
            profile.social_belonging = clamp_score(profile.social_belonging + 3.0)

    def read_confidential_record(
        self,
        character_id: str,
        context: AccessContext,
        guard: ConfidentialityGuard,
        day: int = 1,
        authorized_guardians: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Enforce strict counseling confidentiality before returning any record."""
        guard.require_access(
            context=context,
            subject_id=character_id,
            record_type="counseling_record",
            day=day,
            authorized_guardians=authorized_guardians,
        )
        return self.get_or_create_profile(character_id).to_dict()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_seq": self._session_seq,
            "centers": {k: v.to_dict() for k, v in self.centers.items()},
            "profiles": {k: v.to_dict() for k, v in self.profiles.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WellbeingService":
        svc = cls()
        svc._session_seq = int(data.get("session_seq", 0))
        if data.get("centers"):
            svc.centers = {k: CounselingCenter.from_dict(v) for k, v in data["centers"].items()}
        svc.profiles = {k: WellbeingProfile.from_dict(v) for k, v in data.get("profiles", {}).items()}
        return svc
