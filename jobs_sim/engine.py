"""Tick and action-based job simulator engine for Life in Paradise."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .announcements import (
    announce_shift_end,
    announce_shift_start,
    announce_task,
    announce_task_result,
    live_event,
)
from .catalog import CAREER_CATALOG, CareerDefinition, JobTaskTemplate, get_career

SCHEMA_VERSION = 1


@dataclass
class CareerProgress:
    xp: int = 0
    level: int = 1
    reputation: float = 50.0  # 0 to 100
    shifts_completed: int = 0
    total_earnings: float = 0.0

    def add_xp(self, amount: int) -> bool:
        self.xp += max(0, amount)
        leveled = False
        while self.xp >= self.xp_for_next_level():
            self.xp -= self.xp_for_next_level()
            self.level += 1
            leveled = True
        return leveled

    def xp_for_next_level(self) -> int:
        return 100 + (self.level - 1) * 50

    def to_dict(self) -> Dict[str, Any]:
        return {
            "xp": self.xp,
            "level": self.level,
            "reputation": round(self.reputation, 2),
            "shifts_completed": self.shifts_completed,
            "total_earnings": round(self.total_earnings, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CareerProgress":
        return cls(
            xp=int(data.get("xp", 0)),
            level=int(data.get("level", 1)),
            reputation=float(data.get("reputation", 50.0)),
            shifts_completed=int(data.get("shifts_completed", 0)),
            total_earnings=float(data.get("total_earnings", 0.0)),
        )


@dataclass
class ShiftState:
    career_id: str
    hours_elapsed: float = 0.0
    tasks_completed: int = 0
    task_pay: float = 0.0
    xp_earned: int = 0
    current_task_id: Optional[str] = None
    active: bool = True
    log: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "career_id": self.career_id,
            "hours_elapsed": round(self.hours_elapsed, 2),
            "tasks_completed": self.tasks_completed,
            "task_pay": round(self.task_pay, 2),
            "xp_earned": self.xp_earned,
            "current_task_id": self.current_task_id,
            "active": self.active,
            "log": list(self.log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShiftState":
        return cls(
            career_id=str(data["career_id"]),
            hours_elapsed=float(data.get("hours_elapsed", 0.0)),
            tasks_completed=int(data.get("tasks_completed", 0)),
            task_pay=float(data.get("task_pay", 0.0)),
            xp_earned=int(data.get("xp_earned", 0)),
            current_task_id=data.get("current_task_id"),
            active=bool(data.get("active", True)),
            log=list(data.get("log", [])),
        )


def _extract_weather_time_modifiers(weather_time: Optional[Any], career: CareerDefinition) -> Dict[str, float]:
    """Read optional weather_time.WeatherTimeManager snapshot without hard import coupling."""
    if weather_time is None:
        return {"stress_mult": 1.0, "energy_mult": 1.0, "pay_mult": 1.0}

    stress_mult = 1.0
    energy_mult = 1.0
    pay_mult = 1.0

    try:
        snap = weather_time.get_snapshot(include_announcement=False)
        mods = snap.get("modifiers", {})
        time_info = snap.get("time", {})

        comfort = float(mods.get("outdoor_comfort_score", 80))
        if career.outdoor and comfort < 45:
            stress_mult *= 1.35
            energy_mult *= 1.25
            pay_mult *= 1.15  # hazard/weather allowance

        if time_info.get("is_rush_hour") and career.career_id in ("transit_driver", "shopkeeper", "chef"):
            stress_mult *= 1.20
            pay_mult *= 1.10

        if not time_info.get("is_daylight", True):
            pay_mult *= 1.12  # night shift differential
    except Exception:
        return {"stress_mult": 1.0, "energy_mult": 1.0, "pay_mult": 1.0}

    return {"stress_mult": stress_mult, "energy_mult": energy_mult, "pay_mult": pay_mult}


class JobSimulator:
    """Interactive job shift simulator with weather/time hooks and JSON persistence."""

    def __init__(
        self,
        energy: float = 100.0,
        stress: float = 10.0,
        balance: float = 0.0,
        seed: Optional[int] = None,
    ) -> None:
        self._rng = random.Random(seed)
        self.energy = max(0.0, min(100.0, float(energy)))
        self.stress = max(0.0, min(100.0, float(stress)))
        self.balance = float(balance)
        self.progress: Dict[str, CareerProgress] = {
            cid: CareerProgress() for cid in CAREER_CATALOG
        }
        self.active_shift: Optional[ShiftState] = None

    @staticmethod
    def list_careers(lang: str = "fa") -> List[Dict[str, Any]]:
        return [
            {
                "career_id": c.career_id,
                "name": c.name_fa if lang == "fa" else c.name_en,
                "hourly_base_pay": c.hourly_base_pay,
                "shift_hours": c.shift_hours,
                "outdoor": c.outdoor,
            }
            for c in CAREER_CATALOG.values()
        ]

    def get_progress(self, career_id: str) -> CareerProgress:
        career = get_career(career_id)
        if career.career_id not in self.progress:
            self.progress[career.career_id] = CareerProgress()
        return self.progress[career.career_id]

    def _find_task(self, career: CareerDefinition, task_id: Optional[str]) -> JobTaskTemplate:
        if task_id:
            for t in career.tasks:
                if t.task_id == task_id:
                    return t
        return self._rng.choice(career.tasks)

    def start_shift(self, career_id: str, lang: str = "fa") -> Dict[str, Any]:
        if self.active_shift and self.active_shift.active:
            raise RuntimeError("A shift is already active. End it before starting another.")
        if self.energy < 15.0:
            msg = (
                "انرژی شما برای شروع شیفت کافی نیست. ابتدا استراحت کنید."
                if lang == "fa"
                else "Not enough energy to start a shift. Rest first."
            )
            return {"started": False, "announcement": live_event(msg, lang=lang, priority="assertive")}

        career = get_career(career_id)
        prog = self.get_progress(career.career_id)
        first_task = self._rng.choice(career.tasks)

        self.active_shift = ShiftState(
            career_id=career.career_id,
            current_task_id=first_task.task_id,
        )
        return {
            "started": True,
            "career_id": career.career_id,
            "current_task": {
                "task_id": first_task.task_id,
                "title": first_task.title_fa if lang == "fa" else first_task.title_en,
                "is_emergency": first_task.is_emergency,
            },
            "announcement": announce_shift_start(career, prog.level, lang=lang),
            "task_announcement": announce_task(first_task, lang=lang),
        }

    def tick_shift(
        self,
        hours: float = 1.0,
        weather_time: Optional[Any] = None,
        lang: str = "fa",
    ) -> Dict[str, Any]:
        if not self.active_shift or not self.active_shift.active:
            raise RuntimeError("No active shift.")
        if hours <= 0:
            raise ValueError("hours must be > 0")

        career = get_career(self.active_shift.career_id)
        mods = _extract_weather_time_modifiers(weather_time, career)

        self.active_shift.hours_elapsed += hours
        self.energy = max(0.0, self.energy - career.energy_burn_per_hour * hours * mods["energy_mult"])
        self.stress = min(100.0, self.stress + career.stress_gain_per_hour * hours * mods["stress_mult"])

        next_task = self._rng.choice(career.tasks)
        self.active_shift.current_task_id = next_task.task_id
        auto_end = self.active_shift.hours_elapsed >= career.shift_hours or self.energy <= 0.0

        return {
            "hours_elapsed": round(self.active_shift.hours_elapsed, 2),
            "energy": round(self.energy, 1),
            "stress": round(self.stress, 1),
            "shift_due_to_end": auto_end,
            "current_task": {
                "task_id": next_task.task_id,
                "title": next_task.title_fa if lang == "fa" else next_task.title_en,
                "is_emergency": next_task.is_emergency,
            },
            "announcement": announce_task(next_task, lang=lang),
        }

    def perform_task(
        self,
        quality: float = 1.0,
        weather_time: Optional[Any] = None,
        lang: str = "fa",
    ) -> Dict[str, Any]:
        if not self.active_shift or not self.active_shift.active:
            raise RuntimeError("No active shift.")

        quality_clamped = max(0.25, min(1.5, float(quality)))
        career = get_career(self.active_shift.career_id)
        prog = self.get_progress(career.career_id)
        task = self._find_task(career, self.active_shift.current_task_id)
        mods = _extract_weather_time_modifiers(weather_time, career)

        level_bonus = 1.0 + (prog.level - 1) * 0.08
        earned_pay = round(task.base_pay * quality_clamped * level_bonus * mods["pay_mult"], 2)
        xp_gained = int(round(task.base_xp * quality_clamped))

        self.active_shift.tasks_completed += 1
        self.active_shift.task_pay += earned_pay
        self.active_shift.xp_earned += xp_gained
        self.active_shift.log.append(task.task_id)

        self.energy = max(0.0, self.energy - task.energy_cost * (mods["energy_mult"] if task.weather_sensitive else 1.0))
        self.stress = min(100.0, self.stress + task.stress_delta * (mods["stress_mult"] if task.weather_sensitive else 1.0))
        prog.reputation = min(100.0, max(0.0, prog.reputation + (quality_clamped - 0.7) * 4.0))
        leveled_up = prog.add_xp(xp_gained)

        next_task = self._rng.choice(career.tasks)
        self.active_shift.current_task_id = next_task.task_id

        return {
            "task_id": task.task_id,
            "earned_pay": earned_pay,
            "xp_gained": xp_gained,
            "leveled_up": leveled_up,
            "new_level": prog.level,
            "reputation": round(prog.reputation, 1),
            "energy": round(self.energy, 1),
            "stress": round(self.stress, 1),
            "next_task_id": next_task.task_id,
            "announcement": announce_task_result(
                task, earned_pay, xp_gained, leveled_up, prog.level, lang=lang
            ),
        }

    def end_shift(self, weather_time: Optional[Any] = None, lang: str = "fa") -> Dict[str, Any]:
        if not self.active_shift or not self.active_shift.active:
            raise RuntimeError("No active shift.")

        career = get_career(self.active_shift.career_id)
        prog = self.get_progress(career.career_id)
        mods = _extract_weather_time_modifiers(weather_time, career)

        level_bonus = 1.0 + (prog.level - 1) * 0.08
        hourly_pay = self.active_shift.hours_elapsed * career.hourly_base_pay * level_bonus * mods["pay_mult"]
        total_pay = round(hourly_pay + self.active_shift.task_pay, 2)

        self.balance = round(self.balance + total_pay, 2)
        prog.total_earnings = round(prog.total_earnings + total_pay, 2)
        prog.shifts_completed += 1

        summary = {
            "career_id": career.career_id,
            "career_name_fa": career.name_fa,
            "career_name_en": career.name_en,
            "hours_worked": round(self.active_shift.hours_elapsed, 2),
            "tasks_completed": self.active_shift.tasks_completed,
            "hourly_pay": round(hourly_pay, 2),
            "task_pay": round(self.active_shift.task_pay, 2),
            "total_pay": total_pay,
            "xp_earned": self.active_shift.xp_earned,
            "level": prog.level,
            "reputation": round(prog.reputation, 1),
            "energy_remaining": round(self.energy, 1),
            "stress_level": round(self.stress, 1),
            "balance": self.balance,
        }
        self.active_shift.active = False
        self.active_shift = None
        summary["announcement"] = announce_shift_end(summary, lang=lang)
        return summary

    def rest(self, hours: float = 8.0) -> Dict[str, float]:
        if hours <= 0:
            raise ValueError("hours must be > 0")
        self.energy = min(100.0, self.energy + hours * 11.0)
        self.stress = max(0.0, self.stress - hours * 9.0)
        return {"energy": round(self.energy, 1), "stress": round(self.stress, 1)}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "energy": round(self.energy, 2),
            "stress": round(self.stress, 2),
            "balance": round(self.balance, 2),
            "progress": {k: v.to_dict() for k, v in self.progress.items()},
            "active_shift": self.active_shift.to_dict() if self.active_shift else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobSimulator":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Unsupported jobs_sim schema_version: {data.get('schema_version')!r}")
        sim = cls(
            energy=float(data.get("energy", 100.0)),
            stress=float(data.get("stress", 10.0)),
            balance=float(data.get("balance", 0.0)),
        )
        for cid, pdata in data.get("progress", {}).items():
            sim.progress[cid] = CareerProgress.from_dict(pdata)
        if data.get("active_shift"):
            sim.active_shift = ShiftState.from_dict(data["active_shift"])
        return sim

    def save_to_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_from_json(cls, path: Union[str, Path]) -> "JobSimulator":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
