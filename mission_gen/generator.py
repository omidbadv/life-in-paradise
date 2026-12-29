"""Deterministic, seedable procedural mission generator for Life in Paradise."""

from __future__ import annotations

import random
from typing import Dict, List, Optional

from .models import (
    BranchBonus,
    DailyMissionBoard,
    FailureCondition,
    Mission,
    MissionCategory,
    Objective,
    RewardBundle,
    StoryArc,
    WorldContext,
)
from .templates import (
    CATEGORY_SOUNDS,
    MISSION_TEMPLATES,
    STORY_ARC_TEMPLATES,
    TIME_LABELS,
    WEATHER_LABELS,
)

_VEHICLE_SPEED_TIME_FACTOR: Dict[str, float] = {
    "none": 1.25,
    "bicycle": 1.05,
    "motorcycle": 0.9,
    "car": 0.85,
}

_CAREER_CATEGORY_AFFINITY: Dict[str, List[MissionCategory]] = {
    "courier": [MissionCategory.DELIVERY, MissionCategory.DRIVING_CHALLENGE],
    "transit_driver": [MissionCategory.TRANSIT_SHIFT, MissionCategory.DRIVING_CHALLENGE],
    "paramedic": [MissionCategory.EMERGENCY, MissionCategory.WEATHER_RESPONSE, MissionCategory.SOCIAL_HELP],
    "software_dev": [MissionCategory.CAREER_TASK, MissionCategory.EXPLORATION],
    "mechanic": [MissionCategory.CAREER_TASK, MissionCategory.WEATHER_RESPONSE, MissionCategory.DRIVING_CHALLENGE],
    "chef": [MissionCategory.CAREER_TASK, MissionCategory.SOCIAL_HELP, MissionCategory.DELIVERY],
}


