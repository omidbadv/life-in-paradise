"""Culture & Languages system: dialects, name pools, etiquette, language learning, and multilingual NPCs."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Dict, List, Optional, Tuple

from .models import CharacterProfile, Country, normalize_language
from .registry import CountryRegistry


def proficiency_tier(score: float) -> str:
    """Convert 0.0..1.0 language proficiency score into a clear tier."""
    if score >= 0.9:
        return "native"
    if score >= 0.7:
        return "fluent"
    if score >= 0.4:
        return "conversational"
    if score >= 0.15:
        return "beginner"
    return "none"


@dataclass(frozen=True)
class InteractionOutcome:
    shared_language: Optional[str]
    comprehension_score: float
    tier: str
    etiquette_bonus: float
    rapport_delta: float
    summary_en: str
    summary_fa: str

    def summary(self, lang: str = "en") -> str:
        return self.summary_fa if normalize_language(lang) == "fa" else self.summary_en


class CultureLanguageEngine:
    """Handles language discovery, learning progression, local NPC naming, and multilingual interactions."""

    def __init__(self, registry: CountryRegistry) -> None:
        self.registry = registry

    def all_languages(self) -> List[str]:
        langs = set()
        for country in self.registry.all_countries():
            langs.update(country.culture.official_languages)
            langs.update(country.culture.regional_languages)
        return sorted(langs)

    def countries_speaking(self, language_code: str) -> List[Country]:
        code = language_code.strip().lower()
        return [
            c
            for c in self.registry.all_countries()
            if code in [x.lower() for x in c.culture.official_languages]
            or code in [x.lower() for x in c.culture.regional_languages]
        ]

    def generate_local_name(self, country_id: str, seed: str) -> str:
        """Deterministically draw a culturally appropriate first + last name."""
        country = self.registry.require(country_id)
        firsts = country.culture.first_names or ["Alex"]
        lasts = country.culture.last_names or ["Traveler"]
        digest = hashlib.sha256(f"{country_id}:{seed}".encode("utf-8")).digest()
        f_idx = int.from_bytes(digest[:2], "big") % len(firsts)
        l_idx = int.from_bytes(digest[2:4], "big") % len(lasts)
        return f"{firsts[f_idx]} {lasts[l_idx]}"

    def practice_language(
        self,
        character: CharacterProfile,
        language_code: str,
        study_hours: float,
        immersion_country_id: Optional[str] = None,
    ) -> Tuple[float, str]:
        """Advance a character's proficiency in a language (0.0 to 1.0)."""
        if study_hours < 0:
            raise ValueError("study_hours must be non-negative")
        code = language_code.strip().lower()
        current = float(character.known_languages.get(code, 0.0))
        gain = study_hours * 0.025
        if immersion_country_id:
            country = self.registry.get(immersion_country_id)
            if country and code in [x.lower() for x in country.culture.official_languages]:
                gain *= 1.5
        # Diminishing returns near fluency
        remaining = max(0.0, 1.0 - current)
        updated = min(1.0, round(current + gain * (0.4 + 0.6 * remaining), 4))
        character.known_languages[code] = updated
        return updated, proficiency_tier(updated)

    def interact_with_npc(
        self,
        player: CharacterProfile,
        npc_country_id: str,
        npc_languages: Dict[str, float],
        respected_etiquette: bool = True,
    ) -> InteractionOutcome:
        """Compute multilingual comprehension and cultural rapport modifier."""
        country = self.registry.require(npc_country_id)
        best_lang: Optional[str] = None
        best_score = 0.0
        for lang_code, npc_level in npc_languages.items():
            code = lang_code.strip().lower()
            player_level = float(player.known_languages.get(code, 0.0))
            if player_level > 0 and npc_level > 0:
                score = min(player_level, float(npc_level))
                if score > best_score:
                    best_score = score
                    best_lang = code

        tier = proficiency_tier(best_score)
        hospitality = float(country.culture.npc_modifiers.get("hospitality", 1.0))
        formality = float(country.culture.npc_modifiers.get("formality", 0.5))
        etiquette_bonus = round((0.15 if respected_etiquette else -0.20) * (0.5 + formality), 3)
        rapport_delta = round((best_score * 0.6 + etiquette_bonus) * hospitality, 3)

        if best_lang:
            summary_en = (
                f"Communicated in '{best_lang}' ({tier}, score {best_score:.2f}); "
                f"rapport change {rapport_delta:+.2f}."
            )
            summary_fa = (
                f"گفت‌وگو با زبان «{best_lang}» ({tier}، امتیاز {best_score:.2f})؛ "
                f"تغییر صمیمیت {rapport_delta:+.2f}."
            )
        else:
            summary_en = (
                f"No shared language found; relied on gestures (rapport change {rapport_delta:+.2f})."
            )
            summary_fa = (
                f"زبان مشترکی وجود نداشت؛ ارتباط با اشاره انجام شد (تغییر صمیمیت {rapport_delta:+.2f})."
            )

        return InteractionOutcome(
            shared_language=best_lang,
            comprehension_score=round(best_score, 3),
            tier=tier,
            etiquette_bonus=etiquette_bonus,
            rapport_delta=rapport_delta,
            summary_en=summary_en,
            summary_fa=summary_fa,
        )
