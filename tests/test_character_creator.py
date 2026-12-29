"""Pytest-compatible unit tests for character_creator package."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from character_creator import (
    PRESETS,
    SCHEMA_VERSION,
    SKILL_KEYS,
    CharacterBuilder,
    CharacterValidationError,
    SkillSet,
    describe_character,
    dumps_character,
    load_character,
    loads_character,
    save_character,
    validate_accessibility,
    validate_skills,
)
from character_creator.models import AccessibilityProfile


def test_build_full_character_fa() -> None:
    builder = (
        CharacterBuilder(lang="fa")
        .set_identity(name="آرش راد", pronoun_id="he", age=28, bio="پیک باتجربه")
        .set_location("paradise_capital")
        .set_career("courier")
        .set_vehicle("motorcycle")
        .set_skills(
            {
                "driving": 6,
                "stamina": 5,
                "communication": 4,
                "medical": 2,
                "engineering": 3,
                "cooking": 2,
                "coding": 2,
                "navigation": 7,
                "finance": 5,
            }
        )
        .set_accessibility(
            language="fa",
            verbosity="detailed",
            audio_cue_level="high",
            auto_navigation_hints=True,
            pace="relaxed",
        )
    )
    char = builder.build()

    assert char.schema_version == SCHEMA_VERSION == 1
    assert char.identity.name == "آرش راد"
    assert char.location.city_id == "paradise_capital"
    assert char.vehicle.vehicle_type == "motorcycle"
    # Career bonus adds +1 driving, +1 navigation, +1 stamina
    assert char.skills.driving == 7
    assert char.skills.navigation == 8
    assert char.skills.stamina == 6
    assert char.money == 950 - 420
    assert char.vitals.health == 100
    assert len(char.inventory) >= 4
    assert any(a.sound_key == "character_created" for a in builder.announcements)


def test_all_presets_are_balanced_and_valid() -> None:
    for preset_id in PRESETS:
        builder = CharacterBuilder(lang="en").apply_preset(preset_id, name="Test User")
        char = builder.build()
        assert char.preset_id == preset_id
        assert char.money >= 0


def test_deterministic_randomization() -> None:
    c1 = CharacterBuilder(lang="en").randomize(seed=2026).build()
    c2 = CharacterBuilder(lang="en").randomize(seed=2026).build()
    c3 = CharacterBuilder(lang="en").randomize(seed=2027).build()

    assert c1.to_dict() == c2.to_dict()
    assert c1.skills.as_dict() != c3.skills.as_dict() or c1.identity.name != c3.identity.name


def test_validation_errors_localized_fa_and_en() -> None:
    builder_fa = CharacterBuilder(lang="fa")
    ok_fa, errs_fa = builder_fa.validate()
    assert not ok_fa
    codes_fa = {e.code for e in errs_fa}
    assert "name_required" in codes_fa
    assert "location_required" in codes_fa
    assert "career_required" in codes_fa
    assert "skill_budget_unspent" in codes_fa
    assert all(e.message("fa") for e in errs_fa)
    assert all(e.message("en") for e in errs_fa)
    assert builder_fa.announcements[-1].politeness == "assertive"

    # Build should raise CharacterValidationError
    raised = False
    try:
        builder_fa.build()
    except CharacterValidationError as exc:
        raised = True
        assert exc.errors
    assert raised


def test_skill_point_buy_validation() -> None:
    over = SkillSet(**{k: 5 for k in SKILL_KEYS})  # sum = 45 > 36
    errs = validate_skills(over, point_budget=36)
    assert any(e.code == "skill_budget_exceeded" for e in errs)

    out_of_range = SkillSet(**{k: 4 for k in SKILL_KEYS})
    out_of_range.driving = 9
    out_of_range.stamina = 3
    errs2 = validate_skills(out_of_range, point_budget=36, min_skill=1, max_skill=8)
    assert any(e.code == "skill_out_of_range" for e in errs2)


def test_accessibility_validation() -> None:
    bad = AccessibilityProfile(language="de", verbosity="huge", audio_cue_level="max", pace="turbo")  # type: ignore[arg-type]
    errs = validate_accessibility(bad)
    codes = {e.code for e in errs}
    assert codes == {
        "invalid_language",
        "invalid_verbosity",
        "invalid_audio_cue_level",
        "invalid_pace",
    }


def test_describe_character_bilingual_and_verbosity() -> None:
    char = CharacterBuilder(lang="fa").apply_preset("coastal_responder", name="سارا").build()
    fa_detailed = describe_character(char, lang="fa", verbosity="detailed")
    fa_brief = describe_character(char, lang="fa", verbosity="brief")
    en_detailed = describe_character(char, lang="en", verbosity="detailed")
    en_brief = describe_character(char, lang="en", verbosity="brief")

    assert "سارا" in fa_detailed and "بندر آزادی" in fa_detailed
    assert len(fa_detailed) > len(fa_brief)
    assert "Coastal Responder" in en_detailed or "Emergency Paramedic" in en_detailed
    assert len(en_detailed) > len(en_brief)


def test_json_save_load_roundtrip_and_schema_guard() -> None:
    char = CharacterBuilder(lang="fa").apply_preset("oasis_developer", name="نیما").build()
    raw = dumps_character(char)
    parsed = json.loads(raw)
    assert parsed["schema_version"] == 1
    restored = loads_character(raw)
    assert restored.to_dict() == char.to_dict()

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "char.json"
        save_character(char, path)
        loaded = load_character(path)
        assert loaded.to_dict() == char.to_dict()

    bad = dict(parsed)
    bad["schema_version"] = 99
    try:
        loads_character(json.dumps(bad))
        assert False, "Expected ValueError for unsupported schema_version"
    except ValueError:
        pass
