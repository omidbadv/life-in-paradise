"""Keyboard-first, text-first bilingual (fa/en) CLI compatible with NVDA/screen readers."""

from __future__ import annotations

import sys
from decimal import Decimal
from typing import Callable, Optional

from .i18n import announce, get_direction, t
from .simulation import GlobalTradeEngine


def render_menu(lang: str) -> str:
    lines = [
        f"=== {t('app_title', lang)} [lang={lang} dir=\"{get_direction(lang)}\"] ===",
        t("menu_1", lang),
        t("menu_2", lang),
        t("menu_3", lang),
        t("menu_4", lang),
        t("menu_5", lang),
        t("menu_6", lang),
        t("menu_7", lang),
        t("menu_0", lang),
    ]
    return "\n".join(lines)


def run_cli(
    engine: Optional[GlobalTradeEngine] = None,
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    sim = engine or GlobalTradeEngine()
    if not sim.goods_market.list_goods():
        sim.seed_world()
    current_lang = "fa" if lang.lower().startswith("fa") else "en"

    while True:
        output_fn(render_menu(current_lang))
        try:
            choice = input_fn(t("menu_prompt", current_lang)).strip().lower()
        except EOFError:
            break

        if choice in ("0", "q", "quit", "exit"):
            output_fn(announce(t("exiting", current_lang), current_lang, "polite").format_cli())
            break
        elif choice == "1":
            for cid in sim.world.list_countries():
                st = sim.structure.ensure_country_stats(cid)
                msg = t(
                    "trade_balance",
                    current_lang,
                    country=cid,
                    exports=st.exports_total,
                    imports=st.imports_total,
                    net=st.trade_balance,
                )
                output_fn(announce(msg, current_lang, "polite").format_cli())
        elif choice == "2":
            for g in sim.goods_market.list_goods():
                label = g.name_fa if current_lang == "fa" else g.name_en
                output_fn(f"- {g.good_id} [{g.category}] {label}: {g.market_price} {g.currency} (vol={g.production_volume})")
        elif choice == "3":
            res = sim.run_three_country_cycle()
            msg = t("cycle_complete", current_lang, landed=res["landed_cost"], currency=res["currency"])
            output_fn(announce(msg, current_lang, "assertive").format_cli())
        elif choice == "4":
            for cid, cp in sorted(sim.customs.checkpoints.items()):
                msg = t(
                    "customs_status",
                    current_lang,
                    cid=cid,
                    kind=cp.kind,
                    processed=cp.processed_today,
                    capacity=cp.daily_capacity,
                    wait=cp.current_wait_hours,
                    bonded=len(cp.bonded_warehouse),
                )
                output_fn(announce(msg, current_lang, "polite").format_cli())
        elif choice == "5":
            safe, factor = sim.fx.check_cycle_arbitrage(["ARD", "VLR", "SLD", "ARD"], Decimal("1000.00"))
            key = "arbitrage_ok" if safe else "arbitrage_blocked"
            prio = "polite" if safe else "assertive"
            msg = t(key, current_lang, factor=factor, detail=f"factor={factor}")
            output_fn(announce(msg, current_lang, prio).format_cli())
        elif choice == "6":
            tick = sim.advance_day()
            msg = t("npc_trades_done", current_lang, count=tick["npc_trades_count"])
            output_fn(announce(msg, current_lang, "polite").format_cli())
        elif choice == "7":
            current_lang = "fa" if current_lang == "en" else "en"
            output_fn(announce(t("language_switched", current_lang), current_lang, "assertive").format_cli())
        else:
            output_fn(announce(t("invalid_choice", current_lang), current_lang, "assertive").format_cli())


def main() -> None:
    lang = "fa" if "--fa" in sys.argv else "en"
    run_cli(lang=lang)


if __name__ == "__main__":
    main()
