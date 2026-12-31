"""Section H: Keyboard-first, text-first bilingual (en/fa) CLI compatible with NVDA and system screen readers."""

from __future__ import annotations

import argparse
import sys
from typing import Callable

from .careers import CAREER_ROLES
from .common import DiplomaticCharacter, LocalizedText, format_accessible_text, normalize_lang
from .player_mission import DEFAULT_NEGOTIATION_CHOICES, GlobalDiplomacyWorld, build_default_world


def _msg(lang: str, en: str, fa: str) -> str:
    return fa if normalize_lang(lang) == "fa" else en


def render_mission_summary(world: GlobalDiplomacyWorld, lang: str = "en") -> str:
    """Render a screen-reader-friendly summary of countries, relations, and mission state."""
    lang = normalize_lang(lang)
    lines: list[str] = []
    lines.append(
        format_accessible_text(
            _msg(lang, "Global Diplomacy CLI Ready", "رابط متنی دیپلماسی جهانی آماده است"),
            lang=lang,
            politeness="polite",
        )
    )
    country_names = ", ".join(c.name.get(lang) for c in world.countries.all())
    lines.append(
        _msg(
            lang,
            f"Countries: {country_names}",
            f"کشورها: {country_names}",
        )
    )
    for key, rel in sorted(world.relations.relations.items()):
        imp = rel.compute_impacts()
        lines.append(
            _msg(
                lang,
                f"Relation {key}: score={rel.score}, tier={rel.tier}, trade_mult={imp.trade_multiplier}, visa={imp.visa_regime}",
                f"روابط {key}: امتیاز={rel.score}، سطح={rel.tier}، ضریب تجارت={imp.trade_multiplier}، روادید={imp.visa_regime}",
            )
        )
    if world.player_mission:
        lines.append(
            _msg(
                lang,
                f"Mission {world.player_mission.mission_code} step: {world.player_mission.current_step}",
                f"مرحله مأموریت {world.player_mission.mission_code}: {world.player_mission.current_step}",
            )
        )
    return "\n".join(lines)


def run_demo_mission(
    world: GlobalDiplomacyWorld,
    lang: str = "en",
    dialogue_choice: str = "win_win",
    output_fn: Callable[[str], None] = print,
) -> dict[str, str]:
    """Run the full playable diplomatic mission workflow end-to-end with accessible text output."""
    lang = normalize_lang(lang)
    player = DiplomaticCharacter(
        character_id="player_001",
        name=LocalizedText(en="Omid Envoy", fa="فرستاده امید"),
        nationality_id="PRD",
        languages={"en": 5, "fa": 5},
        is_blind=False,  # Sighted by default
        preferred_lang=lang,
    )
    world.take_diplomatic_job(player, role_id="diplomat")
    output_fn(
        format_accessible_text(
            _msg(lang, "Step 1: Diplomatic job accepted (Diplomat).", "گام ۱: شغل دیپلماتیک پذیرفته شد (دیپلمات)."),
            lang=lang,
        )
    )
    world.receive_mission()
    city = world.travel_to_host()
    output_fn(
        format_accessible_text(
            _msg(lang, f"Step 2-3: Mission assigned. Traveled to {city}.", f"گام ۲ تا ۳: مأموریت ابلاغ شد. سفر به {city}."),
            lang=lang,
        )
    )
    embassy = world.check_in_embassy()
    world.attend_meeting()
    output_fn(
        format_accessible_text(
            _msg(
                lang,
                f"Step 4-5: Checked into {embassy.name.en} and attended meeting.",
                f"گام ۴ تا ۵: ورود به {embassy.name.fa} و شرکت در نشست رسمی.",
            ),
            lang=lang,
        )
    )
    choice = world.negotiate(dialogue_choice)
    agreement = world.log_outcomes()
    output_fn(
        format_accessible_text(
            _msg(
                lang,
                f"Step 6-7: Negotiated '{choice.choice_id}' and logged {agreement.agreement_id}.",
                f"گام ۶ تا ۷: مذاکره «{choice.choice_id}» انجام و توافق‌نامه {agreement.agreement_id} ثبت شد.",
            ),
            lang=lang,
            politeness="assertive",
        )
    )
    report = world.write_mission_report()
    impact = world.track_agreement_impact()
    record = world.complete_and_update_career()
    output_fn(
        format_accessible_text(
            _msg(
                lang,
                f"Step 8-10: Report {report.report_id} submitted. Career commendations={record.commendations}.",
                f"گام ۸ تا ۱۰: گزارش {report.report_id} ارسال شد. تشویق‌های شغلی={record.commendations}.",
            ),
            lang=lang,
            politeness="assertive",
        )
    )
    return impact


def interactive_loop(world: GlobalDiplomacyWorld, lang: str = "en") -> int:
    """Simple keyboard-first interactive menu compatible with screen readers."""
    lang = normalize_lang(lang)
    print(render_mission_summary(world, lang=lang))
    while True:
        print(
            _msg(
                lang,
                "\n[1] Status  [2] Run Full Mission  [3] List 12 Roles  [4] Toggle EN/FA  [q] Quit",
                "\n[1] وضعیت  [2] اجرای کامل مأموریت  [3] فهرست ۱۲ شغل  [4] تغییر زبان  [q] خروج",
            )
        )
        cmd = input("> ").strip().lower()
        if cmd == "q":
            print(format_accessible_text(_msg(lang, "Session closed.", "نشست بسته شد."), lang=lang))
            return 0
        if cmd == "1":
            print(render_mission_summary(world, lang=lang))
        elif cmd == "2":
            print(
                _msg(
                    lang,
                    f"Choose dialogue ({', '.join(DEFAULT_NEGOTIATION_CHOICES.keys())}) [win_win]:",
                    f"گزینه مذاکره را انتخاب کنید ({', '.join(DEFAULT_NEGOTIATION_CHOICES.keys())}) [win_win]:",
                )
            )
            chosen = input("> ").strip() or "win_win"
            if chosen not in DEFAULT_NEGOTIATION_CHOICES:
                chosen = "win_win"
            run_demo_mission(world, lang=lang, dialogue_choice=chosen)
        elif cmd == "3":
            for role in CAREER_ROLES.values():
                print(f"- {role.role_id}: {role.title.get(lang)} (grade {role.grade}, {role.base_monthly_salary})")
        elif cmd == "4":
            lang = "fa" if lang == "en" else "en"
            print(format_accessible_text(_msg(lang, "Language switched to English.", "زبان به فارسی تغییر یافت."), lang=lang))
        else:
            print(format_accessible_text(_msg(lang, "Unknown option.", "گزینه نامعتبر است."), lang=lang, politeness="assertive"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Global Diplomacy CLI (keyboard-first, NVDA-compatible)")
    parser.add_argument("--lang", default="en", choices=("en", "fa"), help="UI language (en or fa)")
    parser.add_argument("--demo", action="store_true", help="Run the complete fictional diplomatic mission non-interactively")
    parser.add_argument(
        "--choice",
        default="win_win",
        choices=tuple(DEFAULT_NEGOTIATION_CHOICES.keys()),
        help="Negotiation dialogue choice for --demo mode",
    )
    args = parser.parse_args(argv)
    world = build_default_world()
    if args.demo:
        print(render_mission_summary(world, lang=args.lang))
        run_demo_mission(world, lang=args.lang, dialogue_choice=args.choice)
        return 0
    return interactive_loop(world, lang=args.lang)


if __name__ == "__main__":
    sys.exit(main())
