"""Section G: Bilingual NVDA-friendly, keyboard-first, text-first CLI.

Supports English ('en', dir="ltr") and Persian ('fa', dir="rtl") with explicit
aria-live markers. Does NOT force any custom TTS engine — designed cleanly for
NVDA and standard system screen readers.
"""

from __future__ import annotations

import argparse
import sys
from typing import Callable, Optional

from . import FilmTheatreMediaWorld
from .core import get_direction, normalize_lang, t
from .demo import run_acceptance_demo


def print_aria(world: FilmTheatreMediaWorld, message: str, aria_live: str = "polite") -> None:
    event = world.emitter.emit(message, aria_live=aria_live)
    print(event.to_cli_line())


def run_cli(
    lang: str = "en",
    run_demo_only: bool = False,
    input_fn: Callable[[str], str] = input,
) -> int:
    lcode = normalize_lang(lang)
    world = FilmTheatreMediaWorld(lang=lcode)

    print_aria(world, t("app_title", world.emitter.lang), aria_live="polite")

    if run_demo_only:
        result = run_acceptance_demo(lang=world.emitter.lang)
        summary = result["summary"]
        print_aria(world, t("demo_done", world.emitter.lang), aria_live="polite")
        for key, value in summary.items():
            print(f"  - {key}: {value}")
        return 0

    active_showtime_id: Optional[str] = None

    while True:
        cur_lang = world.emitter.lang
        cur_dir = get_direction(cur_lang)
        print(f'\n=== {t("cli_menu_header", cur_lang)} [lang={cur_lang} dir="{cur_dir}"] ===')
        for key in (
            "cli_opt_demo",
            "cli_opt_seats",
            "cli_opt_film",
            "cli_opt_theatre",
            "cli_opt_tv",
            "cli_opt_audio",
            "cli_opt_lang",
            "cli_opt_quit",
        ):
            print(t(key, cur_lang))

        choice = input_fn(t("cli_prompt", cur_lang)).strip().lower()
        if choice == "q":
            print_aria(world, t("cli_goodbye", cur_lang), aria_live="polite")
            return 0
        if choice == "l":
            next_lang = "fa" if cur_lang == "en" else "en"
            ev = world.emitter.set_lang(next_lang)
            print(ev.to_cli_line())
            continue
        if choice == "1":
            result = run_acceptance_demo(lang=cur_lang)
            world = result["world"]
            active_showtime_id = "st_premiere_01"
            print_aria(world, t("demo_done", cur_lang), aria_live="polite")
            print(f"  Film: {result['summary']['film_title']} | Net: {result['summary']['film_net_revenue']}")
            print(f"  Cinema Revenue: {result['summary']['cinema_total_revenue']}")
            print(f"  Audio Revenue: {result['summary']['audio_total_revenue']}")
            continue
        if choice == "2":
            if not active_showtime_id or active_showtime_id not in world.cinemas.showtimes:
                print_aria(world, t("no_active_showtime", cur_lang), aria_live="assertive")
                continue
            for line in world.cinemas.list_accessible_seats(active_showtime_id, lang=cur_lang):
                print(f"  {line}")
            seat_label = input_fn(t("prompt_seat_label", cur_lang)).strip()
            if not seat_label:
                continue
            patron = input_fn(t("prompt_patron_name", cur_lang)).strip() or "Guest"
            try:
                world.cinemas.reserve_seat(active_showtime_id, seat_label, patron)
                print(world.emitter.last_event().to_cli_line())
            except (KeyError, ValueError):
                print(world.emitter.last_event().to_cli_line())
            continue
        if choice == "3":
            for proj in world.production.projects.values():
                print(f"  {proj.title} [{proj.genre}] | Stage: {proj.stage} | Net: {proj.net_revenue}")
            continue
        if choice == "4":
            print(f"  Theatre Total Revenue: {world.theatre.total_theatre_revenue()}")
            continue
        if choice == "5":
            print(f"  TV Total Ad Revenue: {world.television.total_ad_revenue()}")
            continue
        if choice == "6":
            print(f"  Audio Total Revenue: {world.audio.total_audio_revenue()}")
            continue
        print_aria(world, t("cli_invalid", cur_lang), aria_live="assertive")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Life in Paradise — film_theatre_media CLI")
    parser.add_argument("--lang", choices=["en", "fa"], default="en", help="UI language (en/fa)")
    parser.add_argument("--demo", action="store_true", help="Run full acceptance demo and exit")
    args = parser.parse_args(argv)
    return run_cli(lang=args.lang, run_demo_only=args.demo)


if __name__ == "__main__":
    sys.exit(main())
