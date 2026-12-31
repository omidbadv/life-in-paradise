"""Comprehensive unittest suite for architecture_interior_home (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
import json
import tempfile
import unittest

from architecture_interior_home import (
    APPLIANCE_SPECS,
    ARCHITECTURAL_TEMPLATES,
    FURNITURE_CATALOG,
    ROOM_TYPE_SPECS,
    SCHEMA_VERSION,
    ApplianceManager,
    ApplianceType,
    ArchitecturalStyle,
    CharacterProfile,
    ComplexUnit,
    HomeLifeManager,
    HomeSimulationState,
    InteriorDesignManager,
    LocalizedAnnouncement,
    MaintenanceManager,
    ResidentialComplex,
    Room,
    RoomType,
    SpatialNavigator,
    UrbanZoningHook,
    apply_delta,
    build_building_from_template,
    compute_delta,
    create_sample_home,
    create_sample_home_simulation,
    money,
    run_cli,
    run_scripted_demo,
)


class TestArchitectureAndSpaces(unittest.TestCase):
    def test_all_6_architectural_styles_and_templates(self) -> None:
        self.assertEqual(len(ArchitecturalStyle), 6)
        self.assertEqual(len(ARCHITECTURAL_TEMPLATES), 6)
        for style in ArchitecturalStyle:
            plan = build_building_from_template(
                building_id=f"b_{style.value}",
                style=style,
                property_id=f"PROP-{style.value}",
                zoning_zone_id="ZONE-R2",
            )
            self.assertEqual(plan.style, style)
            self.assertGreater(len(plan.rooms), 0)
            self.assertTrue(plan.facade_en)
            self.assertTrue(plan.facade_fa)
            self.assertGreater(plan.floor_height_m, 0)
            self.assertIn(plan.entrance_room_id, plan.rooms)
            self.assertTrue(plan.accessibility_routes)

    def test_all_19_room_types_and_acoustic_profiles(self) -> None:
        self.assertEqual(len(RoomType), 19)
        self.assertEqual(len(ROOM_TYPE_SPECS), 19)
        expected = {
            "living_room", "reception", "bedroom", "kitchen", "bathroom", "wc",
            "home_office", "study_room", "music_room", "game_room", "storage_room",
            "parking", "balcony", "terrace", "courtyard", "wardrobe", "guest_room",
            "home_gym", "utility_room",
        }
        self.assertEqual({rt.value for rt in RoomType}, expected)
        for rt in RoomType:
            room = Room(room_id=f"r_{rt.value}", room_type=rt)
            self.assertIsNotNone(room.audio_profile)
            self.assertTrue(room.audio_profile.reverb_descriptor_en)
            self.assertTrue(room.audio_profile.reverb_descriptor_fa)
            self.assertGreaterEqual(len(room.audio_profile.ambient_cues), 1)
            self.assertTrue(room.audio_profile.ambient_cues[0].cue_id.startswith("room."))

    def test_zoning_validation_hook(self) -> None:
        zoning = UrbanZoningHook("Z1", "R-2", max_floors=4, mixed_use_allowed=False)
        ok = zoning.validate_building(3, False)
        self.assertTrue(ok["compliant"])
        bad = zoning.validate_building(6, True)
        self.assertFalse(bad["compliant"])
        self.assertEqual(len(bad["issues"]), 2)


class TestSpatialAudioAndNavigation(unittest.TestCase):
    def test_bfs_routing_distances_and_acoustics(self) -> None:
        plan = create_sample_home()
        nav = SpatialNavigator(plan, start_room_id="living_room")

        where_en = nav.where_am_i("en")
        self.assertEqual(where_en.render("en")["dir"], "ltr")
        self.assertEqual(where_en.render("en")["aria-live"], "assertive")
        self.assertIn("Living Room", where_en.render("en")["text"])

        where_fa = nav.where_am_i("fa")
        self.assertEqual(where_fa.render("fa")["dir"], "rtl")
        self.assertIn("اتاق نشیمن", where_fa.render("fa")["text"])

        route = nav.find_shortest_path("living_room", "storage_room")
        self.assertIsNotNone(route)
        self.assertEqual(route["path"][0], "living_room")
        self.assertEqual(route["path"][-1], "storage_room")
        self.assertGreater(route["distance_m"], 0)
        self.assertEqual(len(route["audio_cues"]), route["hops"])

        # Accessible-only routing avoids stairs
        acc_route = nav.find_shortest_path("reception", "home_office", accessible_only=True)
        self.assertIsNotNone(acc_route)
        edge_types = [e["edge_type"] for e in acc_route["edges"]]
        self.assertNotIn("stairs", edge_types)

        # Keyboard command execution
        cmd_ann = nav.execute_command("go kitchen", lang="en")
        self.assertEqual(nav.current_room_id, "kitchen")
        self.assertIn("Kitchen", cmd_ann.render("en")["text"])
        self.assertIn("tile", cmd_ann.render("en")["text"].lower())


class TestInteriorDesignAndAppliances(unittest.TestCase):
    def test_furniture_buy_move_replace_upgrade_decimal(self) -> None:
        plan = create_sample_home()
        mgr = InteriorDesignManager()
        living = plan.rooms["living_room"]
        reception = plan.rooms["reception"]

        sofa = mgr.buy_furniture("FURN-SOFA-MOD", living, color="navy")
        self.assertIsInstance(sofa.purchase_price, Decimal)
        self.assertEqual(sofa.installed_room_id, "living_room")
        self.assertIn(sofa.instance_id, living.furniture_ids)

        mgr.move_furniture(sofa.instance_id, living, reception)
        self.assertNotIn(sofa.instance_id, living.furniture_ids)
        self.assertIn(sofa.instance_id, reception.furniture_ids)

        up = mgr.upgrade_furniture(sofa.instance_id)
        self.assertEqual(up["upgrade_level"], 2)
        self.assertIsInstance(up["upgrade_cost"], Decimal)

        rep = mgr.replace_furniture(sofa.instance_id, "FURN-RUG-PERSIAN", reception, color="crimson_navy")
        self.assertIsInstance(rep["trade_in_credit"], Decimal)
        self.assertIsInstance(rep["net_cost"], Decimal)
        self.assertNotIn(sofa.instance_id, reception.furniture_ids)

        score = mgr.calculate_room_design_score("reception")
        self.assertGreater(score["score"], 0.0)
        self.assertGreaterEqual(len(FURNITURE_CATALOG), 12)

    def test_all_15_appliances_wear_breakdown_and_repair(self) -> None:
        self.assertEqual(len(ApplianceType), 15)
        self.assertEqual(len(APPLIANCE_SPECS), 15)
        plan = create_sample_home()
        room = plan.rooms["kitchen"]
        app_mgr = ApplianceManager()
        installed = []
        for atype in ApplianceType:
            app = app_mgr.install(atype, room)
            self.assertIsInstance(app.price, Decimal)
            self.assertIsInstance(app.maintenance_cost, Decimal)
            self.assertEqual(app.installed_room_id, room.room_id)
            installed.append(app)

        # Simulate heavy wear until breakdown
        fridge = app_mgr.find_by_type(ApplianceType.REFRIGERATOR)[0]
        fridge.health = 5.0
        maint = MaintenanceManager()
        tick = maint.tick_usage_and_wear(app_mgr, hours=2000.0)
        self.assertIn(fridge.appliance_id, tick["new_breakdowns"])
        self.assertTrue(fridge.is_broken)

        # Technician repair workflow
        req = maint.request_technician_repair(fridge, "Compressor failure", specialty="appliance")
        self.assertIsInstance(req.total_cost, Decimal)
        self.assertGreater(req.wait_hours, 0)
        done = maint.complete_repair(req.request_id, fridge)
        self.assertEqual(done.status, "completed")
        self.assertFalse(fridge.is_broken)
        self.assertGreater(fridge.health, 90.0)


class TestHomeLifeComplexAndRenovation(unittest.TestCase):
    def test_home_life_workflows(self) -> None:
        plan = create_sample_home()
        hl = HomeLifeManager()
        hl.add_to_shopping_list("GROC-RICE", 2)
        hl.add_to_shopping_list("GROC-CHICKEN", 2)
        hl.add_to_shopping_list("GROC-OIL", 1)
        hl.add_to_shopping_list("GROC-DETERGENT", 1)

        shop = hl.go_grocery_shopping(day=1)
        self.assertIsInstance(shop["total_cost"], Decimal)
        self.assertGreater(shop["total_cost"], Decimal("0.00"))
        self.assertEqual(hl.pantry["GROC-RICE"], 2)

        meal = hl.cook_meal("joojeh_rice")
        self.assertTrue(meal["cooked"])
        self.assertEqual(hl.meals_cooked, 1)

        hl.laundry_dirty_loads = 2
        laundry = hl.do_laundry(1)
        self.assertEqual(laundry["washed_loads"], 1)

        room = plan.rooms["living_room"]
        room.dirty(40.0)
        self.assertGreater(hl.clean_room(room, 30.0), 50.0)

        bills = hl.generate_utility_bills("2026-12", electricity_kwh=Decimal("200.00"))
        self.assertEqual(len(bills), 4)
        for b in bills:
            self.assertIsInstance(b.amount, Decimal)
            hl.pay_utility_bill(b.bill_id, day=2)
            self.assertTrue(b.paid)

        hl.invite_guest("Mina", room, day=3)
        hl.host_house_party("Winter Gathering", ["Ali", "Sara", "Reza"], plan.rooms["reception"], day=4)
        summary = hl.expense_summary()
        self.assertGreater(Decimal(summary["total"]), Decimal("0.00"))

    def test_residential_complex_hoa_elevator_notices_disputes(self) -> None:
        cx = ResidentialComplex("CX-1", "Rose Tower", "برج رز", monthly_hoa_fee=money("150.00"))
        cx.add_unit(ComplexUnit("U1", "101", 1, "Omid", money("150.00"), "P1"))
        cx.add_unit(ComplexUnit("U2", "102", 1, "Sara", money("150.00"), "P2"))

        fee = cx.pay_hoa_fee("U1", "2026-12")
        self.assertEqual(fee, money("150.00"))
        self.assertGreater(cx.service_elevator(money("200.00"), day=2), 95.0)
        cx.post_notice("Water Shutoff", "قطع آب", "Maintenance 9–11 AM.", "تعمیرات ۹ تا ۱۱.", day=3, urgent=True)
        self.assertEqual(len(cx.notice_board), 1)

        ticket = cx.open_repair_ticket("lobby", "Broken door closer", "U1", "high")
        cx.resolve_repair_ticket(ticket.ticket_id, money("95.00"), day=4)
        self.assertEqual(cx.repair_tickets[ticket.ticket_id].status, "resolved")

        case = cx.file_dispute("U1", "U2", "Late night noise")
        cx.resolve_dispute(case.case_id, "Agreed quiet hours after 22:00.")
        self.assertEqual(cx.disputes[case.case_id].status, "resolved")

    def test_renovation_quality_and_real_estate_value_lift(self) -> None:
        sim = create_sample_home_simulation()
        old_val = sim.real_estate_hook.base_value
        old_q = sim.real_estate_hook.quality_score
        reno = sim.maintenance.plan_renovation(
            "Living Room Upgrade", "ارتقای اتاق نشیمن", ["living_room"],
            money("1500.00"), money("1000.00"), quality_lift=10.0,
        )
        res = sim.maintenance.complete_renovation(
            reno.renovation_id, sim.building, real_estate_hook=sim.real_estate_hook
        )
        self.assertTrue(res["completed"])
        self.assertGreater(sim.real_estate_hook.base_value, old_val)
        self.assertGreater(sim.real_estate_hook.quality_score, old_q)


class TestPersistenceAccessibilityAndDemo(unittest.TestCase):
    def test_sighted_by_default(self) -> None:
        prof = CharacterProfile("c1", "Test", "تست")
        self.assertFalse(prof.is_blind)
        sim = create_sample_home_simulation()
        self.assertFalse(sim.character.is_blind)

    def test_delta_json_save_load_roundtrip(self) -> None:
        sim = create_sample_home_simulation()
        self.assertEqual(sim.to_dict()["schema_version"], SCHEMA_VERSION)
        base = sim.to_dict()

        sim.current_room_id = "kitchen"
        sim.character.spend(money("250.00"))
        sim.home_life.stock_pantry("GROC-TEA", 3)
        delta = sim.diff_from(base)
        self.assertIn("current_room_id", delta)

        restored = HomeSimulationState.restore_with_delta(base, delta)
        self.assertEqual(restored.current_room_id, "kitchen")
        self.assertEqual(restored.character.wallet_balance, sim.character.wallet_balance)
        self.assertEqual(restored.home_life.pantry["GROC-TEA"], 3)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
            path = tf.name
        sim.save_json_file(path)
        loaded = HomeSimulationState.load_json_file(path)
        self.assertEqual(loaded.current_room_id, "kitchen")
        self.assertEqual(loaded.building.style, sim.building.style)

    def test_bilingual_rtl_ltr_aria_live_cli(self) -> None:
        msg = LocalizedAnnouncement("Door opened.", "در باز شد.", aria_live="assertive", cue_tags=["nav.door"])
        en_line = msg.format_cli("en")
        fa_line = msg.format_cli("fa")
        self.assertIn('dir="ltr"', en_line)
        self.assertIn('dir="rtl"', fa_line)
        self.assertIn('aria-live="assertive"', fa_line)

        inputs = iter(["where", "lang fa", "go kitchen", "quit"])
        outputs = []
        run_cli(input_fn=lambda _: next(inputs), output_fn=outputs.append, lang="en")
        joined = "\n".join(outputs)
        self.assertIn('dir="ltr"', joined)
        self.assertIn('dir="rtl"', joined)

    def test_scripted_home_demo_runs_end_to_end(self) -> None:
        report = run_scripted_demo("en")
        self.assertTrue(report["meal_cooked"]["cooked"])
        self.assertEqual(report["bills_paid"], 4)
        self.assertTrue(report["restored_room_matches"])
        self.assertTrue(report["restored_wallet_matches"])
        self.assertGreater(Decimal(report["new_property_value"]), Decimal("320000.00"))


if __name__ == "__main__":
    unittest.main()
