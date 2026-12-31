"""Section K: Keyboard-First, Text-First, NVDA-Compatible Bilingual CLI.

Supports Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`), structured
`aria-live` (`polite` / `assertive`) status lines, and full keyboard navigation.
Does NOT force any custom TTS engine so NVDA / OS screen readers read cleanly.
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .core import announce, get_fictional_notice, normalize_lang, text_direction
from .demo import run_end_to_end_demo
from .world import ScienceWorld


def _menu_text(lang: str) -> str:
    if normalize_lang(lang) == "fa":
        return (
            "\n=== منوی علم، پژوهش، کتابخانه و فناوری (پردیس) ===\n"
            "1. نمایش وضعیت حوزه‌های علمی (۱۸ حوزه)\n"
            "2. نمایش فناوری‌های قابل شبیه‌سازی (۱۴ حوزه)\n"
            "3. نمایش خلاصه اقتصاد و مشاغل علمی\n"
            "4. اجرای چرخه کامل تخیلی پژوهش تا بازار\n"
            "5. تغییر زبان (fa/en)\n"
            "0. خروج\n"
            "شماره گزینه را وارد کنید: "
        )
    return (
        "\n=== Paradise Science, Research, Libraries & Tech CLI ===\n"
        "1. List Scientific Fields (18 Domains)\n"
        "2. List Simulatable Technologies (14 Domains)\n"
        "3. Show Economy & Jobs Summary\n"
        "4. Run End-to-End Fictional Demo Cycle\n"
        "5. Switch Language (en/fa)\n"
        "0. Exit\n"
        "Enter option number: "
    )


def run_cli(
    world: Optional[ScienceWorld] = None,
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    """Run an accessible keyboard-first CLI loop."""
    current_lang = normalize_lang(lang)
    state = world or ScienceWorld(populate_defaults=True)

    output_fn(
        announce(
            en=get_fictional_notice("en"),
            fa=get_fictional_notice("fa"),
            lang=current_lang,
            politeness="polite",
        ).format_cli()
    )

    while True:
        choice = input_fn(_menu_text(current_lang)).strip()
        if choice == "0":
            output_fn(
                announce(
                    en="Exiting Science & Research CLI.",
                    fa="خروج از رابط کاربری علم و پژوهش.",
                    lang=current_lang,
                    politeness="polite",
                ).format_cli()
            )
            break
        elif choice == "1":
            lines = [
                f"- {f.field_id}: {f.name.get(current_lang)} (budget={f.budget:.2f})"
                for f in state.fields.fields.values()
            ]
            output_fn(
                announce(
                    en=f"Loaded {len(lines)} scientific fields.",
                    fa=f"تعداد {len(lines)} حوزه علمی بارگذاری شد.",
                    lang=current_lang,
                    politeness="polite",
                ).format_cli()
            )
            for line in lines:
                output_fn(line)
        elif choice == "2":
            lines = [
                f"- {d.domain_id}: {d.name.get(current_lang)} (maturity={d.maturity_level}, value={d.market_value:.2f})"
                for d in state.technologies.domains.values()
            ]
            output_fn(
                announce(
                    en=f"Loaded {len(lines)} technology domains.",
                    fa=f"تعداد {len(lines)} حوزه فناوری بارگذاری شد.",
                    lang=current_lang,
                    politeness="polite",
                ).format_cli()
            )
            for line in lines:
                output_fn(line)
        elif choice == "3":
            summary = state.sync_economy_bridge()
            output_fn(
                announce(
                    en=f"Economy summary ready (dir={text_direction(current_lang)}).",
                    fa=f"خلاصه اقتصاد آماده است (dir={text_direction(current_lang)}).",
                    lang=current_lang,
                    politeness="polite",
                ).format_cli()
            )
            for k, v in summary.items():
                output_fn(f"  {k}: {v}")
        elif choice == "4":
            demo = run_end_to_end_demo()
            state = demo["world"]
            output_fn(
                announce(
                    en="End-to-end fictional simulation cycle completed.",
                    fa="چرخه کامل شبیه‌سازی تخیلی با موفقیت اجرا شد.",
                    lang=current_lang,
                    politeness="assertive",
                ).format_cli()
            )
            for k, v in demo["summary"].items():
                if k != "economy":
                    output_fn(f"  {k}: {v}")
        elif choice == "5":
            current_lang = "fa" if current_lang == "en" else "en"
            output_fn(
                announce(
                    en="Language switched to English (LTR).",
                    fa="زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
                    lang=current_lang,
                    politeness="assertive",
                ).format_cli()
            )
        else:
            output_fn(
                announce(
                    en="Invalid option. Please enter a number from 0 to 5.",
                    fa="گزینه نامعتبر است. لطفاً عددی بین ۰ تا ۵ وارد کنید.",
                    lang=current_lang,
                    politeness="assertive",
                ).format_cli()
            )


def main() -> None:
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    run_cli(lang=lang)


if __name__ == "__main__":
    main()
