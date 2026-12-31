"""Section I: Keyboard-first, text-first, NVDA/system-screen-reader friendly bilingual CLI."""

from __future__ import annotations

import argparse
import sys
from typing import Callable, Optional

from .demo import run_east_meadow_simulation
from .types import AccessibilityAnnouncement, LocalizedText, locale_dir


def format_line(text: str, locale: str = "en", politeness: str = "polite") -> str:
    """Wrap text with semantic dir and aria-live tags without forcing a custom TTS engine."""
    direction = locale_dir(locale)
    return f'[dir="{direction}" aria-live="{politeness}"] {text}'


def render_menu(locale: str = "en") -> str:
    if locale == "fa":
        lines = [
            "=== مدیریت توسعه شهری و شهرداری (چمنزار شرقی) ===",
            "1) گزارش قبل و بعد از توسعه محله",
            "2) گزارش مالی و عملکرد شهرداری",
            "3) وضعیت پروژه‌های خودگردان NPC",
            "4) بازدید پویا از فضای عمومی",
            "5) گزارش مدت غیبت و تغییرات",
            "6) تغییر زبان (English / فارسی)",
            "0) خروج",
        ]
    else:
        lines = [
            "=== Urban Development & Municipal CLI (East Meadow) ===",
            "1) Before-vs-After Neighborhood Impact Report",
            "2) Municipal Financial & Performance Reports",
            "3) Autonomous NPC Developer Status",
            "4) Dynamic Public Space Footfall",
            "5) Offline Away-Period Summary Report",
            "6) Switch Language (English / فارسی)",
            "0) Quit",
        ]
    return "\n".join(format_line(line, locale=locale, politeness="polite") for line in lines)


def handle_choice(choice: str, sim: dict, locale: str) -> tuple[str, str]:
    """Process a single keyboard command and return (rendered_output, new_locale)."""
    choice = choice.strip()
    if choice == "1":
        rep = sim["before_after_report"]
        return (
            AccessibilityAnnouncement(rep.summary, politeness="polite", category="impact").render(locale),
            locale,
        )
    if choice == "2":
        fin = sim["financial_report"]
        perf = sim["performance_report"]
        msg = LocalizedText(
            en=(
                f"Budget remaining: {fin.capital_budget_remaining}, Disbursed: {fin.total_disbursed}, "
                f"Archived projects: {perf.archived_projects}/{perf.total_projects}."
            ),
            fa=(
                f"بودجه باقی‌مانده: {fin.capital_budget_remaining}، پرداخت‌شده: {fin.total_disbursed}، "
                f"پروژه‌های بایگانی‌شده: {perf.archived_projects}/{perf.total_projects}."
            ),
        )
        return (AccessibilityAnnouncement(msg, politeness="polite", category="finance").render(locale), locale)
    if choice == "3":
        eng = sim["state"].npc_developers
        completed = sum(1 for p in eng.projects.values() if p.status.value == "completed")
        bankrupt = sum(1 for p in eng.projects.values() if p.status.value == "bankrupt")
        msg = LocalizedText(
            en=f"NPC projects: {completed} completed, {bankrupt} bankrupt.",
            fa=f"پروژه‌های NPC: {completed} تکمیل‌شده، {bankrupt} ورشکسته.",
        )
        return (AccessibilityAnnouncement(msg, politeness="polite", category="npc").render(locale), locale)
    if choice == "4":
        ff = sim["evening_footfall"]
        park_ff = ff.get("ps_em_park", 0)
        msg = LocalizedText(
            en=f"East Meadow Park weekend evening festival footfall: {park_ff} citizens.",
            fa=f"تردد بازدیدکنندگان پارک چمنزار شرقی در جشن عصر آخر هفته: {park_ff} شهروند.",
        )
        return (AccessibilityAnnouncement(msg, politeness="polite", category="footfall").render(locale), locale)
    if choice == "5":
        away = sim["away_report"]
        return (
            AccessibilityAnnouncement(away.summary, politeness="assertive", category="away").render(locale),
            locale,
        )
    if choice == "6":
        new_loc = "fa" if locale == "en" else "en"
        msg = LocalizedText(
            en="Language switched to English (LTR).",
            fa="زبان به فارسی تغییر یافت (راست‌به‌چپ).",
        )
        return (AccessibilityAnnouncement(msg, politeness="assertive", category="locale").render(new_loc), new_loc)
    if choice == "0":
        msg = LocalizedText(en="Exiting municipal CLI.", fa="خروج از رابط متنی شهرداری.")
        return (AccessibilityAnnouncement(msg, politeness="polite", category="exit").render(locale), locale)
    msg = LocalizedText(
        en=f"Unknown option '{choice}'. Please press 0-6.",
        fa=f"گزینه نامعتبر «{choice}». لطفاً عددی بین ۰ تا ۶ وارد کنید.",
    )
    return (AccessibilityAnnouncement(msg, politeness="assertive", category="error").render(locale), locale)


def main(
    argv: Optional[list[str]] = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> int:
    parser = argparse.ArgumentParser(description="City Expansion & Municipal CLI (NVDA-friendly, bilingual)")
    parser.add_argument("--locale", choices=("en", "fa"), default="en", help="Initial display language")
    parser.add_argument("--demo-once", action="store_true", help="Print East Meadow summary and exit")
    args = parser.parse_args(argv)

    locale = args.locale
    sim = run_east_meadow_simulation(locale=locale)

    if args.demo_once:
        for key in ("1", "2", "3", "4", "5"):
            out, locale = handle_choice(key, sim, locale)
            output_fn(out)
        return 0

    while True:
        output_fn(render_menu(locale))
        prompt = "انتخاب: " if locale == "fa" else "Select [0-6]: "
        try:
            choice = input_fn(prompt)
        except EOFError:
            break
        out, locale = handle_choice(choice, sim, locale)
        output_fn(out)
        if choice.strip() == "0":
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
