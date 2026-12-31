"""Mandatory test suite for Mission 10 — Package 01: finance_monetary_central_bank.

Covers:
1. Money issuance, circulation, and strict conservation-of-money.
2. Multi-currency FX conversion and exact Decimal precision (zero float drift & zero leak).
3. Deterministic CPI basket and dynamic inflation driven by supply/demand, costs, wages + damping guard.
4. Full schema_version = 1 delta JSON persistence & reload recovery.
5. Crisis scenario, central bank counter-policy, monetary reform, and rollback from invalid state.
6. Economy integration hooks, verified news emitter, bilingual fa/en dir/aria-live CLI, is_blind=False.
"""

from __future__ import annotations

import json
import unittest
from decimal import Decimal

from finance_monetary_central_bank import (
    CharacterProfile,
    ConservationViolationError,
    CrisisType,
    FXEngine,
    ISSUANCE_VOID,
    InflationDrivers,
    InflationEngine,
    MonetarySystem,
    Money,
    RETIREMENT_VOID,
    SCHEMA_VERSION,
    StrictDecimalError,
    allocate_exact,
    build_default_cpi_basket,
    build_default_currencies,
    to_decimal,
)
from finance_monetary_central_bank.cli import render_monetary_report


class TestFinanceMonetaryCentralBank(unittest.TestCase):
    # ------------------------------------------------------------------
    # 1. Money issuance, circulation, and strict conservation-of-money
    # ------------------------------------------------------------------
    def test_01_issuance_circulation_and_strict_conservation(self) -> None:
        sys_obj = MonetarySystem()
        cb = sys_obj.central_banks["PAR"]

        mint_entry, mint_dec = cb.mint_and_issue(
            sys_obj.ledger,
            tick=0,
            amount="10000.00",
            destination=cb.treasury_account_id,
            rationale="Initial mint",
        )
        self.assertEqual(mint_entry.origin, ISSUANCE_VOID)
        self.assertEqual(mint_entry.destination, cb.treasury_account_id)
        self.assertEqual(mint_dec.action, "MINT_ISSUANCE")

        # Circulation: Treasury -> Household -> Business -> Treasury (tax)
        sys_obj.households.pay_wage(
            tick=1,
            employer_account=cb.treasury_account_id,
            household_account="HH::ALICE",
            currency_code="PRD",
            base_amount="2500.00",
        )
        sys_obj.households.pay_goods_or_service(
            tick=1,
            buyer_account="HH::ALICE",
            seller_account="BIZ::BAKERY",
            currency_code="PRD",
            amount="400.00",
        )
        sys_obj.tax_markets.collect_tax(
            tick=1,
            taxpayer_account="BIZ::BAKERY",
            treasury_account=cb.treasury_account_id,
            currency_code="PRD",
            taxable_amount="400.00",
            tax_rate_pct="10.00",
        )
        # Retire part of supply
        burn_entry, _ = cb.retire_currency(
            sys_obj.ledger,
            tick=2,
            amount="500.00",
            origin=cb.treasury_account_id,
            rationale="Planned retirement",
        )
        self.assertEqual(burn_entry.destination, RETIREMENT_VOID)
        self.assertEqual(sys_obj.ledger.total_circulating_supply("PRD"), Decimal("9500.00"))
        self.assertTrue(sys_obj.ledger.validate_conservation("PRD"))

        # Check M0/M1/M2 consistency
        agg = cb.compute_money_supply(sys_obj.ledger, tick=2)
        self.assertEqual(agg.m0, Decimal("9500.00"))
        self.assertGreater(agg.m1, agg.m0)
        self.assertGreater(agg.m2, agg.m1)

        # Unrecorded creation / destruction MUST be caught and blocked
        sys_obj.ledger.inject_unrecorded_tamper_for_test("HH::ALICE", "PRD", "1.00")
        with self.assertRaises(ConservationViolationError):
            sys_obj.ledger.validate_conservation("PRD")

        # Direct mint into systemic void is rejected
        with self.assertRaises(ConservationViolationError):
            sys_obj.ledger.record_mint(
                tick=2,
                currency_code="PRD",
                amount="50.00",
                destination=RETIREMENT_VOID,
                reason="Invalid mint",
            )

        # Direct transfer referencing void is rejected
        with self.assertRaises(ConservationViolationError):
            sys_obj.ledger.record_transfer(
                tick=2,
                currency_code="PRD",
                amount="10.00",
                origin=ISSUANCE_VOID,
                destination="HH::ALICE",
                reason="Illegal bypass",
            )

    # ------------------------------------------------------------------
    # 2. Multi-currency FX conversion & exact Decimal precision
    # ------------------------------------------------------------------
    def test_02_multicurrency_fx_and_exact_decimal_precision(self) -> None:
        # Float inputs strictly rejected
        with self.assertRaises(StrictDecimalError):
            to_decimal(12.34)
        with self.assertRaises(StrictDecimalError):
            Money(10.5, "PRD")  # type: ignore[arg-type]

        reg = build_default_currencies()
        fx = FXEngine(
            reg,
            base_currency="PRD",
            rates_per_base={
                "PRD": "1.0000",
                "SLR": "1.2500",
                "VRD": "0.8000",
                "KRL": "2.0000",
            },
            default_spread_bps="0",
        )

        # Zero-spread round-trip PRD -> SLR -> PRD preserves exact value
        q1 = fx.quote("PRD", "SLR", "100.00", spread_bps="0")
        self.assertEqual(q1.output_amount, Decimal("125.00"))
        q2 = fx.quote("SLR", "PRD", q1.output_amount, spread_bps="0")
        self.assertEqual(q2.output_amount, Decimal("100.00"))

        # Exact denomination breakdown
        prd = reg.get("PRD")
        change = prd.make_change("187.41")
        rebuilt = sum((denom * count for denom, count in change.items()), Decimal("0.00"))
        self.assertEqual(rebuilt, Decimal("187.41"))

        # Zero-leak allocation across 3 equal parts of 100.00
        parts = allocate_exact("100.00", [1, 1, 1], precision=2)
        self.assertEqual(sum(parts, Decimal("0.00")), Decimal("100.00"))
        self.assertEqual(parts, [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")])

        # Ledger-backed FX conversion requires clearing reserves (blocks unbacked creation)
        sys_obj = MonetarySystem()
        sys_obj.central_banks["PAR"].mint_and_issue(
            sys_obj.ledger, tick=0, amount="500.00", destination="BIZ::IMP"
        )
        with self.assertRaises(ConservationViolationError):
            sys_obj.trade_fx.settle_trade(
                tick=1,
                importer_account="BIZ::IMP",
                exporter_account="BIZ::EXP",
                from_currency="PRD",
                to_currency="SLR",
                amount="100.00",
                trade_ref="UNFUNDED",
            )
        # No partial debit occurred on failed atomic FX conversion
        self.assertEqual(sys_obj.ledger.balance_of("BIZ::IMP", "PRD"), Decimal("500.00"))

        # Once clearing reserves are minted, conversion succeeds and stays conserved
        sys_obj.seed_fx_clearing_reserves({"PRD": "500.00", "SLR": "500.00"})
        quote = sys_obj.trade_fx.settle_trade(
            tick=1,
            importer_account="BIZ::IMP",
            exporter_account="BIZ::EXP",
            from_currency="PRD",
            to_currency="SLR",
            amount="100.00",
            spread_recipient="CB::CB-PAR::RESERVES",
            trade_ref="PO-01",
        )
        self.assertGreater(quote.output_amount, Decimal("0.00"))
        self.assertTrue(sys_obj.ledger.validate_conservation("PRD"))
        self.assertTrue(sys_obj.ledger.validate_conservation("SLR"))

    # ------------------------------------------------------------------
    # 3. Deterministic CPI basket, dynamic inflation & damping guard
    # ------------------------------------------------------------------
    def test_03_deterministic_cpi_inflation_and_damping(self) -> None:
        drivers = InflationDrivers(
            supply_demand_gap_pct="2.00",
            production_cost_growth_pct="1.50",
            wage_growth_pct="1.00",
            policy_interest_rate_pct="4.00",
            neutral_rate_pct="4.00",
            money_supply_growth_pct="0.80",
            regional_variance_pct="0.10",
        )
        e1 = InflationEngine(country_code="PAR", basket=build_default_cpi_basket())
        e2 = InflationEngine(country_code="PAR", basket=build_default_cpi_basket())
        s1 = e1.step(tick=1, drivers=drivers)
        s2 = e2.step(tick=1, drivers=drivers)

        # Strict determinism: identical inputs -> identical output
        self.assertEqual(s1.to_dict(), s2.to_dict())
        self.assertGreater(s1.cpi, Decimal("100.0000"))
        self.assertLess(s1.purchasing_power_index, Decimal("100.0000"))
        self.assertFalse(s1.damping_triggered)

        # Extreme shock engages anti-spike damping circuit breaker
        shock = InflationDrivers(
            supply_demand_gap_pct="30.00",
            production_cost_growth_pct="25.00",
            wage_growth_pct="15.00",
            policy_interest_rate_pct="1.00",
            neutral_rate_pct="4.00",
            money_supply_growth_pct="20.00",
        )
        s_shock = e1.step(tick=2, drivers=shock)
        self.assertTrue(s_shock.damping_triggered)
        self.assertLessEqual(s_shock.applied_inflation_pct - s1.applied_inflation_pct, e1.max_tick_step_pct)
        self.assertEqual(len(e1.history), 2)

        # Regional variance produces distinct inflation across fictional countries
        e_sol = InflationEngine(country_code="SOL", basket=build_default_cpi_basket(), regional_bias_pct="0.50")
        s_sol = e_sol.step(tick=1, drivers=drivers)
        self.assertGreater(s_sol.applied_inflation_pct, s1.applied_inflation_pct)

    # ------------------------------------------------------------------
    # 4. Full schema_version = 1 delta JSON persistence & reload
    # ------------------------------------------------------------------
    def test_04_schema_v1_delta_json_persistence(self) -> None:
        sys_obj = MonetarySystem()
        base_dict = sys_obj.to_dict()
        self.assertEqual(base_dict["schema_version"], SCHEMA_VERSION)

        # Mutate state across modules
        cb = sys_obj.central_banks["PAR"]
        cb.mint_and_issue(sys_obj.ledger, tick=0, amount="50000.00", destination=cb.treasury_account_id)
        cb.schedule_rate_change(effective_tick=1, new_rate_pct="5.00", rationale="Delta test hike")
        sys_obj.advance_tick({
            "PAR": InflationDrivers(supply_demand_gap_pct="1.00", policy_interest_rate_pct="4.25")
        })

        # Compute & JSON-round-trip the delta patch
        delta = sys_obj.diff_from(base_dict)
        delta_json = json.dumps(delta, ensure_ascii=False)
        parsed_delta = json.loads(delta_json)
        self.assertEqual(parsed_delta["schema_version"], 1)
        self.assertEqual(parsed_delta["patch_type"], "delta")

        # Reconstruct from baseline + delta patch
        reloaded = MonetarySystem.from_delta(base_dict, parsed_delta)
        self.assertEqual(reloaded.clock.current_tick, 1)
        self.assertEqual(reloaded.central_banks["PAR"].policy_interest_rate_pct, Decimal("5.0000"))
        self.assertEqual(reloaded.ledger.total_circulating_supply("PRD"), Decimal("50000.00"))
        self.assertEqual(
            reloaded.inflation_engines["PAR"].current_cpi,
            sys_obj.inflation_engines["PAR"].current_cpi,
        )
        self.assertTrue(reloaded.ledger.validate_conservation("PRD"))

        # Reject incompatible schema_version
        bad = dict(base_dict)
        bad["schema_version"] = 99
        with self.assertRaises(ValueError):
            MonetarySystem.from_dict(bad)

    # ------------------------------------------------------------------
    # 5. Crisis, counter-policy, redenomination reform & rollback
    # ------------------------------------------------------------------
    def test_05_crisis_counter_policy_reform_and_rollback(self) -> None:
        sys_obj = MonetarySystem()
        cb = sys_obj.central_banks["PAR"]
        cb.mint_and_issue(sys_obj.ledger, tick=0, amount="100000.00", destination=cb.reserves_account_id)
        cb.mint_and_issue(sys_obj.ledger, tick=0, amount="20000.00", destination="BIZ::BANK_A")

        # Trigger high-inflation crisis and apply counter-policy
        sc = sys_obj.stability.trigger_crisis(
            tick=1,
            country_code="PAR",
            crisis_type=CrisisType.HIGH_INFLATION,
            severity="0.80",
            summary_en="Demand-driven inflation surge.",
            summary_fa="جهش تورم ناشی از تقاضا.",
        )
        pre_report = sys_obj.stability.evaluate_health(
            tick=1, central_bank=cb, inflation_engine=sys_obj.inflation_engines["PAR"], ledger=sys_obj.ledger
        )
        self.assertEqual(pre_report.urgency, "assertive")
        self.assertIn(sc.scenario_id, pre_report.active_crises)

        old_rate = cb.policy_interest_rate_pct
        resolved = sys_obj.stability.apply_counter_policy(
            scenario_id=sc.scenario_id,
            tick=2,
            central_bank=cb,
            ledger=sys_obj.ledger,
            counterparty_account="BIZ::BANK_A",
            injection_amount="5000.00",
        )
        self.assertFalse(resolved.active)
        self.assertGreater(cb.policy_interest_rate_pct, old_rate)
        self.assertTrue(sys_obj.ledger.validate_conservation("PRD"))

        # Fictional 1:10 redenomination reform preserves exact ledger conservation
        res = sys_obj.stability.simulate_redenomination(
            tick=3,
            central_bank=cb,
            ledger=sys_obj.ledger,
            divisor="10",
            accounts=(cb.reserves_account_id, "BIZ::BANK_A"),
            rationale="Fictional 10:1 redenomination",
        )
        self.assertEqual(res.old_circulating_supply, Decimal("120000.00"))
        self.assertEqual(res.new_circulating_supply, Decimal("12000.00"))
        self.assertTrue(sys_obj.ledger.validate_conservation("PRD"))

        # Rollback from invalid state leaves ledger & bank completely untouched
        before_supply = sys_obj.ledger.total_circulating_supply("PRD")
        before_rate = cb.policy_interest_rate_pct
        with self.assertRaises(ConservationViolationError):
            def failing_op() -> None:
                cb.set_policy_interest_rate(tick=4, new_rate_pct="12.00", rationale="Should roll back")
                sys_obj.ledger.inject_unrecorded_tamper_for_test("BIZ::BANK_A", "PRD", "999.00")
            sys_obj.stability.run_with_rollback(sys_obj.ledger, cb, failing_op)

        self.assertEqual(sys_obj.ledger.total_circulating_supply("PRD"), before_supply)
        self.assertEqual(cb.policy_interest_rate_pct, before_rate)
        self.assertTrue(sys_obj.ledger.validate_conservation("PRD"))

    # ------------------------------------------------------------------
    # 6. Hooks, verified news emitter, bilingual fa/en dir/aria-live CLI & is_blind=False
    # ------------------------------------------------------------------
    def test_06_hooks_news_bilingual_cli_and_sighted_default(self) -> None:
        sys_obj = MonetarySystem()
        # Sighted by default contract
        self.assertFalse(sys_obj.default_profile.is_blind)
        self.assertFalse(CharacterProfile("C1", "Test").is_blind)

        cb = sys_obj.central_banks["PAR"]
        cb.mint_and_issue(sys_obj.ledger, tick=0, amount="10000.00", destination=cb.treasury_account_id)
        cb.schedule_rate_change(effective_tick=1, new_rate_pct="4.50", rationale="Hook test")
        sys_obj.advance_tick()

        # Verified news emitter requires a real source_event_id
        self.assertGreaterEqual(len(sys_obj.news_emitter.events), 1)
        self.assertTrue(all(ev.verified and ev.source_event_id for ev in sys_obj.news_emitter.events))
        with self.assertRaises(ValueError):
            sys_obj.news_emitter.emit(
                tick=1,
                source_event_id="",
                category="POLICY_RATE",
                urgency="polite",
                headline_en="Unverified",
                headline_fa="تأیید نشده",
            )

        # Market rate adapter hook responds to policy rate & inflation
        rates = sys_obj.tax_markets.reference_market_rates(cb, sys_obj.inflation_engines["PAR"])
        self.assertEqual(rates["policy_rate_pct"], Decimal("4.5000"))

        # Bilingual CLI output: EN=ltr, FA=rtl, aria-live present, is_blind=False
        en_json = json.loads(render_monetary_report(sys_obj, country_code="PAR", lang="en", as_json=True))
        fa_json = json.loads(render_monetary_report(sys_obj, country_code="PAR", lang="fa", as_json=True))
        self.assertEqual(en_json["dir"], "ltr")
        self.assertEqual(en_json["lang"], "en")
        self.assertIn(en_json["aria-live"], ("polite", "assertive"))
        self.assertFalse(en_json["is_blind"])

        self.assertEqual(fa_json["dir"], "rtl")
        self.assertEqual(fa_json["lang"], "fa")
        self.assertIn(fa_json["aria-live"], ("polite", "assertive"))
        self.assertFalse(fa_json["is_blind"])

        fa_text = render_monetary_report(sys_obj, country_code="PAR", lang="fa", as_json=False)
        self.assertIn('dir="rtl"', fa_text)
        self.assertIn("aria-live=", fa_text)


if __name__ == "__main__":
    unittest.main()
