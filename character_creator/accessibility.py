"""Screen-reader & aria-live accessibility helpers for Character Creator."""

from __future__ import annotations

from typing import List

from .catalog import CLIMATE_LABELS, PRONOUN_OPTIONS, SKILL_LABELS
from .models import (
    SKILL_KEYS,
    AriaAnnouncement,
    AriaPoliteness,
    CharacterProfile,
    Language,
    ValidationErrorItem,
)


def make_announcement(
    text: str,
    lang: Language = "fa",
    politeness: AriaPoliteness = "polite",
    sound_key: str | None = None,
    role: str = "status",
) -> AriaAnnouncement:
    """Create a structured aria-live announcement payload."""
    return AriaAnnouncement(
        text=text.strip(),
        lang=lang,
        politeness=politeness,
        role=role,
        sound_key=sound_key,
        category="character_creator",
    )


def announce_validation_errors(
    errors: List[ValidationErrorItem],
    lang: Language = "fa",
) -> AriaAnnouncement:
    """Build an assertive aria-live announcement summarizing validation errors."""
    if not errors:
        ok_text = (
            "تمام اطلاعات کاراکتر معتبر است."
            if lang == "fa"
            else "All character fields are valid."
        )
        return make_announcement(ok_text, lang=lang, politeness="polite", sound_key="ui_confirm")

    lines = [err.message(lang) for err in errors]
    if lang == "fa":
        header = f"{len(errors)} خطای اعتبارسنجی وجود دارد: "
    else:
        header = f"{len(errors)} validation error(s): "
    return make_announcement(
        header + " ".join(lines),
        lang=lang,
        politeness="assertive",
        role="alert",
        sound_key="ui_error",
    )


def describe_character(
    character: CharacterProfile,
    lang: Language = "fa",
    verbosity: str | None = None,
) -> str:
    """Generate a full text-to-speech / screen-reader summary of a character."""
    level_of_detail = verbosity or character.accessibility.verbosity
    pronoun = PRONOUN_OPTIONS.get(character.identity.pronoun_id, {}).get(
        lang, character.identity.pronoun_id
    )
    climate = CLIMATE_LABELS.get(character.location.climate_zone, {}).get(
        lang, character.location.climate_zone
    )
    career = character.career_name_fa if lang == "fa" else character.career_name_en
    vehicle = character.vehicle.display_label(lang)
    city = character.location.display_city(lang)
    province = character.location.display_province(lang)

    if lang == "fa":
        core = (
            f"کاراکتر {character.identity.name}، "
            f"{character.identity.age} ساله، ضمیر {pronoun}. "
            f"شغل شروع: {career}. "
            f"محل شروع: شهر {city} در {province} (اقلیم {climate}). "
            f"وسیله نقلیه: {vehicle}. "
            f"موجودی مالی: {character.money} سکه. "
            f"اعتبار: {character.reputation}. "
            f"سطح: {character.level}."
        )
        if level_of_detail == "brief":
            return core

        skills_text = "، ".join(
            f"{SKILL_LABELS[k]['fa']} {character.skills.get(k)}" for k in SKILL_KEYS
        )
        vitals_text = (
            f"سلامتی {character.vitals.health} درصد، "
            f"انرژی {character.vitals.energy} درصد، "
            f"استرس {character.vitals.stress} درصد، "
            f"گرسنگی {character.vitals.hunger} درصد."
        )
        inv_text = (
            "، ".join(f"{item.name_fa} ({item.quantity} عدد)" for item in character.inventory)
            if character.inventory
            else "بدون وسیله"
        )
        acc = character.accessibility
        acc_text = (
            f"تنظیمات دسترس‌پذیری: زبان فارسی، "
            f"جزئیات صفحه‌خوان {'مفصل' if acc.verbosity == 'detailed' else 'خلاصه'}، "
            f"نشانه‌های صوتی {acc.audio_cue_level}، "
            f"راهنمای مسیریابی خودکار {'فعال' if acc.auto_navigation_hints else 'غیرفعال'}، "
            f"سرعت بازی {acc.pace}."
        )
        return (
            f"{core} "
            f"وضعیت حیاتی: {vitals_text} "
            f"مهارت‌ها: {skills_text}. "
            f"وسایل همراه: {inv_text}. "
            f"{acc_text}"
        )

    # English description
    core = (
        f"Character {character.identity.name}, "
        f"age {character.identity.age}, pronouns {pronoun}. "
        f"Starting career: {career}. "
        f"Starting location: {city}, {province} ({climate} climate). "
        f"Starter vehicle: {vehicle}. "
        f"Funds: {character.money} coins. "
        f"Reputation: {character.reputation}. "
        f"Level: {character.level}."
    )
    if level_of_detail == "brief":
        return core

    skills_text = ", ".join(
        f"{SKILL_LABELS[k]['en']} {character.skills.get(k)}" for k in SKILL_KEYS
    )
    vitals_text = (
        f"Health {character.vitals.health}%, "
        f"Energy {character.vitals.energy}%, "
        f"Stress {character.vitals.stress}%, "
        f"Hunger {character.vitals.hunger}%."
    )
    inv_text = (
        ", ".join(f"{item.name_en} (x{item.quantity})" for item in character.inventory)
        if character.inventory
        else "none"
    )
    acc = character.accessibility
    acc_text = (
        f"Accessibility preferences: language English, "
        f"screen-reader verbosity {acc.verbosity}, "
        f"audio cue level {acc.audio_cue_level}, "
        f"auto-navigation hints {'enabled' if acc.auto_navigation_hints else 'disabled'}, "
        f"pace {acc.pace}."
    )
    return (
        f"{core} "
        f"Vitals: {vitals_text} "
        f"Skills: {skills_text}. "
        f"Inventory: {inv_text}. "
        f"{acc_text}"
    )
