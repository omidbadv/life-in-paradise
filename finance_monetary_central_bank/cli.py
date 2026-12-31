"""Section 5: Keyboard-First, Text-First, Bilingual (fa/en) NVDA-Friendly CLI.

Designed to work cleanly with NVDA / system screen readers using standard stdout
text, explicit `dir="rtl"` / `dir="ltr"` metadata, and `aria-live="polite"` /
`aria-live="assertive"` announcements — does NOT force any custom TTS engine.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence

from .adapters import MonetarySystem
from .common import (
    FICTIONAL_NOTICE_EN,
    FICTIONAL_NOTICE_FA,
    biling,
    dec_to_str,
    format_aria_announcement,
    normalize_lang,
    text_direction,
)


def render_monetary_report(
    system: MonetarySystem,
    *,
    country_code: str = "PAR",
    lang: str = "en",
    as_json: bool = False,
) -> str:
    """Render a screen-reader friendly bilingual monetary report (no custom TTS forced)."""
    l = normalize_lang(lang)
    cc = country_code.upper()
    cb = system.central_banks[cc]
    inf_eng = system.inflation_engines[cc]
    report = system.stability.evaluate_health(
        tick=system.clock.current_tick,
        central_bank=cb,
        inflation_engine=inf_eng,
        ledger=system.ledger,
    )
    market_rates = system.tax_markets.reference_market_rates(cb, inf_eng)
    direction = text_direction(l)
    urgency = report.urgency

    title = biling(
        f"{cb.name_en} — Monetary Report ({system.clock.calendar_label('en')})",
        f"{cb.name_fa} — گزارش پولی ({system.clock.calendar_label('fa')})",
        l,
    )
    notice = FICTIONAL_NOTICE_FA if l == "fa" else FICTIONAL_NOTICE_EN
    aria_line = format_aria_announcement(
        biling(
            f"Status {report.status}, Health {report.health_score}/100, Policy Rate {report.policy_rate_pct}%, CPI {report.cpi}, Inflation {report.latest_inflation_pct}%.",
            f"وضعیت {report.status}، سلامت {report.health_score} از ۱۰۰، نرخ سیاست‌گذاری {report.policy_rate_pct}٪، شاخص قیمت {report.cpi}، تورم {report.latest_inflation_pct}٪.",
            l,
        ),
        lang=l,
        urgency=urgency,
    )

    payload: Dict[str, Any] = {
        "dir": direction,
        "lang": l,
        "aria-live": urgency,
        "role": aria_line["role"],
        "is_blind": system.default_profile.is_blind,
        "fictional_notice": notice,
        "title": title,
        "announcement": aria_line,
        "report": report.to_dict(),
        "market_rates": {k: dec_to_str(v) for k, v in market_rates.items()},
        "recent_news": [e.to_aria(l) for e in system.news_emitter.events[-3:]],
    }

    if as_json:
        return json.dumps(payload, ensure_ascii=False, indent=2)

    lines: List[str] = [
        f'[dir="{direction}" lang="{l}" aria-live="{urgency}" role="{aria_line["role"]}"]',
        title,
        notice,
        f"{biling('Health Score', 'امتیاز سلامت', l)}: {report.health_score}/100 ({report.status})",
        f"{biling('Policy Rate', 'نرخ سیاست‌گذاری', l)}: {report.policy_rate_pct}% | {biling('Reserve Ratio', 'نسبت ذخیره', l)}: {report.reserve_ratio_pct}%",
        f"{biling('CPI', 'شاخص قیمت مصرف‌کننده', l)}: {report.cpi} | {biling('Purchasing Power', 'قدرت خرید', l)}: {report.purchasing_power_index}",
        f"{biling('Latest Inflation (tick)', 'تورم اخیر (تیک)', l)}: {report.latest_inflation_pct}%",
        f"M0={report.m0} | M1={report.m1} | M2={report.m2} {report.currency_code}",
        f"{biling('Conservation Valid', 'صحت بقای پول', l)}: {report.conservation_valid}",
        f"{biling('Savings Yield Hint', 'بازده مرجع پس‌انداز', l)}: {market_rates['savings_yield_pct']}% | {biling('Credit Rate Hint', 'نرخ مرجع اعتبار', l)}: {market_rates['credit_lending_rate_pct']}%",
    ]
    if report.active_crises:
        lines.append(
            f"[aria-live=\"assertive\"] {biling('Active Crises', 'بحران‌های فعال', l)}: {', '.join(report.active_crises)}"
        )
    if system.news_emitter.events:
        lines.append(biling("Latest Verified News:", "آخرین اخبار تأییدشده:", l))
        for ev in system.news_emitter.events[-3:]:
            a = ev.to_aria(l)
            lines.append(f'  [{a["aria-live"]}] {a["text"]}')
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="finance-monetary-cli",
        description="Keyboard-first bilingual (en/fa) NVDA-friendly monetary report CLI (fictional game simulation).",
    )
    parser.add_argument("--lang", choices=["en", "fa"], default="en", help="Display language (en=ltr, fa=rtl).")
    parser.add_argument("--country", default="PAR", help="Fictional country code (PAR, SOL, VRD, KRL).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON with dir/aria-live metadata.")
    args = parser.parse_args(argv)

    system = MonetarySystem()
    cb = system.central_banks[args.country.upper()]
    cb.mint_and_issue(system.ledger, tick=0, amount=Decimal("1000000.00"), rationale="CLI baseline issuance")
    print(render_monetary_report(system, country_code=args.country, lang=args.lang, as_json=args.json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
