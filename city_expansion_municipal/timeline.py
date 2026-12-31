"""Section H: Development Timeline, Resource-Bound Guard & Offline Persistence Away-Report."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .types import (
    D,
    LocalizedText,
    ResourcePool,
    money,
    parse_iso_date,
    quantize_pct,
)


class ExecutionStage(str, Enum):
    PLANNING = "planning"
    TENDERING = "tendering"
    MOBILIZATION = "mobilization"
    CONSTRUCTION = "construction"
    INSPECTION = "inspection"
    COMPLETION = "completion"
    OPENING_CEREMONY = "opening_ceremony"


class ResourceBoundError(RuntimeError):
    """Raised when attempting unrealistic development without budget, materials, or workforce."""


class ResourceBoundGuard:
    """Enforces bounded municipal budget, materials, and workforce before project execution."""

    @staticmethod
    def validate_and_reserve(
        pool: ResourcePool,
        required_budget: Decimal,
        required_materials: Optional[Dict[str, int]] = None,
        required_workforce: int = 0,
        project_label: str = "project",
    ) -> None:
        ok, missing = pool.can_afford(required_budget, required_materials, required_workforce)
        if not ok:
            raise ResourceBoundError(
                f"Resource-bound guard blocked '{project_label}': missing {', '.join(missing)}"
            )
        pool.consume(required_budget, required_materials, required_workforce)


@dataclass
class TimelineEntry:
    entry_id: str
    project_id: str
    neighborhood_id: str
    stage: ExecutionStage
    start_date: date
    planned_end_date: date
    actual_end_date: Optional[date] = None
    delay_days: int = 0
    opening_ceremony_held: bool = False
    progress_pct: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.progress_pct = quantize_pct(self.progress_pct)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "project_id": self.project_id,
            "neighborhood_id": self.neighborhood_id,
            "stage": self.stage.value,
            "start_date": self.start_date.isoformat(),
            "planned_end_date": self.planned_end_date.isoformat(),
            "actual_end_date": self.actual_end_date.isoformat() if self.actual_end_date else None,
            "delay_days": self.delay_days,
            "opening_ceremony_held": self.opening_ceremony_held,
            "progress_pct": decimal_to_str(self.progress_pct),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TimelineEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            project_id=str(data["project_id"]),
            neighborhood_id=str(data["neighborhood_id"]),
            stage=ExecutionStage(data["stage"]),
            start_date=parse_iso_date(data["start_date"]),
            planned_end_date=parse_iso_date(data["planned_end_date"]),
            actual_end_date=parse_iso_date(data["actual_end_date"]) if data.get("actual_end_date") else None,
            delay_days=int(data.get("delay_days", 0)),
            opening_ceremony_held=bool(data.get("opening_ceremony_held", False)),
            progress_pct=quantize_pct(data.get("progress_pct", "0.00")),
        )


def decimal_to_str(val: Decimal) -> str:
    return format(val, "f")


@dataclass
class ChangeLogEntry:
    event_date: date
    neighborhood_id: str
    category: str
    message: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_date": self.event_date.isoformat(),
            "neighborhood_id": self.neighborhood_id,
            "category": self.category,
            "message": self.message.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChangeLogEntry":
        return cls(
            event_date=parse_iso_date(data["event_date"]),
            neighborhood_id=str(data["neighborhood_id"]),
            category=str(data["category"]),
            message=LocalizedText.from_dict(data["message"]),
        )


@dataclass
class AwayPeriodReport:
    """Bilingual summary of offline development progress while player was away."""

    from_date: date
    to_date: date
    days_elapsed: int
    projects_advanced: int
    projects_completed: int
    delayed_projects: int
    summary: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "from_date": self.from_date.isoformat(),
            "to_date": self.to_date.isoformat(),
            "days_elapsed": self.days_elapsed,
            "projects_advanced": self.projects_advanced,
            "projects_completed": self.projects_completed,
            "delayed_projects": self.delayed_projects,
            "summary": self.summary.to_dict(),
        }


class DevelopmentTimeline:
    """Tracks project timelines, delays, opening ceremonies, change logs & away catch-up."""

    def __init__(self, current_date: date) -> None:
        self.current_date = current_date
        self.entries: Dict[str, TimelineEntry] = {}
        self.change_log: List[ChangeLogEntry] = []

    def add_entry(self, entry: TimelineEntry) -> TimelineEntry:
        self.entries[entry.entry_id] = entry
        return entry

    def record_delay(
        self,
        entry_id: str,
        delay_days: int,
        reason: LocalizedText,
    ) -> TimelineEntry:
        entry = self.entries[entry_id]
        entry.delay_days += max(0, delay_days)
        entry.planned_end_date = entry.planned_end_date + timedelta(days=max(0, delay_days))
        self.change_log.append(
            ChangeLogEntry(
                event_date=self.current_date,
                neighborhood_id=entry.neighborhood_id,
                category="delay",
                message=reason,
            )
        )
        return entry

    def hold_opening_ceremony(self, entry_id: str, ceremony_date: date, title: LocalizedText) -> TimelineEntry:
        entry = self.entries[entry_id]
        entry.stage = ExecutionStage.OPENING_CEREMONY
        entry.progress_pct = Decimal("100.00")
        entry.actual_end_date = ceremony_date
        entry.opening_ceremony_held = True
        self.change_log.append(
            ChangeLogEntry(
                event_date=ceremony_date,
                neighborhood_id=entry.neighborhood_id,
                category="opening",
                message=LocalizedText(
                    en=f"Opening ceremony held for {title.en}.",
                    fa=f"مراسم افتتاح {title.fa} برگزار شد.",
                ),
            )
        )
        return entry

    def advance_offline(self, new_date: date) -> AwayPeriodReport:
        """Simulate elapsed offline days and return a bilingual away-period report."""
        from_d = self.current_date
        days = max(0, (new_date - from_d).days)
        self.current_date = new_date
        advanced = 0
        completed = 0
        delayed = 0

        for entry in self.entries.values():
            if entry.progress_pct >= Decimal("100.00"):
                continue
            if entry.delay_days > 0:
                delayed += 1
            total_span = max(1, (entry.planned_end_date - entry.start_date).days)
            if days > 0:
                step = quantize_pct((D(days) / D(total_span)) * D("100"))
                entry.progress_pct = quantize_pct(min(D("100.00"), entry.progress_pct + step))
                advanced += 1
                if entry.progress_pct >= Decimal("100.00"):
                    entry.stage = ExecutionStage.COMPLETION
                    entry.actual_end_date = new_date
                    completed += 1
                    self.change_log.append(
                        ChangeLogEntry(
                            event_date=new_date,
                            neighborhood_id=entry.neighborhood_id,
                            category="completion",
                            message=LocalizedText(
                                en=f"Project {entry.project_id} completed during away period.",
                                fa=f"پروژه {entry.project_id} در مدت غیبت تکمیل شد.",
                            ),
                        )
                    )
                elif entry.stage in (ExecutionStage.PLANNING, ExecutionStage.TENDERING, ExecutionStage.MOBILIZATION):
                    entry.stage = ExecutionStage.CONSTRUCTION

        summary = LocalizedText(
            en=(
                f"Away {days} day(s) ({from_d.isoformat()} to {new_date.isoformat()}): "
                f"{advanced} project(s) advanced, {completed} completed, {delayed} delayed."
            ),
            fa=(
                f"مدت غیبت {days} روز ({from_d.isoformat()} تا {new_date.isoformat()}): "
                f"{advanced} پروژه پیشرفت کرد، {completed} تکمیل شد، {delayed} دارای تأخیر."
            ),
        )
        return AwayPeriodReport(
            from_date=from_d,
            to_date=new_date,
            days_elapsed=days,
            projects_advanced=advanced,
            projects_completed=completed,
            delayed_projects=delayed,
            summary=summary,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_date": self.current_date.isoformat(),
            "entries": {k: v.to_dict() for k, v in self.entries.items()},
            "change_log": [e.to_dict() for e in self.change_log],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DevelopmentTimeline":
        tl = cls(current_date=parse_iso_date(data["current_date"]))
        tl.entries = {k: TimelineEntry.from_dict(v) for k, v in data.get("entries", {}).items()}
        tl.change_log = [ChangeLogEntry.from_dict(e) for e in data.get("change_log", [])]
        return tl
