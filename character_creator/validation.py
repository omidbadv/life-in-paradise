"""Localized validation rules (Persian & English) for character creation."""

from __future__ import annotations

from typing import List

from .catalog import CAREERS, PRONOUN_OPTIONS, VEHICLES
from .models import (
    SKILL_KEYS,
    AccessibilityProfile,
    CreationDraft,
    SkillSet,
    ValidationErrorItem,
)

VALID_LANGUAGES = ("fa", "en")
VALID_VERBOSITY = ("brief", "detailed")
VALID_AUDIO_LEVELS = ("off", "low", "normal", "high")
VALID_PACES = ("relaxed", "standard", "brisk")


def validate_name(name: str) -> List[ValidationErrorItem]:
    errors: List[ValidationErrorItem] = []
    cleaned = name.strip()
    if not cleaned:
        errors.append(
            ValidationErrorItem(
                code="name_required",
                field="identity.name",
                message_fa="نام کاراکتر نمی‌تواند خالی باشد.",
                message_en="Character name cannot be empty.",
            )
        )
    elif len(cleaned) < 2:
        errors.append(
            ValidationErrorItem(
                code="name_too_short",
                field="identity.name",
                message_fa="نام کاراکتر باید حداقل ۲ حرف داشته باشد.",
                message_en="Character name must be at least 2 characters long.",
            )
        )
    elif len(cleaned) > 40:
        errors.append(
            ValidationErrorItem(
                code="name_too_long",
                field="identity.name",
                message_fa="نام کاراکتر نباید بیشتر از ۴۰ حرف باشد.",
                message_en="Character name must be 40 characters or fewer.",
            )
        )
    return errors


def validate_age(age: int) -> List[ValidationErrorItem]:
    errors: List[ValidationErrorItem] = []
    if age < 18 or age > 85:
        errors.append(
            ValidationErrorItem(
                code="age_out_of_range",
                field="identity.age",
                message_fa="سن کاراکتر باید بین ۱۸ تا ۸۵ سال باشد.",
                message_en="Character age must be between 18 and 85.",
            )
        )
    return errors


def validate_pronoun(pronoun_id: str) -> List[ValidationErrorItem]:
    if pronoun_id not in PRONOUN_OPTIONS:
        return [
            ValidationErrorItem(
                code="invalid_pronoun",
                field="identity.pronoun_id",
                message_fa=f"گزینه ضمیر نامعتبر است: {pronoun_id}.",
                message_en=f"Invalid pronoun option: {pronoun_id}.",
            )
        ]
    return []


def validate_skills(
    skills: SkillSet,
    point_budget: int = 36,
    min_skill: int = 1,
    max_skill: int = 8,
) -> List[ValidationErrorItem]:
    errors: List[ValidationErrorItem] = []
    values = skills.as_dict()
    for key in SKILL_KEYS:
        val = values[key]
        if val < min_skill or val > max_skill:
            errors.append(
                ValidationErrorItem(
                    code="skill_out_of_range",
                    field=f"skills.{key}",
                    message_fa=f"مقدار مهارت «{key}» باید بین {min_skill} تا {max_skill} باشد (مقدار فعلی: {val}).",
                    message_en=f"Skill '{key}' must be between {min_skill} and {max_skill} (got {val}).",
                )
            )
    total = skills.total_points()
    if total > point_budget:
        excess = total - point_budget
        errors.append(
            ValidationErrorItem(
                code="skill_budget_exceeded",
                field="skills",
                message_fa=f"مجموع امتیاز مهارت‌ها ({total}) بیش از سقف مجاز ({point_budget}) است. لطفاً {excess} امتیاز کم کنید.",
                message_en=f"Total skill points ({total}) exceed the budget ({point_budget}). Remove {excess} point(s).",
            )
        )
    elif total < point_budget:
        remaining = point_budget - total
        errors.append(
            ValidationErrorItem(
                code="skill_budget_unspent",
                field="skills",
                message_fa=f"هنوز {remaining} امتیاز مهارت تخصیص داده نشده است ({total} از {point_budget}).",
                message_en=f"You still have {remaining} unspent skill point(s) ({total} of {point_budget}).",
            )
        )
    return errors


