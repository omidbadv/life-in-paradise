"""Keyboard-first, text-first NVDA-friendly CLI for Package 02 (construction_industry)."""

from __future__ import annotations

import argparse
import sys

from .companies import build_default_companies
from .core import pick_text
from .demo import build_bilingual_text_report, run_end_to_end_demo
from .materials import MATERIAL_SPECS, MaterialType
from .project_types import PROJECT_TEMPLATES
from .stages import STAGE_SEQUENCE
from .workforce import ROLE_SPECS


def _print_menu(lang: str) -> None:
    print()
    print(pick_text(lang, "Construction Industry CLI (keyboard-first, screen-reader friendly)", "رابط خط فرمان صنعت ساختمان (مناسب کیبورد و صفحه‌خوان)"))
    print(pick_text(lang, "1. List 9 company types", "۱. نمایش ۹ نوع شرکت ساختمانی"))
    print(pick_text(lang, "2. List 16 project templates", "۲. نمایش ۱۶ الگوی پروژه"))
    print(pick_text(lang, "3. List 17 construction stages", "۳. نمایش ۱۷ مرحله ساخت"))
    print(pick_text(lang, "4. List 15 building materials", "۴. نمایش ۱۵ مصالح ساختمانی"))
    print(pick_text(lang, "5. List 12 workforce roles", "۵. نمایش ۱۲ نقش نیروی کار"))
    print(pick_text(lang, "6. Run full end-to-end demo", "۶. اجرای شبیه‌سازی کامل"))
    print(pick_text(lang, "0. Exit", "۰. خروج"))


def run_interactive(lang: str = "en", export_dir: str | None = None) -> int:
    companies = build_default_companies()
    while True:
        _print_menu(lang)
        try:
            choice = input(pick_text(lang, "Select option [0-6]: ", "انتخاب گزینه [0-6]: ")).strip()
        except EOFError:
            return 0
        if choice == "0":
            return 0
        if choice == "1":
            for c in companies.values():
                print(f"- {c.name} [{c.label(lang)}] rating={c.rating}")
        elif choice == "2":
            for tpl in PROJECT_TEMPLATES.values():
                print(f"- {tpl.code.value}: {tpl.label(lang)} ({tpl.default_area_sqm} m2, {tpl.default_floors} floors)")
        elif choice == "3":
            for s in STAGE_SEQUENCE:
                print(f"{s.order}. {s.label(lang)} ({s.base_duration_days}d, {s.base_cost})")
        elif choice == "4":
            for m in MaterialType:
                spec = MATERIAL_SPECS[m]
                print(f"- {m.value}: {pick_text(lang, str(spec['en']), str(spec['fa']))} ({spec['base_price']} / {spec['unit']})")
        elif choice == "5":
            for r, spec in ROLE_SPECS.items():
                print(f"- {r.value}: {pick_text(lang, str(spec['en']), str(spec['fa']))} ({spec['daily_rate']}/day)")
        elif choice == "6":
            result = run_end_to_end_demo(export_dir=export_dir)
            print(build_bilingual_text_report(result["project"], result["summary"], lang=lang))
        else:
            print(pick_text(lang, "Invalid selection. Enter a number from 0 to 6.", "انتخاب نامعتبر. عددی بین ۰ تا ۶ وارد کنید."))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Construction Industry Simulation CLI")
    parser.add_argument("--lang", choices=("en", "fa"), default="en", help="UI language (en or fa)")
    parser.add_argument("--demo", action="store_true", help="Run full end-to-end simulation demo")
    parser.add_argument("--export-dir", default=None, help="Optional directory to export JSON/HTML/TXT reports")
    parser.add_argument("--interactive", action="store_true", help="Launch keyboard-first interactive menu")
    args = parser.parse_args(argv)

    if args.demo or (not args.interactive):
        result = run_end_to_end_demo(export_dir=args.export_dir)
        print(build_bilingual_text_report(result["project"], result["summary"], lang=args.lang))
        if result["exported_files"]:
            print(pick_text(args.lang, "Exported files:", "فایل‌های خروجی:"))
            for f in result["exported_files"]:
                print(f"- {f}")
        return 0
    return run_interactive(lang=args.lang, export_dir=args.export_dir)


if __name__ == "__main__":
    sys.exit(main())
