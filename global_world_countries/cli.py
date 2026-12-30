"""Keyboard-first, text-first NVDA-friendly bilingual CLI for global_world_countries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Optional

from .cities import CityDirectory
from .economy_profiles import EconomyAnalyzer
from .geography import GeographicGraph, LocationTracker
from .global_time import GlobalTimeEngine
from .models import (
    AccessibleMessage,
    CharacterProfile,
    normalize_language,
)
from .registry import CountryRegistry


class GlobalWorldCLI:
    """Screen-reader-friendly interactive command handler (no custom TTS forced)."""

    def __init__(
        self,
        registry: Optional[CountryRegistry] = None,
        player: Optional[CharacterProfile] = None,
        now_provider: Optional[Callable[[], datetime]] = None,
    ) -> None:
        self.registry = registry or CountryRegistry()
        self.player = player or CharacterProfile(
            character_id="player_1",
            name="Traveler",
            preferred_language="en",
            is_blind=False,
        )
        self.graph = GeographicGraph(self.registry)
        self.cities = CityDirectory(self.registry)
        self.economy = EconomyAnalyzer(self.registry)
        self.time_engine = GlobalTimeEngine(self.registry)
        self.tracker = LocationTracker(self.registry, self.player)
        self._now_provider = now_provider or (lambda: datetime.now(timezone.utc))

    @property
    def language(self) -> str:
        return normalize_language(self.player.preferred_language)

    def _msg(self, en_text: str, fa_text: str, aria_live: str = "polite") -> AccessibleMessage:
        lang = self.language
        return AccessibleMessage(
            text=fa_text if lang == "fa" else en_text,
            language=lang,
            aria_live=aria_live,
        )

    def help_message(self) -> AccessibleMessage:
        en = (
            "Commands: search <query> | info <country_id> | city <city_id> | "
            "time <city_id> | where | move <country_id> [city_id] | "
            "lang <en|fa> | load <json_path> | list | quit"
        )
        fa = (
            "دستورها: search <عبارت> | info <شناسه_کشور> | city <شناسه_شهر> | "
            "time <شناسه_شهر> | where | move <شناسه_کشور> [شناسه_شهر] | "
            "lang <en|fa> | load <مسیر_فایل> | list | quit"
        )
        return self._msg(en, fa, aria_live="polite")

    def handle_command(self, raw_command: str) -> AccessibleMessage:
        parts = (raw_command or "").strip().split()
        if not parts:
            return self.help_message()
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd in ("help", "h", "?"):
            return self.help_message()

        if cmd == "list":
            items = [
                f"{c.country_id}: {c.common_name.get(self.language)} ({c.economy.currency_code})"
                for c in self.registry.all_countries()
            ]
            joined = " | ".join(items)
            return self._msg(
                f"Countries ({len(items)}): {joined}",
                f"کشورها ({len(items)}): {joined}",
                aria_live="polite",
            )

        if cmd == "lang":
            if not args or args[0].lower() not in ("en", "fa"):
                return self._msg(
                    "Usage: lang en or lang fa.",
                    "استفاده: lang en یا lang fa.",
                    aria_live="assertive",
                )
            self.player.preferred_language = normalize_language(args[0])
            return self._msg(
                "Language switched to English (LTR).",
                "زبان به فارسی تغییر یافت (راست‌به‌چپ).",
                aria_live="assertive",
            )

        if cmd == "where":
            return self.tracker.announce_location(lang=self.language, aria_live="assertive")

        if cmd == "search":
            query = " ".join(args)
            matches = self.registry.search_countries(query, lang=self.language)
            if not matches:
                return self._msg(
                    f"No countries matched '{query}'.",
                    f"هیچ کشوری با «{query}» پیدا نشد.",
                    aria_live="assertive",
                )
            summary = ", ".join(f"{c.common_name.get(self.language)} [{c.country_id}]" for c in matches)
            return self._msg(
                f"Matches ({len(matches)}): {summary}",
                f"نتایج ({len(matches)}): {summary}",
                aria_live="polite",
            )

        if cmd == "info":
            if not args:
                return self._msg(
                    "Usage: info <country_id>.",
                    "استفاده: info <شناسه_کشور>.",
                    aria_live="assertive",
                )
            country = self.registry.get(args[0])
            if country is None:
                return self._msg(
                    f"Country '{args[0]}' not found.",
                    f"کشور «{args[0]}» یافت نشد.",
                    aria_live="assertive",
                )
            cap = country.get_capital_city()
            cap_name = cap.name.get(self.language) if cap else "-"
            langs = ", ".join(country.culture.official_languages)
            en = (
                f"{country.official_name.en}. Capital: {cap_name}. "
                f"Economy: {country.economy.archetype.value}. "
                f"Currency: {country.economy.currency_code}. "
                f"Official languages: {langs}. "
                f"Avg monthly salary (USD): {country.economy.average_monthly_salary_usd}. "
                f"Population: {country.population:,}."
            )
            fa = (
                f"{country.official_name.fa}. پایتخت: {cap_name}. "
                f"اقتصاد: {country.economy.archetype.value}. "
                f"واحد پول: {country.economy.currency_code}. "
                f"زبان‌های رسمی: {langs}. "
                f"میانگین حقوق ماهانه (دلار): {country.economy.average_monthly_salary_usd}. "
                f"جمعیت: {country.population:,}."
            )
            return self._msg(en, fa, aria_live="polite")

        if cmd == "city":
            if not args:
                return self._msg(
                    "Usage: city <city_id>.",
                    "استفاده: city <شناسه_شهر>.",
                    aria_live="assertive",
                )
            hit = self.registry.find_city(args[0])
            if hit is None:
                return self._msg(
                    f"City '{args[0]}' not found.",
                    f"شهر «{args[0]}» یافت نشد.",
                    aria_live="assertive",
                )
            country, city = hit
            desc = self.cities.describe_city(country.country_id, city.city_id, lang=self.language)  # type: ignore[union-attr]
            en = (
                f"{desc['city_name']} ({desc['country_name']}). "
                f"Types: {', '.join(desc['city_types'])}. "
                f"Population: {desc['population']:,}. "
                f"Districts: {desc['district_count']}."
            )
            fa = (
                f"{desc['city_name']} ({desc['country_name']}). "
                f"نوع شهر: {', '.join(desc['city_types'])}. "
                f"جمعیت: {desc['population']:,}. "
                f"تعداد مناطق: {desc['district_count']}."
            )
            return self._msg(en, fa, aria_live="polite")

        if cmd == "time":
            if not args:
                return self._msg(
                    "Usage: time <city_id>.",
                    "استفاده: time <شناسه_شهر>.",
                    aria_live="assertive",
                )
            city_id = args[0]
            try:
                now = self._now_provider()
                loc = self.time_engine.local_time(city_id, now)
                country, city = self.registry.find_city(city_id)  # type: ignore[misc]
                season = self.time_engine.season_for(country.country_id, loc.month)
                activity = self.time_engine.npc_activity_state(city_id, now)
                en = (
                    f"Local time in {city.name.en}: {loc.strftime('%Y-%m-%d %H:%M %z')}. "  # type: ignore[union-attr]
                    f"Season: {season}. NPC schedule: {activity}."
                )
                fa = (
                    f"ساعت محلی در {city.name.fa}: {loc.strftime('%Y-%m-%d %H:%M %z')}. "  # type: ignore[union-attr]
                    f"فصل: {season}. برنامه شخصیت‌ها: {activity}."
                )
                return self._msg(en, fa, aria_live="polite")
            except (KeyError, TypeError):
                return self._msg(
                    f"City '{city_id}' not found.",
                    f"شهر «{city_id}» یافت نشد.",
                    aria_live="assertive",
                )

        if cmd == "move":
            if not args:
                return self._msg(
                    "Usage: move <country_id> [city_id].",
                    "استفاده: move <شناسه_کشور> [شناسه_شهر].",
                    aria_live="assertive",
                )
            cid = args[0]
            city_id = args[1] if len(args) > 1 else None
            try:
                return self.tracker.move_to(cid, city_id=city_id)
            except KeyError as exc:
                return self._msg(
                    f"Unable to move: {exc}",
                    f"انتقال امکان‌پذیر نیست: {exc}",
                    aria_live="assertive",
                )

        if cmd == "load":
            if not args:
                return self._msg(
                    "Usage: load <path_to_country.json>.",
                    "استفاده: load <مسیر_فایل_کشور.json>.",
                    aria_live="assertive",
                )
            path = " ".join(args)
            try:
                country = self.registry.load_country_file(path)
                return self._msg(
                    f"Loaded country '{country.common_name.en}' [{country.country_id}] dynamically.",
                    f"کشور «{country.common_name.fa}» [{country.country_id}] به‌صورت پویا بارگذاری شد.",
                    aria_live="assertive",
                )
            except Exception as exc:
                return self._msg(
                    f"Failed to load country JSON: {exc}",
                    f"بارگذاری فایل JSON کشور ناموفق بود: {exc}",
                    aria_live="assertive",
                )

        return self._msg(
            f"Unknown command '{cmd}'. Type 'help' for options.",
            f"دستور ناشناخته «{cmd}». برای راهنما دستور help را وارد کنید.",
            aria_live="assertive",
        )

    def run_interactive(self) -> None:
        """Keyboard-only text loop compatible with NVDA / system screen readers."""
        intro = self.help_message()
        print(f"[dir={intro.direction} aria-live={intro.aria_live}] {intro.text}")
        while True:
            try:
                line = input("> ")
            except (EOFError, KeyboardInterrupt):
                break
            if line.strip().lower() in ("quit", "exit", "q"):
                bye = self._msg("Goodbye.", "خدانگهدار.", aria_live="polite")
                print(f"[dir={bye.direction} aria-live={bye.aria_live}] {bye.text}")
                break
            msg = self.handle_command(line)
            print(f"[dir={msg.direction} aria-live={msg.aria_live}] {msg.text}")


def main() -> None:
    cli = GlobalWorldCLI()
    cli.run_interactive()


if __name__ == "__main__":
    main()
