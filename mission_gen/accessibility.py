"""Screen-reader briefings, announcements, and sound_gen hints for missions."""

from __future__ import annotations

from .models import Language, Mission, MissionAnnouncement, Objective, RewardBundle
from .templates import CATEGORY_LABELS, TIME_LABELS, WEATHER_LABELS


def format_mission_briefing(mission: Mission, lang: Language = "fa") -> str:
    """Produce a screen-reader-friendly briefing covering objectives, deadline, and rewards."""
    cat_label = CATEGORY_LABELS[mission.category][lang]
    weather_label = WEATHER_LABELS.get(mission.weather_condition, {}).get(
        lang, mission.weather_condition
    )
    time_label = TIME_LABELS.get(mission.time_of_day, {}).get(lang, mission.time_of_day)

    if lang == "fa":
        objs = "؛ ".join(
            f"{'اختیاری: ' if o.optional else ''}{o.title_fa} ({o.current_count} از {o.target_count})"
            for o in mission.objectives
        )
        return (
            f"مأموریت: {mission.title_fa}. "
            f"دسته: {cat_label}. "
            f"درجه سختی: {mission.difficulty} از ۵. "
            f"زمان: {time_label}، هوا: {weather_label}. "
            f"مهلت: {mission.time_limit_minutes} دقیقه. "
            f"{mission.briefing_fa} "
            f"اهداف: {objs}. "
            f"پاداش پایه: {mission.rewards.xp} امتیاز تجربه، {mission.rewards.money} سکه، {mission.rewards.reputation} اعتبار."
        )

    objs = "; ".join(
        f"{'Optional: ' if o.optional else ''}{o.title_en} ({o.current_count}/{o.target_count})"
        for o in mission.objectives
    )
    return (
        f"Mission: {mission.title_en}. "
        f"Category: {cat_label}. "
        f"Difficulty: {mission.difficulty} of 5. "
        f"Time: {time_label}, weather: {weather_label}. "
        f"Time limit: {mission.time_limit_minutes} minutes. "
        f"{mission.briefing_en} "
        f"Objectives: {objs}. "
        f"Base rewards: {mission.rewards.xp} XP, {mission.rewards.money} coins, {mission.rewards.reputation} reputation."
    )


def announce_mission_started(mission: Mission, lang: Language = "fa") -> MissionAnnouncement:
    text = format_mission_briefing(mission, lang=lang)
    return MissionAnnouncement(
        text=text,
        lang=lang,
        politeness="assertive",
        role="alert",
        sound_key=mission.sound_keys.get("start", "mission_start"),
        mission_id=mission.mission_id,
        event_type="mission_started",
    )


def announce_objective_update(
    mission: Mission,
    objective: Objective,
    newly_completed: bool,
    lang: Language = "fa",
) -> MissionAnnouncement:
    if lang == "fa":
        if newly_completed:
            text = f"هدف تکمیل شد: {objective.title_fa} ({objective.current_count} از {objective.target_count})."
        else:
            text = f"پیشرفت هدف {objective.title_fa}: {objective.current_count} از {objective.target_count}."
    else:
        if newly_completed:
            text = f"Objective completed: {objective.title_en} ({objective.current_count}/{objective.target_count})."
        else:
            text = f"Objective progress for {objective.title_en}: {objective.current_count}/{objective.target_count}."

    return MissionAnnouncement(
        text=text,
        lang=lang,
        politeness="polite",
        role="status",
        sound_key=objective.sound_key if not newly_completed else mission.sound_keys.get("step", "objective_complete"),
        mission_id=mission.mission_id,
        event_type="objective_completed" if newly_completed else "objective_progress",
    )


def announce_mission_completed(
    mission: Mission,
    total_reward: RewardBundle,
    lang: Language = "fa",
) -> MissionAnnouncement:
    if lang == "fa":
        text = (
            f"مأموریت «{mission.title_fa}» با موفقیت انجام شد! "
            f"پاداش کل: {total_reward.xp} امتیاز تجربه، {total_reward.money} سکه، {total_reward.reputation} اعتبار."
        )
    else:
        text = (
            f"Mission '{mission.title_en}' completed! "
            f"Total rewards: {total_reward.xp} XP, {total_reward.money} coins, {total_reward.reputation} reputation."
        )
    return MissionAnnouncement(
        text=text,
        lang=lang,
        politeness="assertive",
        role="alert",
        sound_key=mission.sound_keys.get("complete", "mission_complete_chime"),
        mission_id=mission.mission_id,
        event_type="mission_completed",
    )


def announce_mission_failed(
    mission: Mission,
    reason_fa: str,
    reason_en: str,
    expired: bool = False,
    lang: Language = "fa",
) -> MissionAnnouncement:
    if lang == "fa":
        status_word = "منقضی شد" if expired else "ناموفق بود"
        text = f"مأموریت «{mission.title_fa}» {status_word}. دلیل: {reason_fa}"
    else:
        status_word = "expired" if expired else "failed"
        text = f"Mission '{mission.title_en}' {status_word}. Reason: {reason_en}"
    return MissionAnnouncement(
        text=text,
        lang=lang,
        politeness="assertive",
        role="alert",
        sound_key=mission.sound_keys.get("fail", "mission_fail_buzz"),
        mission_id=mission.mission_id,
        event_type="mission_expired" if expired else "mission_failed",
    )
