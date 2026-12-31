"""Comprehensive unittest suite for sports_business_economy (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from sports_business_economy import (
    AccountType,
    AriaLive,
    BUSINESS_TYPE_LABELS,
    BusinessType,
    ContractStatus,
    InvestmentType,
    Language,
    LedgerLine,
    PRODUCT_CATEGORY_LABELS,
    ProductCategory,
    RawMaterial,
    SCHEMA_VERSION,
    SalesChannel,
    ShippingStatus,
    SponsorshipTargetType,
    SportsBusinessWorld,
    TourType,
    announce,
    format_demo_report,
    get_direction,
    money,
    run_acceptance_demo,
)
from sports_business_economy.cli import run_cli


class TestSportsBusinessEconomy(unittest.TestCase):
    def setUp(self) -> None:
        self.world = SportsBusinessWorld()
        self.player = self.world.businesses.register_character(
            name="Aria Farhadi",
            is_player=True,
            personal_cash="2500000.00",
        )

    def test_section_a_all_12_business_types_and_player_ownership(self) -> None:
        self.assertEqual(len(BusinessType), 12)
        self.assertFalse(self.player.is_blind)  # Sighted by default

        created_ids = []
        for idx, btype in enumerate(BusinessType, start=1):
            self.assertIn(btype, BUSINESS_TYPE_LABELS)
            biz = self.world.businesses.create_business(
                name=f"Parsia Venture {idx}",
                business_type=btype,
                owner_id=self.player.character_id,
                initial_capital="100000.00",
            )
            self.assertEqual(biz.owner_id, self.player.character_id)
            self.assertEqual(biz.ceo_id, self.player.character_id)
            created_ids.append(biz.business_id)

        self.assertEqual(len(created_ids), 12)
        first_biz = created_ids[0]
        self.world.businesses.hire_staff(first_biz, 5, "1000.00")
        self.assertEqual(self.world.businesses.businesses[first_biz].employees, 15)
        self.world.businesses.open_branch(first_biz, "Shiraz Hub", "15000.00")
        self.assertIn("Shiraz Hub", self.world.businesses.businesses[first_biz].branches)
        val = self.world.businesses.calculate_valuation(first_biz)
        self.assertIsInstance(val, Decimal)
        self.assertGreater(val, Decimal("0.00"))
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_b_all_13_product_categories_manufacturing(self) -> None:
        self.assertEqual(len(ProductCategory), 13)
        biz = self.world.businesses.create_business(
            name="Kaspian Factory Group",
            business_type=BusinessType.EQUIPMENT_MANUFACTURER,
            owner_id=self.player.character_id,
            initial_capital="500000.00",
        )
        factory = self.world.manufacturing.register_factory(
            business_id=biz.business_id,
            name="Plant Alpha",
            monthly_capacity=300,
        )
        catalog = self.world.manufacturing.seed_default_catalog(biz.business_id)
        self.assertEqual(len(catalog), 13)
        self.assertEqual({p.category for p in catalog}, set(ProductCategory))
        for cat in ProductCategory:
            self.assertIn(cat, PRODUCT_CATEGORY_LABELS)

        ball = catalog[0]
        self.assertEqual(ball.production_cost, money("37.50"))
        self.assertEqual(ball.gross_margin, money("47.50"))

        batch = self.world.manufacturing.produce_batch(factory_id=factory.factory_id, sku=ball.sku, quantity=50)
        self.assertEqual(batch["total_cost"], money("1875.00"))
        self.assertEqual(ball.stock_inventory, 150)
        self.assertEqual(factory.remaining_capacity, 250)

        with self.assertRaises(ValueError):
            self.world.manufacturing.produce_batch(factory_id=factory.factory_id, sku=ball.sku, quantity=500)

        # Outdoor gear validation hook
        with self.assertRaises(ValueError):
            self.world.manufacturing.register_product(
                name="Unsafe Harness",
                brand="BadGear",
                category=ProductCategory.MOUNTAINEERING_GEAR,
                retail_price="100.00",
                raw_materials=[RawMaterial("Rope", "10.00", "1")],
                quality_score=40,
                labor_overhead_cost="5.00",
            )
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_c_marketplace_full_lifecycle(self) -> None:
        seller = self.world.businesses.create_business(
            name="Nava Retail & Rental",
            business_type=BusinessType.SPORTS_RETAIL_STORE,
            owner_id=self.player.character_id,
            initial_capital="300000.00",
        )
        club = self.world.clubs.register_club(name="Sorkheh FC", city="Yazd", initial_cash="200000.00")
        catalog = self.world.manufacturing.seed_default_catalog(seller.business_id)
        ball = catalog[0]
        shoe = catalog[2]

        self.world.marketplace.sync_from_manufacturing(ball.sku, 80)
        self.world.marketplace.add_used_stock(shoe.sku, 10)

        # Wholesale bulk default discount (15%)
        wholesale = self.world.marketplace.place_order(
            seller_id=seller.business_id,
            buyer_id=club.club_id,
            sku=ball.sku,
            quantity=20,
            channel=SalesChannel.WHOLESALE_BULK,
        )
        self.assertEqual(wholesale.discount_pct, Decimal("15.00"))
        self.assertEqual(wholesale.total_amount, money("1445.00"))

        # Seasonal discount online sale + shipping
        online = self.world.marketplace.place_order(
            seller_id=seller.business_id,
            buyer_id=club.club_id,
            sku=ball.sku,
            quantity=10,
            channel=SalesChannel.ONLINE,
            seasonal_discount_pct="10.00",
        )
        self.world.marketplace.update_shipping_status(online.order_id, ShippingStatus.IN_TRANSIT)
        self.world.marketplace.update_shipping_status(online.order_id, ShippingStatus.DELIVERED)
        self.assertEqual(online.shipping_status, ShippingStatus.DELIVERED)

        # Used gear sale
        used_order = self.world.marketplace.place_order(
            seller_id=seller.business_id,
            buyer_id=club.club_id,
            sku=shoe.sku,
            quantity=4,
            channel=SalesChannel.SPECIALTY_STORE,
            is_used=True,
        )
        self.assertTrue(used_order.is_used)

        # Club supply contract
        sc = self.world.marketplace.create_supply_contract(
            supplier_id=seller.business_id,
            club_id=club.club_id,
            sku=ball.sku,
            agreed_unit_price="60.00",
            annual_commitment_units=100,
        )
        sup_order = self.world.marketplace.place_order(
            seller_id=seller.business_id,
            buyer_id=club.club_id,
            sku=ball.sku,
            quantity=25,
            channel=SalesChannel.CLUB_SUPPLY,
            contract_id=sc.contract_id,
            record_buyer_expense=True,
        )
        self.assertEqual(sup_order.total_amount, money("1500.00"))
        self.assertEqual(sc.fulfilled_units, 25)

        # Rental + deposit refund
        rental = self.world.marketplace.rent_equipment(
            business_id=seller.business_id,
            customer_id=club.club_id,
            sku=shoe.sku,
            quantity=3,
            days=5,
            daily_rate="12.50",
            deposit="100.00",
        )
        self.assertEqual(rental.total_fee, money("187.50"))
        self.world.marketplace.return_rental(rental.rental_id)
        self.assertTrue(rental.returned)
        self.assertEqual(self.world.ledger.account_balance(seller.business_id, "customer_deposits_liability"), money("0.00"))

        # Repair ticket
        repair = self.world.marketplace.create_repair_ticket(
            business_id=seller.business_id,
            customer_id=club.club_id,
            sku=ball.sku,
            issue_description="Valve replacement",
            parts_cost="8.00",
            labor_fee="15.00",
        )
        self.assertEqual(repair.total_charge, money("23.00"))
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_d_sponsorship_lifecycle(self) -> None:
        club = self.world.clubs.register_club(name="Darya United", city="Rasht", initial_cash="100000.00")
        sponsor = self.world.sponsorships.register_sponsor(
            name="Alborz Clear Water",
            industry="Beverages",
            annual_budget="250000.00",
            brand_tier=3,
        )
        contract = self.world.sponsorships.sign_contract(
            sponsor_id=sponsor.sponsor_id,
            target_type=SponsorshipTargetType.CLUB,
            target_id=club.club_id,
            annual_value="90000.00",
            duration_years=2,
            deliverables=["Kit sleeve", "Press backdrop"],
        )
        self.assertEqual(contract.total_contract_value, money("180000.00"))
        self.assertEqual(contract.paid_years, 1)

        self.world.sponsorships.complete_deliverable(contract.contract_id, 0)
        score = self.world.sponsorships.evaluate_effectiveness(contract.contract_id, 80000, 1000)
        self.assertGreater(score, Decimal("0.00"))

        self.world.sponsorships.renew_contract(contract.contract_id, 1, "105000.00")
        self.assertEqual(contract.status, ContractStatus.RENEWED)
        self.assertEqual(contract.duration_years, 3)

        penalty = self.world.sponsorships.terminate_contract(contract.contract_id, "5000.00")
        self.assertEqual(penalty, money("5000.00"))
        self.assertEqual(contract.status, ContractStatus.TERMINATED)
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_e_club_pl_debt_and_bankruptcy_trigger(self) -> None:
        club = self.world.clubs.register_club(
            name="Mizan Athletic",
            city="Kerman",
            initial_cash="50000.00",
            bankruptcy_threshold="-100000.00",
        )
        self.world.clubs.record_membership_revenue(club.club_id, "20000.00")
        self.world.clubs.record_transfer_revenue(club.club_id, "15000.00", "Navid Moradi")
        self.world.clubs.take_loan(club.club_id, "200000.00")
        self.world.clubs.record_salaries_expense(club.club_id, "220000.00")
        self.world.clubs.record_coaching_expense(club.club_id, "40000.00")
        self.world.clubs.record_travel_expense(club.club_id, "15000.00")
        pl = self.world.clubs.generate_pl_statement(club.club_id)
        self.assertTrue(pl.is_bankrupt)
        self.assertIn("threshold", pl.bankruptcy_reason)
        self.assertIsInstance(pl.net_income, Decimal)
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_f_athlete_financial_statement(self) -> None:
        club = self.world.clubs.register_club(name="Damavand SC", city="Karaj", initial_cash="500000.00")
        athlete = self.world.athletes.register_athlete(
            name="Kaveh Rahimi",
            sport="Football",
            schedule_id="SCH-KAVEH-2026",
        )
        self.assertFalse(athlete.is_blind)  # Sighted by default
        contract = self.world.athletes.sign_pro_contract(
            athlete_id=athlete.athlete_id,
            club_id=club.club_id,
            annual_fixed_salary="100000.00",
            performance_bonus_cap="20000.00",
        )
        self.world.athletes.pay_salary(contract.contract_id, "50000.00")
        self.world.athletes.record_performance_bonus(contract.contract_id, "8000.00")
        self.world.athletes.record_competition_prize(athlete.athlete_id, "CUP-01", "12000.00")
        self.world.athletes.record_endorsement_income(athlete.athlete_id, "15000.00", "DaryaSwim")
        self.world.athletes.record_signature_merch_sales(athlete.athlete_id, "6500.00", "KR10 Line")
        self.world.athletes.record_personal_coach_expense(athlete.athlete_id, "4000.00")
        self.world.athletes.record_gear_expense(athlete.athlete_id, "1500.00")

        stmt = self.world.athletes.generate_financial_statement(athlete.athlete_id)
        self.assertEqual(stmt.total_income, money("91500.00"))
        self.assertEqual(stmt.total_expenses, money("5500.00"))
        self.assertEqual(stmt.net_savings, money("86000.00"))
        self.assertEqual(stmt.schedule_id, "SCH-KAVEH-2026")
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_g_sports_tourism_bundles(self) -> None:
        biz = self.world.businesses.create_business(
            name="Sepahan Travel Sports",
            business_type=BusinessType.SPORTS_TOURISM_FIRM,
            owner_id=self.player.character_id,
            initial_capital="150000.00",
        )
        pkg = self.world.tourism.create_package(
            business_id=biz.business_id,
            name="Damavand Alpine Challenge",
            tour_type=TourType.RECREATIONAL_SPORTS_TOUR,
            destination="Damavand",
            base_price="200.00",
            hotel_component="150.00",
            ticket_component="50.00",
            transit_component="75.00",
            max_seats=10,
            discipline="mountaineering",
        )
        booking = self.world.tourism.book_package(package_id=pkg.package_id, traveler_name="Niloofar Azadi", seats=2)
        self.assertEqual(booking.total_paid, money("950.00"))
        self.assertTrue(booking.hotel_confirmation.startswith("HTL-"))
        self.assertTrue(booking.ticket_confirmation.startswith("TKT-"))
        self.assertTrue(booking.transit_confirmation.startswith("TRN-"))
        self.assertEqual(pkg.remaining_seats, 8)
        self.assertEqual(len(self.world.adapters.individual_outdoor.tours), 1)
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_h_investments_equity_and_roi(self) -> None:
        biz = self.world.businesses.create_business(
            name="Roodbar Capital Sports",
            business_type=BusinessType.CLUB_MANAGEMENT_FIRM,
            owner_id=self.player.character_id,
            initial_capital="800000.00",
        )
        self.world.investments.seed_fictional_market()
        shares = self.world.investments.buy_shares(investor_id=biz.business_id, ticker="KSPG", shares=200)
        self.world.investments.update_share_price("KSPG", "51.00")
        self.world.investments.record_investment_return(shares.investment_id, "300.00")

        stadium = self.world.investments.make_investment(
            investor_id=biz.business_id,
            investment_type=InvestmentType.BUILD_STADIUM,
            target_name="New Parsia West Arena",
            amount="400000.00",
            stadium_capacity=30000,
        )
        self.assertEqual(len(self.world.adapters.infrastructure.projects), 1)
        self.world.investments.record_investment_return(stadium.investment_id, "20000.00", new_value="420000.00")

        roi = self.world.investments.calculate_portfolio_roi(biz.business_id)
        self.assertIsInstance(roi["roi_pct"], Decimal)
        self.assertGreater(roi["net_gain"], Decimal("0.00"))
        comp = self.world.investments.simulate_competition_pressure("100.00")
        self.assertEqual(comp["competitor_count"], 3)
        self.assertTrue(self.world.ledger.is_balanced())

    def test_section_i_acceptance_demo_and_delta_json_round_trip(self) -> None:
        result = run_acceptance_demo(Language.EN)
        self.assertTrue(result["ledger_balanced"])
        self.assertFalse(result["player"].is_blind)
        self.assertFalse(result["athlete"].is_blind)
        self.assertFalse(result["club_pl"].is_bankrupt)
        self.assertGreater(result["portfolio_roi"]["roi_pct"], Decimal("0.00"))
        self.assertIn("Nava Peak Sports Group", format_demo_report(result, Language.EN))
        self.assertIn("is_blind=False", format_demo_report(result, Language.EN))

        world: SportsBusinessWorld = result["world"]
        baseline = world.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)

        # Mutate state and verify delta JSON save/load matches full state exactly
        world.clubs.record_membership_revenue(result["club"].club_id, "12500.00")
        with tempfile.TemporaryDirectory() as tmpdir:
            delta_path = Path(tmpdir) / "delta.json"
            full_path = Path(tmpdir) / "full.json"
            world.save_json(full_path)
            delta = world.save_delta_json(baseline, delta_path)
            self.assertTrue(delta)

            restored_full = SportsBusinessWorld.load_json(full_path)
            restored_delta = SportsBusinessWorld.load_with_delta_json(baseline, delta_path)
            self.assertEqual(restored_full.to_dict(), restored_delta.to_dict())
            self.assertTrue(restored_delta.ledger.is_balanced())

    def test_bilingual_fa_en_accessibility_and_cli(self) -> None:
        self.assertEqual(get_direction(Language.EN), "ltr")
        self.assertEqual(get_direction(Language.FA), "rtl")

        msg_fa = announce("bankruptcy_alert", lang=Language.FA, aria_live=AriaLive.ASSERTIVE, club_name="تست")
        self.assertEqual(msg_fa.direction, "rtl")
        self.assertEqual(msg_fa.aria_live, AriaLive.ASSERTIVE)
        line = msg_fa.format_cli_line()
        self.assertIn('dir="rtl"', line)
        self.assertIn('aria-live="assertive"', line)

        inputs = iter(["1", "5", "2", "3", "4", "0"])
        outputs: list[str] = []
        final_lang = run_cli(input_fn=lambda _: next(inputs), output_fn=outputs.append)
        self.assertEqual(final_lang, Language.FA)
        combined = "\n".join(outputs)
        self.assertIn('dir="ltr"', combined)
        self.assertIn('dir="rtl"', combined)
        self.assertIn("aria-live=", combined)

    def test_ledger_rejects_unbalanced_entry(self) -> None:
        with self.assertRaises(ValueError):
            self.world.ledger.post(
                entity_id="E1",
                description="Broken entry",
                lines=[
                    LedgerLine("cash", AccountType.ASSET, debit="100.00"),
                    LedgerLine("revenue", AccountType.REVENUE, credit="99.00"),
                ],
            )


if __name__ == "__main__":
    unittest.main()
