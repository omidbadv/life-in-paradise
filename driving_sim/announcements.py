"""Screen-reader-friendly Persian and English cues for driving simulator."""

from __future__ import annotations

from typing import Any, Dict, List

from .environment import RoadConditions, RoadHazard, TrafficSignal
from .vehicles import VehicleClass, VehicleState

LANE_NAMES_FA = {0: "خط چپ", 1: "خط وسط", 2: "خط راست"}
LANE_NAMES_EN = {0: "left lane", 1: "center lane", 2: "right lane"}


def live_cue(text: str, lang: str = "fa", priority: str = "polite", sound_event: str = "") -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "text": text,
        "lang": lang,
        "priority": priority if priority in ("polite", "assertive") else "polite",
    }
    if sound_event:
        payload["sound_event"] = sound_event
    return payload


def announce_telemetry(state: VehicleState, lang: str = "fa") -> Dict[str, Any]:
    lane_fa = LANE_NAMES_FA.get(state.lane, "نامشخص")
    lane_en = LANE_NAMES_EN.get(state.lane, "unknown lane")
    if lang == "fa":
        unit = "دور بر دقیقه" if state.vehicle_class != VehicleClass.BICYCLE else "ریتم رکاب"
        energy_part = (
            f"سوخت {state.fuel_pct:.0f} درصد"
            if state.vehicle_class != VehicleClass.BICYCLE
            else f"انرژی رکاب‌زن {state.stamina_pct:.0f} درصد"
        )
        text = (
            f"{state.vehicle_class.label_fa}: سرعت {state.speed_kmh:.0f} کیلومتر بر ساعت، "
            f"دنده {state.gear}، {unit} {state.rpm_or_cadence:.0f}، {lane_fa}، {energy_part}."
        )
    else:
        unit = "RPM" if state.vehicle_class != VehicleClass.BICYCLE else "cadence"
        energy_part = (
            f"fuel {state.fuel_pct:.0f} percent"
            if state.vehicle_class != VehicleClass.BICYCLE
            else f"stamina {state.stamina_pct:.0f} percent"
        )
        text = (
            f"{state.vehicle_class.label_en}: {state.speed_kmh:.0f} km/h, "
            f"gear {state.gear}, {unit} {state.rpm_or_cadence:.0f}, {lane_en}, {energy_part}."
        )
    return live_cue(text, lang=lang, priority="polite")


def announce_turn_by_turn(
    instruction: str,
    distance_m: float,
    lang: str = "fa",
) -> Dict[str, Any]:
    if lang == "fa":
        text = f"در {distance_m:.0f} متری: {instruction}."
    else:
        text = f"In {distance_m:.0f} meters: {instruction}."
    return live_cue(text, lang=lang, priority="polite", sound_event="notification_chime")


def announce_alerts(
    signal: TrafficSignal,
    hazards: List[RoadHazard],
    conditions: RoadConditions,
    state: VehicleState,
    lang: str = "fa",
) -> List[Dict[str, Any]]:
    cues: List[Dict[str, Any]] = []
    if signal == TrafficSignal.RED and state.speed_kmh > 1.0:
        msg = (
            "چراغ قرمز است! ترمز کنید."
            if lang == "fa"
            else "Red light ahead! Apply brakes."
        )
        cues.append(live_cue(msg, lang=lang, priority="assertive", sound_event="error_tone"))
    for hz in hazards:
        if hz.distance_m <= 60.0 and hz.lane == state.lane:
            msg = (
                f"هشدار در {hz.distance_m:.0f} متری: {hz.description_fa}."
                if lang == "fa"
                else f"Warning in {hz.distance_m:.0f} meters: {hz.description_en}."
            )
            cues.append(live_cue(msg, lang=lang, priority="assertive", sound_event="notification_chime"))
    if conditions.headlights_recommended and not state.headlights_on:
        msg = (
            "دید کم است؛ روشن کردن چراغ‌ها توصیه می‌شود."
            if lang == "fa"
            else "Low visibility; turning on headlights is recommended."
        )
        cues.append(live_cue(msg, lang=lang, priority="polite"))
    return cues
