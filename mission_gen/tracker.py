"""Runtime mission state tracker with timers, branching bonuses, and aria-live logs."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .accessibility import (
    announce_mission_completed,
    announce_mission_failed,
    announce_mission_started,
    announce_objective_update,
)
from .models import (
    SCHEMA_VERSION,
    Language,
    Mission,
    MissionAnnouncement,
    MissionStatus,
    RewardBundle,
)


class MissionTracker:
    """Tracks active/completed/failed missions and emits accessible announcements."""

    def __init__(self, lang: Language = "fa") -> None:
        self.lang: Language = lang
        self.missions: Dict[str, Mission] = {}
        self.announcements: List[MissionAnnouncement] = []
        self.total_rewards = RewardBundle()

    def register(self, mission: Mission) -> None:
        self.missions[mission.mission_id] = mission

    def accept(self, mission: Mission) -> MissionAnnouncement:
        self.missions[mission.mission_id] = mission
        mission.status = MissionStatus.ACTIVE
        ann = announce_mission_started(mission, lang=self.lang)
        self.announcements.append(ann)
        return ann

    def advance_objective(
        self,
        mission_id: str,
        objective_id: str,
        amount: int = 1,
    ) -> Tuple[Optional[MissionAnnouncement], Optional[MissionAnnouncement]]:
        """Advance an objective. Returns (objective_ann, completion_ann_if_finished)."""
        mission = self.missions[mission_id]
        if mission.status != MissionStatus.ACTIVE:
            return (None, None)

        target_obj = next((o for o in mission.objectives if o.objective_id == objective_id), None)
        if target_obj is None:
            raise KeyError(f"Unknown objective_id '{objective_id}' in mission '{mission_id}'")

        newly_completed = target_obj.advance(amount=amount)
        obj_ann = announce_objective_update(
            mission, target_obj, newly_completed=newly_completed, lang=self.lang
        )
        self.announcements.append(obj_ann)

        comp_ann: Optional[MissionAnnouncement] = None
        if mission.required_objectives_done():
            comp_ann = self.complete_mission(mission_id)
        return (obj_ann, comp_ann)

    def tick_time(self, mission_id: str, minutes: int) -> Optional[MissionAnnouncement]:
        """Advance elapsed mission minutes and trigger expiry if deadline is reached."""
        mission = self.missions[mission_id]
        if mission.status != MissionStatus.ACTIVE:
            return None
        mission.elapsed_minutes += max(0, int(minutes))
        if mission.elapsed_minutes >= mission.time_limit_minutes:
            return self.fail_mission(
                mission_id,
                reason_fa="مهلت زمانی مأموریت به پایان رسید.",
                reason_en="The mission time limit expired.",
                expired=True,
            )
        return None

    def record_mistake(self, mission_id: str, count: int = 1) -> Optional[MissionAnnouncement]:
        """Record mistakes and fail mission if the threshold is reached."""
        mission = self.missions[mission_id]
        if mission.status != MissionStatus.ACTIVE:
            return None
        mission.mistakes += max(1, int(count))
        for cond in mission.failure_conditions:
            if cond.rule_type == "too_many_mistakes" and mission.mistakes >= cond.threshold:
                return self.fail_mission(
                    mission_id,
                    reason_fa=cond.description_fa,
                    reason_en=cond.description_en,
                    expired=False,
                )
        return None

    def complete_mission(self, mission_id: str) -> MissionAnnouncement:
        mission = self.missions[mission_id]
        if mission.status == MissionStatus.COMPLETED:
            return announce_mission_completed(mission, mission.rewards, lang=self.lang)

        mission.status = MissionStatus.COMPLETED
        earned = RewardBundle(
            xp=mission.rewards.xp,
            money=mission.rewards.money,
            reputation=mission.rewards.reputation,
        )

        # Evaluate branching bonuses
        for bonus in mission.branch_bonuses:
            if bonus.unlocked:
                continue
            triggered = False
            if bonus.trigger_key == "time_remaining_half":
                triggered = mission.remaining_minutes() >= (mission.time_limit_minutes / 2)
            elif bonus.trigger_key == "no_mistakes":
                triggered = mission.mistakes == 0
            elif bonus.trigger_key == "all_optional":
                triggered = mission.optional_objectives_done()
            if triggered:
                bonus.unlocked = True
                earned = earned.add(bonus.reward)

        self.total_rewards = self.total_rewards.add(earned)
        ann = announce_mission_completed(mission, earned, lang=self.lang)
        self.announcements.append(ann)
        return ann

    def fail_mission(
        self,
        mission_id: str,
        reason_fa: str,
        reason_en: str,
        expired: bool = False,
    ) -> MissionAnnouncement:
        mission = self.missions[mission_id]
        mission.status = MissionStatus.EXPIRED if expired else MissionStatus.FAILED
        ann = announce_mission_failed(
            mission,
            reason_fa=reason_fa,
            reason_en=reason_en,
            expired=expired,
            lang=self.lang,
        )
        self.announcements.append(ann)
        return ann

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "lang": self.lang,
            "missions": {mid: m.to_dict() for mid, m in self.missions.items()},
            "announcements": [a.to_dict() for a in self.announcements],
            "total_rewards": self.total_rewards.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "MissionTracker":
        version = int(data.get("schema_version", SCHEMA_VERSION))  # type: ignore[arg-type]
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported tracker schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        tracker = cls(lang=data.get("lang", "fa"))  # type: ignore[arg-type]
        raw_missions = data.get("missions", {})
        if isinstance(raw_missions, dict):
            for mid, mdata in raw_missions.items():
                tracker.missions[str(mid)] = Mission.from_dict(mdata)
        raw_anns = data.get("announcements", [])
        if isinstance(raw_anns, list):
            tracker.announcements = [MissionAnnouncement.from_dict(a) for a in raw_anns]
        raw_rewards = data.get("total_rewards")
        if isinstance(raw_rewards, dict):
            tracker.total_rewards = RewardBundle.from_dict(raw_rewards)
        return tracker
