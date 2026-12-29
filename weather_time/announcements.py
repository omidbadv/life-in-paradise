"""Screen-reader-friendly Persian and English announcements for weather & time."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .climate_profiles import AlertLevel, WeatherCondition, get_climate_profile
from .time_system import TimeSystem
from .weather_system import TransitActivityModifiers, WeatherAlert, WeatherState

CONDITION_LABELS_EN: Dict[WeatherCondition, str] = {
    WeatherCondition.CLEAR: "clear skies",
    WeatherCondition.PARTLY_CLOUDY: "partly cloudy",
    WeatherCondition.CLOUDY: "overcast",
    WeatherCondition.LIGHT_RAIN: "light rain",
    WeatherCondition.HEAVY_RAIN: "heavy rain",
    WeatherCondition.THUNDERSTORM: "thunderstorm",
    WeatherCondition.FOG: "foggy",
    WeatherCondition.DUST_STORM: "dust storm",
    WeatherCondition.SNOW: "snow",
    WeatherCondition.HEATWAVE: "heatwave",
    WeatherCondition.WINDY: "windy",
}

CONDITION_LABELS_FA: Dict[WeatherCondition, str] = {
    WeatherCondition.CLEAR: "آسمان صاف",
    WeatherCondition.PARTLY_CLOUDY: "کمی ابری",
    WeatherCondition.CLOUDY: "ابری",
    WeatherCondition.LIGHT_RAIN: "باران سبک",
    WeatherCondition.HEAVY_RAIN: "باران شدید",
    WeatherCondition.THUNDERSTORM: "رگبار و رعدوبرق",
    WeatherCondition.FOG: "مه‌آلود",
    WeatherCondition.DUST_STORM: "طوفان گردوخاک",
    WeatherCondition.SNOW: "برفی",
    WeatherCondition.HEATWAVE: "موج گرما",
    WeatherCondition.WINDY: "وزش باد شدید",
}


def condition_label(condition: WeatherCondition, lang: str = "fa") -> str:
    return CONDITION_LABELS_FA[condition] if lang == "fa" else CONDITION_LABELS_EN[condition]


def announce_time(time_system: TimeSystem, lang: str = "fa", concise: bool = False) -> str:
    if lang == "fa":
        if concise:
            return f"ساعت {time_system.formatted_time('fa')}، {time_system.day_phase.label_fa}."
        return (
            f"ساعت {time_system.formatted_time('fa')}، {time_system.day_phase.label_fa}. "
            f"{time_system.formatted_date('fa')}، فصل {time_system.season.label_fa}."
        )
    if concise:
        return f"It is {time_system.formatted_time('en')}, {time_system.day_phase.label_en}."
    return (
        f"It is {time_system.formatted_time('en')}, {time_system.day_phase.label_en}. "
        f"{time_system.formatted_date('en')}, {time_system.season.label_en}."
    )


def announce_weather(
    state: WeatherState,
    zone_name: Optional[str] = None,
    lang: str = "fa",
    concise: bool = False,
) -> str:
    profile = get_climate_profile(state.zone_id)
    label = condition_label(state.condition, lang=lang)
    zone_text = zone_name or (profile.name_fa if lang == "fa" else profile.name_en)

    if lang == "fa":
        if concise:
            return f"{zone_text}: {label}، دما {state.temperature_c:.0f} درجه."
        parts = [
            f"وضعیت هوای {zone_text}: {label}.",
            f"دما {state.temperature_c:.1f} درجه سانتی‌گراد، دمای محسوس {state.feels_like_c:.1f} درجه.",
            f"رطوبت {state.humidity_pct:.0f} درصد، سرعت باد {state.wind_speed_kmh:.0f} کیلومتر بر ساعت.",
            f"دید افقی {state.visibility_km:.1f} کیلومتر.",
        ]
        if state.precipitation_mm_h > 0:
            parts.append(f"شدت بارش {state.precipitation_mm_h:.1f} میلی‌متر در ساعت.")
        if state.uv_index > 0:
            parts.append(f"شاخص فرابنفش {state.uv_index:.1f}.")
        return " ".join(parts)

    if concise:
        return f"{zone_text}: {label}, {state.temperature_c:.0f} degrees Celsius."
    parts = [
        f"Weather in {zone_text}: {label}.",
        f"Temperature {state.temperature_c:.1f} degrees Celsius, feels like {state.feels_like_c:.1f}.",
        f"Humidity {state.humidity_pct:.0f} percent, wind {state.wind_speed_kmh:.0f} kilometers per hour.",
        f"Visibility {state.visibility_km:.1f} kilometers.",
    ]
    if state.precipitation_mm_h > 0:
        parts.append(f"Precipitation {state.precipitation_mm_h:.1f} millimeters per hour.")
    if state.uv_index > 0:
        parts.append(f"UV index {state.uv_index:.1f}.")
    return " ".join(parts)


def announce_alerts(alerts: List[WeatherAlert], lang: str = "fa") -> List[str]:
    if lang == "fa":
        return [f"{a.title_fa}: {a.message_fa}" for a in alerts]
    return [f"{a.title_en}: {a.message_en}" for a in alerts]


def announce_transition(
    old_state: WeatherState,
    new_state: WeatherState,
    lang: str = "fa",
) -> Optional[str]:
    if old_state.condition == new_state.condition:
        return None
    old_lbl = condition_label(old_state.condition, lang=lang)
    new_lbl = condition_label(new_state.condition, lang=lang)
    if lang == "fa":
        return f"تغییر وضعیت هوا: از {old_lbl} به {new_lbl}."
    return f"Weather changed from {old_lbl} to {new_lbl}."


def announce_transit_impact(
    modifiers: TransitActivityModifiers,
    route_label: str = "METB01",
    lang: str = "fa",
) -> str:
    delay_pct = max(0, int(round((modifiers.road_traffic_multiplier - 1.0) * 100)))
    if lang == "fa":
        if delay_pct == 0:
            return f"مسیر {route_label} بدون تاخیر ناشی از آب‌وهوا در حال حرکت است."
        return f"مسیر {route_label} به دلیل شرایط جوی حدود {delay_pct} درصد کندتر از حالت عادی است."
    if delay_pct == 0:
        return f"Route {route_label} is operating with no weather delays."
    return f"Route {route_label} is running about {delay_pct} percent slower due to weather."


def announce_snapshot(
    time_system: TimeSystem,
    state: WeatherState,
    zone_name: Optional[str] = None,
    lang: str = "fa",
    concise: bool = False,
) -> str:
    pieces = [
        announce_time(time_system, lang=lang, concise=concise),
        announce_weather(state, zone_name=zone_name, lang=lang, concise=concise),
    ]
    pieces.extend(announce_alerts(state.alerts, lang=lang))
    return " ".join(pieces)


def build_live_region_event(
    text: str,
    lang: str = "fa",
    alert_level: AlertLevel = AlertLevel.NONE,
) -> Dict[str, Any]:
    """Return a screen-reader live region payload compatible with aria-live UIs."""
    return {
        "text": text,
        "lang": lang,
        "priority": alert_level.priority,
    }
