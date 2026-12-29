"""Screen-reader-friendly Persian and English announcements for job simulators."""

from __future__ import annotations

from typing import Any, Dict

from .catalog import CareerDefinition, JobTaskTemplate


def live_event(text: str, lang: str = "fa", priority: str = "polite") -> Dict[str, Any]:
    return {
        "text": text,
        "lang": lang,
        "priority": priority if priority in ("polite", "assertive") else "polite",
    }


def announce_shift_start(career: CareerDefinition, level: int, lang: str = "fa") -> Dict[str, Any]:
    if lang == "fa":
        text = (
            f"شیفت کاری {career.name_fa} آغاز شد. "
            f"سطح مهارت {level}، مدت شیفت {career.shift_hours} ساعت."
        )
    else:
        text = (
            f"Shift started as {career.name_en}. "
            f"Skill level {level}, scheduled duration {career.shift_hours} hours."
        )
    return live_event(text, lang=lang, priority="polite")


def announce_task(task: JobTaskTemplate, lang: str = "fa") -> Dict[str, Any]:
    prio = "assertive" if task.is_emergency else "polite"
    if lang == "fa":
        prefix = "ماموریت فوری: " if task.is_emergency else "وظیفه جدید: "
        text = f"{prefix}{task.title_fa}. {task.action_prompt_fa}"
    else:
        prefix = "Urgent task: " if task.is_emergency else "New task: "
        text = f"{prefix}{task.title_en}. {task.action_prompt_en}"
    return live_event(text, lang=lang, priority=prio)


def announce_task_result(
    task: JobTaskTemplate,
    earned_pay: float,
    xp_gained: int,
    leveled_up: bool,
    new_level: int,
    lang: str = "fa",
) -> Dict[str, Any]:
    if lang == "fa":
        text = (
            f"وظیفه «{task.title_fa}» انجام شد. "
            f"درآمد {earned_pay:.1f} و تجربه {xp_gained} ثبت شد."
        )
        if leveled_up:
            text += f" تبریک! سطح مهارت شما به {new_level} ارتقا یافت."
    else:
        text = (
            f"Completed '{task.title_en}'. "
            f"Earned {earned_pay:.1f} and gained {xp_gained} XP."
        )
        if leveled_up:
            text += f" Congratulations, you reached skill level {new_level}!"
    return live_event(text, lang=lang, priority="assertive" if leveled_up else "polite")


def announce_shift_end(summary: Dict[str, Any], lang: str = "fa") -> Dict[str, Any]:
    if lang == "fa":
        text = (
            f"پایان شیفت {summary['career_name_fa']}. "
            f"تعداد وظایف انجام‌شده: {summary['tasks_completed']}. "
            f"مجموع درآمد: {summary['total_pay']:.1f}. "
            f"تجربه کسب‌شده: {summary['xp_earned']}. "
            f"انرژی باقی‌مانده: {summary['energy_remaining']:.0f} درصد."
        )
    else:
        text = (
            f"Shift ended for {summary['career_name_en']}. "
            f"Tasks completed: {summary['tasks_completed']}. "
            f"Total pay: {summary['total_pay']:.1f}. "
            f"XP earned: {summary['xp_earned']}. "
            f"Remaining energy: {summary['energy_remaining']:.0f} percent."
        )
    return live_event(text, lang=lang, priority="polite")
