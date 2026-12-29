"""Accessible step-by-step CharacterBuilder with presets and deterministic randomization."""

from __future__ import annotations

import copy
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import announce_validation_errors, describe_character, make_announcement
from .catalog import (
    BASE_STARTER_ITEMS,
    CAREERS,
    LOCATIONS,
    PRESETS,
    PRONOUN_OPTIONS,
    VEHICLES,
)
from .models import (
    SKILL_KEYS,
    AccessibilityProfile,
    AriaAnnouncement,
    AudioCueLevel,
    CharacterProfile,
    CreationDraft,
    InventoryItem,
    Language,
    PacePreference,
    SkillSet,
    ValidationErrorItem,
    VehicleType,
    Verbosity,
    VitalStats,
)
from .validation import validate_draft

_RANDOM_NAMES_FA = ("آرش", "سارا", "نیما", "مریم", "کیان", "نگار", "پارسا", "هستی", "سینا", "دریا")
_RANDOM_NAMES_EN = ("Arash", "Sara", "Nima", "Maryam", "Kian", "Negar", "Parsa", "Hasti", "Sina", "Darya")


class CharacterValidationError(ValueError):
    """Raised when finalizing a draft that has validation errors."""

    def __init__(self, errors: List[ValidationErrorItem], lang: Language = "fa") -> None:
        self.errors = errors
        self.lang = lang
        super().__init__(" | ".join(err.message(lang) for err in errors))


