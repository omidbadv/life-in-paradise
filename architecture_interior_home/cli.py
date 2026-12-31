"""Keyboard-first, text-first bilingual CLI compatible with NVDA / screen readers."""

from __future__ import annotations

from typing import Callable, Optional
import sys

from .core import LocalizedAnnouncement
from .demo import HomeSimulationState, create_sample_home_simulation


def run_cli(
    sim: Optional[HomeSimulationState] = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    lang: Optional[str] = None,
) -> HomeSimulationState:
    """Interactive keyboard-first CLI loop with dir='rtl'/'ltr' and aria-live announcements."""
    state = sim or create_sample_home_simulation(lang=lang or "en", is_blind=False)
    active_lang = lang or state.character.preferred_lang
    nav = state.navigator()

    welcome = LocalizedAnnouncement(
        "Life in Paradise — Home & Architecture CLI. Type 'help' for commands, 'lang fa'/'lang en' to switch language, 'quit' to exit.",
        "زندگی در پردیس — رابط متنی خانه و معماری. برای راهنما 'help'، برای تغییر زبان 'lang en'/'lang fa' و برای خروج 'quit' را وارد کنید.",
        aria_live="polite",
        cue_tags=["ui.start"],
    )
    output_fn(welcome.format_cli(active_lang))
    output_fn(nav.where_am_i(active_lang).format_cli(active_lang))

    while True:
        try:
            prompt = "> " if active_lang == "en" else "< "
            raw = input_fn(prompt).strip()
        except EOFError:
            break

        if not raw:
            continue
        low = raw.lower()
        if low in ("quit", "exit", "q", "خروج"):
            bye = LocalizedAnnouncement("Session closed.", "نشست بسته شد.", "polite", ["ui.exit"])
            output_fn(bye.format_cli(active_lang))
            break
        if low in ("lang fa", "fa"):
            active_lang = "fa"
            state.character.preferred_lang = "fa"
            msg = LocalizedAnnouncement("Language set to Persian.", "زبان روی فارسی تنظیم شد.", "assertive")
            output_fn(msg.format_cli(active_lang))
            continue
        if low in ("lang en", "en"):
            active_lang = "en"
            state.character.preferred_lang = "en"
            msg = LocalizedAnnouncement("Language set to English.", "زبان روی انگلیسی تنظیم شد.", "assertive")
            output_fn(msg.format_cli(active_lang))
            continue
        if low in ("wallet", "balance", "کیف"):
            msg = LocalizedAnnouncement(
                f"Wallet balance: ${state.character.wallet_balance}. Property value: ${state.real_estate_hook.base_value}.",
                f"موجودی کیف پول: ${state.character.wallet_balance}. ارزش ملک: ${state.real_estate_hook.base_value}.",
                "polite",
            )
            output_fn(msg.format_cli(active_lang))
            continue

        ann = nav.execute_command(raw, lang=active_lang)
        state.current_room_id = nav.current_room_id
        output_fn(ann.format_cli(active_lang))

    return state


def main() -> int:
    lang = "fa" if "--fa" in sys.argv else "en"
    run_cli(lang=lang)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
