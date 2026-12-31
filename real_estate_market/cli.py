"""Section J: Keyboard-first, text-first bilingual CLI (en/fa) compatible with NVDA / system screen readers."""

from __future__ import annotations

from pathlib import Path

from .demo import build_sample_market
from .i18n import announce, translate
from .state import RealEstateMarketState


def run_cli(state: RealEstateMarketState | None = None, lang: str = "en") -> None:
    """Interactive keyboard-first CLI loop without forcing any custom TTS engine."""
    market = state or build_sample_market()
    current_lang = "fa" if lang == "fa" else "en"
    save_file = Path("real_estate_market_save.json")

    print(announce(translate("app_title", current_lang), current_lang, "polite").format_cli())

    while True:
        print("\n" + translate("menu_search", current_lang))
        print(translate("menu_inspect", current_lang))
        print(translate("menu_offer", current_lang))
        print(translate("menu_rentals", current_lang))
        print(translate("menu_portfolio", current_lang))
        print(translate("menu_brokerages", current_lang))
        print(translate("menu_npc_tick", current_lang))
        print(translate("menu_save_load", current_lang))
        print(translate("menu_lang", current_lang))

        try:
            choice = input(translate("menu_prompt", current_lang)).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print(announce(translate("bye", current_lang), current_lang, "polite").format_cli())
            break

        if choice in ("q", "quit", "exit"):
            print(announce(translate("bye", current_lang), current_lang, "polite").format_cli())
            break
        if choice == "1":
            props = market.registry.list_all()
            if not props:
                print(announce(translate("no_results", current_lang), current_lang, "polite").format_cli())
            else:
                for p in props:
                    line = (
                        f"{p.property_id} | {p.title} | {p.district} | "
                        f"sale={p.sale_price} | rent={p.monthly_rent} | owner={p.owner_id}"
                    )
                    print(announce(line, current_lang, "polite").format_cli())
        elif choice == "2":
            pid = input("Property ID: ").strip()
            prop = market.registry.get(pid)
            if prop is None:
                print(announce(translate("property_not_found", current_lang), current_lang, "assertive").format_cli())
            else:
                info = market.sales.inspect_property(pid)
                label = info["type_label_fa"] if current_lang == "fa" else info["type_label_en"]
                print(
                    announce(
                        f"{prop.property_id}: {prop.title} ({label}), area={prop.effective_area_sqm} sqm, value={prop.appraised_value}",
                        current_lang,
                        "polite",
                    ).format_cli()
                )
        elif choice == "3":
            pid = input("Property ID: ").strip()
            prop = market.registry.get(pid)
            if prop is None:
                print(announce(translate("property_not_found", current_lang), current_lang, "assertive").format_cli())
                continue
            price = input(f"Offer price (asking {prop.sale_price}): ").strip()
            try:
                offer = market.sales.submit_offer(pid, "player_1", price)
                market.sales.accept_offer(offer.offer_id, prop.owner_id)
                contract = market.sales.sign_and_settle(offer.offer_id, allow_buyer_overdraft=True)
                print(announce(f"Purchased {pid} under contract {contract.contract_id}.", current_lang, "assertive").format_cli())
            except Exception as exc:  # noqa: BLE001
                print(announce(str(exc), current_lang, "assertive").format_cli())
        elif choice == "4":
            for lid, lease in market.rentals.leases.items():
                print(announce(f"{lid}: {lease.property_id} rent={lease.monthly_rent} status={lease.status}", current_lang, "polite").format_cli())
            if not market.rentals.leases:
                print(announce("No active leases.", current_lang, "polite").format_cli())
        elif choice == "5":
            summary = market.investments.get_portfolio_summary("player_1")
            debt = market.financing.get_total_debt("player_1")
            print(announce(f"Portfolio: {summary} | Total debt: {debt}", current_lang, "polite").format_cli())
        elif choice == "6":
            for oid, office in market.brokerages.offices.items():
                print(announce(f"{oid}: {office.name} | branches={len(office.branches)} | earned={office.total_commission_earned}", current_lang, "polite").format_cli())
        elif choice == "7":
            trades = market.npcs.run_autonomous_tick(max_trades=2)
            print(
                announce(
                    f"{translate('npc_tick_done', current_lang)} Trades={len(trades)}, index={market.pricing.market_index}",
                    current_lang,
                    "polite",
                ).format_cli()
            )
        elif choice == "8":
            market.save_json(save_file)
            reloaded = RealEstateMarketState.load_json(save_file)
            ok = reloaded.to_dict() == market.to_dict()
            print(
                announce(
                    f"{translate('save_ok', current_lang)} exact_match={ok}",
                    current_lang,
                    "polite" if ok else "assertive",
                ).format_cli()
            )
        elif choice == "9":
            current_lang = "fa" if current_lang == "en" else "en"
            print(announce(translate("app_title", current_lang), current_lang, "polite").format_cli())
        else:
            print(announce(translate("invalid_choice", current_lang), current_lang, "assertive").format_cli())


if __name__ == "__main__":
    run_cli()
