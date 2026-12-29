"""Visual design, painting, drawing, sculpture, photography & craft system (طراحی و هنرهای تجسمی)."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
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


class DesignDiscipline(str, Enum):
    """Supported visual design and fine arts disciplines."""

    GRAPHIC_DESIGN = "graphic_design"
    PAINTING = "painting"
    SKETCHING = "sketching"
    ARCHITECTURE = "architecture"
    INTERIOR_DESIGN = "interior_design"
    POTTERY_SCULPTURE = "pottery_sculpture"
    PHOTOGRAPHY = "photography"
    FASHION_CRAFT = "fashion_craft"

    def label(self, lang: str = "fa") -> str:
        mapping = {
            DesignDiscipline.GRAPHIC_DESIGN: ("طراحی گرافیک", "Graphic Design"),
            DesignDiscipline.PAINTING: ("نقاشی", "Painting"),
            DesignDiscipline.SKETCHING: ("طراحی و اسکیس", "Sketching"),
            DesignDiscipline.ARCHITECTURE: ("معماری", "Architecture"),
            DesignDiscipline.INTERIOR_DESIGN: ("طراحی داخلی", "Interior Design"),
            DesignDiscipline.POTTERY_SCULPTURE: ("سفالگری و مجسمه‌سازی", "Pottery & Sculpture"),
            DesignDiscipline.PHOTOGRAPHY: ("عکاسی", "Photography"),
            DesignDiscipline.FASHION_CRAFT: ("طراحی مد و صنایع دستی", "Fashion & Craft"),
        }
        fa, en = mapping[self]
        return localized(fa, en, lang)


DISCIPLINE_MATERIALS: dict[DesignDiscipline, list[str]] = {
    DesignDiscipline.GRAPHIC_DESIGN: ["tablet", "vector_suite", "color_swatch"],
    DesignDiscipline.PAINTING: ["canvas", "oil_paint", "brushes"],
    DesignDiscipline.SKETCHING: ["sketchbook", "charcoal_pencils"],
    DesignDiscipline.ARCHITECTURE: ["drafting_board", "scale_model_kit"],
    DesignDiscipline.INTERIOR_DESIGN: ["fabric_samples", "measuring_tape", "mood_board"],
    DesignDiscipline.POTTERY_SCULPTURE: ["clay", "glaze", "sculpting_wheel"],
    DesignDiscipline.PHOTOGRAPHY: ["camera", "prime_lens", "tripod"],
    DesignDiscipline.FASHION_CRAFT: ["fabric", "sewing_kit", "pattern_paper"],
}

DISCIPLINE_BASE_VALUE: dict[DesignDiscipline, float] = {
    DesignDiscipline.GRAPHIC_DESIGN: 90.0,
    DesignDiscipline.PAINTING: 120.0,
    DesignDiscipline.SKETCHING: 55.0,
    DesignDiscipline.ARCHITECTURE: 220.0,
    DesignDiscipline.INTERIOR_DESIGN: 170.0,
    DesignDiscipline.POTTERY_SCULPTURE: 110.0,
    DesignDiscipline.PHOTOGRAPHY: 85.0,
    DesignDiscipline.FASHION_CRAFT: 130.0,
}


@dataclass
class ArtworkProject:
    """Completed visual design or fine-art portfolio item."""

    project_id: str
    title_fa: str
    title_en: str
    discipline: DesignDiscipline
    color_harmony: float
    composition: float
    technique: float
    materials: list[str]
    quality_score: float
    quality_tier: QualityTier
    estimated_value: float
    accessibility_desc_fa: str
    accessibility_desc_en: str
    exhibited: bool = False
    sold: bool = False
    commission_id: str | None = None

    def describe(self, lang: str = "fa") -> str:
        return localized(self.accessibility_desc_fa, self.accessibility_desc_en, lang)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "discipline": self.discipline.value,
            "color_harmony": round(self.color_harmony, 2),
            "composition": round(self.composition, 2),
            "technique": round(self.technique, 2),
            "materials": list(self.materials),
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "estimated_value": round(self.estimated_value, 2),
            "accessibility_desc_fa": self.accessibility_desc_fa,
            "accessibility_desc_en": self.accessibility_desc_en,
            "exhibited": self.exhibited,
            "sold": self.sold,
            "commission_id": self.commission_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ArtworkProject":
        return cls(
            project_id=str(data["project_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            discipline=DesignDiscipline(data["discipline"]),
            color_harmony=float(data["color_harmony"]),
            composition=float(data["composition"]),
            technique=float(data["technique"]),
            materials=[str(m) for m in data.get("materials", [])],
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            estimated_value=float(data["estimated_value"]),
            accessibility_desc_fa=str(data.get("accessibility_desc_fa", "")),
            accessibility_desc_en=str(data.get("accessibility_desc_en", "")),
            exhibited=bool(data.get("exhibited", False)),
            sold=bool(data.get("sold", False)),
            commission_id=data.get("commission_id"),
        )


@dataclass
class ClientCommission:
    """Freelance design/art client commission."""

    commission_id: str
    client_name_fa: str
    client_name_en: str
    discipline: DesignDiscipline
    min_quality: float
    payout: float
    accepted: bool = False
    completed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "commission_id": self.commission_id,
            "client_name_fa": self.client_name_fa,
            "client_name_en": self.client_name_en,
            "discipline": self.discipline.value,
            "min_quality": round(self.min_quality, 2),
            "payout": round(self.payout, 2),
            "accepted": self.accepted,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ClientCommission":
        return cls(
            commission_id=str(data["commission_id"]),
            client_name_fa=str(data["client_name_fa"]),
            client_name_en=str(data["client_name_en"]),
            discipline=DesignDiscipline(data["discipline"]),
            min_quality=float(data["min_quality"]),
            payout=float(data["payout"]),
            accepted=bool(data.get("accepted", False)),
            completed=bool(data.get("completed", False)),
        )


@dataclass
class Exhibition:
    """Gallery exhibition featuring portfolio artworks."""

    exhibition_id: str
    title_fa: str
    title_en: str
    venue_fa: str
    venue_en: str
    artwork_ids: list[str]
    attendance: int
    reputation_gain: float
    ticket_revenue: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "exhibition_id": self.exhibition_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "venue_fa": self.venue_fa,
            "venue_en": self.venue_en,
            "artwork_ids": list(self.artwork_ids),
            "attendance": self.attendance,
            "reputation_gain": round(self.reputation_gain, 2),
            "ticket_revenue": round(self.ticket_revenue, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Exhibition":
        return cls(
            exhibition_id=str(data["exhibition_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            venue_fa=str(data["venue_fa"]),
            venue_en=str(data["venue_en"]),
            artwork_ids=[str(a) for a in data.get("artwork_ids", [])],
            attendance=int(data["attendance"]),
            reputation_gain=float(data["reputation_gain"]),
            ticket_revenue=float(data["ticket_revenue"]),
        )


class DesignSystem:
    """Manages visual art & design projects, portfolio, exhibitions, and freelance commissions."""

    def __init__(
        self,
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> None:
        self.rng = rng or random.Random(43)
        self.announcements = announcements or AnnouncementBuffer()
        self.skill = SkillProgress("design", "طراحی و هنرهای تجسمی", "Visual Design & Arts")
        self.portfolio: list[ArtworkProject] = []
        self.commissions: list[ClientCommission] = []
        self.exhibitions: list[Exhibition] = []
        self.reputation: float = 0.0
        self.total_earnings: float = 0.0
        self._proj_counter: int = 0
        self._comm_counter: int = 0
        self._exh_counter: int = 0

    def create_project(
        self,
        title_fa: str,
        title_en: str,
        discipline: DesignDiscipline,
        *,
        color_harmony: float | None = None,
        composition: float | None = None,
        technique: float | None = None,
        inspiration_bonus: float = 0.0,
        materials: list[str] | None = None,
        visual_note_fa: str = "",
        visual_note_en: str = "",
    ) -> tuple[ArtworkProject, dict[str, Any]]:
        """Create a design/art project with accessible bilingual descriptions."""
        skill_base = 42.0 + min(42.0, self.skill.level * 1.8) + inspiration_bonus * 0.25
        ch = clamp(skill_base + self.rng.uniform(-10.0, 12.0) if color_harmony is None else color_harmony)
        comp = clamp(skill_base + self.rng.uniform(-10.0, 12.0) if composition is None else composition)
        tech = clamp(skill_base + self.rng.uniform(-10.0, 12.0) if technique is None else technique)

        quality = clamp(ch * 0.3 + comp * 0.35 + tech * 0.35)
        tier = score_to_quality_tier(quality)
        base_val = DISCIPLINE_BASE_VALUE[discipline]
        est_value = round(base_val * (0.45 + (quality / 100.0) * 1.65 + self.reputation * 0.005), 2)
        used_materials = list(materials) if materials is not None else list(DISCIPLINE_MATERIALS[discipline])

        self._proj_counter += 1
        desc_fa = (
            f"اثر «{title_fa}» در رشته {discipline.label('fa')}. "
            f"هارمونی رنگ {ch:.0f}، ترکیب‌بندی {comp:.0f}، تکنیک {tech:.0f}. "
            f"کیفیت کلی {quality:.0f} از ۱۰۰ ({tier.label('fa')}). "
            f"{visual_note_fa or 'با ابزارهای ' + '، '.join(used_materials) + ' خلق شده است.'}"
        )
        desc_en = (
            f"Artwork '{title_en}' in {discipline.label('en')}. "
            f"Color harmony {ch:.0f}, composition {comp:.0f}, technique {tech:.0f}. "
            f"Overall quality {quality:.0f}/100 ({tier.label('en')}). "
            f"{visual_note_en or 'Created using ' + ', '.join(used_materials) + '.'}"
        )

        project = ArtworkProject(
            project_id=f"art_{self._proj_counter}",
            title_fa=title_fa,
            title_en=title_en,
            discipline=discipline,
            color_harmony=ch,
            composition=comp,
            technique=tech,
            materials=used_materials,
            quality_score=quality,
            quality_tier=tier,
            estimated_value=est_value,
            accessibility_desc_fa=desc_fa,
            accessibility_desc_en=desc_en,
        )
        self.portfolio.append(project)

        xp_info = self.skill.add_xp(18.0 + quality * 0.25)
        self.announcements.emit(
            f"اثر «{title_fa}» در پورتفولیو ثبت شد. کیفیت: {quality:.0f} از ۱۰۰ ({tier.label('fa')}).",
            f"Added '{title_en}' to portfolio. Quality: {quality:.0f}/100 ({tier.label('en')}).",
            politeness="assertive" if tier == QualityTier.MASTERWORK else "polite",
            category="design",
            metadata={"project_id": project.project_id},
        )
        if xp_info["leveled_up"]:
            self.announcements.emit(
                f"تبریک! مهارت طراحی شما به سطح {xp_info['new_level']} رسید.",
                f"Level up! Visual design reached level {xp_info['new_level']}.",
                politeness="assertive",
                category="skill",
            )
        return project, xp_info

    def generate_commission(
        self,
        discipline: DesignDiscipline | None = None,
    ) -> ClientCommission:
        """Create a deterministic freelance commission offer."""
        disc = discipline or self.rng.choice(list(DesignDiscipline))
        clients = [
            ("گالری مهر", "Mehr Gallery"),
            ("استودیو باران", "Baran Studio"),
            ("انتشارات افق", "Ofogh Publishing"),
            ("معماری پارسه", "Parseh Architecture"),
            ("خانه مد سپهر", "Sepehr Fashion House"),
        ]
        name_fa, name_en = self.rng.choice(clients)
        min_q = clamp(35.0 + self.skill.level * 0.9 + self.rng.uniform(-5.0, 10.0), 25.0, 90.0)
        payout = round(DISCIPLINE_BASE_VALUE[disc] * (1.25 + min_q / 100.0), 2)
        self._comm_counter += 1
        comm = ClientCommission(
            commission_id=f"comm_{self._comm_counter}",
            client_name_fa=name_fa,
            client_name_en=name_en,
            discipline=disc,
            min_quality=round(min_q, 1),
            payout=payout,
        )
        self.commissions.append(comm)
        self.announcements.emit(
            f"سفارش جدید از {name_fa} برای {disc.label('fa')} با دستمزد {payout:.0f}.",
            f"New {disc.label('en')} commission from {name_en} paying {payout:.0f}.",
            politeness="polite",
            category="design",
        )
        return comm

    def deliver_commission(self, commission_id: str, project_id: str) -> dict[str, Any]:
        """Deliver a portfolio artwork to satisfy a client commission."""
        comm = self._find_commission(commission_id)
        art = self._find_project(project_id)
        if comm.completed:
            raise ValueError(f"Commission {commission_id} already completed.")
        if art.discipline != comm.discipline:
            raise ValueError("Artwork discipline does not match commission.")
        accepted = art.quality_score >= comm.min_quality
        comm.accepted = True
        comm.completed = True
        art.commission_id = comm.commission_id
        art.sold = True
        if accepted:
            bonus = 1.15 if art.quality_score >= comm.min_quality + 15 else 1.0
            payout = round(comm.payout * bonus, 2)
            rep_gain = 6.0 if bonus > 1.0 else 3.5
        else:
            payout = round(comm.payout * 0.35, 2)
            rep_gain = -1.5
        self.total_earnings = round(self.total_earnings + payout, 2)
        self.reputation = clamp(self.reputation + rep_gain, 0.0, 100.0)
        self.announcements.emit(
            f"سفارش {comm.client_name_fa} تحویل شد. درآمد: {payout:.0f}.",
            f"Delivered commission to {comm.client_name_en}. Payout: {payout:.0f}.",
            politeness="polite",
            category="design",
        )
        return {
            "commission_id": commission_id,
            "accepted": accepted,
            "payout": payout,
            "reputation_gain": rep_gain,
        }

    def host_exhibition(
        self,
        title_fa: str,
        title_en: str,
        artwork_ids: list[str],
        *,
        venue_fa: str = "نگارخانه پارادایس",
        venue_en: str = "Paradise Gallery",
    ) -> Exhibition:
        """Host a gallery exhibition displaying selected portfolio works."""
        if not artwork_ids:
            raise ValueError("At least one artwork is required for an exhibition.")
        selected = [self._find_project(aid) for aid in artwork_ids]
        avg_quality = sum(a.quality_score for a in selected) / len(selected)
        attendance = int(15 + len(selected) * 12 + avg_quality * 0.9 + self.reputation * 1.4)
        rep_gain = round(clamp(4.0 + avg_quality * 0.08 + len(selected) * 1.2, 2.0, 22.0), 2)
        revenue = round(attendance * (6.5 + avg_quality * 0.06), 2)
        for art in selected:
            art.exhibited = True
        self.reputation = clamp(self.reputation + rep_gain, 0.0, 100.0)
        self.total_earnings = round(self.total_earnings + revenue, 2)
        self._exh_counter += 1
        exh = Exhibition(
            exhibition_id=f"exh_{self._exh_counter}",
            title_fa=title_fa,
            title_en=title_en,
            venue_fa=venue_fa,
            venue_en=venue_en,
            artwork_ids=list(artwork_ids),
            attendance=attendance,
            reputation_gain=rep_gain,
            ticket_revenue=revenue,
        )
        self.exhibitions.append(exh)
        self.announcements.emit(
            f"نمایشگاه «{title_fa}» با حضور {attendance} بازدیدکننده برگزار شد؛ درآمد بلیت {revenue:.0f}.",
            f"Exhibition '{title_en}' drew {attendance} visitors; ticket revenue {revenue:.0f}.",
            politeness="assertive",
            category="design",
        )
        return exh

    def sell_artwork(self, project_id: str) -> float:
        """Sell a portfolio artwork directly."""
        art = self._find_project(project_id)
        if art.sold:
            raise ValueError(f"Artwork {project_id} already sold.")
        art.sold = True
        payout = round(art.estimated_value, 2)
        self.total_earnings = round(self.total_earnings + payout, 2)
        self.announcements.emit(
            f"اثر «{art.title_fa}» به مبلغ {payout:.0f} فروخته شد.",
            f"Sold artwork '{art.title_en}' for {payout:.0f}.",
            politeness="polite",
            category="design",
        )
        return payout

    def describe_artwork(self, project_id: str, lang: str = "fa") -> str:
        return self._find_project(project_id).describe(lang)

    def _find_project(self, project_id: str) -> ArtworkProject:
        for art in self.portfolio:
            if art.project_id == project_id:
                return art
        raise KeyError(f"Artwork not found: {project_id}")

    def _find_commission(self, commission_id: str) -> ClientCommission:
        for c in self.commissions:
            if c.commission_id == commission_id:
                return c
        raise KeyError(f"Commission not found: {commission_id}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill.to_dict(),
            "portfolio": [p.to_dict() for p in self.portfolio],
            "commissions": [c.to_dict() for c in self.commissions],
            "exhibitions": [e.to_dict() for e in self.exhibitions],
            "reputation": round(self.reputation, 2),
            "total_earnings": round(self.total_earnings, 2),
            "proj_counter": self._proj_counter,
            "comm_counter": self._comm_counter,
            "exh_counter": self._exh_counter,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> "DesignSystem":
        sys = cls(rng=rng, announcements=announcements)
        if "skill" in data:
            sys.skill = SkillProgress.from_dict(data["skill"])
        sys.portfolio = [ArtworkProject.from_dict(p) for p in data.get("portfolio", [])]
        sys.commissions = [ClientCommission.from_dict(c) for c in data.get("commissions", [])]
        sys.exhibitions = [Exhibition.from_dict(e) for e in data.get("exhibitions", [])]
        sys.reputation = float(data.get("reputation", 0.0))
        sys.total_earnings = float(data.get("total_earnings", 0.0))
        sys._proj_counter = int(data.get("proj_counter", len(sys.portfolio)))
        sys._comm_counter = int(data.get("comm_counter", len(sys.commissions)))
        sys._exh_counter = int(data.get("exh_counter", len(sys.exhibitions)))
        return sys
