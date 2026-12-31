"""Keyboard-first, text-first bilingual CLI (en/fa) for ecology_protection_policy.

Designed for NVDA / system screen readers:
- Pure text output with explicit dir="rtl"/"ltr" and aria-live tags.
- Does NOT force any custom TTS engine.
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .i18n import get_dir, t, wrap_accessible_line
from .simulation import EcologyProtectionPolicyState


def render_menu(lang: str = "en") -> str:
    direction = get_dir(lang)
    lines = [
        f'=== {t("app_title", lang)} [dir="{direction}"] ===',
        t("disclaimer", lang),
        t("menu_overview", lang),
        t("menu_institutions", lang),
        t("menu_protected", lang),
        t("menu_resources", lang),
        t("menu_laws", lang),
        t("menu_monitoring", lang),
        t("menu_restoration", lang),
        t("menu_green", lang),
        t("menu_jobs", lang),
        t("menu_tick", lang),
        t("menu_lang", lang),
        t("menu_exit", lang),
    ]
    return "\n".join(lines)


def handle_choice(
    state: EcologyProtectionPolicyState, choice: str, lang: str
) -> tuple[str, str, bool]:
    """Process one menu key and return (output_text, new_lang, should_exit)."""
    c = choice.strip().lower()
    if c == "0":
        return wrap_accessible_line(t("goodbye", lang), lang, "info"), lang, True
    if c == "l":
        new_lang = "fa" if lang == "en" else "en"
        msg = t("app_title", new_lang)
        return wrap_accessible_line(msg, new_lang, "info"), new_lang, False
    if c == "t":
        res = state.tick()
        msg = t("tick_advanced", lang, tick=res["tick"])
        sev = "spike" if res["pollution_spikes"] else "info"
        return wrap_accessible_line(msg, lang, sev), lang, False
    if c == "1":
        lines = [
            f"Tick: {state.tick_count} | Schema: v{state.schema_version}",
            f"Total Budget: {state.institutions.total_budget()} | Remaining: {state.institutions.total_remaining()}",
            f"Fines Collected: {state.laws.total_fines_collected}",
            f"Protected Areas: {len(state.protected_areas.areas)} | Resources: {len(state.resources.reserves)}",
            f"Restoration Projects: {len(state.restoration.projects)} | Job Roles: {len(state.jobs.roles)}",
        ]
        return wrap_accessible_line(" | ".join(lines), lang, "info"), lang, False
    if c == "2":
        items = [
            f"{i.name_fa if lang == 'fa' else i.name_en}: {i.remaining_budget()}/{i.conservation_budget}"
            for i in state.institutions.institutions.values()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "3":
        items = [
            f"{a.name_fa if lang == 'fa' else a.name_en} ({a.area_type.value}): health={a.habitat_health_index}"
            for a in state.protected_areas.areas.values()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "4":
        items = [
            f"{r.name_fa if lang == 'fa' else r.name_en}: {r.stock}/{r.max_stock} (quota={r.remaining_quota()})"
            for r in state.resources.reserves.values()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "5":
        items = [
            f"{law.title_fa if lang == 'fa' else law.title_en} (v{law.version}, limit={law.numeric_limit})"
            for law in state.laws.laws.values()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "6":
        items = [
            f"{z['zone_id']}: A={z['air']} W={z['water']} S={z['soil']} N={z['noise']}"
            for z in state.monitoring.compare_regions()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "7":
        items = [
            f"{p.name_fa if lang == 'fa' else p.name_en}: {p.progress_pct}% (budget={p.budget})"
            for p in state.restoration.projects.values()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "8":
        board = state.green_policies.leaderboard()
        items = [
            f"#{b['rank']} {b['name_fa'] if lang == 'fa' else b['name_en']} ({b['green_index']})"
            for b in board
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    if c == "9":
        items = [
            f"{r.title_fa if lang == 'fa' else r.title_en} ({r.monthly_salary})"
            for r in state.jobs.list_roles()
        ]
        return wrap_accessible_line("; ".join(items), lang, "info"), lang, False
    return wrap_accessible_line(t("invalid_choice", lang), lang, "warning"), lang, False


def main(
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    state: Optional[EcologyProtectionPolicyState] = None,
) -> int:
    sim = state if state is not None else EcologyProtectionPolicyState()
    current_lang = lang if lang in ("en", "fa") else "en"
    while True:
        output_fn(render_menu(current_lang))
        choice = input_fn(t("menu_prompt", current_lang))
        out, current_lang, done = handle_choice(sim, choice, current_lang)
        output_fn(out)
        if done:
            return 0


if __name__ == "__main__":
    initial_lang = "fa" if "--fa" in sys.argv else "en"
    raise SystemExit(main(lang=initial_lang))