class MissionGenerator:
    """Seedable generator producing scaled missions, daily boards, and chained story arcs."""

    def __init__(self, seed: int = 1001) -> None:
        self.base_seed = int(seed)
        self._rng = random.Random(self.base_seed)
        self._counter = 0

    def _next_seed(self) -> int:
        self._counter += 1
        return self._rng.randint(1, 10_000_000)

    def _compute_difficulty(
        self,
        context: WorldContext,
        category: MissionCategory,
        rng: random.Random,
    ) -> int:
        base = 1 + (max(1, context.character_level) // 2)
        if context.weather_alert or category in (MissionCategory.EMERGENCY, MissionCategory.WEATHER_RESPONSE):
            base += 1
        if context.time_of_day == "night":
            base += 1
        jitter = rng.choice([-1, 0, 0, 1])
        return max(1, min(5, base + jitter))

    def _choose_category(self, context: WorldContext, rng: random.Random) -> MissionCategory:
        weighted: List[MissionCategory] = list(MissionCategory)
        if context.weather_alert:
            weighted.extend([MissionCategory.WEATHER_RESPONSE, MissionCategory.EMERGENCY])
        affinity = _CAREER_CATEGORY_AFFINITY.get(context.career_id, [])
        weighted.extend(affinity)
        if context.vehicle_type in ("bicycle", "motorcycle", "car"):
            weighted.append(MissionCategory.DRIVING_CHALLENGE)
        return rng.choice(weighted)

    def generate_mission(
        self,
        context: WorldContext,
        category: Optional[MissionCategory] = None,
        seed: Optional[int] = None,
        arc_id: Optional[str] = None,
        arc_step: Optional[int] = None,
        mission_id: Optional[str] = None,
    ) -> Mission:
        """Generate a single dynamically scaled mission."""
        actual_seed = int(seed) if seed is not None else self._next_seed()
        rng = random.Random(actual_seed)

        chosen_category = category or self._choose_category(context, rng)
        template_list = MISSION_TEMPLATES[chosen_category]
        tpl = rng.choice(template_list)

        difficulty = self._compute_difficulty(context, chosen_category, rng)
        skill_name = str(tpl["skill"])
        player_skill = context.skills.get(skill_name, 2)

        weather_fa = WEATHER_LABELS.get(context.weather_condition, {}).get("fa", context.weather_condition)
        weather_en = WEATHER_LABELS.get(context.weather_condition, {}).get("en", context.weather_condition)
        time_fa = TIME_LABELS.get(context.time_of_day, {}).get("fa", context.time_of_day)
        time_en = TIME_LABELS.get(context.time_of_day, {}).get("en", context.time_of_day)

        title_fa = str(tpl["title_fa"]).format(
            city=context.city_name_fa, weather=weather_fa, time=time_fa
        )
        title_en = str(tpl["title_en"]).format(
            city=context.city_name_en, weather=weather_en, time=time_en
        )
        briefing_fa = str(tpl["briefing_fa"]).format(
            city=context.city_name_fa, weather=weather_fa, time=time_fa
        )
        briefing_en = str(tpl["briefing_en"]).format(
            city=context.city_name_en, weather=weather_en, time=time_en
        )

        # Scale time limit by vehicle speed, weather alert, and skill
        base_minutes = int(tpl["base_minutes"])
        vehicle_factor = _VEHICLE_SPEED_TIME_FACTOR.get(context.vehicle_type, 1.0)
        weather_bonus_min = 6 if context.weather_alert else 0
        skill_bonus_min = max(0, player_skill - 3)
        time_limit = max(12, int(round(base_minutes * vehicle_factor)) + weather_bonus_min + skill_bonus_min)

        # Scale rewards by difficulty, level, and weather alert
        scale = 1.0 + (difficulty - 1) * 0.25 + (max(1, context.character_level) - 1) * 0.1
        if context.weather_alert:
            scale += 0.2
        rewards = RewardBundle(
            xp=int(round(int(tpl["base_xp"]) * scale)),
            money=int(round(int(tpl["base_money"]) * scale)),
            reputation=max(1, int(round(int(tpl["base_rep"]) * (0.9 + 0.15 * difficulty)))),
        )

        sounds = dict(CATEGORY_SOUNDS[chosen_category])
        objectives: List[Objective] = []
        for idx, (obj_key, obj_fa, obj_en, target_base, is_opt) in enumerate(tpl["objectives"]):
            scaled_target = int(target_base)
            if not is_opt and difficulty >= 4 and scaled_target >= 2:
                scaled_target += 1
            objectives.append(
                Objective(
                    objective_id=f"{obj_key}_{idx + 1}",
                    title_fa=str(obj_fa),
                    title_en=str(obj_en),
                    target_count=scaled_target,
                    optional=bool(is_opt),
                    sound_key=sounds["step"],
                )
            )

        branch_bonuses = [
            BranchBonus(
                bonus_id="bonus_fast",
                trigger_key="time_remaining_half",
                label_fa="پاداش سرعت: اتمام با بیش از نیمی از زمان باقی‌مانده",
                label_en="Speed bonus: finish with over half the time remaining",
                reward=RewardBundle(
                    xp=max(15, rewards.xp // 4),
                    money=max(20, rewards.money // 4),
                    reputation=3,
                ),
            ),
            BranchBonus(
                bonus_id="bonus_clean",
                trigger_key="no_mistakes",
                label_fa="پاداش دقت: انجام کامل بدون هیچ خطا",
                label_en="Precision bonus: complete with zero mistakes",
                reward=RewardBundle(
                    xp=max(10, rewards.xp // 5),
                    money=max(15, rewards.money // 5),
                    reputation=4,
                ),
            ),
            BranchBonus(
                bonus_id="bonus_optional",
                trigger_key="all_optional",
                label_fa="پاداش کامل‌گرایی: انجام تمام اهداف اختیاری",
                label_en="Completionist bonus: finish all optional objectives",
                reward=RewardBundle(
                    xp=max(15, rewards.xp // 4),
                    money=max(25, rewards.money // 4),
                    reputation=5,
                ),
            ),
        ]

        failure_conditions = [
            FailureCondition(
                condition_id="fail_timer",
                rule_type="timer_expired",
                threshold=time_limit,
                description_fa="اتمام مهلت زمانی مأموریت",
                description_en="Mission deadline expired",
            ),
            FailureCondition(
                condition_id="fail_mistakes",
                rule_type="too_many_mistakes",
                threshold=max(2, 5 - (difficulty // 2)),
                description_fa="ثبت خطاهای پی‌درپی بیش از حد مجاز",
                description_en="Too many mistakes recorded",
            ),
        ]

        m_id = mission_id or f"msn_{chosen_category.value}_{context.city_id}_{actual_seed}"
        return Mission(
            mission_id=m_id,
            category=chosen_category,
            title_fa=title_fa,
            title_en=title_en,
            briefing_fa=briefing_fa,
            briefing_en=briefing_en,
            province_id=context.province_id,
            city_id=context.city_id,
            city_name_fa=context.city_name_fa,
            city_name_en=context.city_name_en,
            difficulty=difficulty,
            recommended_skill=skill_name,
            required_vehicle=str(tpl["vehicle"]),
            time_of_day=context.time_of_day,
            weather_condition=context.weather_condition,
            time_limit_minutes=time_limit,
            objectives=objectives,
            rewards=rewards,
            branch_bonuses=branch_bonuses,
            failure_conditions=failure_conditions,
            sound_keys=sounds,
            arc_id=arc_id,
            arc_step=arc_step,
            seed=actual_seed,
        )

    def generate_daily_board(
        self,
        context: WorldContext,
        count: int = 5,
        seed: Optional[int] = None,
    ) -> DailyMissionBoard:
        """Generate a deterministic daily mission board covering diverse categories."""
        board_seed = int(seed) if seed is not None else self._next_seed()
        rng = random.Random(board_seed)

        categories = list(MissionCategory)
        rng.shuffle(categories)
        if context.weather_alert and MissionCategory.WEATHER_RESPONSE in categories:
            categories.remove(MissionCategory.WEATHER_RESPONSE)
            categories.insert(0, MissionCategory.WEATHER_RESPONSE)

        missions: List[Mission] = []
        for idx in range(max(1, count)):
            cat = categories[idx % len(categories)]
            m_seed = rng.randint(1, 10_000_000)
            missions.append(
                self.generate_mission(
                    context=context,
                    category=cat,
                    seed=m_seed,
                    mission_id=f"daily_d{context.day_index}_{idx + 1}_{cat.value}",
                )
            )

        return DailyMissionBoard(
            board_id=f"board_d{context.day_index}_{context.city_id}_{board_seed}",
            day_index=context.day_index,
            city_id=context.city_id,
            seed=board_seed,
            missions=missions,
        )

    def generate_story_arc(
        self,
        context: WorldContext,
        arc_index: int = 0,
        seed: Optional[int] = None,
    ) -> StoryArc:
        """Generate a chained multi-step StoryArc with linked next_mission_id references."""
        arc_seed = int(seed) if seed is not None else self._next_seed()
        rng = random.Random(arc_seed)
        tpl = STORY_ARC_TEMPLATES[arc_index % len(STORY_ARC_TEMPLATES)]
        arc_id = f"{tpl['arc_id']}_{context.city_id}_{arc_seed}"

        categories: List[MissionCategory] = tpl["categories"]
        missions: List[Mission] = []
        for idx, cat in enumerate(categories):
            m_seed = rng.randint(1, 10_000_000)
            m_id = f"{arc_id}_step{idx + 1}"
            mission = self.generate_mission(
                context=context,
                category=cat,
                seed=m_seed,
                arc_id=arc_id,
                arc_step=idx + 1,
                mission_id=m_id,
            )
            missions.append(mission)

        for idx in range(len(missions) - 1):
            missions[idx].next_mission_id = missions[idx + 1].mission_id

        return StoryArc(
            arc_id=arc_id,
            title_fa=str(tpl["title_fa"]),
            title_en=str(tpl["title_en"]),
            description_fa=str(tpl["description_fa"]),
            description_en=str(tpl["description_en"]),
            missions=missions,
            current_step_index=0,
            completed=False,
        )
