"""Section H: Keyboard-first, text-first NVDA-friendly bilingual CLI (no forced TTS)."""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .i18n import CLI_LABELS, accessibility_header
from .schema import lang_dir
from .simulation import EcologyClimateWaterSimulation


def render_menu(lang: str = "en") -> str:
    hdr = accessibility_header(lang=lang, aria_live="polite")
    lines = [
        f"=== {CLI_LABELS['title'].get(lang)} [lang={hdr['lang']} dir={hdr['dir']}] ===",
        CLI_LABELS["cmd_weather"].get(lang),
        CLI_LABELS["cmd_forecast"].get(lang),
        CLI_LABELS["cmd_water"].get(lang),
        CLI_LABELS["cmd_alerts"].get(lang),
        CLI_LABELS["cmd_consumption"].get(lang),
        CLI_LABELS["cmd_agriculture"].get(lang),
        CLI_LABELS["cmd_advance"].get(lang),
    ]
    return "\n".join(lines)


def handle_command(
    sim: EcologyClimateWaterSimulation,
    choice: str,
    lang: str = "en",
    region_id: str = "marj_basin",
) -> tuple[str, str, bool]:
    """Process a single keyboard command and return (output_text, next_lang, should_quit)."""
    key = choice.strip().lower()
    if key == "q":
        return CLI_LABELS["goodbye"].get(lang), lang, True
    if key == "l":
        new_lang = "fa" if lang == "en" else "en"
        msg = (
            f"زبان به فارسی تغییر کرد (dir={lang_dir(new_lang)})."
            if new_lang == "fa"
            else f"Language switched to English (dir={lang_dir(new_lang)})."
        )
        return msg, new_lang, False
    if key == "1":
        return sim.regions[region_id].meteorological_report().format_cli_line(lang), lang, False
    if key == "2":
        return sim.regions[region_id].forecast_report(days=5).format_cli_line(lang), lang, False
    if key == "3":
        return sim.water_resources.status_message(sim.day).format_cli_line(lang), lang, False
    if key == "4":
        alerts = sim.active_alerts(limit=5)
        if not alerts:
            empty = "هیچ هشداری ثبت نشده است." if lang == "fa" else "No active environmental alerts."
            return f"[INFO | lang={lang} dir={lang_dir(lang)} aria-live=polite] {empty}", lang, False
        return "\n".join(a.format_cli_line(lang) for a in alerts), lang, False
    if key == "5":
        return sim.urban_water.consumption_announcement(sim.day).format_cli_line(lang), lang, False
    if key == "6":
        return sim.agriculture.status_message(sim.day).format_cli_line(lang), lang, False
    if key == "7":
        step = sim.advance_day()
        if lang == "fa":
            out = (
                f"شبیه‌سازی به روز {step['day']} رسید. ذخیره آب: {step['fill_pct']}٪، "
                f"وضعیت سازمان آب: {step['shortage_level']}."
            )
        else:
            out = (
                f"Advanced to day {step['day']}. Water storage: {step['fill_pct']}%, "
                f"urban authority status: {step['shortage_level']}."
            )
        return f"[INFO | lang={lang} dir={lang_dir(lang)} aria-live=polite] {out}", lang, False
    return CLI_LABELS["invalid_choice"].get(lang), lang, False


def run_cli(
    sim: Optional[EcologyClimateWaterSimulation] = None,
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    """Interactive keyboard-first loop compatible with NVDA / system screen readers."""
    simulation = sim or EcologyClimateWaterSimulation()
    current_lang = "fa" if lang == "fa" else "en"
    output_fn(render_menu(current_lang))
    while True:
        choice = input_fn(CLI_LABELS["menu_prompt"].get(current_lang))
        text, current_lang, should_quit = handle_command(simulation, choice, lang=current_lang)
        output_fn(text)
        if should_quit:
            break


if __name__ == "__main__":
    default_lang = "fa" if "--fa" in sys.argv else "en"
    run_cli(lang=default_lang)
