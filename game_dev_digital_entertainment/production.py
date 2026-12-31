"""Section C: Game Production Lifecycle — 17 Stages.

Stages in exact order:
1. concept_idea
2. genre_selection
3. team_assembly
4. gdd (Product Design Doc)
5. budget (Decimal)
6. production_schedule
7. prototype
8. content_creation
9. alpha_beta_build
10. qa_testing
11. bug_fixing
12. release_candidate
13. launch_release
14. marketing
15. feedback_collection
16. patch_update
17. dlc_expansion_pack
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .core import D, d_from_str, d_to_str

PRODUCTION_STAGES: Tuple[str, ...] = (
    "concept_idea",
    "genre_selection",
    "team_assembly",
    "gdd",
    "budget",
    "production_schedule",
    "prototype",
    "content_creation",
    "alpha_beta_build",
    "qa_testing",
    "bug_fixing",
    "release_candidate",
    "launch_release",
    "marketing",
    "feedback_collection",
    "patch_update",
    "dlc_expansion_pack",
)

STAGE_LABELS: Dict[str, Dict[str, str]] = {
    "concept_idea": {"en": "Concept / Idea", "fa": "ایده و کانسپت"},
    "genre_selection": {"en": "Genre Selection", "fa": "انتخاب ژانر"},
    "team_assembly": {"en": "Team Assembly", "fa": "تشکیل تیم"},
    "gdd": {"en": "Product Design Doc (GDD)", "fa": "سند طراحی بازی (GDD)"},
    "budget": {"en": "Budget", "fa": "بودجه‌بندی"},
    "production_schedule": {"en": "Production Schedule", "fa": "زمان‌بندی تولید"},
    "prototype": {"en": "Prototype", "fa": "نمونه اولیه"},
    "content_creation": {"en": "Content Creation", "fa": "تولید محتوا"},
    "alpha_beta_build": {"en": "Alpha / Beta Build", "fa": "نسخه آلفا / بتا"},
    "qa_testing": {"en": "QA Testing", "fa": "آزمون کیفیت (QA)"},
    "bug_fixing": {"en": "Bug Fixing", "fa": "رفع باگ‌ها"},
    "release_candidate": {"en": "Release Candidate", "fa": "کاندیدای انتشار"},
    "launch_release": {"en": "Launch / Release", "fa": "انتشار رسمی"},
    "marketing": {"en": "Marketing", "fa": "بازاریابی"},
    "feedback_collection": {"en": "Feedback Collection", "fa": "جمع‌آوری بازخورد"},
    "patch_update": {"en": "Patch / Update", "fa": "پچ و به‌روزرسانی"},
    "dlc_expansion_pack": {"en": "DLC / Expansion Pack", "fa": "بسته الحاقی (DLC)"},
}


@dataclass
class StageRecord:
    """Completion record for a single production lifecycle stage."""

    stage_id: str
    completed: bool = False
    cost: Decimal = field(default_factory=lambda: D("0.00"))
    notes: str = ""
    quality_delta: int = 0
    bugs_found: int = 0
    bugs_fixed: int = 0

    def __post_init__(self) -> None:
        self.cost = D(self.cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage_id": self.stage_id,
            "completed": self.completed,
            "cost": d_to_str(self.cost),
            "notes": self.notes,
            "quality_delta": self.quality_delta,
            "bugs_found": self.bugs_found,
            "bugs_fixed": self.bugs_fixed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StageRecord":
        return cls(
            stage_id=data["stage_id"],
            completed=bool(data.get("completed", False)),
            cost=d_from_str(data.get("cost", "0.00")),
            notes=data.get("notes", ""),
            quality_delta=int(data.get("quality_delta", 0)),
            bugs_found=int(data.get("bugs_found", 0)),
            bugs_fixed=int(data.get("bugs_fixed", 0)),
        )


@dataclass
class GameProject:
    """Tracks a fictional game through all 17 production stages."""

    project_id: str
    title: str
    studio_id: str
    genre: str
    planned_budget: Decimal
    schedule_months: int = 12
    assigned_team_ids: List[str] = field(default_factory=list)
    gdd_summary: str = ""
    quality_score: int = 50  # 0..100
    open_bugs: int = 0
    fixed_bugs: int = 0
    version: str = "0.1.0"
    dlc_titles: List[str] = field(default_factory=list)
    feedback_notes: List[str] = field(default_factory=list)
    current_stage_index: int = 0
    stages: Dict[str, StageRecord] = field(
        default_factory=lambda: {sid: StageRecord(stage_id=sid) for sid in PRODUCTION_STAGES}
    )

    def __post_init__(self) -> None:
        self.planned_budget = D(self.planned_budget)
        for sid in PRODUCTION_STAGES:
            self.stages.setdefault(sid, StageRecord(stage_id=sid))

    def total_spent(self) -> Decimal:
        total = Decimal("0.00")
        for rec in self.stages.values():
            total += rec.cost
        return D(total)

    def remaining_budget(self) -> Decimal:
        return D(self.planned_budget - self.total_spent())

    def completed_stages(self) -> List[str]:
        return [sid for sid in PRODUCTION_STAGES if self.stages[sid].completed]

    def is_released(self) -> bool:
        return self.stages["launch_release"].completed

    def is_complete_lifecycle(self) -> bool:
        return all(self.stages[sid].completed for sid in PRODUCTION_STAGES)

    def complete_stage(
        self,
        stage_id: str,
        cost: Decimal = Decimal("0.00"),
        notes: str = "",
        quality_delta: int = 2,
        bugs_found: int = 0,
        bugs_fixed: int = 0,
    ) -> StageRecord:
        if stage_id not in self.stages:
            raise ValueError(f"Unknown production stage: {stage_id!r}")
        rec = self.stages[stage_id]
        rec.completed = True
        rec.cost = D(rec.cost + D(cost))
        if notes:
            rec.notes = notes
        rec.quality_delta += quality_delta
        rec.bugs_found += bugs_found
        rec.bugs_fixed += bugs_fixed

        self.open_bugs = max(0, self.open_bugs + bugs_found - bugs_fixed)
        self.fixed_bugs += bugs_fixed
        self.quality_score = max(0, min(100, self.quality_score + quality_delta))

        stage_idx = PRODUCTION_STAGES.index(stage_id)
        if stage_idx >= self.current_stage_index:
            self.current_stage_index = min(stage_idx + 1, len(PRODUCTION_STAGES) - 1)

        if stage_id == "launch_release":
            self.version = "1.0.0"
        elif stage_id == "patch_update":
            self.version = "1.1.0"
        elif stage_id == "dlc_expansion_pack":
            self.version = "1.2.0-dlc"

        if stage_id == "feedback_collection" and notes:
            self.feedback_notes.append(notes)
        if stage_id == "dlc_expansion_pack" and notes:
            self.dlc_titles.append(notes)

        return rec

    def advance_next_stage(
        self,
        cost: Decimal = Decimal("0.00"),
        notes: str = "",
        quality_delta: int = 2,
        bugs_found: int = 0,
        bugs_fixed: int = 0,
    ) -> StageRecord:
        for sid in PRODUCTION_STAGES:
            if not self.stages[sid].completed:
                return self.complete_stage(
                    sid,
                    cost=cost,
                    notes=notes,
                    quality_delta=quality_delta,
                    bugs_found=bugs_found,
                    bugs_fixed=bugs_fixed,
                )
        raise RuntimeError("All 17 production stages are already completed.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title": self.title,
            "studio_id": self.studio_id,
            "genre": self.genre,
            "planned_budget": d_to_str(self.planned_budget),
            "schedule_months": self.schedule_months,
            "assigned_team_ids": list(self.assigned_team_ids),
            "gdd_summary": self.gdd_summary,
            "quality_score": self.quality_score,
            "open_bugs": self.open_bugs,
            "fixed_bugs": self.fixed_bugs,
            "version": self.version,
            "dlc_titles": list(self.dlc_titles),
            "feedback_notes": list(self.feedback_notes),
            "current_stage_index": self.current_stage_index,
            "stages": {sid: rec.to_dict() for sid, rec in self.stages.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameProject":
        proj = cls(
            project_id=data["project_id"],
            title=data["title"],
            studio_id=data["studio_id"],
            genre=data["genre"],
            planned_budget=d_from_str(data["planned_budget"]),
            schedule_months=int(data.get("schedule_months", 12)),
            assigned_team_ids=list(data.get("assigned_team_ids", [])),
            gdd_summary=data.get("gdd_summary", ""),
            quality_score=int(data.get("quality_score", 50)),
            open_bugs=int(data.get("open_bugs", 0)),
            fixed_bugs=int(data.get("fixed_bugs", 0)),
            version=data.get("version", "0.1.0"),
            dlc_titles=list(data.get("dlc_titles", [])),
            feedback_notes=list(data.get("feedback_notes", [])),
            current_stage_index=int(data.get("current_stage_index", 0)),
            stages={
                sid: StageRecord.from_dict(rec)
                for sid, rec in data.get("stages", {}).items()
            },
        )
        return proj
