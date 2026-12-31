"""Section K: Full End-to-End Acceptance Scenario.

Lifecycle executed end-to-end:
1. Player buys land parcel (with autonomous NPC developers/traders active concurrently)
2. Obtains building permit
3. Hires architect & contractor (founds construction company)
4. Procures materials
5. Builds project to 100% completion
6. Receives occupancy certificate & deed
7. Sells or leases asset
8. Updates ecosystem bridge, complexes, hospitality, and missions
9. Saves full state + delta JSON and reloads cleanly with zero data loss
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List

from .adapters import ParcelRecord, UrbanPlatformAdapters
from .assets import AssetPortfolio, PropertyAsset
from .business_types import PropertyBusinessInstance
from .company_founding import CompanyProject, ConstructionCompany, TenderOffer
from .complexes import ComplexUnit, LargeComplex
from .ecosystem_bridge import EcosystemBridge
from .guards import IntegrityGuards
from .hospitality import HospitalityProperty, HotelRoom
from .i18n import CharacterProfile
from .missions import MissionTracker
from .persistence import SCHEMA_VERSION, apply_delta, compute_delta, dumps_json, loads_json, quantize_money


@dataclass
class ScenarioResult:
    adapters: UrbanPlatformAdapters
    company: ConstructionCompany
    businesses: List[PropertyBusinessInstance]
    complex_obj: LargeComplex
    hotel: HospitalityProperty
    portfolio: AssetPortfolio
    ecosystem: EcosystemBridge
    missions: MissionTracker
    guards: IntegrityGuards
    player: CharacterProfile
    npc_trades_completed: int
    player_sale_price: Decimal
    delta_keys_changed: int
    roundtrip_verified: bool

    def to_full_state(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "adapters": self.adapters.to_dict(),
            "company": self.company.to_dict(),
            "businesses": [b.to_dict() for b in self.businesses],
            "complex": self.complex_obj.to_dict(),
            "hotel": self.hotel.to_dict(),
            "portfolio": self.portfolio.to_dict(),
            "ecosystem": self.ecosystem.to_dict(),
            "missions": self.missions.to_dict(),
            "guards": self.guards.to_dict(),
            "player": {
                "character_id": self.player.character_id,
                "name": self.player.name,
                "is_blind": self.player.is_blind,
                "preferred_locale": self.player.preferred_locale,
            },
        }


def run_acceptance_scenario() -> ScenarioResult:
    player = CharacterProfile(character_id="player_01", name="Omid", is_blind=False, preferred_locale="en")
    adapters = UrbanPlatformAdapters()
    guards = IntegrityGuards()
    ecosystem = EcosystemBridge()
    missions = MissionTracker()
    portfolio = AssetPortfolio()

    assert adapters.market and adapters.architecture and adapters.municipal

    # Register baseline city parcels across districts/zones
    seed_parcels = [
        ParcelRecord("P-1001", "Downtown", "mixed_use", Decimal("600.00"), Decimal("180000.00"), development_tier="standard"),
        ParcelRecord("P-1002", "Harbor", "hospitality", Decimal("900.00"), Decimal("320000.00"), development_tier="developing"),
        ParcelRecord("P-1003", "Eastside", "residential", Decimal("450.00"), Decimal("95000.00"), development_tier="underserved"),
        ParcelRecord("P-1004", "Westpark", "commercial", Decimal("750.00"), Decimal("240000.00"), development_tier="standard"),
        ParcelRecord("P-1005", "Northgate", "residential", Decimal("500.00"), Decimal("110000.00"), development_tier="standard"),
        ParcelRecord("P-1006", "Midtown", "industrial", Decimal("1200.00"), Decimal("210000.00"), development_tier="standard"),
    ]
    for p in seed_parcels:
        adapters.planning.register_parcel(p)

    # 1. Player buys parcel P-1001
    player_parcel_id = "P-1001"
    buy_price = Decimal("180000.00")
    guards.record_trade("TRD-PLAYER-001")
    deed_buy = adapters.market.transfer_ownership(player_parcel_id, None, player.character_id, buy_price)
    guards.set_owner(player_parcel_id, player.character_id)
    ecosystem.link_ownership_to_asset_ledger(player_parcel_id)
    missions.advance("m01_first_land")
    missions.claim_reward("m01_first_land")

    # Autonomous NPC developers/traders acting concurrently
    npc_trades = 0
    for idx, (pid, npc_id, price) in enumerate([
        ("P-1004", "npc_dev_alpha", Decimal("245000.00")),
        ("P-1005", "npc_trader_beta", Decimal("115000.00")),
        ("P-1006", "npc_builder_gamma", Decimal("218000.00")),
    ], start=1):
        guards.record_trade(f"TRD-NPC-{idx:03d}")
        adapters.market.transfer_ownership(pid, None, npc_id, price)
        guards.set_owner(pid, npc_id)
        adapters.market.record_listing(pid, npc_id, price * Decimal("1.08"), listing_type="sale")
        npc_trades += 1

    # 2. Obtain building permit
    permit_id = adapters.planning.issue_permit(player_parcel_id, player.character_id)
    guards.check_permit(player_parcel_id, True)
    missions.advance("m04_first_permit")

    # 3. Found construction company, hire architect & contractor/staff
    company = ConstructionCompany(
        company_id="CO-001",
        name="Paradise Urban Builders",
        owner_id=player.character_id,
        specialization="mixed_use",
        hq_office="100 Main Blvd",
        initial_capital=Decimal("1500000.00"),
    )
    company.register_in_economy("BANK-001")
    company.obtain_license("LIC-001", Decimal("5000.00"))
    company.lease_office("100 Main Blvd, Suite 4B", Decimal("3200.00"))
    company.hire_staff("STF-01", "Sara", "manager", Decimal("4500.00"))
    company.hire_staff("STF-02", "Reza", "engineer", Decimal("3800.00"))
    company.hire_staff("STF-03", "Mina", "architect", Decimal("4200.00"))
    company.purchase_equipment("EQ-01", "Tower Crane", Decimal("85000.00"))
    ecosystem.link_construction_to_hiring("PRJ-001", 3)
    missions.advance("m05_first_contractor")
    missions.advance("m09_found_construction_co")

    # Commission architectural design
    adapters.architecture.commission_design(player_parcel_id, "STF-03", Decimal("18000.00"), style="modern")

    # Receive & win a commercial tender
    tender = TenderOffer(
        tender_id="TND-001",
        title="Civic Plaza Upgrade",
        issuer="Municipality",
        budget_cap=Decimal("400000.00"),
        contract_type="public_works",
    )
    company.receive_tender(tender)
    company.submit_bid("TND-001", Decimal("360000.00"))
    company.award_tender("TND-001")

    # 4. Procure materials
    materials_bundle = {"cement": 200, "steel_beams": 80, "glass_panels": 120}
    material_cost = adapters.construction.procure_materials("PRJ-001", materials_bundle, Decimal("120.00"))
    ecosystem.link_materials_to_goods_market(material_cost)

    # 5. Start & complete construction project
    proj = CompanyProject(
        project_id="PRJ-001",
        name="Paradise Mixed-Use Residence",
        parcel_id=player_parcel_id,
        contract_value=Decimal("420000.00"),
        estimated_cost=Decimal("260000.00"),
        delivery_date="2027-04-15",
        assigned_staff_ids=["STF-01", "STF-02", "STF-03"],
        material_stock=dict(materials_bundle),
    )
    company.start_project(proj)
    guards.register_contract(player_parcel_id, "active_construction")
    ecosystem.link_project_to_banking("PRJ-001", Decimal("200000.00"))
    company.advance_project("PRJ-001", Decimal("60.00"), Decimal("140000.00"))
    company.advance_project("PRJ-001", Decimal("40.00"), Decimal("110000.00"))
    guards.release_contract(player_parcel_id, "active_construction")
    adapters.construction.register_project("PRJ-001", player_parcel_id, company.company_id, Decimal("260000.00"))
    adapters.construction.update_project_progress("PRJ-001", Decimal("100.00"))
    missions.advance("m02_first_house")

    # 6. Issue occupancy certificate & verify deed
    occ_cert = adapters.municipal.issue_occupancy_certificate(player_parcel_id, "PRJ-001")
    assert occ_cert.startswith("OCC-")
    ecosystem.link_building_to_utilities(adapters, "BLD-1001", Decimal("125.50"), Decimal("48.00"))

    # Add completed building to player asset portfolio
    asset = PropertyAsset(
        asset_id="AST-001",
        parcel_id=player_parcel_id,
        name="Paradise Mixed-Use Residence",
        property_type="commercial",
        owner_id=player.character_id,
        appraised_value=Decimal("480000.00"),
        monthly_rental_income=Decimal("6500.00"),
        monthly_maintenance_cost=Decimal("900.00"),
        contract_id="LSE-001",
        contract_end_date="2027-01-20",
        next_payment_due_date="2027-01-05",
    )
    portfolio.add_asset(asset)
    ecosystem.link_rental_to_cashflow(asset.monthly_rental_income)

    # Snapshot before sale for delta diff test
    pre_sale_state = {
        "portfolio": portfolio.to_dict(),
        "adapters": adapters.to_dict(),
    }

    # 7. Lease & Sell/Transfer final deed cleanly
    sale_price = Decimal("520000.00")
    guards.record_trade("TRD-PLAYER-SELL-001")
    guards.check_economic_growth(Decimal("480000.00"), sale_price, "asset_sale")
    deed_sell = adapters.market.transfer_ownership(player_parcel_id, player.character_id, "buyer_corp_01", sale_price)
    assert deed_sell != deed_buy
    guards.set_owner(player_parcel_id, "buyer_corp_01", expected_previous=player.character_id)
    portfolio.sell_asset("AST-001", "buyer_corp_01", sale_price)

    post_sale_state = {
        "portfolio": portfolio.to_dict(),
        "adapters": adapters.to_dict(),
    }
    delta = compute_delta(pre_sale_state, post_sale_state)
    rebuilt_after_delta = apply_delta(pre_sale_state, delta)
    assert rebuilt_after_delta["portfolio"]["assets"]["AST-001"]["owner_id"] == "buyer_corp_01"

    # Populate Business Types, Complex & Hospitality examples for complete integration
    businesses = [
        PropertyBusinessInstance("BIZ-01", "brokerage", "Paradise Realty", player.character_id, Decimal("50000.00")),
        PropertyBusinessInstance("BIZ-02", "architecture", "Paradise Architects", player.character_id, Decimal("90000.00")),
    ]

    complex_obj = LargeComplex(
        complex_id="CPX-001",
        name="Emerald Mall & Residences",
        complex_type="shopping_mall",
        district="Downtown",
        manager_id="STF-01",
        staff_ids=["STF-01", "STF-02"],
    )
    complex_obj.add_unit(ComplexUnit("U-1", "shop", Decimal("85.00"), Decimal("4200.00"), owner_id=player.character_id))
    complex_obj.add_unit(ComplexUnit("U-2", "shop", Decimal("95.00"), Decimal("4800.00"), owner_id=player.character_id))
    complex_obj.assign_tenant("U-1", "tenant_retail_1")
    complex_obj.record_shared_expense(Decimal("1100.00"))
    complex_obj.add_maintenance_service("HVAC Service", Decimal("450.00"))
    ecosystem.link_mall_to_retail("CPX-001", 2)
    ecosystem.link_complex_to_population_transit(adapters, "CPX-001", 120, 85)

    hotel = HospitalityProperty(
        property_id="HTL-001",
        name="Harbor Grand Hotel",
        hotel_type="luxury_hotel",
        district="Harbor",
        is_peak_season=True,
    )
    hotel.add_room(HotelRoom("R-101", "suite", 3, Decimal("220.00")))
    hotel.add_room(HotelRoom("R-102", "deluxe", 2, Decimal("140.00")))
    res = hotel.book_room("R-101", "Guest Amir", 2, 3)
    hotel.check_in(res.reservation_id)
    hotel.check_out(res.reservation_id, satisfaction_score=Decimal("4.80"))
    hotel.complete_housekeeping("R-101")
    hotel.record_restaurant_sale(Decimal("380.00"))
    ecosystem.link_hotel_to_tourism("HTL-001", 2)

    # Full JSON save/reload verification (zero data loss)
    result = ScenarioResult(
        adapters=adapters,
        company=company,
        businesses=businesses,
        complex_obj=complex_obj,
        hotel=hotel,
        portfolio=portfolio,
        ecosystem=ecosystem,
        missions=missions,
        guards=guards,
        player=player,
        npc_trades_completed=npc_trades,
        player_sale_price=quantize_money(sale_price),
        delta_keys_changed=len(delta.get("changes", {})),
        roundtrip_verified=False,
    )
    encoded = dumps_json(result.to_full_state())
    decoded = loads_json(encoded)

    # Verify lossless round-trip across key modules
    reloaded_company = ConstructionCompany.from_dict(decoded["company"])
    reloaded_complex = LargeComplex.from_dict(decoded["complex"])
    reloaded_hotel = HospitalityProperty.from_dict(decoded["hotel"])
    reloaded_portfolio = AssetPortfolio.from_dict(decoded["portfolio"])
    reloaded_missions = MissionTracker.from_dict(decoded["missions"])
    reloaded_guards = IntegrityGuards.from_dict(decoded["guards"])

    assert reloaded_company.bank_balance == company.bank_balance
    assert reloaded_complex.monthly_rental_income() == complex_obj.monthly_rental_income()
    assert reloaded_hotel.total_revenue == hotel.total_revenue
    assert reloaded_portfolio.assets["AST-001"].appraised_value == sale_price
    assert reloaded_missions.completed_count() == missions.completed_count()
    assert len(reloaded_guards.executed_trade_ids) == len(guards.executed_trade_ids)
    assert permit_id.startswith("PRM-")

    result.roundtrip_verified = True
    return result
