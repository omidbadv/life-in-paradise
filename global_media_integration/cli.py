"""Section H: Unified Global Accessibility CLI.

Keyboard-only, screen-reader-friendly (NVDA / system screen readers — NO custom TTS forced),
bilingual Persian (fa, dir="rtl") / English (en, dir="ltr"), aria-live polite/assertive,
zero visual-map dependency.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .ecosystem_bridge import CrossSystemGlobalBridge
from .models import AriaAnnouncement, BilingualText, LanguageCode


class GlobalAccessibilityCLI:
    """Text-first, keyboard-driven accessible interface for the global world state."""

    MENU_COMMANDS: dict[str, BilingualText] = {
        "1": BilingualText("Country & Local Time Report", "گزارش کشور و ساعت محلی"),
        "2": BilingualText("Search Countries", "جستجوی کشورها"),
        "3": BilingualText("Diplomatic & Trade Ties", "روابط دیپلماتیک و تجاری"),
        "4": BilingualText("Foreign & Multinational Companies", "شرکت‌های خارجی و چندملیتی"),
        "5": BilingualText("Travel & Residency Status", "وضعیت سفر و اقامت"),
        "6": BilingualText("Financial & FX Report", "گزارش مالی و نرخ ارز"),
        "7": BilingualText("International News Archive", "آرشیو اخبار بین‌المللی"),
        "8": BilingualText("Events & Organization Guide", "راهنمای رویدادها و سازمان‌ها"),
        "L": BilingualText("Switch Language (EN/FA)", "تغییر زبان (EN/FA)"),
        "Q": BilingualText("Quit", "خروج"),
    }

    def __init__(self, bridge: CrossSystemGlobalBridge, lang: LanguageCode = "en") -> None:
        self.bridge = bridge
        self.lang: LanguageCode = lang

    def toggle_language(self) -> AriaAnnouncement:
        self.lang = "fa" if self.lang == "en" else "en"
        return AriaAnnouncement.create(
            BilingualText("Language switched to English.", "زبان به فارسی تغییر یافت."),
            lang=self.lang,
            aria_live="assertive",
        )

    def render_menu(self) -> list[AriaAnnouncement]:
        header = AriaAnnouncement.create(
            BilingualText(
                "Global Civilization Keyboard Menu (type key + Enter):",
                "منوی صفحه‌کلید تمدن جهانی (کلید را تایپ و Enter بزنید):",
            ),
            lang=self.lang,
            aria_live="polite",
        )
        items = [
            AriaAnnouncement.create(f"[{key}] {label.get(self.lang)}", lang=self.lang, aria_live="polite")
            for key, label in self.MENU_COMMANDS.items()
        ]
        return [header, *items]

    def announce_country(self, country_code: str, *, base_utc: datetime | None = None) -> AriaAnnouncement:
        country = self.bridge.adapters.world_countries.get_country(country_code)
        if country is None:
            return AriaAnnouncement.create(
                BilingualText(f"Country '{country_code}' not found.", f"کشور «{country_code}» پیدا نشد."),
                lang=self.lang,
                aria_live="assertive",
            )
        ref_utc = base_utc or datetime.now(timezone.utc)
        local_dt = ref_utc + timedelta(hours=country.utc_offset_hours)
        local_str = local_dt.strftime("%Y-%m-%d %H:%M")
        offset_str = f"UTC{country.utc_offset_hours:+d}"
        text = BilingualText(
            en=(
                f"{country.name_en} ({country.code}) | Capital: {country.capital} | "
                f"Timezone: {country.timezone_name} ({offset_str}) | Local Time: {local_str} | "
                f"Language: {country.language} | Currency: {country.currency} | GDP: ${country.gdp_usd}"
            ),
            fa=(
                f"{country.name_fa} ({country.code}) | پایتخت: {country.capital} | "
                f"منطقه زمانی: {country.timezone_name} ({offset_str}) | ساعت محلی: {local_str} | "
                f"زبان: {country.language} | ارز: {country.currency} | تولید ناخالص داخلی: {country.gdp_usd} دلار"
            ),
        )
        return AriaAnnouncement.create(text, lang=self.lang, aria_live="polite")

    def search_countries(self, query: str) -> list[AriaAnnouncement]:
        q = query.strip().lower()
        matches = [
            c
            for c in self.bridge.adapters.world_countries.list_countries()
            if q in c.code.lower() or q in c.name_en.lower() or q in c.name_fa or q in c.capital.lower()
        ]
        if not matches:
            return [
                AriaAnnouncement.create(
                    BilingualText(f"No countries matching '{query}'.", f"هیچ کشوری برای «{query}» یافت نشد."),
                    lang=self.lang,
                    aria_live="polite",
                )
            ]
        return [self.announce_country(c.code) for c in matches]

    def report_trade_ties(self) -> list[AriaAnnouncement]:
        rels = self.bridge.adapters.diplomacy.list_relations()
        if not rels:
            return [
                AriaAnnouncement.create(
                    BilingualText("No diplomatic or trade ties recorded.", "هیچ رابطه دیپلماتیک یا تجاری ثبت نشده است."),
                    lang=self.lang,
                )
            ]
        out: list[AriaAnnouncement] = []
        for r in rels:
            txt = BilingualText(
                en=f"{r.country_a}<->{r.country_b}: status={r.status}, embassy={r.embassy_open}, trust={r.trust_score}, agreements={len(r.agreements)}",
                fa=f"{r.country_a}<->{r.country_b}: وضعیت={r.status}، سفارت={r.embassy_open}، اعتماد={r.trust_score}، توافق‌ها={len(r.agreements)}",
            )
            out.append(AriaAnnouncement.create(txt, lang=self.lang))
        return out

    def report_companies(self) -> list[AriaAnnouncement]:
        companies = self.bridge.adapters.multinationals_finance.list_companies()
        return [
            AriaAnnouncement.create(
                BilingualText(
                    en=f"{c.name} ({c.company_id}) | HQ: {c.hq_country} | Cash: {c.cash_balance} {c.currency} | Employees: {c.employees}",
                    fa=f"{c.name} ({c.company_id}) | دفتر مرکزی: {c.hq_country} | نقدینگی: {c.cash_balance} {c.currency} | کارکنان: {c.employees}",
                ),
                lang=self.lang,
            )
            for c in companies
        ]

    def report_travel_residency(self, npc_id: str | None = None) -> list[AriaAnnouncement]:
        records = self.bridge.adapters.travel_immigration.list_movements(npc_id)
        if not records:
            return [
                AriaAnnouncement.create(
                    BilingualText("No travel or residency records.", "هیچ سابقه سفر یا اقامتی ثبت نشده است."),
                    lang=self.lang,
                )
            ]
        return [
            AriaAnnouncement.create(
                BilingualText(
                    en=f"{r.npc_id}: {r.from_country}->{r.to_country} ({r.record_type}, visa={r.visa_status}, tick={r.tick})",
                    fa=f"{r.npc_id}: {r.from_country}->{r.to_country} ({r.record_type}، ویزا={r.visa_status}، تیک={r.tick})",
                ),
                lang=self.lang,
            )
            for r in records
        ]

    def report_financial_fx(self) -> list[AriaAnnouncement]:
        fin = self.bridge.adapters.multinationals_finance
        rates = fin.list_fx_rates() if hasattr(fin, "list_fx_rates") else {}  # type: ignore[attr-defined]
        lines = [
            AriaAnnouncement.create(
                BilingualText(f"FX {pair} = {val}", f"نرخ ارز {pair} = {val}"),
                lang=self.lang,
            )
            for pair, val in sorted(rates.items())
        ]
        if not lines:
            lines.append(
                AriaAnnouncement.create(
                    BilingualText("No FX rates available.", "هیچ نرخ ارزی موجود نیست."),
                    lang=self.lang,
                )
            )
        return lines

    def report_news(self, limit: int = 5) -> list[AriaAnnouncement]:
        recent = list(reversed(self.bridge.media_network.archive[-limit:]))
        if not recent:
            return [
                AriaAnnouncement.create(
                    BilingualText("No verified news published yet.", "هنوز خبر تاییدشده‌ای منتشر نشده است."),
                    lang=self.lang,
                )
            ]
        return [a.render_accessible(self.lang) for a in recent]

    def report_events_guide(self) -> list[AriaAnnouncement]:
        events = list(self.bridge.event_registry.events.values())
        if not events:
            return [
                AriaAnnouncement.create(
                    BilingualText("No international events scheduled.", "هیچ رویداد بین‌المللی زمان‌بندی نشده است."),
                    lang=self.lang,
                )
            ]
        return [
            AriaAnnouncement.create(
                BilingualText(
                    en=f"{e.title.en} [{e.event_type}] at {e.venue}, {e.city}, {e.host_country} | Cost: ${e.cost_usd} | Status: {e.status}",
                    fa=f"{e.title.fa} [{e.event_type}] در {e.venue}، {e.city}، {e.host_country} | هزینه: {e.cost_usd} دلار | وضعیت: {e.status}",
                ),
                lang=self.lang,
            )
            for e in events
        ]

    def dispatch_command(self, key: str, arg: str = "") -> list[AriaAnnouncement]:
        k = key.strip().upper()
        if k == "1":
            return [self.announce_country(arg or "SOL")]
        if k == "2":
            return self.search_countries(arg)
        if k == "3":
            return self.report_trade_ties()
        if k == "4":
            return self.report_companies()
        if k == "5":
            return self.report_travel_residency(arg or None)
        if k == "6":
            return self.report_financial_fx()
        if k == "7":
            return self.report_news()
        if k == "8":
            return self.report_events_guide()
        if k == "L":
            return [self.toggle_language()]
        return [
            AriaAnnouncement.create(
                BilingualText(f"Unknown command: {key}", f"دستور نامعتبر: {key}"),
                lang=self.lang,
                aria_live="assertive",
            )
        ]

    def format_output(self, announcements: list[AriaAnnouncement]) -> str:
        return "\n".join(a.format_line() for a in announcements)
