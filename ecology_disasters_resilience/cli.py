"""Section H: Voice-ready, keyboard-first, NVDA-friendly bilingual CLI (fa/en).

No custom TTS engine is forced — all output is clean semantic text annotated
with dir="rtl"|"ltr" and aria-live="polite"|"assertive" for screen readers.
"""

from __future__ import annotations

import sys
from typing import Callable, Dict, List, TextIO

from .models import AriaLive, direction_for_lang
from .simulation import EcologyResilienceSimulation


def format_announcement(
    text: str,
    lang: str = "en",
    aria_live: AriaLive = "polite",
    role: str = "status",
) -> str:
    direction = direction_for_lang(lang)
    return f'[dir="{direction}" aria-live="{aria_live}" role="{role}"] {text}'


class AccessibleEcologyCLI:
    """Keyboard-first, bilingual (fa/en) text-first CLI."""

    def __init__(self, sim: EcologyResilienceSimulation, lang: str = "en") -> None:
        self.sim = sim
        self.lang = "fa" if lang == "fa" else "en"

    def set_language(self, lang: str) -> str:
        self.lang = "fa" if lang == "fa" else "en"
        if self.lang == "fa":
            return format_announcement("زبان رابط کاربری به فارسی (راست‌به‌چپ) تغییر یافت.", "fa", "polite")
        return format_announcement("Interface language set to English (left-to-right).", "en", "polite")

    def announce_weather(self) -> str:
        cw = self.sim.packages.climate_water
        if self.lang == "fa":
            msg = f"وضعیت آب‌وهوای فرضی: دما {cw.temperature_c:.1f} درجه، بارش {cw.rainfall_mm:.1f} میلی‌متر، باد {cw.wind_speed_kmh:.1f} کیلومتر بر ساعت."
        else:
            msg = f"Fictional weather: temp {cw.temperature_c:.1f} C, rainfall {cw.rainfall_mm:.1f} mm, wind {cw.wind_speed_kmh:.1f} km/h."
        return format_announcement(msg, self.lang, "polite")

    def announce_alerts(self) -> str:
        alerts = self.sim.crisis.alerts
        if not alerts:
            msg = "هیچ هشدار بحران فعالی ثبت نشده است." if self.lang == "fa" else "No active fictional crisis alerts."
            return format_announcement(msg, self.lang, "polite")
        return alerts[-1].render_accessible(self.lang)

    def announce_resource_quality(self) -> str:
        pp = self.sim.packages.protection_policy
        wc = self.sim.packages.waste_circular
        if self.lang == "fa":
            msg = f"کیفیت هوا {pp.air_quality_index:.1f} از 100، کیفیت آب {pp.water_quality_index:.1f} از 100، نرخ بازیافت {wc.recycling_rate_pct():.1f} درصد."
        else:
            msg = f"Air quality {pp.air_quality_index:.1f}/100, water quality {pp.water_quality_index:.1f}/100, recycling rate {wc.recycling_rate_pct():.1f}%."
        return format_announcement(msg, self.lang, "polite")

    def announce_power_status(self) -> str:
        eg = self.sim.packages.energy_grid
        live: AriaLive = "assertive" if eg.outage_active else "polite"
        if self.lang == "fa":
            state = "دارای قطعی فرضی" if eg.outage_active else "پایدار"
            msg = f"شبکه برق {state}؛ ظرفیت عملیاتی {eg.operational_capacity_mw()} مگاوات، مصرف {eg.simulated_consumption_mw} مگاوات."
        else:
            state = "outage active" if eg.outage_active else "stable"
            msg = f"Power grid {state}; operational {eg.operational_capacity_mw()} MW, consumption {eg.simulated_consumption_mw} MW."
        return format_announcement(msg, self.lang, live)

    def announce_water_status(self) -> str:
        cw = self.sim.packages.climate_water
        pct = cw.water_reserve_pct()
        live: AriaLive = "assertive" if pct < 40.0 else "polite"
        if self.lang == "fa":
            msg = f"ذخیره آب {cw.total_water_reserve_m3()} مترمکعب ({pct:.1f} درصد ظرفیت)."
        else:
            msg = f"Water reserve {cw.total_water_reserve_m3()} m3 ({pct:.1f}% of capacity)."
        return format_announcement(msg, self.lang, live)

    def announce_crisis_zones(self) -> str:
        active = self.sim.disasters.active_events
        if not active:
            msg = "منطقه بحرانی فعالی وجود ندارد." if self.lang == "fa" else "No active fictional crisis zones."
            return format_announcement(msg, self.lang, "polite")
        zones = sorted({z for ev in active for z in ev.affected_zones})
        if self.lang == "fa":
            msg = f"مناطق تحت تأثیر بحران فرضی: {', '.join(zones)}."
        else:
            msg = f"Active fictional crisis zones: {', '.join(zones)}."
        return format_announcement(msg, self.lang, "assertive", role="alert")

    def announce_accessible_route(self) -> str:
        active_zones = {z for ev in self.sim.disasters.active_events for z in ev.affected_zones}
        safe = [d for d in self.sim.districts if d.district_id not in active_zones]
        best = max(safe, key=lambda d: d.alternate_routes) if safe else self.sim.districts[0]
        if self.lang == "fa":
            msg = f"مسیر دسترس‌پذیر پیشنهادی: انتقال به {best.name.fa} ({best.alternate_routes} مسیر جایگزین)."
        else:
            msg = f"Suggested accessible route: proceed toward {best.name.en} ({best.alternate_routes} alternate routes)."
        return format_announcement(msg, self.lang, "polite")

    def announce_environmental_report(self) -> str:
        snap = self.sim.resilience.compute_snapshot(self.sim.districts, self.sim.packages)
        pp = self.sim.packages.protection_policy
        if self.lang == "fa":
            msg = f"گزارش محیط‌زیست: شاخص تاب‌آوری {snap.resilience_index:.1f} از 100، کیفیت محیط‌زیست {pp.env_quality_composite():.1f} از 100."
        else:
            msg = f"Environmental report: resilience index {snap.resilience_index:.1f}/100, env quality {pp.env_quality_composite():.1f}/100."
        return format_announcement(msg, self.lang, "polite")

    def menu_text(self) -> str:
        if self.lang == "fa":
            items = [
                "1: آب‌وهوا",
                "2: هشدارهای بحران",
                "3: کیفیت منابع",
                "4: شبکه برق",
                "5: شبکه آب",
                "6: مناطق بحرانی",
                "7: مسیر دسترس‌پذیر",
                "8: گزارش محیط‌زیست",
                "L: تغییر زبان (en/fa)",
                "Q: خروج",
            ]
        else:
            items = [
                "1: Weather",
                "2: Crisis Alerts",
                "3: Resource Quality",
                "4: Power Grid",
                "5: Water Network",
                "6: Crisis Zones",
                "7: Accessible Route",
                "8: Environmental Report",
                "L: Toggle Language (en/fa)",
                "Q: Quit",
            ]
        return format_announcement(" | ".join(items), self.lang, "polite", role="navigation")

    def handle_key(self, key: str) -> str:
        k = key.strip().upper()
        handlers: Dict[str, Callable[[], str]] = {
            "1": self.announce_weather,
            "2": self.announce_alerts,
            "3": self.announce_resource_quality,
            "4": self.announce_power_status,
            "5": self.announce_water_status,
            "6": self.announce_crisis_zones,
            "7": self.announce_accessible_route,
            "8": self.announce_environmental_report,
        }
        if k in handlers:
            return handlers[k]()
        if k == "L":
            return self.set_language("en" if self.lang == "fa" else "fa")
        msg = "کلید نامعتبر." if self.lang == "fa" else "Invalid key."
        return format_announcement(msg, self.lang, "polite")

    def run_cli(self, input_stream: TextIO = sys.stdin, output_stream: TextIO = sys.stdout) -> List[str]:
        outputs: List[str] = []
        menu = self.menu_text()
        outputs.append(menu)
        output_stream.write(menu + "\n")
        for line in input_stream:
            key = line.strip()
            if key.upper() == "Q":
                bye = "خروج از رابط کاربری." if self.lang == "fa" else "Exiting Ecology CLI."
                out = format_announcement(bye, self.lang, "polite")
                outputs.append(out)
                output_stream.write(out + "\n")
                break
            out = self.handle_key(key)
            outputs.append(out)
            output_stream.write(out + "\n")
        return outputs
