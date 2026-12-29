"""Other arts (سایر هنرها): writing/poetry, filmmaking, dance/choreography & traditional crafts."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .accessibility import (
    AnnouncementBuffer,
    QualityTier,
    SkillProgress,
    clamp,
    localized,
    score_to_quality_tier,
)


class ArtCategory(str, Enum):
    LITERATURE = "literature"
    FILMMAKING = "filmmaking"
    DANCE = "dance"
    CRAFT = "craft"


@dataclass
class LiteraryWork:
    work_id: str
    title_fa: str
    title_en: str
    form: str  # book | poem | screenplay
    word_count: int
    quality_score: float
    quality_tier: QualityTier
    royalties: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "work_id": self.work_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "form": self.form,
            "word_count": self.word_count,
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "royalties": round(self.royalties, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LiteraryWork":
        return cls(
            work_id=str(data["work_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            form=str(data.get("form", "poem")),
            word_count=int(data.get("word_count", 0)),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            royalties=float(data.get("royalties", 0.0)),
        )


@dataclass
class FilmProject:
    film_id: str
    title_fa: str
    title_en: str
    genre: str
    runtime_min: int
    quality_score: float
    quality_tier: QualityTier
    box_office_revenue: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "film_id": self.film_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "genre": self.genre,
            "runtime_min": self.runtime_min,
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "box_office_revenue": round(self.box_office_revenue, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FilmProject":
        return cls(
            film_id=str(data["film_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            genre=str(data.get("genre", "drama")),
            runtime_min=int(data.get("runtime_min", 15)),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            box_office_revenue=float(data["box_office_revenue"]),
        )


@dataclass
class DanceChoreography:
    dance_id: str
    title_fa: str
    title_en: str
    style: str
    duration_min: float
    quality_score: float
    quality_tier: QualityTier
    performance_fee: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "dance_id": self.dance_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "style": self.style,
            "duration_min": round(self.duration_min, 2),
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "performance_fee": round(self.performance_fee, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DanceChoreography":
        return cls(
            dance_id=str(data["dance_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            style=str(data.get("style", "contemporary")),
            duration_min=float(data.get("duration_min", 5.0)),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            performance_fee=float(data["performance_fee"]),
        )


@dataclass
class CraftWork:
    craft_id: str
    title_fa: str
    title_en: str
    craft_type: str  # calligraphy | carpet_weaving | ceramics | woodworking
    quality_score: float
    quality_tier: QualityTier
    sale_value: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "craft_id": self.craft_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "craft_type": self.craft_type,
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "sale_value": round(self.sale_value, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CraftWork":
        return cls(
            craft_id=str(data["craft_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            craft_type=str(data.get("craft_type", "calligraphy")),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            sale_value=float(data["sale_value"]),
        )


class OtherArtsSystem:
    """Manages writing/poetry, filmmaking, choreography/dance, calligraphy, and handicrafts."""

    def __init__(
        self,
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> None:
        self.rng = rng or random.Random(46)
        self.announcements = announcements or AnnouncementBuffer()
        self.skills: dict[str, SkillProgress] = {
            "writing": SkillProgress("writing", "نویسندگی و شعر", "Writing & Poetry"),
            "filmmaking": SkillProgress("filmmaking", "فیلم‌سازی و کارگردانی", "Filmmaking & Directing"),
            "dance": SkillProgress("dance", "رقص و حرکت", "Dance & Choreography"),
            "crafts": SkillProgress("crafts", "خوشنویسی و صنایع دستی", "Calligraphy & Handicrafts"),
        }
        self.literary_works: list[LiteraryWork] = []
        self.films: list[FilmProject] = []
        self.choreographies: list[DanceChoreography] = []
        self.crafts: list[CraftWork] = []
        self.total_earnings: float = 0.0
        self._counter: int = 0

    def write_work(
        self,
        title_fa: str,
        title_en: str,
        *,
        form: str = "poem",
        word_count: int = 400,
        inspiration_bonus: float = 0.0,
    ) -> LiteraryWork:
        skill = self.skills["writing"]
        quality = clamp(40.0 + skill.level * 1.4 + inspiration_bonus * 0.3 + self.rng.uniform(-5.0, 9.0))
        tier = score_to_quality_tier(quality)
        base = {"poem": 35.0, "screenplay": 180.0, "book": 260.0}.get(form, 45.0)
        royalties = round(base * (0.5 + quality / 85.0), 2)
        self._counter += 1
        work = LiteraryWork(
            work_id=f"lit_{self._counter}",
            title_fa=title_fa,
            title_en=title_en,
            form=form,
            word_count=max(20, int(word_count)),
            quality_score=quality,
            quality_tier=tier,
            royalties=royalties,
        )
        self.literary_works.append(work)
        self.total_earnings = round(self.total_earnings + royalties, 2)
        skill.add_xp(20.0 if form == "poem" else 35.0)
        self.announcements.emit(
            f"اثر ادبی «{title_fa}» ({form}) نوشته شد. کیفیت: {quality:.0f} از ۱۰۰ ({tier.label('fa')}).",
            f"Completed literary work '{title_en}' ({form}). Quality: {quality:.0f}/100 ({tier.label('en')}).",
            politeness="polite",
            category="other_arts",
        )
        return work

    def direct_film(
        self,
        title_fa: str,
        title_en: str,
        *,
        genre: str = "drama",
        runtime_min: int = 20,
        inspiration_bonus: float = 0.0,
    ) -> FilmProject:
        skill = self.skills["filmmaking"]
        quality = clamp(36.0 + skill.level * 1.5 + inspiration_bonus * 0.25 + self.rng.uniform(-6.0, 10.0))
        tier = score_to_quality_tier(quality)
        revenue = round((120.0 + runtime_min * 6.0) * (0.5 + quality / 70.0), 2)
        self._counter += 1
        film = FilmProject(
            film_id=f"film_{self._counter}",
            title_fa=title_fa,
            title_en=title_en,
            genre=genre,
            runtime_min=max(3, int(runtime_min)),
            quality_score=quality,
            quality_tier=tier,
            box_office_revenue=revenue,
        )
        self.films.append(film)
        self.total_earnings = round(self.total_earnings + revenue, 2)
        skill.add_xp(32.0 + runtime_min * 0.5)
        self.announcements.emit(
            f"فیلم «{title_fa}» اکران شد. فروش: {revenue:.0f}، کیفیت: {quality:.0f} از ۱۰۰.",
            f"Film '{title_en}' released. Revenue: {revenue:.0f}, quality: {quality:.0f}/100.",
            politeness="assertive" if tier == QualityTier.MASTERWORK else "polite",
            category="other_arts",
        )
        return film

    def choreograph_dance(
        self,
        title_fa: str,
        title_en: str,
        *,
        style: str = "persian_folk",
        duration_min: float = 6.0,
        inspiration_bonus: float = 0.0,
    ) -> DanceChoreography:
        skill = self.skills["dance"]
        quality = clamp(38.0 + skill.level * 1.4 + inspiration_bonus * 0.28 + self.rng.uniform(-5.0, 9.0))
        tier = score_to_quality_tier(quality)
        fee = round((75.0 + duration_min * 12.0) * (0.6 + quality / 90.0), 2)
        self._counter += 1
        dance = DanceChoreography(
            dance_id=f"dance_{self._counter}",
            title_fa=title_fa,
            title_en=title_en,
            style=style,
            duration_min=max(1.0, float(duration_min)),
            quality_score=quality,
            quality_tier=tier,
            performance_fee=fee,
        )
        self.choreographies.append(dance)
        self.total_earnings = round(self.total_earnings + fee, 2)
        skill.add_xp(22.0 + duration_min * 1.5)
        self.announcements.emit(
            f"طراحی حرکت «{title_fa}» آماده اجرا شد. کیفیت: {quality:.0f} از ۱۰۰.",
            f"Choreography '{title_en}' is ready. Quality: {quality:.0f}/100.",
            politeness="polite",
            category="other_arts",
        )
        return dance

    def create_craft(
        self,
        title_fa: str,
        title_en: str,
        *,
        craft_type: str = "carpet_weaving",
        inspiration_bonus: float = 0.0,
    ) -> CraftWork:
        skill = self.skills["crafts"]
        quality = clamp(40.0 + skill.level * 1.45 + inspiration_bonus * 0.22 + self.rng.uniform(-5.0, 9.0))
        tier = score_to_quality_tier(quality)
        base = {
            "calligraphy": 75.0,
            "carpet_weaving": 280.0,
            "ceramics": 110.0,
            "woodworking": 150.0,
        }.get(craft_type, 95.0)
        value = round(base * (0.5 + quality / 85.0), 2)
        self._counter += 1
        craft = CraftWork(
            craft_id=f"craft_{self._counter}",
            title_fa=title_fa,
            title_en=title_en,
            craft_type=craft_type,
            quality_score=quality,
            quality_tier=tier,
            sale_value=value,
        )
        self.crafts.append(craft)
        self.total_earnings = round(self.total_earnings + value, 2)
        skill.add_xp(26.0)
        self.announcements.emit(
            f"اثر صنایع دستی «{title_fa}» ({craft_type}) ساخته شد. ارزش: {value:.0f}.",
            f"Handicraft '{title_en}' ({craft_type}) completed. Value: {value:.0f}.",
            politeness="polite",
            category="other_arts",
        )
        return craft

    def to_dict(self) -> dict[str, Any]:
        return {
            "skills": {k: v.to_dict() for k, v in self.skills.items()},
            "literary_works": [w.to_dict() for w in self.literary_works],
            "films": [f.to_dict() for f in self.films],
            "choreographies": [d.to_dict() for d in self.choreographies],
            "crafts": [c.to_dict() for c in self.crafts],
            "total_earnings": round(self.total_earnings, 2),
            "counter": self._counter,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> "OtherArtsSystem":
        sys = cls(rng=rng, announcements=announcements)
        for key, raw in data.get("skills", {}).items():
            sys.skills[key] = SkillProgress.from_dict(raw)
        sys.literary_works = [LiteraryWork.from_dict(w) for w in data.get("literary_works", [])]
        sys.films = [FilmProject.from_dict(f) for f in data.get("films", [])]
        sys.choreographies = [DanceChoreography.from_dict(d) for d in data.get("choreographies", [])]
        sys.crafts = [CraftWork.from_dict(c) for c in data.get("crafts", [])]
        sys.total_earnings = float(data.get("total_earnings", 0.0))
        sys._counter = int(data.get("counter", 0))
        return sys
