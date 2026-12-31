"""Section I: Acceptance Demo — independent club lifecycle + player-owned sports business ROI."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .businesses import BusinessType
from .i18n import AriaLive, Language, announce
from .investments import InvestmentType
from .ledger import money
from .marketplace import SalesChannel, ShippingStatus
from .sponsorship import SponsorshipTargetType
from .sports_tourism import TourType
from .state import SportsBusinessWorld


def run_acceptance_demo(lang: Language | str = Language.EN) -> dict[str, Any]:
    """Run the full end-to-end acceptance demo using strictly fictional in-world entities."""
    world = SportsBusinessWorld()

    # 1. Player (sighted by default: is_blind=False) creates and manages a sports business
    player = world.businesses.register_character(
        name="Omid Razi",
        is_player=True,
        is_blind=False,
        personal_cash="1200000.00",
        character_id="CHR-PLAYER-01",
    )
    player_biz = world.businesses.create_business(
        name="Nava Peak Sports Group",
        business_type=BusinessType.EQUIPMENT_MANUFACTURER,
        owner_id=player.character_id,
        ceo_id=player.character_id,
        initial_capital="600000.00",
        city="New Parsia",
        business_id="BIZ-PLAYER-01",
    )

    # 2. Seed manufacturing factory and all 13 fictional product categories
    factory = world.manufacturing.register_factory(
        business_id=player_biz.business_id,
        name="Nava Peak Central Plant",
        monthly_capacity=2000,
    )
    catalog = world.manufacturing.seed_default_catalog(player_biz.business_id)
    match_ball = catalog[0]  # SKU-CAT-01 (Balls)
    jersey = catalog[1]      # SKU-CAT-02 (Apparel)
    world.manufacturing.produce_batch(factory_id=factory.factory_id, sku=match_ball.sku, quantity=120)
    world.marketplace.sync_from_manufacturing(match_ball.sku, 100)
    world.marketplace.sync_from_manufacturing(jersey.sku, 80)

    # 3. Create an independent fictional club
    venue = world.adapters.infrastructure.commission_stadium(
        project_name="Kharman Municipal Arena",
        capacity=24000,
        budget=money("4500000.00"),
    )
    club = world.clubs.register_club(
        name="Kharman Rovers FC",
        city="Kharman",
        initial_cash="350000.00",
        venue_id=venue["venue_id"],
        club_id="CLB-KHARMAN-01",
    )

    # 4. Hire an athlete (sighted by default: is_blind=False) and link schedule
    athlete = world.athletes.register_athlete(
        name="Darius Kiani",
        sport="Football",
        is_blind=False,
        schedule_id="SCH-2026-KR01",
        athlete_id="ATH-DARIUS-01",
    )
    pro_contract = world.athletes.sign_pro_contract(
        athlete_id=athlete.athlete_id,
        club_id=club.club_id,
        annual_fixed_salary="120000.00",
        performance_bonus_cap="35000.00",
        duration_years=2,
    )
    world.athletes.pay_salary(pro_contract.contract_id, "60000.00")
    world.athletes.record_performance_bonus(pro_contract.contract_id, "12000.00", "Opening derby goals")
    world.athletes.record_personal_coach_expense(athlete.athlete_id, "4500.00", "Coach Farhad")
    world.athletes.record_gear_expense(athlete.athlete_id, "1800.00", "Match boots and recovery kit")

    # 5. Club buys equipment via supply contract & order from player's business
    supply_contract = world.marketplace.create_supply_contract(
        supplier_id=player_biz.business_id,
        club_id=club.club_id,
        sku=match_ball.sku,
        agreed_unit_price="68.00",
        annual_commitment_units=200,
    )
    supply_order = world.marketplace.place_order(
        seller_id=player_biz.business_id,
        buyer_id=club.club_id,
        sku=match_ball.sku,
        quantity=60,
        channel=SalesChannel.CLUB_SUPPLY,
        contract_id=supply_contract.contract_id,
        record_buyer_expense=True,
        buyer_expense_account="equipment_expense",
    )
    world.marketplace.update_shipping_status(supply_order.order_id, ShippingStatus.DELIVERED)

    # Also place a wholesale bulk jersey order
    world.marketplace.place_order(
        seller_id=player_biz.business_id,
        buyer_id=club.club_id,
        sku=jersey.sku,
        quantity=50,
        channel=SalesChannel.WHOLESALE_BULK,
        record_buyer_expense=True,
        buyer_expense_account="equipment_expense",
    )

    # 6. Sign a fictional sponsor for club & athlete endorsement
    sponsor = world.sponsorships.register_sponsor(
        name="Zayandeh Volt Energy",
        industry="Renewable Beverage & Energy",
        annual_budget="500000.00",
        brand_tier=4,
    )
    club_sponsorship = world.sponsorships.sign_contract(
        sponsor_id=sponsor.sponsor_id,
        target_type=SponsorshipTargetType.CLUB,
        target_id=club.club_id,
        annual_value="180000.00",
        duration_years=3,
        deliverables=["Front jersey logo", "Stadium LED banner", "Annual fan day"],
    )
    world.sponsorships.complete_deliverable(club_sponsorship.contract_id, 0)
    world.sponsorships.complete_deliverable(club_sponsorship.contract_id, 1)
    world.sponsorships.evaluate_effectiveness(club_sponsorship.contract_id, impressions=120000, conversions=1800)

    # 7. Club hosts a match
    match_result = world.clubs.host_match(
        club_id=club.club_id,
        match_id="MCH-2026-001",
        attendance=18500,
        avg_ticket_price="22.00",
        merch_per_fan="5.50",
        ad_revenue="32000.00",
        match_ops_cost="24000.00",
    )
    club_pl = world.clubs.generate_pl_statement(club.club_id)
    athlete_stmt = world.athletes.generate_financial_statement(athlete.athlete_id)

    # 8. Player business invests in fictional sports equities + academy + tourism and calculates ROI
    world.investments.seed_fictional_market()
    share_inv = world.investments.buy_shares(
        investor_id=player_biz.business_id,
        ticker="KSPG",
        shares=1000,
    )
    world.investments.update_share_price("KSPG", "51.00")
    world.investments.record_investment_return(share_inv.investment_id, "4500.00")

    academy_inv = world.investments.make_investment(
        investor_id=player_biz.business_id,
        investment_type=InvestmentType.ACADEMY_INVESTMENT,
        target_name="Parsia Youth Speed Academy",
        amount="80000.00",
    )
    world.investments.record_investment_return(academy_inv.investment_id, "14000.00", new_value="92000.00")

    pkg = world.tourism.create_package(
        business_id=player_biz.business_id,
        name="Kharman Derby Fan Experience",
        tour_type=TourType.FAN_TRAVEL,
        destination="Kharman",
        base_price="120.00",
        hotel_component="180.00",
        ticket_component="45.00",
        transit_component="55.00",
        max_seats=40,
    )
    world.tourism.book_package(package_id=pkg.package_id, traveler_name="Sara Mehrabi", seats=4)

    portfolio_roi = world.investments.calculate_portfolio_roi(player_biz.business_id)
    biz_valuation = world.businesses.calculate_valuation(player_biz.business_id)
    biz_pnl = world.ledger.profit_and_loss(player_biz.business_id)

    ledger_balanced = world.ledger.is_balanced()
    msg = announce("demo_completed", lang=lang, aria_live=AriaLive.POLITE)

    return {
        "world": world,
        "player": player,
        "player_business": player_biz,
        "player_business_pnl": biz_pnl,
        "player_business_valuation": biz_valuation,
        "club": club,
        "club_pl": club_pl,
        "match_result": match_result,
        "athlete": athlete,
        "athlete_statement": athlete_stmt,
        "supply_order": supply_order,
        "sponsorship_contract": club_sponsorship,
        "portfolio_roi": portfolio_roi,
        "ledger_balanced": ledger_balanced,
        "message": msg,
    }


def format_demo_report(result: dict[str, Any], lang: Language | str = Language.EN) -> str:
    club_pl = result["club_pl"]
    player = result["player"]
    biz = result["player_business"]
    roi = result["portfolio_roi"]
    lines = [
        announce("app_title", lang=lang, aria_live=AriaLive.POLITE).format_cli_line(),
        result["message"].format_cli_line(),
        announce(
            "club_pnl_summary",
            lang=lang,
            club=club_pl.club_name,
            rev=club_pl.total_revenue,
            exp=club_pl.total_expense,
            net=club_pl.net_income,
            solvent=not club_pl.is_bankrupt,
        ).format_cli_line(),
        announce(
            "player_roi_summary",
            lang=lang,
            biz=biz.name,
            owner=f"{player.name} (is_blind={player.is_blind})",
            cost=roi["total_cost"],
            gain=roi["net_gain"],
            roi=roi["roi_pct"],
        ).format_cli_line(),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_demo_report(run_acceptance_demo(Language.EN), Language.EN))
