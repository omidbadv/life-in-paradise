"""Section F: Keyboard-First, Text-First, NVDA-Friendly Bilingual CLI.

Supports English (`en`, `dir="ltr"`) and Persian (`fa`, `dir="rtl"`),
`aria-live` (`polite`/`assertive`) status lines, and spatial/ambient audio
cue readouts without forcing custom TTS.
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .i18n import announce, get_direction, t
from .sample_district import CulturalDistrict, build_sample_district
from .serialization import dumps_json


class CulturalDistrictCLI:
    """Interactive keyboard-first text CLI for a `CulturalDistrict`."""

    def __init__(
        self,
        district: Optional[CulturalDistrict] = None,
        lang: str = "en",
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.district = district or build_sample_district()
        self.lang = "fa" if lang == "fa" else "en"
        self.input_fn = input_fn
        self.output_fn = output_fn

    def _emit(self, en: str, fa: str, aria_live: str = "polite") -> None:
        level = "assertive" if aria_live == "assertive" else "polite"
        self.output_fn(announce(en, fa, lang=self.lang, aria_live=level).format_cli())

    def render_menu(self) -> str:
        direction = get_direction(self.lang)
        lines = [
            f"=== {t('app_title', self.lang)} [lang={self.lang} dir={direction}] ===",
            t("opt_overview", self.lang),
            t("opt_institutions", self.lang),
            t("opt_venues", self.lang),
            t("opt_operations", self.lang),
            t("opt_artists", self.lang),
            t("opt_economy", self.lang),
            t("opt_switch_lang", self.lang),
            t("opt_save", self.lang),
            t("opt_quit", self.lang),
        ]
        return "\n".join(lines)

    def render_overview(self) -> str:
        nb = self.district.neighborhood
        score = nb.compute_attractiveness_score(self.district.venue_managers)
        if self.lang == "fa":
            return (
                f"منطقه: {self.district.name.fa}\n"
                f"هویت: {nb.identity_tagline.fa}\n"
                f"تعداد فضاها: {len(self.district.venue_managers)} | "
                f"هنرمندان: {len(self.district.artists)} | "
                f"امتیاز جذابیت: {score}/100.00"
            )
        return (
            f"District: {self.district.name.en}\n"
            f"Identity: {nb.identity_tagline.en}\n"
            f"Venues: {len(self.district.venue_managers)} | "
            f"Artists: {len(self.district.artists)} | "
            f"Attractiveness: {score}/100.00"
        )

    def render_institutions(self) -> str:
        lines: list[str] = []
        for inst in self.district.institutions:
            if self.lang == "fa":
                lines.append(
                    f"- {inst.name.fa} ({inst.label('fa')}) | بودجه: {inst.annual_budget} | "
                    f"مانده: {inst.remaining_budget} | کمک‌هزینه‌ها: {len(inst.grants)}"
                )
            else:
                lines.append(
                    f"- {inst.name.en} ({inst.label('en')}) | budget: {inst.annual_budget} | "
                    f"remaining: {inst.remaining_budget} | grants: {len(inst.grants)}"
                )
        cal_count = len(self.district.calendar.entries)
        if self.lang == "fa":
            lines.append(f"رویدادهای تقویم فرهنگی شهر: {cal_count}")
        else:
            lines.append(f"City Cultural Calendar entries: {cal_count}")
        return "\n".join(lines)

    def render_venues(self) -> str:
        return "\n".join(f"- {mgr.venue.spatial_summary(self.lang)}" for mgr in self.district.venue_managers)

    def render_operations(self) -> str:
        lines: list[str] = []
        for mgr in self.district.venue_managers:
            if self.lang == "fa":
                lines.append(
                    f"- {mgr.venue.name.fa} | درآمد: {mgr.total_revenue} | هزینه: {mgr.total_expenses} | "
                    f"خالص: {mgr.net_income} | حضور: {mgr.total_attendance} | رضایت: {mgr.average_satisfaction} | "
                    f"شکایات: {len(mgr.complaints)} | نگهداری: {len(mgr.maintenance_tickets)}"
                )
            else:
                lines.append(
                    f"- {mgr.venue.name.en} | rev: {mgr.total_revenue} | exp: {mgr.total_expenses} | "
                    f"net: {mgr.net_income} | attendance: {mgr.total_attendance} | sat: {mgr.average_satisfaction} | "
                    f"complaints: {len(mgr.complaints)} | maintenance: {len(mgr.maintenance_tickets)}"
                )
        return "\n".join(lines)

    def render_artists(self) -> str:
        lines: list[str] = []
        for artist in self.district.artists:
            sight = "sighted" if not artist.is_blind else "blind"
            if self.lang == "fa":
                lines.append(
                    f"- {artist.name.fa} | رشته: {artist.discipline.value} | "
                    f"مرحله: {artist.career_label('fa')} | مهارت: {artist.skill} | "
                    f"درآمد: {artist.income} | همکاران: {len(artist.collaborators)} | رقبا: {len(artist.rivals)}"
                )
            else:
                lines.append(
                    f"- {artist.name.en} | discipline: {artist.discipline.value} | "
                    f"career: {artist.career_label('en')} | skill: {artist.skill} | "
                    f"income: {artist.income} | collaborators: {len(artist.collaborators)} | "
                    f"rivals: {len(artist.rivals)} | profile: {sight}"
                )
        return "\n".join(lines)

    def render_economy(self) -> str:
        nb = self.district.neighborhood
        impact = nb.compute_economic_impact(self.district.venue_managers)
        score = nb.compute_attractiveness_score(self.district.venue_managers)
        if self.lang == "fa":
            return (
                f"امتیاز جذابیت فرهنگی: {score}/100.00\n"
                f"درآمد مستقیم بلیت: {impact.direct_ticket_revenue}\n"
                f"هزینه‌کرد جانبی محله: {impact.indirect_hospitality_spend}\n"
                f"ضریب محلی: {impact.multiplier_used}\n"
                f"کل اثر اقتصادی: {impact.total_economic_impact}\n"
                f"فعالیت‌های هنری خیابانی مجاز: {len(nb.street_art_activities)}"
            )
        return (
            f"Cultural attractiveness: {score}/100.00\n"
            f"Direct ticket revenue: {impact.direct_ticket_revenue}\n"
            f"Indirect hospitality spend: {impact.indirect_hospitality_spend}\n"
            f"Local multiplier: {impact.multiplier_used}\n"
            f"Total economic impact: {impact.total_economic_impact}\n"
            f"Permitted street art activities: {len(nb.street_art_activities)}"
        )

    def handle_choice(self, raw_choice: str) -> bool:
        """Process one keyboard choice. Returns False to quit."""
        choice = raw_choice.strip().lower()
        if choice in ("1", "o"):
            self._emit("District overview loaded.", "نمای کلی منطقه بارگذاری شد.")
            self.output_fn(self.render_overview())
        elif choice in ("2", "i"):
            self._emit("Cultural institutions loaded.", "فهرست نهادهای فرهنگی بارگذاری شد.")
            self.output_fn(self.render_institutions())
        elif choice in ("3", "v"):
            self._emit("Venues and ambient audio cues loaded.", "فضاهای فرهنگی و نشانه‌های صوتی بارگذاری شد.")
            self.output_fn(self.render_venues())
        elif choice in ("4", "m"):
            self._emit("Venue operations loaded.", "گزارش مدیریت فضاها بارگذاری شد.")
            self.output_fn(self.render_operations())
        elif choice in ("5", "a"):
            self._emit("NPC artists loaded.", "فهرست هنرمندان NPC بارگذاری شد.")
            self.output_fn(self.render_artists())
        elif choice in ("6", "e"):
            self._emit("Economic impact report loaded.", "گزارش اثر اقتصادی بارگذاری شد.")
            self.output_fn(self.render_economy())
        elif choice == "l":
            self.lang = "fa" if self.lang == "en" else "en"
            self._emit("Language switched to English (LTR).", "زبان به فارسی (راست‌به‌چپ) تغییر یافت.")
        elif choice == "s":
            snapshot = dumps_json(self.district.to_dict())
            self._emit(
                f"JSON snapshot exported ({len(snapshot)} bytes, schema_version=1).",
                f"تصویر وضعیت JSON صادر شد ({len(snapshot)} بایت، نسخه طرحواره ۱).",
            )
        elif choice in ("q", "quit", "exit"):
            self._emit(t("goodbye", "en"), t("goodbye", "fa"))
            return False
        else:
            self._emit(t("invalid_choice", "en"), t("invalid_choice", "fa"), aria_live="assertive")
        return True

    def run(self) -> None:
        self._emit(
            "Cultural Infrastructure CLI ready. Keyboard-first navigation active.",
            "رابط متنی زیرساخت فرهنگی آماده است. ناوبری صفحه‌کلید فعال است.",
        )
        running = True
        while running:
            self.output_fn(self.render_menu())
            try:
                raw = self.input_fn(t("menu_prompt", self.lang))
            except (EOFError, KeyboardInterrupt):
                self._emit(t("goodbye", "en"), t("goodbye", "fa"))
                break
            running = self.handle_choice(raw)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    lang = "fa" if "--fa" in args else "en"
    cli = CulturalDistrictCLI(lang=lang)
    if "--demo" in args:
        for key in ("1", "2", "3", "4", "5", "6", "l", "1", "q"):
            cli.handle_choice(key)
        return 0
    cli.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
