"""Section F: Language Education — 4 skills, levels, placement test, clubs, teachers, certificates & job link."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import AccessibilityManager, CharacterProfile, decimal_to_str, money

LEARNABLE_LANGUAGES = (
    "english",
    "persian",
    "french",
    "german",
    "spanish",
    "japanese",
    "arabic",
)

LEVEL_RANK = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}


def score_to_level(avg_score: float) -> str:
    if avg_score >= 75:
        return "advanced"
    if avg_score >= 45:
        return "intermediate"
    return "beginner"


@dataclass
class LanguageTeacher:
    teacher_id: str
    name: str
    languages: List[str]
    specialty: str = "conversation"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "teacher_id": self.teacher_id,
            "name": self.name,
            "languages": list(self.languages),
            "specialty": self.specialty,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LanguageTeacher":
        return cls(
            teacher_id=data["teacher_id"],
            name=data["name"],
            languages=list(data["languages"]),
            specialty=data.get("specialty", "conversation"),
        )


@dataclass
class LanguageProfile:
    language: str
    listening: int = 0
    speaking: int = 0
    reading: int = 0
    writing: int = 0
    conversation_sessions: int = 0
    club_sessions: int = 0
    certificate_id: Optional[str] = None

    @property
    def average_score(self) -> int:
        return (self.listening + self.speaking + self.reading + self.writing) // 4

    @property
    def level(self) -> str:
        return score_to_level(float(self.average_score))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language,
            "listening": self.listening,
            "speaking": self.speaking,
            "reading": self.reading,
            "writing": self.writing,
            "conversation_sessions": self.conversation_sessions,
            "club_sessions": self.club_sessions,
            "certificate_id": self.certificate_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LanguageProfile":
        return cls(
            language=data["language"],
            listening=int(data.get("listening", 0)),
            speaking=int(data.get("speaking", 0)),
            reading=int(data.get("reading", 0)),
            writing=int(data.get("writing", 0)),
            conversation_sessions=int(data.get("conversation_sessions", 0)),
            club_sessions=int(data.get("club_sessions", 0)),
            certificate_id=data.get("certificate_id"),
        )


class LanguageEducationManager:
    """Manages multilingual study, 4 skills, placement tests, clubs, teachers & job linkage."""

    def __init__(self, accessibility: AccessibilityManager) -> None:
        self.accessibility = accessibility
        self.class_fee = money("120.00")
        self.teachers: Dict[str, LanguageTeacher] = {
            "t_lang_1": LanguageTeacher("t_lang_1", "Prof. Mina Rahimi", ["english", "persian", "french"], "academic_writing"),
            "t_lang_2": LanguageTeacher("t_lang_2", "Marco Alvarez", ["spanish", "english", "german"], "conversation"),
            "t_lang_3": LanguageTeacher("t_lang_3", "Kenji Sato", ["japanese", "english"], "speaking_club"),
        }
        self.profiles: Dict[str, Dict[str, LanguageProfile]] = {}  # character_id -> lang -> profile
        self.speaking_clubs: Dict[str, List[str]] = {
            "english": [],
            "french": [],
            "german": [],
            "spanish": [],
            "japanese": [],
            "arabic": [],
            "persian": [],
        }

    def _get_or_create(self, character_id: str, language: str) -> LanguageProfile:
        lang = language.lower()
        if lang not in LEARNABLE_LANGUAGES:
            raise ValueError(f"Unsupported language: {language}")
        user_langs = self.profiles.setdefault(character_id, {})
        if lang not in user_langs:
            user_langs[lang] = LanguageProfile(language=lang)
        return user_langs[lang]

    def placement_test(
        self,
        character_id: str,
        language: str,
        listening: int,
        speaking: int,
        reading: int,
        writing: int,
    ) -> LanguageProfile:
        lp = self._get_or_create(character_id, language)
        lp.listening = max(0, min(100, int(listening)))
        lp.speaking = max(0, min(100, int(speaking)))
        lp.reading = max(0, min(100, int(reading)))
        lp.writing = max(0, min(100, int(writing)))
        self.accessibility.announce(
            f"Language placement for {language}: {lp.level} (avg {lp.average_score}/100).",
            f"تعیین سطح زبان {language}: {lp.level} (میانگین {lp.average_score} از ۱۰۰).",
            aria_live="polite",
            audio_cue="confirm",
            category="languages",
        )
        return lp

    def attend_conversation_class(
        self, character: CharacterProfile, language: str, gain: int = 8
    ) -> LanguageProfile:
        character.charge(self.class_fee)
        lp = self._get_or_create(character.character_id, language)
        lp.listening = min(100, lp.listening + gain)
        lp.speaking = min(100, lp.speaking + gain + 2)
        lp.conversation_sessions += 1
        character.add_skill(f"lang_{lp.language}", 5)
        return lp

    def practice_reading_writing(
        self, character: CharacterProfile, language: str, gain: int = 8
    ) -> LanguageProfile:
        lp = self._get_or_create(character.character_id, language)
        lp.reading = min(100, lp.reading + gain)
        lp.writing = min(100, lp.writing + gain)
        character.add_skill(f"lang_{lp.language}", 4)
        return lp

    def join_speaking_club(self, character: CharacterProfile, language: str) -> LanguageProfile:
        lp = self._get_or_create(character.character_id, language)
        members = self.speaking_clubs.setdefault(lp.language, [])
        if character.character_id not in members:
            members.append(character.character_id)
        lp.speaking = min(100, lp.speaking + 6)
        lp.listening = min(100, lp.listening + 4)
        lp.club_sessions += 1
        return lp

    def issue_certificate(
        self, character: CharacterProfile, language: str
    ) -> str:
        lp = self._get_or_create(character.character_id, language)
        if lp.average_score < 45:
            raise ValueError(
                f"Average score {lp.average_score} too low for certificate (min 45)"
            )
        cert_id = f"LANG-{lp.language.upper()}-{lp.level.upper()}-{character.character_id}"
        lp.certificate_id = cert_id
        character.language_certificates[lp.language] = lp.level
        if cert_id not in character.certificates:
            character.certificates.append(cert_id)
        self.accessibility.announce(
            f"Language certificate issued: {cert_id} ({lp.level}).",
            f"گواهینامه زبان صادر شد: {cert_id} ({lp.level}).",
            aria_live="assertive",
            audio_cue="confirm",
            category="languages",
        )
        return cert_id

    def meets_requirement(
        self, character: CharacterProfile, language: str, min_level: str
    ) -> bool:
        actual = character.language_certificates.get(language.lower())
        if not actual:
            user_langs = self.profiles.get(character.character_id, {})
            if language.lower() in user_langs:
                actual = user_langs[language.lower()].level
        if not actual:
            return False
        return LEVEL_RANK.get(actual, 0) >= LEVEL_RANK.get(min_level.lower(), 1)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_fee": decimal_to_str(self.class_fee),
            "teachers": {k: v.to_dict() for k, v in self.teachers.items()},
            "profiles": {
                cid: {lang: lp.to_dict() for lang, lp in langs.items()}
                for cid, langs in self.profiles.items()
            },
            "speaking_clubs": {k: list(v) for k, v in self.speaking_clubs.items()},
        }

    @classmethod
    def from_dict(
        cls, data: Dict[str, Any], accessibility: AccessibilityManager
    ) -> "LanguageEducationManager":
        mgr = cls(accessibility=accessibility)
        if "class_fee" in data:
            mgr.class_fee = money(data["class_fee"])
        if "teachers" in data:
            mgr.teachers = {
                k: LanguageTeacher.from_dict(v) for k, v in data["teachers"].items()
            }
        mgr.profiles = {
            cid: {lang: LanguageProfile.from_dict(lp) for lang, lp in langs.items()}
            for cid, langs in data.get("profiles", {}).items()
        }
        if "speaking_clubs" in data:
            mgr.speaking_clubs = {
                k: list(v) for k, v in data["speaking_clubs"].items()
            }
        return mgr
