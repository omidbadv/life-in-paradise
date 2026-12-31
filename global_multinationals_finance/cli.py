"""Keyboard-first, text-first bilingual CLI (fa/en) for NVDA / screen readers.

Emits structured dir="rtl"/"ltr" and aria-live ("polite"/"assertive") metadata
without forcing any custom TTS engine.
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .core import format_accessible_message, get_lang_dir, t
from .demo import build_demo_world
from .state import GlobalFinanceWorld


def render_menu(lang: str = "en") -> str:
    """Return a clean keyboard-first text menu suitable for screen readers."""
    direction = get_lang_dir(lang)
    lines = [
        f"[{lang.upper()} | dir={direction}] {t('app_title', lang)}",
        t("disclaimer", lang),
        "",
        t("menu_summary", lang),
        t("menu_fdi", lang),
        t("menu_hiring", lang),
        t("menu_fx", lang),
        t("menu_market", lang),
        t("menu_intercompany", lang),
        t("menu_competition", lang),
        t("menu_lang", lang),
        t("menu_exit", lang),
    ]
    return "\n".join(lines)


def handle_action(world: GlobalFinanceWorld, choice: str, lang: str = "en") -> tuple[str, str, str]:
    """Execute one CLI menu action and return (message_text, new_lang, politeness)."""
    c = choice.strip()
    if c == "1":
        corp = world.mnc_registry.get("mnc_paradise_tech")
        rep = corp.consolidated_financial_report()
        msg = (
            f"{rep['name']} ({rep['reporting_currency']}): "
            f"Branches={rep['active_branches']}, Employees={rep['employee_count']}, "
            f"Revenue={rep['total_revenue']}, Expenses={rep['total_expenses']}, "
            f"Net Income={rep['net_income']}"
        )
        return msg, lang, "polite"
    if c == "2":
        roi = world.fdi.projects["fdi_sg_hub"].roi_report()
        msg = (
            f"FDI {roi['project_id']} ({roi['target_country']}): "
            f"Status={roi['status']}, Committed={roi['committed_capital']}, "
            f"Net Profit={roi['net_profit']}, ROI={roi['roi_percent']}%"
        )
        return msg, lang, "polite"
    if c == "3":
        msg = (
            f"Contracts={len(world.hiring.contracts)}, "
            f"Transfers={len(world.hiring.transfer_history)}"
        )
        return msg, lang, "polite"
    if c == "4":
        rep = world.fx_market.foreign_asset_report("acct_hq")
        msg = (
            f"HQ FX Account: Total={rep['total_value_usd']} USD, "
            f"Basis={rep['total_basis_usd']} USD, "
            f"FX Gain/Loss={rep['total_fx_gain_loss_usd']} USD"
        )
        return msg, lang, "polite"
    if c == "5":
        pf = world.stock_exchange.portfolio_valuation("player_1")
        msg = (
            f"Portfolio (Fictional): Cash={pf['cash_usd']} USD, "
            f"Stocks={pf['stocks_value_usd']} USD, Funds={pf['funds_value_usd']} USD, "
            f"Bonds={pf['bonds_value_usd']} USD, Total={pf['total_portfolio_usd']} USD"
        )
        return msg, lang, "polite"
    if c == "6":
        ic = world.intercompany.profitability_report()
        msg = (
            f"Inter-Company Contracts={ic['contract_count']}, "
            f"Logistics={ic['total_logistics_cost_usd']} USD, "
            f"Regional Profit={ic['regional_profit_usd']}"
        )
        return msg, lang, "polite"
    if c == "7":
        shares = {k: str(v.market_share) for k, v in world.competition.competitors.items()}
        msg = f"Market Shares: {shares}"
        return msg, lang, "polite"
    if c == "8":
        new_lang = "fa" if lang == "en" else "en"
        return t("switched_lang", new_lang), new_lang, "assertive"
    return t("invalid_choice", lang), lang, "assertive"


def run_cli(
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    world: Optional[GlobalFinanceWorld] = None,
) -> None:
    """Interactive keyboard-first CLI loop."""
    active_world = world or build_demo_world()
    current_lang = "fa" if (lang or "en").lower().startswith("fa") else "en"
    while True:
        output_fn(render_menu(current_lang))
        choice = input_fn(t("menu_prompt", current_lang)).strip()
        if choice == "0":
            ann = format_accessible_message(t("goodbye", current_lang), lang=current_lang, politeness="polite")
            output_fn(ann["text"])
            break
        text, current_lang, politeness = handle_action(active_world, choice, current_lang)
        ann = format_accessible_message(text, lang=current_lang, politeness=politeness)
        output_fn(f"[aria-live={ann['aria_live']} dir={ann['dir']}] {ann['text']}")


if __name__ == "__main__":
    default_lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    run_cli(lang=default_lang)
