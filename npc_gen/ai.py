"""Utility-based autonomous decision making and step-by-step action loop for NPCs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .profiles import LocationRef, NPCProfile

WEATHER_LABELS: Dict[str, Dict[str, str]] = {
    "clear": {"en": "clear skies", "fa": "آسمان صاف"},
    "cloudy": {"en": "cloudy weather", "fa": "هوای ابری"},
    "rain": {"en": "rain", "fa": "باران"},
    "snow": {"en": "snow", "fa": "برف"},
    "heatwave": {"en": "extreme heatwave", "fa": "موج گرمای شدید"},
    "dust_storm": {"en": "dust storm", "fa": "طوفان گردوغبار"},
    "flood": {"en": "flood risk", "fa": "خطر سیلاب"},
    "storm": {"en": "severe storm", "fa": "طوفان شدید"},
    "earthquake": {"en": "earthquake alert", "fa": "هشدار زلزله"},
}


@dataclass
class WeatherState:
    """Weather and climate alert state passed from weather/climate modules."""

    condition: str = "clear"
    temperature_c: float = 22.0
    severity: int = 0  # 0=normal, 1=mild, 2=severe, 3=critical
    alert_level: str = "none"  # "none", "advisory", "warning", "emergency"
    description_fa: str = ""
    description_en: str = ""

    @property
    def is_severe(self) -> bool:
        return self.severity >= 2 or self.alert_level in ("warning", "emergency")

    def label(self, lang: str = "fa") -> str:
        if lang == "fa" and self.description_fa:
            return self.description_fa
        if lang == "en" and self.description_en:
            return self.description_en
        return WEATHER_LABELS.get(self.condition, {"en": self.condition, "fa": self.condition}).get(
            lang, self.condition
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "condition": self.condition,
            "temperature_c": self.temperature_c,
            "severity": self.severity,
            "alert_level": self.alert_level,
            "description_fa": self.description_fa,
            "description_en": self.description_en,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherState":
        return cls(
            condition=str(data.get("condition", "clear")),
            temperature_c=float(data.get("temperature_c", 22.0)),
            severity=int(data.get("severity", 0)),
            alert_level=str(data.get("alert_level", "none")),
            description_fa=str(data.get("description_fa", "")),
            description_en=str(data.get("description_en", "")),
        )


@dataclass
class Decision:
    """Evaluated autonomous NPC decision."""

    action: str
    score: float
    reason_fa: str
    reason_en: str
    duration_hours: float = 1.0
    location_target: str = "current"  # "home", "work", "city", "market", "current"
    aria_live: str = "polite"
    sound_event: Optional[str] = None
    score_breakdown: Dict[str, float] = field(default_factory=dict)


class NPCDecisionEngine:
    """Utility-based AI deciding what an NPC does and executing actions per tick."""

    def evaluate_actions(
        self,
        npc: NPCProfile,
        current_hour: float,
        weather_state: Optional[WeatherState] = None,
    ) -> List[Decision]:
        weather = weather_state or WeatherState()
        slot = npc.get_scheduled_slot(current_hour)
        scheduled_activity = slot.activity if slot else "idle"
        needs = npc.needs
        p = npc.personality

        candidates: List[Decision] = []

        # 1. Seek shelter during severe weather
        shelter_score = 5.0
        if weather.is_severe:
            shelter_score += 75.0 + weather.severity * 15.0
            shelter_score += p.get("cautious", 0.5) * 20.0
            shelter_score += (100.0 - needs.safety) * 0.4
            if npc.is_emergency_worker:
                shelter_score -= 35.0
        candidates.append(
            Decision(
                action="seeking_shelter",
                score=round(shelter_score, 2),
                reason_fa=f"به دلیل {weather.label('fa')} و هشدار هواشناسی برای حفظ امنیت پناه می‌گیرد.",
                reason_en=f"Seeking shelter due to {weather.label('en')} alert to stay safe.",
                duration_hours=2.0,
                location_target="home",
                aria_live="assertive" if weather.is_severe else "polite",
                sound_event="alert_weather_warning" if weather.is_severe else None,
                score_breakdown={"weather_severity": weather.severity, "safety_need": round(100 - needs.safety, 1)},
            )
        )

        # 2. Help citizens / emergency response
        help_score = 10.0 + p.get("generous", 0.5) * 22.0
        if weather.is_severe:
            if npc.is_emergency_worker:
                help_score += 95.0 + weather.severity * 12.0
            elif p.get("generous", 0.5) >= 0.72 and needs.energy >= 40:
                help_score += 50.0
        candidates.append(
            Decision(
                action="helping_citizens",
                score=round(help_score, 2),
                reason_fa=f"با توجه به شرایط {weather.label('fa')} و مسئولیت اجتماعی، به شهروندان کمک می‌کند.",
                reason_en=f"Helping citizens during {weather.label('en')} conditions.",
                duration_hours=2.0,
                location_target="city",
                aria_live="assertive" if weather.is_severe else "polite",
                sound_event="alert_emergency_help" if weather.is_severe else "npc_help",
                score_breakdown={"emergency_worker": float(npc.is_emergency_worker), "generous": p.get("generous", 0.5)},
            )
        )

        # 3. Eat
        eat_score = (100.0 - needs.hunger) * 1.15
        if scheduled_activity == "eating":
            eat_score += 22.0
        if needs.hunger < 30:
            eat_score += 35.0
        has_food = npc.inventory_count("food") > 0
        if not has_food and npc.finances.get("cash", 0.0) < 12.0:
            eat_score -= 10.0
        candidates.append(
            Decision(
                action="eating",
                score=round(eat_score, 2),
                reason_fa="گرسنه شده است و برای بازیابی انرژی غذا می‌خورد.",
                reason_en="Hungry and having a meal to restore energy.",
                duration_hours=1.0,
                location_target="home" if has_food else "market",
                aria_live="polite",
                sound_event="npc_eat",
                score_breakdown={"hunger_deficit": round(100 - needs.hunger, 1), "has_food": float(has_food)},
            )
        )

        # 4. Sleep / rest
        sleep_score = (100.0 - needs.energy) * 1.2
        if scheduled_activity == "sleeping":
            sleep_score += 35.0
        if needs.energy < 25:
            sleep_score += 40.0
        hour_mod = current_hour % 24.0
        if hour_mod >= 23.0 or hour_mod < 6.0:
            sleep_score += 25.0
        candidates.append(
            Decision(
                action="sleeping",
                score=round(sleep_score, 2),
                reason_fa="خسته است یا زمان استراحت شبانه رسیده، بنابراین استراحت می‌کند.",
                reason_en="Tired or it is bedtime, so resting to recover energy.",
                duration_hours=2.0,
                location_target="home",
                aria_live="polite",
                sound_event="npc_rest",
                score_breakdown={"energy_deficit": round(100 - needs.energy, 1)},
            )
        )

        # 5. Work shift
        work_score = 18.0 + p.get("ambitious", 0.5) * 20.0 + (100.0 - needs.money) * 0.65
        if scheduled_activity == "working":
            work_score += 42.0
        if weather.is_severe and not npc.is_emergency_worker:
            work_score -= 40.0
        candidates.append(
            Decision(
                action="working",
                score=round(work_score, 2),
                reason_fa=f"برای انجام شیفت شغلی ({npc.job_title_fa}) و کسب درآمد سر کار می‌رود.",
                reason_en=f"Working a shift as {npc.job_title_en} to earn income.",
                duration_hours=2.0,
                location_target="work",
                aria_live="polite",
                sound_event="npc_work",
                score_breakdown={"money_deficit": round(100 - needs.money, 1), "scheduled": float(scheduled_activity == "working")},
            )
        )

        # 6. Commute / drive
        commute_score = 8.0
        if scheduled_activity == "commuting":
            commute_score += 48.0
        if weather.is_severe:
            commute_score -= 30.0
        vehicle_fa = {
            "none": "پیاده",
            "bicycle": "با دوچرخه",
            "motorcycle": "با موتورسیکلت",
            "car": "با خودرو",
        }.get(npc.preferred_vehicle, "پیاده")
        vehicle_en = {
            "none": "on foot",
            "bicycle": "by bicycle",
            "motorcycle": "by motorcycle",
            "car": "by car",
        }.get(npc.preferred_vehicle, "on foot")
        candidates.append(
            Decision(
                action="commuting",
                score=round(commute_score, 2),
                reason_fa=f"طبق برنامه روزانه {vehicle_fa} در شهر رفت‌وآمد می‌کند.",
                reason_en=f"Commuting across the city {vehicle_en} per schedule.",
                duration_hours=1.0,
                location_target="work" if hour_mod < 12.0 else "home",
                aria_live="polite",
                sound_event=f"vehicle_{npc.preferred_vehicle}" if npc.preferred_vehicle != "none" else "footsteps",
                score_breakdown={"scheduled": float(scheduled_activity == "commuting")},
            )
        )

        # 7. Shop
        shop_score = 10.0
        if not has_food and npc.finances.get("cash", 0.0) >= 15.0:
            shop_score += 38.0
        if weather.is_severe:
            shop_score -= 35.0
        candidates.append(
            Decision(
                action="shopping",
                score=round(shop_score, 2),
                reason_fa="برای تهیه خوراک و اقلام ضروری به فروشگاه محلی می‌رود.",
                reason_en="Going to the local market to buy food and essentials.",
                duration_hours=1.0,
                location_target="market",
                aria_live="polite",
                sound_event="ui_shop_buy",
                score_breakdown={"needs_food": float(not has_food)},
            )
        )

        # 8. Socialize
        social_score = (100.0 - needs.social) * 0.75 + p.get("friendly", 0.5) * 18.0
        if scheduled_activity == "socializing":
            social_score += 24.0
        if weather.is_severe:
            social_score -= 45.0
        candidates.append(
            Decision(
                action="socializing",
                score=round(social_score, 2),
                reason_fa="برای رفع دلتنگی و تقویت روابط اجتماعی با دیگران گفت‌وگو می‌کند.",
                reason_en="Socializing with others to boost mood and connection.",
                duration_hours=1.0,
                location_target="city",
                aria_live="polite",
                sound_event="npc_chat",
                score_breakdown={"social_deficit": round(100 - needs.social, 1)},
            )
        )

        # 9. Leisure
        leisure_score = (100.0 - needs.fun) * 0.7 + p.get("curious", 0.5) * 12.0
        if weather.is_severe:
            leisure_score -= 25.0
        candidates.append(
            Decision(
                action="leisure",
                score=round(leisure_score, 2),
                reason_fa="کمی وقت برای تفریح و استراحت ذهنی می‌گذارد.",
                reason_en="Taking some leisure time to relax and recharge.",
                duration_hours=1.0,
                location_target="home" if weather.is_severe else "city",
                aria_live="polite",
                sound_event="npc_leisure",
                score_breakdown={"fun_deficit": round(100 - needs.fun, 1)},
            )
        )

        candidates.sort(key=lambda d: d.score, reverse=True)
        return candidates

    def decide(
        self,
        npc: NPCProfile,
        current_hour: float,
        weather_state: Optional[WeatherState] = None,
    ) -> Decision:
        return self.evaluate_actions(npc, current_hour, weather_state)[0]

    def _move_to_target(self, npc: NPCProfile, target: str) -> None:
        if target == "home":
            npc.current_location = LocationRef.from_dict(npc.home_location.to_dict())
        elif target == "work":
            npc.current_location = LocationRef.from_dict(npc.work_location.to_dict())
        # "city" and "market" keep same city/district context

    def _apply_action_effects(
        self,
        npc: NPCProfile,
        action: str,
        hours: float,
        weather: WeatherState,
    ) -> None:
        # Base passive decay
        npc.needs.apply_delta(
            hunger=-4.5 * hours,
            energy=-3.8 * hours,
            social=-2.0 * hours,
            fun=-1.8 * hours,
            safety=(-6.0 * weather.severity * hours) if weather.is_severe else (1.5 * hours),
        )

        if action == "working":
            shift_hours = max(1, npc.work_shift["end_hour"] - npc.work_shift["start_hour"])
            earned = (npc.finances.get("daily_wage", 70.0) / shift_hours) * hours
            npc.finances["cash"] = round(npc.finances.get("cash", 0.0) + earned, 2)
            npc.needs.apply_delta(money=6.0 * hours, energy=-4.5 * hours, fun=-2.0 * hours)
        elif action == "eating":
            if npc.consume_inventory_category("food", 1):
                npc.needs.apply_delta(hunger=42.0, energy=8.0, fun=4.0)
            elif npc.finances.get("cash", 0.0) >= 12.0:
                npc.finances["cash"] = round(npc.finances["cash"] - 12.0, 2)
                npc.needs.apply_delta(hunger=45.0, energy=10.0, money=-3.0, fun=6.0)
            else:
                npc.needs.apply_delta(hunger=18.0)
        elif action == "sleeping":
            npc.needs.apply_delta(energy=24.0 * hours, safety=5.0 * hours)
        elif action == "commuting":
            npc.needs.apply_delta(energy=-2.5 * hours, fun=-1.0 * hours)
        elif action == "socializing":
            npc.needs.apply_delta(social=26.0 * hours, fun=14.0 * hours)
        elif action == "shopping":
            if npc.finances.get("cash", 0.0) >= 15.0:
                npc.finances["cash"] = round(npc.finances["cash"] - 15.0, 2)
                npc.add_inventory_item("market_meal", "غذای آماده", "Market meal", qty=2, category="food")
                npc.needs.apply_delta(money=-4.0, fun=4.0)
        elif action == "seeking_shelter":
            npc.needs.apply_delta(safety=28.0 * hours, energy=3.0 * hours, fun=-3.0 * hours)
        elif action == "helping_citizens":
            npc.needs.apply_delta(social=14.0 * hours, safety=8.0 * hours, energy=-5.5 * hours, fun=5.0 * hours)
        elif action == "leisure":
            npc.needs.apply_delta(fun=24.0 * hours, energy=4.0 * hours)

        npc.update_mood_from_needs()

    def tick(
        self,
        npc: NPCProfile,
        hours: float = 1.0,
        current_hour: float = 8.0,
        weather_state: Optional[WeatherState] = None,
        lang: str = "fa",
    ) -> Dict[str, Any]:
        """Advance an NPC by `hours`, deciding or continuing an autonomous action."""
        weather = weather_state or WeatherState()
        interrupted = (
            weather.is_severe
            and npc.current_activity not in ("seeking_shelter", "helping_citizens")
        )

        new_decision: Optional[Decision] = None
        if interrupted or npc.current_activity == "idle" or npc.current_action_remaining_hours <= 0.0:
            new_decision = self.decide(npc, current_hour, weather)
            npc.current_activity = new_decision.action
            npc.current_action_remaining_hours = new_decision.duration_hours
            npc.current_action_reason_fa = new_decision.reason_fa
            npc.current_action_reason_en = new_decision.reason_en
            self._move_to_target(npc, new_decision.location_target)
            npc.log_activity(
                hour=current_hour,
                action=new_decision.action,
                reason_fa=new_decision.reason_fa,
                reason_en=new_decision.reason_en,
                aria_live=new_decision.aria_live,
                sound_event=new_decision.sound_event,
            )

        self._apply_action_effects(npc, npc.current_activity, hours, weather)
        npc.current_action_remaining_hours = max(0.0, round(npc.current_action_remaining_hours - hours, 2))
        npc.is_available = npc.current_activity not in ("sleeping", "seeking_shelter")

        aria_live = "assertive" if (weather.is_severe and npc.current_activity in ("seeking_shelter", "helping_citizens")) else "polite"
        sound_event = new_decision.sound_event if new_decision else None

        reason = npc.current_action_reason_fa if lang == "fa" else npc.current_action_reason_en
        if lang == "en":
            msg = f"{npc.full_name_en} is {npc.activity_label('en')}: {reason}"
        else:
            msg = f"{npc.full_name_fa} {npc.activity_label('fa')} است: {reason}"

        return {
            "npc_id": npc.npc_id,
            "hour": round(current_hour % 24.0, 2),
            "action": npc.current_activity,
            "new_decision": new_decision is not None,
            "interrupted_by_weather": interrupted,
            "message": msg,
            "message_fa": f"{npc.full_name_fa} {npc.activity_label('fa')} است: {npc.current_action_reason_fa}",
            "message_en": f"{npc.full_name_en} is {npc.activity_label('en')}: {npc.current_action_reason_en}",
            "aria_live": aria_live,
            "sound_event": sound_event,
            "mood": npc.mood,
            "needs": npc.needs.to_dict(),
        }
