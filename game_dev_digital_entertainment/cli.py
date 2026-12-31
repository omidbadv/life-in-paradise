"""Section H: Keyboard-first, text-first, NVDA-compatible bilingual CLI.

Designed for system screen readers (NVDA / Narrator / VoiceOver):
- Pure text output (no custom TTS engine forced)
- Single-key numeric menu navigation (keyboard-first)
- Bilingual English ('en', dir='ltr') and Persian ('fa', dir='rtl')
- Emits structured aria-live ('polite' / 'assertive') status markers
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .careers import list_roles
from .core import d_to_str, make_announcement, normalize_lang, t, text_direction
from .demo import run_sample_studio_demo
from .entertainment import CATEGORY_LABELS, GAME_CATEGORIES
from .production import PRODUCTION_STAGES, STAGE_LABELS


def _emit(
    en: str,
    fa: str,
    lang: str,
    politeness: str = "polite",
    printer: Callable[[str], None] = print,
) -> None:
    ann = make_announcement(en, fa, lang=lang, politeness=politeness)
    printer(f"[{ann.direction.upper()} | aria-live={ann.politeness}] {ann.message}")


def run_cli(
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    printer: Callable[[str], None] = print,
) -> int:
    """Interactive keyboard-first menu loop."""
    current_lang = normalize_lang(lang)
    _emit(
        "Game Development & Digital Entertainment Industry CLI ready. Use number keys 1-5 or 0 to exit.",
        "رابط متنی صنعت بازی‌سازی و سرگرمی دیجیتال آماده است. از کلیدهای 1 تا 5 یا 0 برای خروج استفاده کنید.",
        current_lang,
        politeness="polite",
        printer=printer,
    )

    while True:
        printer("")
        printer(f"dir={text_direction(current_lang)} lang={current_lang}")
        printer(t("1) Run Complete Sample Studio Demo", "1) اجرای دموی کامل استودیو نمونه", current_lang))
        printer(t("2) List 13 Industry Career Roles", "2) نمایش 13 شغل صنعت بازی", current_lang))
        printer(t("3) List 17 Production Lifecycle Stages", "3) نمایش 17 مرحله تولید بازی", current_lang))
        printer(t("4) List 7 Digital Entertainment Categories", "4) نمایش 7 دسته‌بندی سرگرمی دیجیتال", current_lang))
        printer(t("5) Toggle Language (EN / FA)", "5) تغییر زبان (انگلیسی / فارسی)", current_lang))
        printer(t("0) Exit", "0) خروج", current_lang))

        choice = input_fn(t("Select option [0-5]: ", "انتخاب گزینه [0-5]: ", current_lang)).strip()

        if choice == "0":
            _emit("Goodbye.", "خدانگهدار.", current_lang, politeness="polite", printer=printer)
            return 0
        elif choice == "1":
            result = run_sample_studio_demo(current_lang)
            pnl = result["pnl"]
            _emit(
                f"Studio '{result['studio']['company_name']}' P&L — Revenue: {pnl['total_revenue']}, "
                f"Expenses: {pnl['total_expenses']}, Net Profit: {pnl['net_profit']}.",
                f"سود و زیان استودیو «{result['studio']['company_name']}» — درآمد: {pnl['total_revenue']}، "
                f"هزینه: {pnl['total_expenses']}، سود خالص: {pnl['net_profit']}.",
                current_lang,
                politeness="assertive",
                printer=printer,
            )
        elif choice == "2":
            for idx, role in enumerate(list_roles(), start=1):
                title = role.title_fa if current_lang == "fa" else role.title_en
                printer(f"{idx}. {title} — {d_to_str(role.base_monthly_income)}/mo ({role.team})")
        elif choice == "3":
            for idx, sid in enumerate(PRODUCTION_STAGES, start=1):
                label = STAGE_LABELS[sid][current_lang]
                printer(f"{idx}. {label}")
        elif choice == "4":
            for idx, cid in enumerate(GAME_CATEGORIES, start=1):
                label = CATEGORY_LABELS[cid][current_lang]
                printer(f"{idx}. {label}")
        elif choice == "5":
            current_lang = "fa" if current_lang == "en" else "en"
            _emit(
                "Language switched to English (LTR).",
                "زبان به فارسی (راست‌به‌چپ RTL) تغییر یافت.",
                current_lang,
                politeness="assertive",
                printer=printer,
            )
        else:
            _emit(
                "Invalid option. Enter a digit from 0 to 5.",
                "گزینه نامعتبر است. عددی بین 0 تا 5 وارد کنید.",
                current_lang,
                politeness="assertive",
                printer=printer,
            )


def main(argv: Optional[list[str]] = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    lang = "fa" if "--fa" in args else "en"
    if "--demo" in args:
        result = run_sample_studio_demo(lang=lang)
        print(result["announcement"]["message"])
        print("P&L:", result["pnl"])
        return 0
    return run_cli(lang=lang)


if __name__ == "__main__":
    raise SystemExit(main())
