"""Keyboard-first, text-first CLI compatible with NVDA and system screen readers.

Supports bilingual Persian (fa, dir=rtl) and English (en, dir=ltr) without forcing any custom TTS.
"""

from __future__ import annotations

import json
import sys
from typing import Callable, TextIO

from .clean_energy import source_cost_comparison
from .demo import build_sample_city_engine, run_acceptance_demo
from .i18n import get_direction, translate
from .jobs import list_energy_roles


def render_menu(locale: str) -> str:
    direction = get_direction(locale)
    lines = [
        f'[{translate("app_title", locale)} | locale={locale} | dir={direction} | aria-live=polite]',
        translate("menu_status", locale),
        translate("menu_plants", locale),
        translate("menu_storage", locale),
        translate("menu_companies", locale),
        translate("menu_clean", locale),
        translate("menu_jobs", locale),
        translate("menu_demo", locale),
    ]
    return "\n".join(lines)


def run_cli(
    locale: str = "en",
    input_fn: Callable[[str], str] = input,
    output: TextIO = sys.stdout,
) -> int:
    engine = build_sample_city_engine()
    current_locale = locale if locale in ("en", "fa") else "en"

    output.write(render_menu(current_locale) + "\n")
    while True:
        try:
            raw = input_fn(translate("menu_prompt", current_locale)).strip().lower()
        except (EOFError, KeyboardInterrupt):
            output.write(translate("goodbye", current_locale) + "\n")
            return 0

        if raw == "q":
            output.write(translate("goodbye", current_locale) + "\n")
            return 0
        if raw == "l":
            current_locale = "fa" if current_locale == "en" else "en"
            output.write(translate("lang_switched", current_locale) + "\n")
            output.write(render_menu(current_locale) + "\n")
            continue
        if raw == "1":
            tick = engine.simulate_hour(hour=12, locale=current_locale)
            report = tick["grid_report"]
            output.write(
                f"[dir={get_direction(current_locale)} aria-live={'assertive' if report.rolling_blackout_active else 'polite'}] "
                f"Gen={report.gross_generation_mw} MW | Loss={report.transmission_loss_mw} MW | "
                f"Demand={report.demand_mw} MW | Balance={report.balance_mw} MW | "
                f"Reserve={report.spinning_reserve_mw} MW\n"
            )
        elif raw == "2":
            for p in engine.plants.values():
                output.write(
                    f"- {p.name} ({p.plant_type.value}): {p.capacity_mw} MW | "
                    f"Eff={p.efficiency} | Maint={p.maintenance_cost_monthly}/mo | Online={p.is_online}\n"
                )
        elif raw == "3":
            for u in engine.storage_units.values():
                output.write(
                    f"- {u.name} ({u.tier.value}): {u.stored_mwh}/{u.capacity_mwh} MWh "
                    f"({u.state_of_charge_percent}% SoC) | MaxDischarge={u.max_discharge_mw} MW\n"
                )
        elif raw == "4":
            for c in engine.companies.values():
                output.write(json.dumps(c.pnl_report(), ensure_ascii=False) + "\n")
        elif raw == "5":
            for row in source_cost_comparison():
                output.write(
                    f"- {row['plant_type']}: Opex={row['total_opex_per_mwh']}/MWh | "
                    f"EmissionsIdx={row['emissions_index_per_mwh']} | Incentive={row['fictional_incentive_per_mwh']}/MWh\n"
                )
        elif raw == "6":
            for r in list_energy_roles():
                title = r.title_fa if current_locale == "fa" else r.title_en
                output.write(f"- {title} ({r.role_id}): {r.monthly_salary}/mo -> {r.promotion_to}\n")
        elif raw == "7":
            summary = run_acceptance_demo(locale=current_locale)
            output.write(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
        else:
            output.write(translate("invalid_choice", current_locale) + "\n")


if __name__ == "__main__":
    raise SystemExit(run_cli())
