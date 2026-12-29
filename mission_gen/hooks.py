"""Adapter hooks connecting mission_gen to other Life in Paradise packages.

These helpers accept plain dicts or dataclass instances so mission_gen stays
loosely coupled with `character_creator/`, `country_map/`, `weather_time/`,
`jobs_sim/`, and `driving_sim/`.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .models import Language, WorldContext


def _extract(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def context_from_character(
    character: Any,
    weather_state: Optional[Any] = None,
    map_node: Optional[Any] = None,
    job_state: Optional[Any] = None,
    driving_state: Optional[Any] = None,
    day_index: int = 1,
) -> WorldContext:
    """Build a WorldContext from optional upstream module objects or dicts."""
    identity = _extract(character, "identity")
    location = _extract(character, "location")
    vehicle = _extract(character, "vehicle")
    skills_obj = _extract(character, "skills", {})
    accessibility = _extract(character, "accessibility")

    if hasattr(skills_obj, "as_dict"):
        skills: Dict[str, int] = skills_obj.as_dict()
    elif isinstance(skills_obj, dict):
        skills = {str(k): int(v) for k, v in skills_obj.items()}
    else:
        skills = {}

    lang: Language = _extract(accessibility, "language", "fa")
    if lang not in ("fa", "en"):
        lang = "fa"

    # Prefer live map_node over character starting location if provided
    province_id = str(
        _extract(map_node, "province_id")
        or _extract(location, "province_id", "central")
    )
    city_id = str(
        _extract(map_node, "city_id")
        or _extract(location, "city_id", "paradise_capital")
    )
    city_name_fa = str(
        _extract(map_node, "city_name_fa")
        or _extract(location, "city_name_fa", "بهشت‌شهر")
    )
    city_name_en = str(
        _extract(map_node, "city_name_en")
        or _extract(location, "city_name_en", "Paradise Capital")
    )
    climate_zone = str(
        _extract(map_node, "climate_zone")
        or _extract(location, "climate_zone", "temperate")
    )

    # Prefer live job_state over character career_id
    career_id = str(
        _extract(job_state, "career_id")
        or _extract(character, "career_id", "courier")
    )

    # Prefer live driving_state vehicle over character starter vehicle
    vehicle_type = str(
        _extract(driving_state, "vehicle_type")
        or _extract(vehicle, "vehicle_type", "none")
    )

    time_of_day = str(_extract(weather_state, "time_of_day", "morning"))
    weather_condition = str(_extract(weather_state, "condition", _extract(weather_state, "weather_condition", "clear")))
    weather_alert = bool(
        _extract(weather_state, "alert_active", _extract(weather_state, "weather_alert", weather_condition in ("storm", "snow", "heatwave", "dust")))
    )

    return WorldContext(
        character_id=str(_extract(character, "character_id", _extract(identity, "name", "guest"))),
        character_level=int(_extract(character, "level", 1)),
        career_id=career_id,
        vehicle_type=vehicle_type,
        skills=skills,
        province_id=province_id,
        city_id=city_id,
        city_name_fa=city_name_fa,
        city_name_en=city_name_en,
        climate_zone=climate_zone,
        time_of_day=time_of_day,
        weather_condition=weather_condition,
        weather_alert=weather_alert,
        day_index=int(day_index),
        language=lang,
    )
