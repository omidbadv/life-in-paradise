"""Comprehensive unit and integration tests for Package 03: global_trade_customs."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal

from global_trade_customs import (
    ArbitrageBlockedError,
    CATEGORY_KEYS,
    CharacterProfile,
    CustomsAuthority,
    CustomsCheckpoint,
    DiplomacyAdapter,
    FXMarket,
    GlobalTradeEngine,
    ROUTE_TYPES,
    SCHEMA_VERSION,
    SupplyChainManager,
    announce,
    calculate_landed_cost,
    get_direction,
    t,
)
from global_trade_customs.cli import run_cli
from global_trade_customs.demo import run_demo


class TestGlobalTradeCustoms(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = GlobalTradeEngine()
        self.engine.seed_world()

    def test_all_18_good_categories_present(self) -> None:
        expected = {
            "agricultural_products",
            "food_products",
            "industrial_raw_materials",
            "metals",
            "electronics",
            "machinery",
            "vehicles_auto_parts",
            "home_appliances",
            "textiles_apparel",
            "fictional_pharmaceuticals",
            "medical_equipment",
            "tech_products",
            "software",
            "transport_equipment",
            "building_materials",
            "cultural_goods",
            "sports_equipment",
            "consumer_goods",
        }
        self.assertEqual(len(CATEGORY_KEYS), 18)
        self.assertEqual(set(CATEGORY_KEYS), expected)
        self.assertEqual(set(self.engine.goods_market.covered_categories()), expected)
        for g in self.engine.goods_market.list_goods():
            self.assertIsInstance(g.base_price, Decimal)
            self.assertIsInstance(g.production_volume, Decimal)
            self.assertIsInstance(g.quality, Decimal)
            self.assertIsInstance(g.demand, Decimal)
            self.assertIsInstance(g.supply_capacity, Decimal)

    def test_import_export_landed_cost_decimal(self) -> None:
        landed = calculate_landed_cost(
            base_value=Decimal("1000.00"),
            freight_cost=Decimal("150.25"),
            insurance_cost=Decimal("24.75"),
            tariff_amount=Decimal("58.75"),
            customs_fee=Decimal("40.00"),
        )
        self.assertEqual(landed, Decimal("1273.75"))
        self.assertIsInstance(landed, Decimal)

        reg = self.engine.structure.register_order("ARI", "VEL", "ARI", "G-ELC-01", "electronics", "import", Decimal("5"), Decimal("1000.00"), "ARD", 1)
        imp = self.engine.imports.create_request(
            importer_country_id="ARI",
            importer_company="Test Importer",
            supplier_country_id="VEL",
            supplier_company="Test Supplier",
            good_id="G-ELC-01",
            category="electronics",
            quantity=Decimal("5"),
            unit_price=Decimal("200.00"),
            currency="ARD",
            order_reg_id=reg.reg_id,
            day=1,
            freight_cost=Decimal("150.25"),
            insurance_cost=Decimal("24.75"),
            tariff_rate=Decimal("0.050000"),
            customs_fee=Decimal("40.00"),
        )
        # CIF = 1000 + 150.25 + 24.75 = 1175.00; tariff 5% = 58.75
        self.assertEqual(imp.tariff_amount, Decimal("58.75"))
        self.assertEqual(imp.landed_cost, Decimal("1273.75"))

    def test_customs_kinds_capacity_wait_time_and_bonded_warehouse(self) -> None:
        kinds = {cp.kind for cp in self.engine.customs.checkpoints.values()}
        self.assertEqual(kinds, {"land", "airport", "seaport"})

        ca = CustomsAuthority()
        cp = ca.register_checkpoint(
            CustomsCheckpoint("CUS-T-1", "ARI", "Test Land Gate", "land", 10, 1, Decimal("25.00"), Decimal("4.00"))
        )
        initial_wait = cp.current_wait_hours
        d1 = ca.submit_declaration("CUS-T-1", "SHP-1", "inbound", "G-AGR-01", Decimal("10"), Decimal("500.00"), "ARD", ["commercial_invoice", "packing_list"], Decimal("0.05"), 1)
        ca.process_declaration(d1.declaration_id, approve=True, day=1)
        self.assertEqual(d1.inspection_status, "approved")
        self.assertGreater(cp.current_wait_hours, initial_wait)

        # Second shipment exceeds daily_capacity=1 -> moved to bonded warehouse
        d2 = ca.submit_declaration("CUS-T-1", "SHP-2", "inbound", "G-FOO-01", Decimal("10"), Decimal("300.00"), "ARD", ["commercial_invoice", "packing_list"], Decimal("0.05"), 1)
        ca.process_declaration(d2.declaration_id, approve=True, day=1)
        self.assertEqual(d2.inspection_status, "bonded")
        self.assertEqual(len(cp.bonded_warehouse), 1)

        bond_id = next(iter(cp.bonded_warehouse.keys()))
        storage_fee = ca.release_from_bonded("CUS-T-1", bond_id, release_day=4)
        self.assertEqual(storage_fee, Decimal("15.00"))  # 3 days * 5.00
        self.assertEqual(d2.inspection_status, "approved")

    def test_fx_conversion_spread_history_and_anti_arbitrage_guard(self) -> None:
        fx = FXMarket(spread_rate=Decimal("0.010000"))
        fx.seed_default_rates()
        res = fx.convert(Decimal("1000.00"), "ARD", "VLR", apply_spread=True)
        # mid ARD->VLR = 1.00 / 1.25 = 0.80 -> gross 800.00 -> 1% fee 8.00 -> net 792.00
        self.assertEqual(res.mid_rate, Decimal("0.800000"))
        self.assertEqual(res.fee_amount_in_target, Decimal("8.00"))
        self.assertEqual(res.output_amount, Decimal("792.00"))

        safe, factor = fx.check_cycle_arbitrage(["ARD", "VLR", "SLD", "ARD"], Decimal("1000.00"))
        self.assertTrue(safe)
        self.assertLessEqual(factor, Decimal("1.000000"))

        # Test price comparison
        cmp_map = fx.compare_price_across_countries(Decimal("100.00"), "ARD", ["VLR", "SLD"])
        self.assertEqual(cmp_map["VLR"], Decimal("80.00"))
        self.assertEqual(cmp_map["SLD"], Decimal("125.00"))

        # History grows on ticks
        prev_len = len(fx.rate_history)
        fx.tick_rates(1, {"ARI": Decimal("1.05"), "VEL": Decimal("1.12")}, {"ARI": "ARD", "VEL": "VLR"})
        self.assertEqual(len(fx.rate_history), prev_len + 1)

        # Simulate mispriced/zero-spread arbitrage attempt blocked by guard
        bad_fx = FXMarket(spread_rate=Decimal("0.000000"))
        bad_fx.seed_default_rates()
        # Inject an asymmetric mispricing by monkey-patching get_mid_rate
        orig_mid = bad_fx.get_mid_rate
        def skewed_mid(a: str, b: str) -> Decimal:
            if a == "ARD" and b == "VLR":
                return Decimal("1.500000")
            if a == "VLR" and b == "ARD":
                return Decimal("1.000000")
            return orig_mid(a, b)
        bad_fx.get_mid_rate = skewed_mid  # type: ignore[method-assign]
        with self.assertRaises(ArbitrageBlockedError):
            bad_fx.execute_guarded_cycle(["ARD", "VLR", "ARD"], Decimal("1000.00"))
        self.assertEqual(bad_fx.arbitrage_blocks, 1)

    def test_fta_tariff_drop_and_diplomatic_relation_impact(self) -> None:
        dip = DiplomacyAdapter()
        # Baseline neutral relation (0) with no FTA between ARI and SOL
        dip.set_relation("ARI", "SOL", Decimal("0"))
        base_rate = self.engine.dynamics.effective_tariff_rate("electronics", "ARI", "SOL", dip)

        # Friendly relation lowers tariff
        dip.set_relation("ARI", "SOL", Decimal("80"))
        friendly_rate = self.engine.dynamics.effective_tariff_rate("electronics", "ARI", "SOL", dip)
        self.assertLess(friendly_rate, base_rate)

        # Hostile relation raises tariff
        dip.set_relation("ARI", "SOL", Decimal("-80"))
        hostile_rate = self.engine.dynamics.effective_tariff_rate("electronics", "ARI", "SOL", dip)
        self.assertGreater(hostile_rate, base_rate)

        # Zero-duty FTA between SOL and NOR drops tariff to 0.00
        fta_rate = self.engine.dynamics.effective_tariff_rate("electronics", "SOL", "NOR", dip)
        self.assertEqual(fta_rate, Decimal("0.000000"))

    def test_weather_and_transport_shocks(self) -> None:
        agr = self.engine.goods_market.get_good("G-AGR-01")
        old_vol = agr.production_volume
        old_price = agr.market_price
        affected = self.engine.dynamics.apply_weather_shock("ARI", Decimal("0.70"), self.engine.goods_market)
        self.assertIn("G-AGR-01", affected)
        self.assertLess(agr.production_volume, old_vol)
        self.assertGreater(agr.market_price, old_price)

        mult = self.engine.dynamics.apply_transport_shock(Decimal("1.40"))
        self.assertEqual(mult, Decimal("1.400000"))

    def test_autonomous_npc_company_trade(self) -> None:
        before_count = len(self.engine.dynamics.npc_trades)
        tick = self.engine.advance_day()
        self.assertGreaterEqual(tick["npc_trades_count"], 1)
        self.assertGreater(len(self.engine.dynamics.npc_trades), before_count)

    def test_supply_chain_multileg_delay_and_damage(self) -> None:
        sc = SupplyChainManager()
        ship = sc.create_shipment("G-MET-01", Decimal("20"), Decimal("100.00"), "VLR", Decimal("30.00"))
        for rtype in ROUTE_TYPES:
            sc.add_leg(ship.shipment_id, rtype, "A", "B", "road", 1, Decimal("10.00"))
        self.assertEqual(ship.freight_total, Decimal("60.00"))

        sc.record_delay(ship.shipment_id, 1, 2, "Storm delay at rail hub")
        self.assertEqual(ship.total_delay_days, 2)
        self.assertEqual(ship.status, "delayed")

        claim = sc.log_cargo_damage(ship.shipment_id, Decimal("3"), "Moisture damage", 2)
        self.assertEqual(claim.write_down_amount, Decimal("300.00"))
        self.assertEqual(ship.quantity, Decimal("17.000"))
        self.assertEqual(ship.damage_write_down, Decimal("300.00"))

        for _ in ROUTE_TYPES:
            sc.advance_leg(ship.shipment_id)
        self.assertEqual(ship.status, "delivered")

        sc.receive_inventory("WH-TEST", "G-MET-01", ship.quantity)
        self.assertEqual(sc.get_inventory("WH-TEST", "G-MET-01"), Decimal("17.000"))

    def test_full_three_country_demo_and_delta_json_roundtrip(self) -> None:
        demo_out = run_demo()
        self.assertEqual(demo_out["schema_version"], SCHEMA_VERSION)
        self.assertEqual(demo_out["categories_covered"], 18)
        cycle = demo_out["cycle_summary"]
        self.assertEqual(cycle["origin"], "VEL")
        self.assertEqual(cycle["transit"], "SOL")
        self.assertEqual(cycle["destination"], "ARI")
        self.assertTrue(cycle["anti_arbitrage_safe"])

        # Delta JSON save/load round-trip
        base_state = self.engine.to_dict()
        self.engine.run_three_country_cycle()
        self.engine.advance_day()
        delta = self.engine.export_delta(base_state)
        # Ensure JSON serializable
        delta_json = json.loads(json.dumps(delta, ensure_ascii=False))
        restored = GlobalTradeEngine.from_delta(base_state, delta_json)
        self.assertEqual(restored.schema_version, SCHEMA_VERSION)
        self.assertEqual(restored.day, self.engine.day)
        self.assertEqual(restored.to_dict(), self.engine.to_dict())

    def test_bilingual_rtl_ltr_aria_live_and_sighted_default(self) -> None:
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")

        ann_fa = announce(t("app_title", "fa"), "fa", "assertive")
        self.assertEqual(ann_fa.direction, "rtl")
        self.assertEqual(ann_fa.aria_live, "assertive")
        self.assertIn('dir="rtl"', ann_fa.to_html_attributes())
        self.assertIn('aria-live="assertive"', ann_fa.to_html_attributes())

        ann_en = announce(t("app_title", "en"), "en", "polite")
        self.assertEqual(ann_en.direction, "ltr")
        self.assertEqual(ann_en.aria_live, "polite")
        self.assertIn('dir="ltr"', ann_en.to_html_attributes())

        # Characters are sighted by default (is_blind=False)
        prof = CharacterProfile("CHR-999", "Alex", "ARI")
        self.assertFalse(prof.is_blind)
        for ch in self.engine.characters.values():
            self.assertFalse(ch.is_blind)

        # CLI smoke test: switch to fa, run cycle, exit
        inputs = iter(["7", "3", "0"])
        outputs = []
        run_cli(self.engine, lang="en", input_fn=lambda _: next(inputs), output_fn=outputs.append)
        joined = "\n".join(outputs)
        self.assertIn('dir="rtl"', joined)
        self.assertIn("چرخه تجارت سه‌کشوری تکمیل شد", joined)


if __name__ == "__main__":
    unittest.main()
