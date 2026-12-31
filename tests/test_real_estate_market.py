"""Comprehensive unittest suite for Urban Development Package 03: real_estate_market."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from real_estate_market import (
    LoanType,
    MarketNPC,
    MarketPricingFactors,
    NPCRole,
    PropertyRecord,
    PropertyType,
    RealEstateMarketState,
    SCHEMA_VERSION,
    ZoningParcelRef,
    announce,
    apply_delta,
    compute_delta,
    get_direction,
    list_all_property_types,
    translate,
)
from real_estate_market.demo import build_sample_market, run_demo


class TestRealEstateMarket(unittest.TestCase):
    def test_all_17_property_types_present(self) -> None:
        specs = list_all_property_types()
        self.assertEqual(len(specs), 17)
        expected = {
            "raw_land",
            "detached_villa",
            "apartment",
            "residential_tower",
            "residential_complex",
            "commercial_unit",
            "shop_retail",
            "office_unit",
            "corporate_building",
            "factory",
            "warehouse",
            "hotel",
            "agricultural_land",
            "tourism_property",
            "mixed_use_building",
            "public_government",
            "investment_property",
        }
        self.assertEqual({s.property_type.value for s in specs}, expected)
        for spec in specs:
            self.assertIsInstance(spec.base_price_per_sqm, Decimal)
            self.assertTrue(spec.label_en)
            self.assertTrue(spec.label_fa)

    def test_search_and_filter_accuracy(self) -> None:
        state = build_sample_market()
        res_city = state.sales.search_properties(city="Paradise City")
        self.assertEqual(len(res_city), 3)

        res_district = state.sales.search_properties(district="Downtown Core")
        self.assertEqual([p.property_id for p in res_district], ["PROP-003"])

        res_zoning = state.sales.search_properties(zoning="R1")
        self.assertEqual([p.property_id for p in res_zoning], ["PROP-002"])

        res_price = state.sales.search_properties(min_price="300000.00", max_price="330000.00")
        self.assertEqual([p.property_id for p in res_price], ["PROP-002"])

        res_area = state.sales.search_properties(min_area="100.00", max_area="150.00")
        self.assertEqual([p.property_id for p in res_area], ["PROP-001"])

    def test_negotiation_buy_sell_tax_deed_and_resale(self) -> None:
        state = build_sample_market()
        state.ledger.set_balance("player_1", Decimal("500000.00"))
        prop = state.registry.require("PROP-001")

        # Initial negotiation & buy
        offer = state.sales.submit_offer(prop.property_id, "player_1", Decimal("240000.00"))
        state.sales.counter_offer(offer.offer_id, "npc_seller_1", Decimal("250000.00"))
        state.sales.accept_offer(offer.offer_id, "player_1")
        contract = state.sales.sign_and_settle(offer.offer_id)

        self.assertEqual(prop.owner_id, "player_1")
        self.assertEqual(contract.transfer_tax, Decimal("5000.00"))  # 2% apartment
        self.assertEqual(contract.closing_fee, Decimal("1250.00"))  # 0.5%
        self.assertEqual(state.construction.get_deed_for_property("PROP-001").owner_id, "player_1")
        self.assertEqual(len(prop.ownership_history), 2)

        # Resale back to npc_seller_2
        state.ledger.set_balance("npc_seller_2", Decimal("400000.00"))
        state.sales.list_for_sale("PROP-001", "player_1", Decimal("270000.00"))
        resale_offer = state.sales.submit_offer("PROP-001", "npc_seller_2", Decimal("270000.00"))
        state.sales.accept_offer(resale_offer.offer_id, "player_1")
        resale_contract = state.sales.sign_and_settle(resale_offer.offer_id, reason="resale")

        self.assertEqual(prop.owner_id, "npc_seller_2")
        self.assertEqual(resale_contract.sale_price, Decimal("270000.00"))
        self.assertEqual(len(prop.ownership_history), 3)
        self.assertEqual(len(prop.transaction_history), 2)

    def test_full_rental_lifecycle(self) -> None:
        state = build_sample_market()
        state.rentals.list_for_rent("PROP-001", "npc_seller_1", Decimal("1500.00"))
        lease = state.rentals.sign_lease("PROP-001", "npc_tenant_1", term_months=12, security_deposit_months=2)
        self.assertEqual(lease.security_deposit, Decimal("3000.00"))
        self.assertEqual(lease.deposit_held, Decimal("3000.00"))

        # Late rent payment adds 5% late fee
        receipt = state.rentals.pay_rent(lease.lease_id, is_late=True)
        self.assertEqual(receipt["late_fee"], Decimal("75.00"))
        self.assertEqual(receipt["total_paid"], Decimal("1575.00"))
        self.assertEqual(lease.late_payments_count, 1)

        # Maintenance request & resolution
        mnt = state.rentals.file_maintenance_request(lease.lease_id, "Leaking faucet", Decimal("200.00"))
        state.rentals.resolve_maintenance_request(mnt.request_id, paid_by_landlord=True)
        self.assertEqual(mnt.status, "resolved")

        # Dispute & resolution
        disp = state.rentals.open_dispute(lease.lease_id, "npc_seller_1", "Wall scratch", Decimal("400.00"))
        state.rentals.resolve_dispute(disp.dispute_id, "Partial deduction approved", deposit_deduction=Decimal("300.00"))
        self.assertEqual(disp.status, "resolved")

        # Renewal
        state.rentals.renew_lease(lease.lease_id, additional_months=6, new_monthly_rent=Decimal("1600.00"))
        self.assertEqual(lease.term_months, 18)
        self.assertEqual(lease.status, "renewed")

        # Termination & end-of-lease deposit settlement
        settlement = state.rentals.terminate_and_settle_deposit(lease.lease_id, deduction_amount=Decimal("100.00"))
        self.assertEqual(settlement["deducted"], Decimal("400.00"))  # 300 dispute + 100 direct
        self.assertEqual(settlement["refunded"], Decimal("2600.00"))
        self.assertEqual(lease.status, "terminated")
        self.assertTrue(lease.tenant_moved_out)

    def test_brokerage_commission_and_player_founded_agency(self) -> None:
        state = build_sample_market()
        office = state.brokerages.found_player_brokerage("player_1", "Badvi Realty Group", "Paradise City", Decimal("15000.00"))
        self.assertTrue(office.is_player_founded)
        state.brokerages.add_branch(office.office_id, "Harbor View Branch")
        self.assertEqual(len(office.branches), 2)

        agent = state.brokerages.hire_agent(office.office_id, "Ali Parsa", commission_split_rate="0.6000")
        self.assertFalse(agent.is_blind)

        agr = state.brokerages.sign_agreement(
            office.office_id,
            agent.agent_id,
            "PROP-002",
            "npc_seller_2",
            agreement_type="sale",
            commission_rate="0.0300",
        )
        payout = state.brokerages.settle_commission(agr.agreement_id, Decimal("300000.00"), "npc_seller_2")
        self.assertEqual(payout["total_commission"], Decimal("9000.00"))
        self.assertEqual(payout["agent_share"], Decimal("5400.00"))
        self.assertEqual(payout["office_share"], Decimal("3600.00"))
        self.assertEqual(office.total_commission_earned, Decimal("9000.00"))
        self.assertEqual(agent.deals_closed, 1)

    def test_dynamic_pricing_factors_history_and_anti_bubble_clamp(self) -> None:
        state = build_sample_market()
        prop = state.registry.require("PROP-001")
        original = prop.appraised_value

        extreme_boom = MarketPricingFactors(
            location=Decimal("2.0000"),
            transit_access=Decimal("1.5000"),
            neighborhood_amenities=Decimal("1.4000"),
            building_quality=Decimal("1.5000"),
            building_age_years=0,
            population_density=Decimal("1.3000"),
            housing_demand=Decimal("2.0000"),
            property_supply=Decimal("0.6000"),
            rent_yield=Decimal("0.0100"),
            nearby_construction=Decimal("1.2000"),
            economic_boom=Decimal("1.3000"),
            recession=Decimal("1.0000"),
        )
        point_up = state.pricing.revalue_property(prop, extreme_boom)
        self.assertTrue(point_up.was_clamped)
        self.assertEqual(point_up.appraised_value, (original * Decimal("1.1200")).quantize(Decimal("0.01")))

        extreme_crash = MarketPricingFactors(
            location=Decimal("0.5000"),
            housing_demand=Decimal("0.5000"),
            property_supply=Decimal("2.5000"),
            economic_boom=Decimal("1.0000"),
            recession=Decimal("0.7000"),
        )
        after_up = prop.appraised_value
        point_down = state.pricing.revalue_property(prop, extreme_crash)
        self.assertTrue(point_down.was_clamped)
        self.assertEqual(point_down.appraised_value, (after_up * Decimal("0.9000")).quantize(Decimal("0.01")))
        self.assertEqual(len(state.pricing.price_history["PROP-001"]), 2)

    def test_investment_portfolio_roi_and_vacancy_risk(self) -> None:
        state = build_sample_market()
        state.ledger.set_balance("npc_seller_1", Decimal("200000.00"))
        pos = state.investments.register_position("PROP-001", "npc_seller_1", Decimal("200000.00"), partners={"player_1": "0.2500"})
        state.investments.record_rental_income("PROP-001", Decimal("18000.00"))
        state.investments.record_vacancy_month("PROP-001")
        self.assertEqual(pos.vacancy_rate, Decimal("0.5000"))

        lift = state.investments.renovate_property("PROP-001", Decimal("20000.00"), value_lift_multiplier="1.5000")
        self.assertEqual(lift["value_lift"], Decimal("30000.00"))
        mnt_cost = state.investments.pay_recurring_maintenance("PROP-001", months=2)
        self.assertGreater(mnt_cost, Decimal("0.00"))

        summary = state.investments.get_portfolio_summary("npc_seller_1")
        self.assertEqual(summary["property_count"], 1)
        self.assertIsInstance(Decimal(summary["roi_pct"]), Decimal)

        comp = state.investments.create_investment_company("Paradise REIT", "npc_seller_1", Decimal("50000.00"), {"player_1": "0.3000"})
        self.assertEqual(comp.shareholders["npc_seller_1"], Decimal("0.7000"))

    def test_mortgage_amortization_and_late_penalty(self) -> None:
        state = build_sample_market()
        loan = state.financing.originate_loan(
            borrower_id="player_1",
            property_id="PROP-001",
            loan_type=LoanType.HOME_MORTGAGE,
            property_price=Decimal("250000.00"),
            down_payment=Decimal("50000.00"),
            annual_interest_rate="0.0600",
            term_months=12,
            monthly_income=Decimal("50000.00"),
        )
        self.assertEqual(loan.principal, Decimal("200000.00"))
        self.assertEqual(len(loan.schedule), 12)
        self.assertEqual(loan.schedule[-1].remaining_balance, Decimal("0.00"))

        # Sum of principal installments must equal exact loan principal
        total_principal = sum((i.principal for i in loan.schedule), Decimal("0.00"))
        self.assertEqual(total_principal, Decimal("200000.00"))

        late_pmt = state.financing.pay_installment(loan.loan_id, is_late=True)
        self.assertGreater(late_pmt["late_penalty"], Decimal("0.00"))
        self.assertEqual(loan.total_penalties, late_pmt["late_penalty"])

    def test_autonomous_npc_transactions_and_index_update(self) -> None:
        state = build_sample_market()
        initial_index = state.pricing.market_index
        trades = state.npcs.run_autonomous_tick(max_trades=2)
        self.assertGreaterEqual(len(trades), 1)
        self.assertNotEqual(state.pricing.market_index, initial_index)
        for npc in state.npcs.npcs.values():
            self.assertFalse(npc.is_blind)

    def test_delta_json_save_reload_round_trip(self) -> None:
        state = build_sample_market()
        baseline = state.to_dict()
        state.npcs.run_autonomous_tick(max_trades=1)
        state.investments.register_position("PROP-003", "npc_seller_1", Decimal("300000.00"))

        delta = compute_delta(baseline, state.to_dict())
        self.assertTrue(len(delta) > 0)
        rebuilt = RealEstateMarketState.from_dict(apply_delta(baseline, delta))

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "state.json"
            state.save_json(path)
            reloaded = RealEstateMarketState.load_json(path)

        self.assertEqual(reloaded.schema_version, SCHEMA_VERSION)
        self.assertEqual(reloaded.to_dict(), state.to_dict())
        self.assertEqual(rebuilt.to_dict(), state.to_dict())

    def test_bilingual_accessibility_and_sighted_default(self) -> None:
        self.assertEqual(get_direction("fa"), "rtl")
        self.assertEqual(get_direction("en"), "ltr")
        msg_fa = announce(translate("app_title", "fa"), "fa", "assertive")
        msg_en = announce(translate("app_title", "en"), "en", "polite")
        self.assertIn('dir="rtl"', msg_fa.format_cli())
        self.assertIn('aria-live="assertive"', msg_fa.format_cli())
        self.assertIn('dir="ltr"', msg_en.format_cli())
        self.assertIn('aria-live="polite"', msg_en.format_cli())

        npc = MarketNPC("npc_x", "Test NPC", NPCRole.BUYER, Decimal("100000.00"), "Downtown")
        self.assertFalse(npc.is_blind)

    def test_zoning_adapter_and_demo_run(self) -> None:
        state = build_sample_market()
        self.assertTrue(state.zoning.validate_zoning_compatibility("PAR-101", "residential"))
        self.assertFalse(state.zoning.validate_zoning_compatibility("PAR-101", "industrial"))

        summary = run_demo()
        self.assertTrue(summary["delta_verified"])
        self.assertGreaterEqual(len(summary["npc_trades"]), 1)
        self.assertEqual(summary["purchased_property"], "PROP-001")


if __name__ == "__main__":
    unittest.main()
