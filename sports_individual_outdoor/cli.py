"""Keyboard-first, screen-reader friendly bilingual CLI (NVDA compatible, no custom TTS)."""

from __future__ import annotations

import argparse
import sys

from .core import CharacterProfile, LiveAnnouncement, BilingualText, money, text_dir
from .service import SportsIndividualOutdoorSystem


def _say(text_en: str, text_fa: str, lang: str, politeness: str = "polite") -> str:
    return LiveAnnouncement(BilingualText(text_en, text_fa), politeness=politeness).render(lang)


def run_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sports_individual_outdoor",
        description="Keyboard-first bilingual CLI for Life in Paradise Package 04.",
    )
    parser.add_argument("--lang", choices=["en", "fa"], default="en", help="Display language.")
    sub = parser.add_subparsers(dest="command", required=False)
    sub.add_parser("list-individual", help="List all 16 individual sport disciplines.")
    sub.add_parser("list-water", help="List water sports and coastal centers.")
    sub.add_parser("list-mountain", help="List mountain & nature activities and seasonal events.")
    sub.add_parser("list-equestrian", help="List horses, stables, and riding trails.")
    sub.add_parser("list-motorsports", help="List race tracks, teams, and seasonal events.")
    sub.add_parser("list-recreation", help="List recreational activities.")
    sub.add_parser("demo", help="Run the 6-activity full-lifecycle acceptance demo.")

    args = parser.parse_args(argv)
    lang = args.lang
    system = SportsIndividualOutdoorSystem()
    system.register_character(CharacterProfile("player_1", "Omid", is_blind=False, preferred_lang=lang, wallet_balance=money("1500.00")))

    print(f'[dir="{text_dir(lang)}" aria-live="polite"] Package 04: sports_individual_outdoor ({lang})')

    cmd = args.command or "list-individual"
    if cmd == "list-individual":
        for d in system.individual.list_disciplines():
            print(f"- {d.discipline_id}: {d.name.get(lang)} | {d.difficulty_level} | {d.scoring_method} | {d.entry_fee}")
    elif cmd == "list-water":
        for a in system.water.activities.values():
            print(f"- {a.activity_id}: {a.name.get(lang)} | fee={a.session_fee} | rent={a.equipment_rental_fee}")
    elif cmd == "list-mountain":
        for a in system.mountain.activities.values():
            print(f"- {a.activity_id}: {a.name.get(lang)} | seasons={','.join(a.seasons)} | fee={a.base_fee}")
    elif cmd == "list-equestrian":
        for h in system.equestrian.horses.values():
            print(f"- {h.horse_id}: {h.name} ({h.breed}, age {h.age}, stamina {h.stamina}) | rent={h.rental_rate_per_session}")
    elif cmd == "list-motorsports":
        for e in system.motorsports.events.values():
            print(f"- {e.event_id}: {e.title.get(lang)} | track={e.track_id} | ticket={e.ticket_price}")
    elif cmd == "list-recreation":
        for r in system.recreation.activities.values():
            print(f"- {r.activity_id}: {r.name.get(lang)} | per_person={r.price_per_person}")
    elif cmd == "demo":
        from .demo import run_acceptance_demo
        report = run_acceptance_demo(lang=lang)
        for line in report["summary_lines"]:
            print(line)
    else:
        print(_say("Unknown command.", "دستور ناشناخته است.", lang, "assertive"))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run_cli())
