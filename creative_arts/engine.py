"""Unified CreativeArtsManager orchestrating all creative subsystems, stats, hooks & JSON saves."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .accessibility import SCHEMA_VERSION, AnnouncementBuffer, clamp, normalize_lang
from .acting import ActingGenre, ActingSystem
from .cooking import CookingSystem
from .design import DesignDiscipline, DesignSystem
from .music import Instrument, MusicSystem
from .other_arts import OtherArtsSystem


@dataclass
class CreativeStats:
    """Character state stats interacting with creative & artistic activities."""

    energy: float = 100.0
    stress: float = 15.0
    mood: float = 70.0
    inspiration: float = 50.0
    creativity: float = 40.0
    wallet: float = 500.0

    def apply_activity(
        self,
        *,
        energy_delta: float = 0.0,
        stress_delta: float = 0.0,
        mood_delta: float = 0.0,
        inspiration_delta: float = 0.0,
        creativity_delta: float = 0.0,
        wallet_delta: float = 0.0,
    ) -> None:
        self.energy = clamp(self.energy + energy_delta, 0.0, 100.0)
        self.stress = clamp(self.stress + stress_delta, 0.0, 100.0)
        self.mood = clamp(self.mood + mood_delta, 0.0, 100.0)
        self.inspiration = clamp(self.inspiration + inspiration_delta, 0.0, 100.0)
        self.creativity = clamp(self.creativity + creativity_delta, 0.0, 100.0)
        self.wallet = round(self.wallet + wallet_delta, 2)

    def to_dict(self) -> dict[str, float]:
        return {
            "energy": round(self.energy, 2),
            "stress": round(self.stress, 2),
            "mood": round(self.mood, 2),
            "inspiration": round(self.inspiration, 2),
            "creativity": round(self.creativity, 2),
            "wallet": round(self.wallet, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CreativeStats":
        return cls(
            energy=float(data.get("energy", 100.0)),
            stress=float(data.get("stress", 15.0)),
            mood=float(data.get("mood", 70.0)),
            inspiration=float(data.get("inspiration", 50.0)),
            creativity=float(data.get("creativity", 40.0)),
            wallet=float(data.get("wallet", 500.0)),
        )


@dataclass
class ExternalHooks:
    """Optional integration callbacks to other Life in Paradise modules."""

    on_sound_event: Callable[[str, dict[str, Any]], None] | None = None
    on_income: Callable[[float, str], None] | None = None
    on_character_stat: Callable[[dict[str, float]], None] | None = None
    get_weather_mood_bonus: Callable[[], float] | None = None
    get_location_name: Callable[[], str] | None = None


class CreativeArtsManager:
    """Top-level facade combining Cooking, Design, Music, Acting, and Other Arts."""

    def __init__(
        self,
        *,
        seed: int = 2026,
        language: str = "fa",
        stats: CreativeStats | None = None,
        hooks: ExternalHooks | None = None,
    ) -> None:
        self.seed = int(seed)
        self.language = normalize_lang(language)
        self.rng = random.Random(self.seed)
        self.announcements = AnnouncementBuffer()
        self.stats = stats or CreativeStats()
        self.hooks = hooks or ExternalHooks()

        # Derive independent deterministic RNGs per subsystem
        self.cooking = CookingSystem(rng=random.Random(self.rng.randint(0, 10**9)), announcements=self.announcements)
        self.design = DesignSystem(rng=random.Random(self.rng.randint(0, 10**9)), announcements=self.announcements)
        self.music = MusicSystem(rng=random.Random(self.rng.randint(0, 10**9)), announcements=self.announcements)
        self.acting = ActingSystem(rng=random.Random(self.rng.randint(0, 10**9)), announcements=self.announcements)
        self.other_arts = OtherArtsSystem(rng=random.Random(self.rng.randint(0, 10**9)), announcements=self.announcements)

    def _effective_inspiration(self) -> float:
        weather_bonus = self.hooks.get_weather_mood_bonus() if self.hooks.get_weather_mood_bonus else 0.0
        return clamp(self.stats.inspiration + weather_bonus + self.stats.creativity * 0.2, 0.0, 120.0)

    def _emit_sound(self, key: str, payload: dict[str, Any]) -> None:
        if self.hooks.on_sound_event:
            self.hooks.on_sound_event(key, payload)

    def _record_income(self, amount: float, source: str) -> None:
        if amount:
            self.stats.apply_activity(wallet_delta=amount)
            if self.hooks.on_income:
                self.hooks.on_income(amount, source)

    def drain_announcements(self, lang: str | None = None) -> list[dict[str, str]]:
        return self.announcements.drain(lang or self.language)

    # Convenience high-level integrated actions
    def cook_and_update(
        self,
        recipe_id: str,
        *,
        actual_temp_c: int | None = None,
        actual_minutes: int | None = None,
    ) -> dict[str, Any]:
        mood_mod = self.stats.mood - 50.0
        dish, xp = self.cooking.cook_recipe(
            recipe_id,
            actual_temp_c=actual_temp_c,
            actual_minutes=actual_minutes,
            mood_modifier=mood_mod,
            lang=self.language,
        )
        self.stats.apply_activity(
            energy_delta=-10.0,
            stress_delta=2.0 if dish.burnt else -3.0,
            mood_delta=-6.0 if dish.burnt else 5.0,
            creativity_delta=1.5,
        )
        self._emit_sound("cooking.dish_ready", {"recipe_id": recipe_id, "burnt": dish.burnt})
        return {"dish": dish, "xp": xp}

    def create_artwork(
        self,
        title_fa: str,
        title_en: str,
        discipline: DesignDiscipline,
    ) -> dict[str, Any]:
        art, xp = self.design.create_project(
            title_fa,
            title_en,
            discipline,
            inspiration_bonus=self._effective_inspiration(),
        )
        self.stats.apply_activity(energy_delta=-12.0, stress_delta=-4.0, mood_delta=6.0, inspiration_delta=-8.0, creativity_delta=3.0)
        self._emit_sound(f"design.{discipline.value}", {"project_id": art.project_id})
        return {"artwork": art, "xp": xp}

    def perform_music(
        self,
        instrument: Instrument,
        *,
        venue_type: str = "concert",
        composition_id: str | None = None,
    ) -> dict[str, Any]:
        res = self.music.perform(instrument, venue_type=venue_type, composition_id=composition_id)
        self._record_income(res.ticket_revenue, f"music:{venue_type}")
        self.stats.apply_activity(energy_delta=-15.0, stress_delta=-5.0, mood_delta=9.0, inspiration_delta=4.0, creativity_delta=2.5)
        self._emit_sound(res.sound_event_key, {"notes_hz": res.note_sequence_hz, "audience": res.audience_size})
        return {"performance": res}

    def act_in_role(self, role_id: str) -> dict[str, Any]:
        rec = self.acting.perform_production(role_id)
        self._record_income(rec.net_salary, f"acting:{rec.medium}")
        self.stats.apply_activity(energy_delta=-18.0, stress_delta=5.0, mood_delta=8.0, creativity_delta=2.0)
        self._emit_sound(f"acting.{rec.medium}.wrap", {"critics_rating": rec.critics_rating})
        return {"production": rec}

    def get_summary(self, lang: str | None = None) -> str:
        code = normalize_lang(lang or self.language)
        if code == "en":
            return (
                f"Creative Arts Summary — Cooking Lv.{self.cooking.skill.level}, "
                f"Design Lv.{self.design.skill.level} (Rep {self.design.reputation:.0f}), "
                f"Music Lv.{self.music.skill.level} (Rep {self.music.reputation:.0f}), "
                f"Acting Lv.{self.acting.skill.level} (Fame {self.acting.fame:.0f}), "
                f"Wallet {self.stats.wallet:.0f}."
            )
        return (
            f"خلاصه مهارت‌های هنری — آشپزی سطح {self.cooking.skill.level}، "
            f"طراحی سطح {self.design.skill.level} (اعتبار {self.design.reputation:.0f})، "
            f"موسیقی سطح {self.music.skill.level} (اعتبار {self.music.reputation:.0f})، "
            f"بازیگری سطح {self.acting.skill.level} (شهرت {self.acting.fame:.0f})، "
            f"کیف پول {self.stats.wallet:.0f}."
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seed": self.seed,
            "language": self.language,
            "stats": self.stats.to_dict(),
            "announcements": self.announcements.to_dict(),
            "cooking": self.cooking.to_dict(),
            "design": self.design.to_dict(),
            "music": self.music.to_dict(),
            "acting": self.acting.to_dict(),
            "other_arts": self.other_arts.to_dict(),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        hooks: ExternalHooks | None = None,
    ) -> "CreativeArtsManager":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        mgr = cls(
            seed=int(data.get("seed", 2026)),
            language=str(data.get("language", "fa")),
            stats=CreativeStats.from_dict(data.get("stats", {})),
            hooks=hooks,
        )
        mgr.announcements = AnnouncementBuffer.from_dict(data.get("announcements", {}))
        mgr.cooking = CookingSystem.from_dict(
            data.get("cooking", {}),
            rng=random.Random(mgr.seed + 1),
            announcements=mgr.announcements,
        )
        mgr.design = DesignSystem.from_dict(
            data.get("design", {}),
            rng=random.Random(mgr.seed + 2),
            announcements=mgr.announcements,
        )
        mgr.music = MusicSystem.from_dict(
            data.get("music", {}),
            rng=random.Random(mgr.seed + 3),
            announcements=mgr.announcements,
        )
        mgr.acting = ActingSystem.from_dict(
            data.get("acting", {}),
            rng=random.Random(mgr.seed + 4),
            announcements=mgr.announcements,
        )
        mgr.other_arts = OtherArtsSystem.from_dict(
            data.get("other_arts", {}),
            rng=random.Random(mgr.seed + 5),
            announcements=mgr.announcements,
        )
        return mgr

    def save_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_json(
        cls,
        path: str | Path,
        *,
        hooks: ExternalHooks | None = None,
    ) -> "CreativeArtsManager":
        raw = Path(path).read_text(encoding="utf-8")
        return cls.from_dict(json.loads(raw), hooks=hooks)
