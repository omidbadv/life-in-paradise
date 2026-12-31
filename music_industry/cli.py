"""Keyboard-first, text-first bilingual (fa/en) NVDA-friendly CLI for music_industry."""

from __future__ import annotations

from decimal import Decimal
from typing import Callable, Optional

from .careers import list_careers
from .demo import run_full_demo
from .education import CLASS_CATALOG
from .i18n import announce, format_currency, get_dir, render_cli_banner, t
from .instruments_bands import ENSEMBLE_TYPES, INSTRUMENT_CATALOG
from .models import MusicCharacter
from .state import MusicIndustryState


def _build_menu_text(lang: str) -> str:
    if lang == "fa":
        return (
            "1) نمایش ۱۴ شغل موسیقی\n"
            "2) نمایش کلاس‌های آموزشگاه موسیقی\n"
            "3) نمایش ۱۷ ساز و ۵ نوع گروه\n"
            "4) تنظیم مستقل صدای موسیقی و گفتار و کاهش خودکار صدا (Ducking)\n"
            "5) اجرای دمو کامل چرخه بازیکن (آموزشگاه ← ساز ← گروه ← استودیو ← کنسرت)\n"
            "6) تغییر زبان به انگلیسی (LTR)\n"
            "Q) خروج"
        )
    return (
        "1) List 14 music careers\n"
        "2) List music school classes\n"
        "3) List 17 instruments & 5 ensemble types\n"
        "4) Audio settings: independent music/speech volumes & ducking guard\n"
        "5) Run complete player lifecycle demo\n"
        "6) Switch language to Persian / فارسی (RTL)\n"
        "Q) Quit"
    )


def run_cli(
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    initial_lang: str = "en",
) -> None:
    """Interactive keyboard-first CLI compatible with NVDA / system screen readers."""
    lang = "fa" if initial_lang == "fa" else "en"
    state = MusicIndustryState()
    player = MusicCharacter(
        character_id="cli_player",
        name="Paradise Musician",
        preferred_lang=lang,
        wallet=Decimal("5000.00"),
        is_blind=False,
    )
    state.add_character(player)

    def say(en_text: str, fa_text: str, aria_live: str = "polite") -> None:
        msg = announce(en_text, fa_text, aria_live=aria_live, lang=lang)
        if aria_live == "assertive":
            state.audio.dispatch_announcement(msg)
        output_fn(render_cli_banner(msg))

    say(
        f"{t('app_title', 'en')} — {t('sighted_note', 'en')}",
        f"{t('app_title', 'fa')} — {t('sighted_note', 'fa')}",
        aria_live="polite",
    )

    while True:
        output_fn(f"\n[lang={lang} dir={get_dir(lang)}]")
        output_fn(
            f"{t('wallet', lang)}: {format_currency(player.wallet)} | {t('fame', lang)}: {player.fame}"
        )
        output_fn(_build_menu_text(lang))
        choice = input_fn(t("menu_prompt", lang)).strip().upper()

        if choice == "Q":
            say(t("quit_message", "en"), t("quit_message", "fa"), aria_live="polite")
            break
        elif choice == "1":
            for role in list_careers():
                output_fn(
                    f"- {role.title.get(lang)} | {format_currency(role.base_monthly_income)}/mo"
                )
        elif choice == "2":
            for cdef in CLASS_CATALOG.values():
                output_fn(
                    f"- {cdef.title.get(lang)} | tuition: {format_currency(cdef.tuition)}"
                )
        elif choice == "3":
            for spec in INSTRUMENT_CATALOG.values():
                output_fn(
                    f"- {spec.name.get(lang)} | buy: {format_currency(spec.purchase_price)} | rent/day: {format_currency(spec.daily_rental_fee)}"
                )
            output_fn("Ensembles / گروه‌ها: " + ", ".join(v.get(lang) for v in ENSEMBLE_TYPES.values()))
        elif choice == "4":
            m_in = input_fn("Music volume (0-100): ").strip()
            s_in = input_fn("Speech volume (0-100): ").strip()
            if m_in.isdigit():
                state.audio.set_music_volume(int(m_in))
            if s_in.isdigit():
                state.audio.set_speech_volume(int(s_in))
            duck_flag = t("on", lang) if state.audio.ducking_enabled else t("off", lang)
            say(
                t("volume_status", "en", music=state.audio.music_volume, speech=state.audio.speech_volume, ducking=t("on", "en") if state.audio.ducking_enabled else t("off", "en")),
                t("volume_status", "fa", music=state.audio.music_volume, speech=state.audio.speech_volume, ducking=duck_flag),
                aria_live="polite",
            )
            say(
                t("critical_alert", "en"),
                t("critical_alert", "fa"),
                aria_live="assertive",
            )
            state.audio.release_ducking()
        elif choice == "5":
            result = run_full_demo(lang=lang)
            output_fn(result["banner"])
            output_fn(
                f"Demo OK | Certificate: {result['certificate_id']} | "
                f"Concert Net Profit: {result['concert_net_profit']} | "
                f"Wallet: {result['final_wallet']} | Fame: {result['fame']} | "
                f"Delta Roundtrip: {result['delta_roundtrip_ok']}"
            )
        elif choice == "6":
            lang = "fa" if lang == "en" else "en"
            player.preferred_lang = lang
            say(t("lang_switched", "en"), t("lang_switched", "fa"), aria_live="polite")
        else:
            say(t("invalid_choice", "en"), t("invalid_choice", "fa"), aria_live="assertive")


if __name__ == "__main__":
    run_cli()