class CharacterBuilder:
    """Fluent, screen-reader-friendly character creation controller."""

    def __init__(
        self,
        lang: Language = "fa",
        point_budget: int = 36,
        min_skill: int = 1,
        max_skill: int = 8,
    ) -> None:
        self.draft = CreationDraft(
            accessibility=AccessibilityProfile(language=lang),
            point_budget=point_budget,
            min_skill=min_skill,
            max_skill=max_skill,
        )
        self.announcements: List[AriaAnnouncement] = []
        self._emit(
            "فرآیند ساخت کاراکتر شروع شد." if lang == "fa" else "Character creation started.",
            sound_key="ui_open",
        )

    @property
    def lang(self) -> Language:
        return self.draft.accessibility.language

    def _emit(
        self,
        text: str,
        politeness: str = "polite",
        sound_key: Optional[str] = None,
    ) -> AriaAnnouncement:
        ann = make_announcement(
            text=text,
            lang=self.lang,
            politeness=politeness,  # type: ignore[arg-type]
            sound_key=sound_key,
        )
        self.announcements.append(ann)
        return ann

    def set_identity(
        self,
        name: str,
        pronoun_id: str = "neutral",
        age: int = 24,
        bio: str = "",
    ) -> "CharacterBuilder":
        self.draft.identity.name = name.strip()
        self.draft.identity.pronoun_id = pronoun_id
        self.draft.identity.age = int(age)
        self.draft.identity.bio = bio.strip()
        pronoun_label = PRONOUN_OPTIONS.get(pronoun_id, {}).get(self.lang, pronoun_id)
        if self.lang == "fa":
            self._emit(f"هویت ثبت شد: {self.draft.identity.name}، {age} ساله، ضمیر {pronoun_label}.", sound_key="ui_select")
        else:
            self._emit(f"Identity set: {self.draft.identity.name}, age {age}, pronouns {pronoun_label}.", sound_key="ui_select")
        return self

    def set_location(self, city_id: str) -> "CharacterBuilder":
        if city_id not in LOCATIONS:
            raise KeyError(f"Unknown city_id: {city_id}")
        loc = copy.deepcopy(LOCATIONS[city_id])
        self.draft.location = loc
        if self.lang == "fa":
            self._emit(f"محل شروع انتخاب شد: شهر {loc.city_name_fa}، {loc.province_name_fa}.", sound_key="ui_select")
        else:
            self._emit(f"Starting location set: {loc.city_name_en}, {loc.province_name_en}.", sound_key="ui_select")
        return self

    def set_career(self, career_id: str) -> "CharacterBuilder":
        if career_id not in CAREERS:
            raise KeyError(f"Unknown career_id: {career_id}")
        self.draft.career_id = career_id
        meta = CAREERS[career_id]
        name = meta["name_fa"] if self.lang == "fa" else meta["name_en"]
        if self.lang == "fa":
            self._emit(f"شغل شروع انتخاب شد: {name}.", sound_key="ui_select")
        else:
            self._emit(f"Starting career set: {name}.", sound_key="ui_select")
        return self

    def set_vehicle(self, vehicle_type: VehicleType) -> "CharacterBuilder":
        if vehicle_type not in VEHICLES:
            raise KeyError(f"Unknown vehicle_type: {vehicle_type}")
        self.draft.vehicle_type = vehicle_type
        label = VEHICLES[vehicle_type].display_label(self.lang)
        if self.lang == "fa":
            self._emit(f"وسیله نقلیه انتخاب شد: {label}.", sound_key="vehicle_select")
        else:
            self._emit(f"Starter vehicle set: {label}.", sound_key="vehicle_select")
        return self

    def set_skills(self, allocations: Dict[str, int]) -> "CharacterBuilder":
        for key, value in allocations.items():
            self.draft.skills.set(key, int(value))
        remaining = self.remaining_skill_points()
        if self.lang == "fa":
            self._emit(
                f"مهارت‌ها به‌روزرسانی شد. امتیاز باقی‌مانده: {remaining}.",
                sound_key="ui_tick",
            )
        else:
            self._emit(
                f"Skills updated. Remaining points: {remaining}.",
                sound_key="ui_tick",
            )
        return self

    def remaining_skill_points(self) -> int:
        return self.draft.point_budget - self.draft.skills.total_points()

    def set_accessibility(
        self,
        language: Optional[Language] = None,
        verbosity: Optional[Verbosity] = None,
        audio_cue_level: Optional[AudioCueLevel] = None,
        auto_navigation_hints: Optional[bool] = None,
        pace: Optional[PacePreference] = None,
    ) -> "CharacterBuilder":
        acc = self.draft.accessibility
        if language is not None:
            acc.language = language
        if verbosity is not None:
            acc.verbosity = verbosity
        if audio_cue_level is not None:
            acc.audio_cue_level = audio_cue_level
        if auto_navigation_hints is not None:
            acc.auto_navigation_hints = bool(auto_navigation_hints)
        if pace is not None:
            acc.pace = pace
        if self.lang == "fa":
            self._emit("تنظیمات دسترس‌پذیری ذخیره شد.", sound_key="ui_confirm")
        else:
            self._emit("Accessibility preferences updated.", sound_key="ui_confirm")
        return self

    def apply_preset(self, preset_id: str, name: Optional[str] = None) -> "CharacterBuilder":
        if preset_id not in PRESETS:
            raise KeyError(f"Unknown preset_id: {preset_id}")
        preset = PRESETS[preset_id]
        self.draft.preset_id = preset_id
        self.set_career(str(preset["career_id"]))
        self.set_location(str(preset["city_id"]))
        self.set_vehicle(preset["vehicle_type"])  # type: ignore[arg-type]
        self.set_skills(preset["skills"])  # type: ignore[arg-type]
        if name is not None:
            self.set_identity(name=name, pronoun_id=self.draft.identity.pronoun_id, age=self.draft.identity.age)
        label = preset["label_fa"] if self.lang == "fa" else preset["label_en"]
        if self.lang == "fa":
            self._emit(f"الگوی آماده «{label}» اعمال شد.", sound_key="ui_confirm")
        else:
            self._emit(f"Preset '{label}' applied.", sound_key="ui_confirm")
        return self

    def randomize(self, seed: int = 42, preserve_accessibility: bool = True) -> "CharacterBuilder":
        """Deterministically generate a balanced character draft from a seed."""
        rng = random.Random(seed)
        self.draft.seed = seed
        old_acc = copy.deepcopy(self.draft.accessibility)

        name_pool = _RANDOM_NAMES_FA if self.lang == "fa" else _RANDOM_NAMES_EN
        name = rng.choice(name_pool)
        pronoun_id = rng.choice(list(PRONOUN_OPTIONS.keys()))
        age = rng.randint(20, 48)
        self.set_identity(name=name, pronoun_id=pronoun_id, age=age)

        city_id = rng.choice(list(LOCATIONS.keys()))
        career_id = rng.choice(list(CAREERS.keys()))
        self.set_location(city_id)
        self.set_career(career_id)

        starting_money = int(CAREERS[career_id]["starting_money"])  # type: ignore[arg-type]
        affordable_vehicles = [
            v_type for v_type, v in VEHICLES.items() if v.cost <= starting_money
        ]
        self.set_vehicle(rng.choice(affordable_vehicles))

        # Distribute exact point_budget randomly while respecting min/max bounds
        skills = {k: self.draft.min_skill for k in SKILL_KEYS}
        points_left = self.draft.point_budget - sum(skills.values())
        keys = list(SKILL_KEYS)
        while points_left > 0:
            candidate = rng.choice(keys)
            if skills[candidate] < self.draft.max_skill:
                skills[candidate] += 1
                points_left -= 1
        self.set_skills(skills)

        if preserve_accessibility:
            self.draft.accessibility = old_acc

        if self.lang == "fa":
            self._emit(f"کاراکتر تصادفی متوازن با بذر {seed} ساخته شد.", sound_key="ui_randomize")
        else:
            self._emit(f"Balanced random character generated with seed {seed}.", sound_key="ui_randomize")
        return self

    def validate(self) -> Tuple[bool, List[ValidationErrorItem]]:
        errors = validate_draft(self.draft)
        self.announcements.append(announce_validation_errors(errors, lang=self.lang))
        return (len(errors) == 0, errors)

    def build(self) -> CharacterProfile:
        is_valid, errors = self.validate()
        if not is_valid:
            raise CharacterValidationError(errors, lang=self.lang)

        assert self.draft.location is not None
        assert self.draft.career_id is not None

        career_meta = CAREERS[self.draft.career_id]
        vehicle = copy.deepcopy(VEHICLES[self.draft.vehicle_type])
        starting_money = int(career_meta["starting_money"]) - vehicle.cost  # type: ignore[arg-type]
        starting_rep = int(career_meta["starting_reputation"])  # type: ignore[arg-type]

        # Apply small career skill bonuses as gameplay bonuses (capped at 10)
        final_skills = SkillSet.from_dict(self.draft.skills.to_dict())
        bonuses: Dict[str, int] = career_meta["skill_bonuses"]  # type: ignore[assignment]
        for k, bonus in bonuses.items():
            final_skills.set(k, min(10, final_skills.get(k) + bonus))

        inventory: List[InventoryItem] = [copy.deepcopy(i) for i in BASE_STARTER_ITEMS]
        inventory.extend(copy.deepcopy(i) for i in career_meta["items"])  # type: ignore[arg-type]

        # Deterministic ID when seed is supplied, otherwise derived from name+location+career
        seed_tag = self.draft.seed if self.draft.seed is not None else abs(
            hash((self.draft.identity.name, self.draft.location.city_id, self.draft.career_id))
        ) % 1_000_000
        character_id = f"char_{self.draft.location.city_id}_{seed_tag}"

        profile = CharacterProfile(
            character_id=character_id,
            identity=copy.deepcopy(self.draft.identity),
            location=copy.deepcopy(self.draft.location),
            career_id=self.draft.career_id,
            career_name_fa=str(career_meta["name_fa"]),
            career_name_en=str(career_meta["name_en"]),
            vehicle=vehicle,
            skills=final_skills,
            accessibility=copy.deepcopy(self.draft.accessibility),
            vitals=VitalStats(health=100, energy=100, stress=10, hunger=15),
            inventory=inventory,
            money=starting_money,
            reputation=starting_rep,
            level=1,
            xp=0,
            preset_id=self.draft.preset_id,
            seed=self.draft.seed,
        )

        summary = describe_character(profile, lang=self.lang, verbosity="brief")
        self._emit(
            f"ساخت کاراکتر تکمیل شد. {summary}" if self.lang == "fa" else f"Character created. {summary}",
            sound_key="character_created",
        )
        return profile
