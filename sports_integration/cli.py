"""Keyboard-first, text-first bilingual CLI (NVDA/screen-reader compatible)."""

from __future__ import annotations

import argparse
import sys

from .acceptance_scenario import run_acceptance_scenario, run_benchmark
from .accessibility import UnifiedAccessibilityManager
from .models import direction_for, tr


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sports_integration",
        description="Life in Paradise - Package 06 Sports, Integration & QA CLI",
    )
    parser.add_argument("--lang", choices=("en", "fa"), default="en", help="Interface language (en or fa)")
    parser.add_argument("--action", choices=("menu", "acceptance", "benchmark"), default="menu")
    args = parser.parse_args(argv)

    a11y = UnifiedAccessibilityManager(lang=args.lang, image_free_mode=True)
    header = tr(
        "Life in Paradise — Package 06 (Sports, Integration & QA)",
        "زندگی در بهشت — بسته ۰۶ (ورزش، یکپارچه‌سازی و کنترل کیفیت)",
        args.lang,
    )
    print(f'[dir="{direction_for(args.lang)}" aria-live="polite"] {header}')

    if args.action == "acceptance":
        result = run_acceptance_scenario()
        print(tr(
            f"Acceptance complete. Integrity: {result['data_integrity_ok']}. Save bytes: {result['save_size_bytes']}.",
            f"سناریوی پذیرش تکمیل شد. صحت داده: {result['data_integrity_ok']}. حجم ذخیره: {result['save_size_bytes']} بایت.",
            args.lang,
        ))
        return 0

    if args.action == "benchmark":
        bench = run_benchmark()
        print(tr(
            f"Benchmark: CPU={bench['cpu_time_ms']} ms | RAM peak={bench['ram_peak_kb']} KB | Save={bench['save_size_bytes']} bytes",
            f"بنچمارک: پردازنده={bench['cpu_time_ms']} میلی‌ثانیه | اوج حافظه={bench['ram_peak_kb']} کیلوبایت | ذخیره={bench['save_size_bytes']} بایت",
            args.lang,
        ))
        return 0

    options = [
        tr("Run end-to-end acceptance scenario", "اجرای سناریوی پذیرش سرتاسری", args.lang),
        tr("Run performance benchmark", "اجرای بنچمارک عملکرد", args.lang),
        tr("Show keyboard shortcuts", "نمایش میانبرهای صفحه‌کلید", args.lang),
    ]
    print(a11y.generate_audio_guide(header, options))
    return 0


if __name__ == "__main__":
    sys.exit(main())