def validate_accessibility(profile: AccessibilityProfile) -> List[ValidationErrorItem]:
    errors: List[ValidationErrorItem] = []
    if profile.language not in VALID_LANGUAGES:
        errors.append(
            ValidationErrorItem(
                code="invalid_language",
                field="accessibility.language",
                message_fa="زبان باید فارسی (fa) یا انگلیسی (en) باشد.",
                message_en="Language must be Persian ('fa') or English ('en').",
            )
        )
    if profile.verbosity not in VALID_VERBOSITY:
        errors.append(
            ValidationErrorItem(
                code="invalid_verbosity",
                field="accessibility.verbosity",
                message_fa="سطح جزئیات صفحه‌خوان باید brief یا detailed باشد.",
                message_en="Screen-reader verbosity must be 'brief' or 'detailed'.",
            )
        )
    if profile.audio_cue_level not in VALID_AUDIO_LEVELS:
        errors.append(
            ValidationErrorItem(
                code="invalid_audio_cue_level",
                field="accessibility.audio_cue_level",
                message_fa="سطح نشانه‌های صوتی باید یکی از off، low، normal یا high باشد.",
                message_en="Audio cue level must be one of 'off', 'low', 'normal', or 'high'.",
            )
        )
    if profile.pace not in VALID_PACES:
        errors.append(
            ValidationErrorItem(
                code="invalid_pace",
                field="accessibility.pace",
                message_fa="سرعت تجربه بازی باید یکی از relaxed، standard یا brisk باشد.",
                message_en="Pace preference must be one of 'relaxed', 'standard', or 'brisk'.",
            )
        )
    return errors


def validate_draft(draft: CreationDraft) -> List[ValidationErrorItem]:
    errors: List[ValidationErrorItem] = []
    errors.extend(validate_name(draft.identity.name))
    errors.extend(validate_age(draft.identity.age))
    errors.extend(validate_pronoun(draft.identity.pronoun_id))

    if draft.location is None:
        errors.append(
            ValidationErrorItem(
                code="location_required",
                field="location",
                message_fa="انتخاب استان و شهر شروع الزامی است.",
                message_en="A starting province and city must be selected.",
            )
        )

    if not draft.career_id or draft.career_id not in CAREERS:
        errors.append(
            ValidationErrorItem(
                code="career_required",
                field="career_id",
                message_fa="انتخاب شغل یا پیشینه شروع معتبر الزامی است.",
                message_en="A valid starting career or background must be selected.",
            )
        )

    if draft.vehicle_type not in VEHICLES:
        errors.append(
            ValidationErrorItem(
                code="invalid_vehicle",
                field="vehicle_type",
                message_fa=f"وسیله نقلیه انتخاب‌شده نامعتبر است: {draft.vehicle_type}.",
                message_en=f"Invalid starter vehicle choice: {draft.vehicle_type}.",
            )
        )
    elif draft.career_id in CAREERS:
        starting_money = int(CAREERS[draft.career_id]["starting_money"])  # type: ignore[arg-type]
        vehicle_cost = VEHICLES[draft.vehicle_type].cost
        if vehicle_cost > starting_money:
            errors.append(
                ValidationErrorItem(
                    code="vehicle_unaffordable",
                    field="vehicle_type",
                    message_fa="بودجه اولیه برای خرید این وسیله نقلیه کافی نیست.",
                    message_en="Starting funds are insufficient for the selected vehicle.",
                )
            )

    errors.extend(
        validate_skills(
            draft.skills,
            point_budget=draft.point_budget,
            min_skill=draft.min_skill,
            max_skill=draft.max_skill,
        )
    )
    errors.extend(validate_accessibility(draft.accessibility))
    return errors
