"""End-to-end runnable demo showcasing all 5 sections of `finance_monetary_central_bank`."""

from __future__ import annotations

from decimal import Decimal

from .adapters import MonetarySystem
from .cli import render_monetary_report
from .inflation import InflationDrivers
from .stability import CrisisType


def run_demo() -> str:
    sys_obj = MonetarySystem()
    par_cb = sys_obj.central_banks["PAR"]

    # 1. Seed FX clearing reserves & mint initial Paradise treasury liquidity
    sys_obj.seed_fx_clearing_reserves({"PRD": "500000.00", "SLR": "500000.00", "VRD": "500000.00", "KRL": "500000.00"})
    par_cb.mint_and_issue(sys_obj.ledger, tick=0, amount="1000000.00", destination=par_cb.treasury_account_id, rationale="Initial treasury issuance")
    par_cb.mint_and_issue(sys_obj.ledger, tick=0, amount="500000.00", destination=par_cb.reserves_account_id, rationale="Initial CB reserve pool")

    # 2. Schedule a policy rate shift and run tick 1 with deterministic inflation drivers
    par_cb.schedule_rate_change(effective_tick=1, new_rate_pct="4.75", rationale="Pre-emptive stability tightening")
    sys_obj.advance_tick({
        "PAR": InflationDrivers(
            supply_demand_gap_pct="1.20",
            production_cost_growth_pct="0.80",
            wage_growth_pct="0.60",
            policy_interest_rate_pct=par_cb.policy_interest_rate_pct,
            money_supply_growth_pct="0.50",
        )
    })

    # 3. Household wage & business purchase + international trade FX settlement
    sys_obj.households.pay_wage(
        tick=1,
        employer_account=par_cb.treasury_account_id,
        household_account="HH::OMID",
        currency_code="PRD",
        base_amount="4000.00",
        inflation_adjustment_pct=sys_obj.inflation_engines["PAR"].latest_inflation_pct,
    )
    sys_obj.households.pay_goods_or_service(
        tick=1,
        buyer_account="HH::OMID",
        seller_account="BIZ::PARADISE_MARKET",
        currency_code="PRD",
        amount="350.00",
    )
    sys_obj.trade_fx.settle_trade(
        tick=1,
        importer_account="BIZ::PARADISE_MARKET",
        exporter_account="BIZ::SOLARIA_EXPORT",
        from_currency="PRD",
        to_currency="SLR",
        amount="200.00",
        spread_recipient="CB::CB-PAR::RESERVES",
        trade_ref="PO-1001",
    )

    # 4. Trigger & resolve a crisis with counter-policy
    sc = sys_obj.stability.trigger_crisis(
        tick=1,
        country_code="PAR",
        crisis_type=CrisisType.LIQUIDITY_CRUNCH,
        severity="0.50",
        summary_en="Temporary interbank liquidity squeeze.",
        summary_fa="فشار موقت نقدینگی بین‌بانکی.",
    )
    sys_obj.stability.apply_counter_policy(
        scenario_id=sc.scenario_id,
        tick=2,
        central_bank=par_cb,
        ledger=sys_obj.ledger,
        counterparty_account="BIZ::PARADISE_MARKET",
        injection_amount="10000.00",
    )
    sys_obj.ledger.validate_conservation()

    en_report = render_monetary_report(sys_obj, country_code="PAR", lang="en")
    fa_report = render_monetary_report(sys_obj, country_code="PAR", lang="fa")
    return f"{en_report}\n\n{fa_report}"


if __name__ == "__main__":
    print(run_demo())
