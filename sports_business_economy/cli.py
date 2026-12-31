"""Keyboard-first, text-first bilingual (fa/en) CLI compatible with NVDA/system screen readers."""

from __future__ import annotations

from typing import Callable

from .businesses import BUSINESS_TYPE_LABELS, BusinessType
from .demo import format_demo_report, run_acceptance_demo
from .i18n import AriaLive, Language, announce, translate
from .manufacturing import PRODUCT_CATEGORY_LABELS, ProductCategory
from .state import SportsBusinessWorld


def render_menu(lang: Language) -> str:
    header = announce("app_title", lang=lang, aria_live=AriaLive.POLITE).format_cli_line()
    items = [
        f"1. {translate('menu_summary', lang)}",
        f"2. {translate('menu_demo', lang)}",
        f"3. {translate('menu_businesses', lang)}",
        f"4. {translate('menu_products', lang)}",
        f"5. {translate('menu_lang', lang)}",
        f"0. {translate('menu_exit', lang)}",
    ]
    return "\n".join([header, *items])


def run_cli(
    world: SportsBusinessWorld | None = None,
    lang: Language = Language.EN,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> Language:
    """Interactive keyboard-first CLI loop (no custom TTS engine required)."""
    active_world = world or SportsBusinessWorld()
    current_lang = lang

    while True:
        output_fn(render_menu(current_lang))
        choice = input_fn(translate("menu_prompt", current_lang)).strip()
        if choice == "0":
            output_fn(announce("goodbye", lang=current_lang, aria_live=AriaLive.POLITE).format_cli_line())
            break
        if choice == "1":
            output_fn(
                announce(
                    "summary_counts",
                    lang=current_lang,
                    aria_live=AriaLive.POLITE,
                    biz=len(active_world.businesses.businesses),
                    prod=len(active_world.manufacturing.products),
                    spon=len(active_world.sponsorships.sponsors),
                    clubs=len(active_world.clubs.clubs),
                    ath=len(active_world.athletes.athletes),
                    tours=len(active_world.tourism.packages),
                ).format_cli_line()
            )
        elif choice == "2":
            result = run_acceptance_demo(current_lang)
            active_world = result["world"]
            output_fn(format_demo_report(result, current_lang))
        elif choice == "3":
            for idx, btype in enumerate(BusinessType, start=1):
                label = BUSINESS_TYPE_LABELS[btype][current_lang.value]
                output_fn(f"{idx}. {label} ({btype.value})")
        elif choice == "4":
            for idx, pcat in enumerate(ProductCategory, start=1):
                label = PRODUCT_CATEGORY_LABELS[pcat][current_lang.value]
                output_fn(f"{idx}. {label} ({pcat.value})")
        elif choice == "5":
            current_lang = Language.FA if current_lang == Language.EN else Language.EN
            output_fn(announce("lang_switched", lang=current_lang, aria_live=AriaLive.POLITE).format_cli_line())
        else:
            output_fn(announce("invalid_choice", lang=current_lang, aria_live=AriaLive.ASSERTIVE).format_cli_line())

    return current_lang


if __name__ == "__main__":
    run_cli()
