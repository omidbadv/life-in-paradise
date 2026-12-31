"""Section G: Playable Urban Missions — 16 Missions with prerequisites, progress tracking, and Decimal rewards."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .persistence import SCHEMA_VERSION, quantize_money


@dataclass
class MissionSpec:
    mission_id: str
    title_en: str
    title_fa: str
    prerequisite_ids: List[str]
    reward: Decimal
    target_count: int = 1


DEFAULT_MISSION_SPECS: List[MissionSpec] = [
    MissionSpec("m01_first_land", "Buy First Land Parcel", "خرید اولین قطعه زمین", [], Decimal("5000.00")),
    MissionSpec("m02_first_house", "Build First House", "ساخت اولین خانه", ["m01_first_land"], Decimal("12000.00")),
    MissionSpec("m03_renovate_house", "Renovate Old House", "بازسازی خانه قدیمی", ["m02_first_house"], Decimal("8000.00")),
    MissionSpec("m04_first_permit", "Get First Building Permit", "دریافت اولین پروانه ساخت", ["m01_first_land"], Decimal("3000.00")),
    MissionSpec("m05_first_contractor", "Hire First Contractor", "استخدام اولین پیمانکار", ["m04_first_permit"], Decimal("4000.00")),
    MissionSpec("m06_first_commercial", "Buy First Commercial Unit", "خرید اولین واحد تجاری", ["m01_first_land"], Decimal("15000.00")),
    MissionSpec("m07_found_brokerage", "Found Brokerage", "تأسیس مشاور املاک", ["m06_first_commercial"], Decimal("18000.00")),
    MissionSpec("m08_rental_portfolio", "Buy Multi-Property Rental Portfolio", "خرید سبد چندملکی اجاره‌ای", ["m06_first_commercial"], Decimal("25000.00"), target_count=3),
    MissionSpec("m09_found_construction_co", "Found Construction Company", "تأسیس شرکت ساختمانی", ["m05_first_contractor"], Decimal("35000.00")),
    MissionSpec("m10_public_works", "Execute First Public Works Project", "اجرای اولین پروژه عمرانی عمومی", ["m09_found_construction_co"], Decimal("45000.00")),
    MissionSpec("m11_residential_complex", "Develop Residential Complex", "توسعه مجتمع مسکونی", ["m09_found_construction_co"], Decimal("60000.00")),
    MissionSpec("m12_shopping_mall", "Build Shopping Mall", "ساخت مرکز خرید", ["m11_residential_complex"], Decimal("85000.00")),
    MissionSpec("m13_open_hotel", "Open Hotel", "افتتاح هتل", ["m08_rental_portfolio"], Decimal("75000.00")),
    MissionSpec("m14_urban_dev_company", "Manage Urban Development Company", "مدیریت شرکت توسعه شهری", ["m10_public_works", "m11_residential_complex"], Decimal("100000.00")),
    MissionSpec("m15_municipal_project", "Join Municipal Project", "مشارکت در پروژه شهرداری", ["m10_public_works"], Decimal("90000.00")),
    MissionSpec("m16_transform_district", "Transform Underserved District", "تبدیل محله کم‌برخوردار به محله پیشرفته", ["m14_urban_dev_company", "m15_municipal_project"], Decimal("150000.00")),
]


@dataclass
class MissionState:
    mission_id: str
    progress: int = 0
    completed: bool = False
    reward_claimed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "progress": self.progress,
            "completed": self.completed,
            "reward_claimed": self.reward_claimed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionState":
        return cls(
            mission_id=data["mission_id"],
            progress=int(data.get("progress", 0)),
            completed=bool(data.get("completed", False)),
            reward_claimed=bool(data.get("reward_claimed", False)),
        )


class MissionTracker:
    """Manages the 16 playable urban development missions."""

    def __init__(self, specs: Optional[List[MissionSpec]] = None) -> None:
        self.specs: Dict[str, MissionSpec] = {s.mission_id: s for s in (specs or DEFAULT_MISSION_SPECS)}
        self.states: Dict[str, MissionState] = {
            mid: MissionState(mission_id=mid) for mid in self.specs
        }
        self.total_rewards_claimed: Decimal = Decimal("0.00")

    def prerequisites_met(self, mission_id: str) -> bool:
        spec = self.specs[mission_id]
        return all(self.states[pid].completed for pid in spec.prerequisite_ids)

    def advance(self, mission_id: str, delta: int = 1, require_prerequisites: bool = True) -> bool:
        spec = self.specs[mission_id]
        state = self.states[mission_id]
        if state.completed:
            return True
        if require_prerequisites and not self.prerequisites_met(mission_id):
            return False
        state.progress = min(spec.target_count, state.progress + max(0, delta))
        if state.progress >= spec.target_count:
            state.completed = True
        return state.completed

    def claim_reward(self, mission_id: str) -> Decimal:
        spec = self.specs[mission_id]
        state = self.states[mission_id]
        if not state.completed:
            raise ValueError(f"Mission {mission_id} is not completed yet")
        if state.reward_claimed:
            return Decimal("0.00")
        state.reward_claimed = True
        reward = quantize_money(spec.reward)
        self.total_rewards_claimed = quantize_money(self.total_rewards_claimed + reward)
        return reward

    def completed_count(self) -> int:
        return sum(1 for s in self.states.values() if s.completed)

    def summary(self, locale: str = "en") -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for mid, spec in self.specs.items():
            st = self.states[mid]
            rows.append({
                "mission_id": mid,
                "title": spec.title_fa if locale == "fa" else spec.title_en,
                "progress": st.progress,
                "target": spec.target_count,
                "completed": st.completed,
                "unlocked": self.prerequisites_met(mid),
                "reward": quantize_money(spec.reward),
                "reward_claimed": st.reward_claimed,
            })
        return rows

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "states": {k: v.to_dict() for k, v in self.states.items()},
            "total_rewards_claimed": self.total_rewards_claimed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionTracker":
        tracker = cls()
        for mid, sdata in data.get("states", {}).items():
            if mid in tracker.states:
                tracker.states[mid] = MissionState.from_dict(sdata)
        tracker.total_rewards_claimed = quantize_money(data.get("total_rewards_claimed", "0.00"))
        return tracker
