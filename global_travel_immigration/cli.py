"""Section H: Bilingual (fa/en) keyboard-first NVDA-friendly CLI.

Text-first output with semantic directionality and aria-live tags; does NOT
force any custom TTS engine.
"""

from __future__ import annotations

import sys
from decimal import Decimal
from typing import Callable, Optional

from .demo import run_end_to_end_demo
from .i18n import make_aria_announcement, normalize_locale, render_html_aria_snippet, t, text_direction
from .models import CitizenProfile
from .simulation import GlobalTravelImmigrationSystem


def _emit(
    text: str,
    locale: str,
    politeness: str = "polite",
    printer: Callable[[str], None] = print,
) -> None:
    ann = make_aria_announcement(text, locale=locale, politeness=politeness)
    prefix = f"[{ann['lang']} | dir={ann['dir']} | aria-live={ann['aria-live']}]"
    printer(f"{prefix} {ann['text']}")


def run_cli(
    locale: str = "en",
    input_fn: Callable[[str], str] = input,
    printer: Callable[[str], None] = print,
    auto_demo: bool = False,
) -> int:
    loc = normalize_locale(locale)
    sim = GlobalTravelImmigrationSystem()
    sim.npc_migration.seed_default_cohorts()
    player = CitizenProfile(
        citizen_id="cli_player",
        full_name="Global Traveler",
        origin_country_id="AUR",
        current_country_id="AUR",
        current_city_id="aur_sol",
        languages=["en", "fa"],
        funds=Decimal("10000.00"),
        currency="AUR",
        is_blind=False,
        preferred_locale=loc,
    )
    sim.register_citizen(player)

    _emit(t("app_title", loc), loc, "polite", printer)
    _emit(t("disclaimer", loc), loc, "assertive", printer)

    if auto_demo:
        res = run_end_to_end_demo(locale=loc)
        for ann in res["announcements"]:
            printer(render_html_aria_snippet(ann))
        return 0

    while True:
        printer("")
        if loc == "fa":
            printer("1. جست‌وجوی مقصد  2. زمان محلی  3. مقایسه هزینه سفر  4. اجرای سناریوی کامل  5. تغییر زبان (en/fa)  0. خروج")
        else:
            printer("1. Search destination  2. Local time  3. Compare travel cost  4. Run full scenario  5. Switch language (en/fa)  0. Exit")
        choice = input_fn(t("menu_prompt", loc)).strip().lower()

        if choice in ("0", "q", "exit"):
            _emit(t("goodbye", loc), loc, "polite", printer)
            return 0
        elif choice in ("1", "search"):
            q = input_fn("Query: " if loc == "en" else "عبارت جست‌وجو: ").strip()
            results = sim.travel.search_destinations(q, locale=loc)
            _emit(t("search_results", loc, count=len(results), query=q), loc, "polite", printer)
            for row in results:
                printer(f"  - {row['city_id']}: {row['city_name']} ({row['country_name']}) | {row['currency']} | {row['timezone_name']}")
        elif choice in ("2", "time"):
            cid = input_fn("City ID (e.g. ver_nov): " if loc == "en" else "شناسه شهر (مثال ver_nov): ").strip() or "ver_nov"
            try:
                city = sim.world.get_city(cid)
                lt = sim.travel.get_local_time(cid)
                _emit(t("local_time", loc, city=city.localized_name(loc), time_str=lt["local_display"], tz=lt["timezone_name"]), loc, "polite", printer)
            except KeyError as exc:
                _emit(t("error_generic", loc, detail=str(exc)), loc, "assertive", printer)
        elif choice in ("3", "cost"):
            cid = input_fn("Destination City ID (e.g. ver_nov): " if loc == "en" else "شناسه شهر مقصد (مثال ver_nov): ").strip() or "ver_nov"
            try:
                quotes = sim.travel.compare_transport_modes(player.current_city_id, cid)
                for q in quotes:
                    _emit(t("travel_quote", loc, mode=q["mode"], hours=q["travel_hours"], cost=q["cost"], currency=q["currency"]), loc, "polite", printer)
            except KeyError as exc:
                _emit(t("error_generic", loc, detail=str(exc)), loc, "assertive", printer)
        elif choice in ("4", "demo"):
            res = run_end_to_end_demo(locale=loc)
            for idx, ann in enumerate(res["announcements"], start=1):
                _emit(t("step_guide", loc, step=idx, text=ann["text"]), loc, ann["aria-live"], printer)
        elif choice in ("5", "lang"):
            loc = "en" if loc == "fa" else "fa"
            _emit(f"Language switched to {loc} (dir={text_direction(loc)}).", loc, "polite", printer)
        else:
            _emit(t("invalid_choice", loc), loc, "assertive", printer)


if __name__ == "__main__":
    locale_arg = sys.argv[1] if len(sys.argv) > 1 else "en"
    auto = "--demo" in sys.argv
    raise SystemExit(run_cli(locale=locale_arg, auto_demo=auto))
