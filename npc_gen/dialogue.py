"""Context-aware bilingual (fa/en) NPC dialogue system with aria-live and sound events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .ai import WeatherState
from .profiles import NPCProfile

TONE_EFFECTS: Dict[str, tuple[float, float]] = {
    "friendly": (6.0, 8.0),
    "polite": (4.0, 6.0),
    "humorous": (5.0, 7.0),
    "concerned": (7.0, 7.0),
    "direct": (1.0, 4.0),
    "rude": (-10.0, 3.0),
}


def _time_of_day(hour: float) -> str:
    h = hour % 24.0
    if 5.0 <= h < 12.0:
        return "morning"
    if 12.0 <= h < 17.0:
        return "afternoon"
    if 17.0 <= h < 21.0:
        return "evening"
    return "night"


@dataclass
class DialogueResponse:
    """Accessible response returned by DialogueEngine.respond()."""

    speaker_id: str
    speaker_name: str
    intent: str
    text: str
    text_fa: str
    text_en: str
    aria_live: str = "polite"
    sound_event: str = "ui_dialogue_talk"
    mood_after: str = "neutral"
    trust_delta: float = 0.0
    relationship_tier: str = "stranger"
    choices: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "speaker_id": self.speaker_id,
            "speaker_name": self.speaker_name,
            "intent": self.intent,
            "text": self.text,
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "aria_live": self.aria_live,
            "sound_event": self.sound_event,
            "mood_after": self.mood_after,
            "trust_delta": round(self.trust_delta, 2),
            "relationship_tier": self.relationship_tier,
            "choices": [dict(c) for c in self.choices],
        }


class DialogueEngine:
    """Generates context-aware Persian & English NPC replies."""

    def _default_choices(self, weather: WeatherState) -> List[Dict[str, str]]:
        choices = [
            {"intent": "small_talk", "fa": "احوالپرسی و گپ کوتاه", "en": "Make small talk"},
            {"intent": "ask_weather", "fa": "پرسش درباره آب‌وهوا", "en": "Ask about the weather"},
            {"intent": "ask_job", "fa": "پرسش درباره شغل", "en": "Ask about their job"},
            {"intent": "ask_mission", "fa": "پرسش درباره کار یا مأموریت", "en": "Ask if they need help"},
        ]
        if weather.is_severe:
            choices.insert(0, {"intent": "emergency", "fa": "بررسی وضعیت هشدار هواشناسی", "en": "Check emergency alert"})
        return choices

    def respond(
        self,
        npc: NPCProfile,
        player_id: str = "player",
        intent: str = "greeting",
        tone: str = "friendly",
        lang: str = "fa",
        current_hour: float = 10.0,
        weather_state: Optional[WeatherState] = None,
    ) -> DialogueResponse:
        weather = weather_state or WeatherState()
        rel = npc.get_relationship(player_id)
        tod = _time_of_day(current_hour)

        base_trust, base_fam = TONE_EFFECTS.get(tone, (2.0, 5.0))
        if tone == "friendly" and npc.personality.get("friendly", 0.5) >= 0.65:
            base_trust += 2.0
        if tone == "rude" and npc.personality.get("calm", 0.5) < 0.45:
            base_trust -= 3.0
        rel.update(base_trust, base_fam, hour=current_hour)

        # Slightly boost social need from talking
        npc.needs.apply_delta(social=8.0, fun=3.0 if base_trust >= 0 else -5.0)
        npc.update_mood_from_needs()

        tod_fa = {"morning": "صبح", "afternoon": "ظهر", "evening": "عصر", "night": "شب"}[tod]
        tod_en = tod

        greet_word_fa = {
            "morning": "صبح بخیر",
            "afternoon": "ظهر بخیر",
            "evening": "عصر بخیر",
            "night": "شب بخیر",
        }[tod]
        greet_word_en = {
            "morning": "Good morning",
            "afternoon": "Good afternoon",
            "evening": "Good evening",
            "night": "Good evening",
        }[tod]

        tier = rel.tier()
        aria_live = "polite"
        sound_event = "ui_dialogue_talk"

        if tone == "rude":
            text_fa = f"من {npc.full_name_fa} هستم. ترجیح می‌دهم محترمانه‌تر با هم صحبت کنیم."
            text_en = f"I'm {npc.full_name_en}. I'd appreciate it if we kept things respectful."
            sound_event = "npc_trust_down"
        elif intent == "emergency" or (weather.is_severe and intent in ("greeting", "ask_weather")):
            aria_live = "assertive"
            sound_event = "alert_weather_warning"
            if npc.is_emergency_worker:
                text_fa = (
                    f"هشدار {weather.label('fa')} فعال است! من به‌عنوان {npc.job_title_fa} در حال کمک به مردم هستم. "
                    "لطفاً در مکان امن بمانید."
                )
                text_en = (
                    f"{weather.label('en').title()} alert is active! As a {npc.job_title_en}, I'm out helping citizens. "
                    "Please stay somewhere safe."
                )
            else:
                text_fa = (
                    f"هوا خیلی خطرناک است ({weather.label('fa')})! بهتر است هرچه زودتر به یک پناهگاه یا خانه برویم."
                )
                text_en = (
                    f"The weather is dangerous ({weather.label('en')})! We should head to shelter right away."
                )
        elif intent == "greeting":
            sound_event = "ui_dialogue_greet"
            if tier in ("friend", "close_friend"):
                text_fa = (
                    f"{greet_word_fa}! خوشحالم دوباره می‌بینمت. من {npc.full_name_fa} هستم "
                    f"و الان حالم {npc.mood_label('fa')} است."
                )
                text_en = (
                    f"{greet_word_en}! Great to see you again. It's {npc.full_name_en}, "
                    f"and I'm feeling {npc.mood_label('en')} right now."
                )
            elif tier == "wary":
                text_fa = f"{greet_word_fa}. کاری با من داشتی؟ الان کمی {npc.mood_label('fa')} هستم."
                text_en = f"{greet_word_en}. Did you need something? I'm feeling a bit {npc.mood_label('en')}."
            else:
                text_fa = (
                    f"{greet_word_fa}! من {npc.full_name_fa} هستم، {npc.job_title_fa} در "
                    f"{npc.current_location.city_name_fa}. چطور می‌توانم کمکت کنم؟"
                )
                text_en = (
                    f"{greet_word_en}! I'm {npc.full_name_en}, a {npc.job_title_en} in "
                    f"{npc.current_location.city_name_en}. How can I help?"
                )
        elif intent == "small_talk":
            text_fa = (
                f"الان {tod_fa} در محله {npc.current_location.district_name_fa} هستم و "
                f"{npc.activity_label('fa')} هستم. حالم هم {npc.mood_label('fa')} است."
            )
            text_en = (
                f"It's {tod_en} here in {npc.current_location.district_name_en}. I'm currently "
                f"{npc.activity_label('en')} and feeling {npc.mood_label('en')}."
            )
            sound_event = "npc_chat"
        elif intent == "ask_weather":
            text_fa = (
                f"الان هوا {weather.label('fa')} و دما حدود {weather.temperature_c:.0f} درجه است."
            )
            text_en = (
                f"Right now it's {weather.label('en')} and around {weather.temperature_c:.0f} degrees Celsius."
            )
            sound_event = "ui_weather_info"
        elif intent == "ask_time":
            hh = int(current_hour) % 24
            mm = int(round((current_hour - int(current_hour)) * 60)) % 60
            text_fa = f"ساعت تقریباً {hh:02d}:{mm:02d} ({tod_fa}) است."
            text_en = f"It's roughly {hh:02d}:{mm:02d} ({tod_en})."
        elif intent == "ask_city":
            text_fa = (
                f"ما الان در {npc.current_location.format_name('fa')} هستیم. محله خوب و زنده‌ای است."
            )
            text_en = (
                f"We're in {npc.current_location.format_name('en')}. It's a lively neighborhood."
            )
        elif intent == "ask_job":
            shift_s = npc.work_shift["start_hour"]
            shift_e = npc.work_shift["end_hour"]
            text_fa = (
                f"من {npc.job_title_fa} هستم و معمولاً از ساعت {shift_s:02d}:00 تا {shift_e:02d}:00 کار می‌کنم."
            )
            text_en = (
                f"I work as a {npc.job_title_en}, usually from {shift_s:02d}:00 to {shift_e:02d}:00."
            )
        elif intent == "ask_mission":
            if npc.goals:
                g = npc.goals[0]
                text_fa = f"راستش هدف اصلی من الان این است: {g['fa']}. اگر دوست داشتی، می‌توانیم همکاری کنیم."
                text_en = f"My main goal right now is: {g['en']}. Let me know if you'd like to help out."
            else:
                text_fa = "فعلاً مأموریت خاصی ندارم، ممنون که پرسیدی."
                text_en = "I don't have a specific mission right now, thanks for asking."
            sound_event = "npc_trust_up"
        elif intent == "ask_mood":
            text_fa = f"حالم الان {npc.mood_label('fa')} است و {npc.activity_label('fa')} هستم."
            text_en = f"I'm feeling {npc.mood_label('en')} right now while {npc.activity_label('en')}."
        elif intent == "compliment":
            rel.update(4.0, 2.0, hour=current_hour)
            text_fa = "ممنون از لطفت! این حرفت خیلی حالم را بهتر کرد."
            text_en = "Thank you, that really made my day!"
            sound_event = "npc_trust_up"
        elif intent == "help_offer":
            rel.update(5.0, 3.0, hour=current_hour)
            text_fa = "خیلی ممنونم که پیشنهاد کمک دادی! همیشه قدردان همراهی تو هستم."
            text_en = "Thanks so much for offering to help! I really appreciate it."
            sound_event = "npc_trust_up"
        elif intent == "farewell":
            text_fa = "خداحافظ! مراقب خودت باش و به زودی دوباره هم را می‌بینیم."
            text_en = "Goodbye! Take care and see you around soon."
            sound_event = "ui_dialogue_close"
        else:
            text_fa = (
                f"متوجه شدم. من {npc.full_name_fa} هستم و الان {npc.activity_label('fa')} هستم."
            )
            text_en = (
                f"Got it. I'm {npc.full_name_en}, currently {npc.activity_label('en')}."
            )

        speaker_name = npc.name(lang)
        chosen_text = text_fa if lang == "fa" else text_en

        return DialogueResponse(
            speaker_id=npc.npc_id,
            speaker_name=speaker_name,
            intent=intent,
            text=chosen_text,
            text_fa=text_fa,
            text_en=text_en,
            aria_live=aria_live,
            sound_event=sound_event,
            mood_after=npc.mood,
            trust_delta=base_trust,
            relationship_tier=rel.tier(),
            choices=self._default_choices(weather),
        )
