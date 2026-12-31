"""Unified system container holding Sections A–H with delta JSON save/load."""

from __future__ import annotations

from typing import Any, Dict, Optional

from .academics import AcademicManager
from .campus_life import CampusLifeManager
from .career_pathways import CareerPathwaysManager
from .core import (
    SCHEMA_VERSION,
    AccessibilityManager,
    CharacterProfile,
    apply_delta,
    compute_delta,
    dumps_state,
    loads_state,
)
from .faculty import FacultyManager
from .languages import LanguageEducationManager
from .majors import MajorDef, build_default_major_catalog
from .network import UniversityNetwork, build_default_university_network
from .vocational import VocationalManager


class UniversityVocationalSystem:
    """Root aggregate for Package 02 (`university_vocational/`)."""

    def __init__(self, lang: str = "en") -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.accessibility = AccessibilityManager(lang=lang)
        self.network: UniversityNetwork = build_default_university_network()
        self.majors: Dict[str, MajorDef] = build_default_major_catalog()
        self.faculty = FacultyManager()
        self.academics = AcademicManager(
            network=self.network,
            majors=self.majors,
            accessibility=self.accessibility,
        )
        self.campus_life = CampusLifeManager(
            network=self.network,
            accessibility=self.accessibility,
        )
        self.vocational = VocationalManager(accessibility=self.accessibility)
        self.languages = LanguageEducationManager(accessibility=self.accessibility)
        self.careers = CareerPathwaysManager(
            academics=self.academics,
            languages=self.languages,
            accessibility=self.accessibility,
        )
        self.characters: Dict[str, CharacterProfile] = {}

    def register_character(self, character: CharacterProfile) -> CharacterProfile:
        self.characters[character.character_id] = character
        return character

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "accessibility": self.accessibility.to_dict(),
            "network": self.network.to_dict(),
            "majors": {k: v.to_dict() for k, v in self.majors.items()},
            "faculty": self.faculty.to_dict(),
            "academics": self.academics.to_dict(),
            "campus_life": self.campus_life.to_dict(),
            "vocational": self.vocational.to_dict(),
            "languages": self.languages.to_dict(),
            "careers": self.careers.to_dict(),
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniversityVocationalSystem":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})"
            )
        sys = cls.__new__(cls)
        sys.schema_version = SCHEMA_VERSION
        sys.accessibility = AccessibilityManager.from_dict(data.get("accessibility", {}))
        sys.network = UniversityNetwork.from_dict(data.get("network", {}))
        sys.majors = (
            {k: MajorDef.from_dict(v) for k, v in data["majors"].items()}
            if "majors" in data
            else build_default_major_catalog()
        )
        sys.faculty = FacultyManager.from_dict(data.get("faculty", {}))
        sys.academics = AcademicManager.from_dict(
            data.get("academics", {}), sys.network, sys.majors, sys.accessibility
        )
        sys.campus_life = CampusLifeManager.from_dict(
            data.get("campus_life", {}), sys.network, sys.accessibility
        )
        sys.vocational = VocationalManager.from_dict(
            data.get("vocational", {}), sys.accessibility
        )
        sys.languages = LanguageEducationManager.from_dict(
            data.get("languages", {}), sys.accessibility
        )
        sys.careers = CareerPathwaysManager.from_dict(
            data.get("careers", {}), sys.academics, sys.languages, sys.accessibility
        )
        sys.characters = {
            k: CharacterProfile.from_dict(v)
            for k, v in data.get("characters", {}).items()
        }
        return sys

    def to_json(self) -> str:
        return dumps_state(self.to_dict())

    @classmethod
    def from_json(cls, raw_json: str) -> "UniversityVocationalSystem":
        return cls.from_dict(loads_state(raw_json))

    def diff_from(self, previous_state: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(previous_state, self.to_dict())

    @classmethod
    def load_with_delta(
        cls, base_state: Dict[str, Any], delta: Dict[str, Any]
    ) -> "UniversityVocationalSystem":
        merged = apply_delta(base_state, delta)
        return cls.from_dict(merged)
