"""Section J: Runnable sample real estate market scenario and persistence check."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
from typing import Any

from .adapters import ConstructionDeedRef, ZoningParcelRef
from .financing import LoanType
from .models import apply_delta, compute_delta, decimal_to_str
from .npcs import MarketNPC, NPCRole
from .property_types import PropertyType
from .registry import PropertyRecord
from .state import RealEstateMarketState


def build_sample_market() -> RealEstateMarketState:
    """Create a populated Paradise City sample market with parcels, deeds, properties, NPCs, and a brokerage."""
    state = RealEstateMarketState()

    # Accounts
    state.ledger.ensure_account("player_1", Decimal("180000.00"))
    state.ledger.ensure_account("npc_seller_1", Decimal("50000.00"))
    state.ledger.ensure_account("npc_seller_2", Decimal("40000.00"))
    state.ledger.ensure_account("npc_tenant_1", Decimal("25000.00"))

    # Zoning parcels (urban_planning_zoning adapter)
    parcels = [
        ZoningParcelRef("PAR-101", "R2", "Paradise City", "Cedar Heights", Decimal("320.00"), Decimal("2.50"), ("residential",)),
        ZoningParcelRef("PAR-102", "R1", "Paradise City", "Harbor View", Decimal("450.00"), Decimal("1.20"), ("residential",)),
        ZoningParcelRef("PAR-103", "C2", "Paradise City", "Downtown Core", Decimal("210.00"), Decimal("4.00"), ("commercial", "mixed")),
    ]
    for parcel in parcels:
        state.zoning.register_parcel(parcel)

    # Properties
    p1 = PropertyRecord(
        property_id="PROP-001",
        title="Cedar Heights Modern Apartment",
        parcel_id="PAR-101",
        owner_id="npc_seller_1",
        property_type=PropertyType.APARTMENT,
        zoning="R2",
        land_area_sqm=Decimal("100.00"),
        built_area_sqm=Decimal("110.00"),
        floors=1,
        unit_count=1,
        building_age_years=4,
        amenities=["elevator", "parking", "balcony"],
        maintenance_state="excellent",
        city="Paradise City",
        district="Cedar Heights",
        address="14 Cedar Lane, Unit 4B",
        appraised_value=Decimal("250000.00"),
        sale_price=Decimal("260000.00"),
        monthly_rent=Decimal("1350.00"),
        listed_for_sale=True,
        deed_id="DEED-INIT-001",
        occupancy_certificate_id="OCC-1001",
    )
    p2 = PropertyRecord(
        property_id="PROP-002",
        title="Harbor View Detached Villa",
        parcel_id="PAR-102",
        owner_id="npc_seller_2",
        property_type=PropertyType.DETACHED_VILLA,
        zoning="R1",
        land_area_sqm=Decimal("450.00"),
        built_area_sqm=Decimal("180.00"),
        floors=2,
        unit_count=1,
        building_age_years=8,
        amenities=["garden", "pool", "garage"],
        maintenance_state="good",
        city="Paradise City",
        district="Harbor View",
        address="88 Marina Drive",
        appraised_value=Decimal("320000.00"),
        sale_price=Decimal("310000.00"),
        monthly_rent=Decimal("1600.00"),
        listed_for_sale=True,
        deed_id="DEED-INIT-002",
        occupancy_certificate_id="OCC-1002",
    )
    p3 = PropertyRecord(
        property_id="PROP-003",
        title="Downtown Retail Shop",
        parcel_id="PAR-103",
        owner_id="npc_seller_1",
        property_type=PropertyType.SHOP_RETAIL,
        zoning="C2",
        land_area_sqm=Decimal("90.00"),
        built_area_sqm=Decimal("90.00"),
        floors=1,
        unit_count=1,
        building_age_years=6,
        amenities=["street_front", "storage"],
        maintenance_state="good",
        city="Paradise City",
        district="Downtown Core",
        address="102 Market Blvd",
        appraised_value=Decimal("350000.00"),
        sale_price=Decimal("355000.00"),
        monthly_rent=Decimal("2650.00"),
        listed_for_sale=True,
        deed_id="DEED-INIT-003",
        occupancy_certificate_id="OCC-1003",
    )
    for prop in (p1, p2, p3):
        state.registry.add(prop)
        state.construction.record_deed(
            ConstructionDeedRef(
                deed_id=prop.deed_id or "",
                property_id=prop.property_id,
                parcel_id=prop.parcel_id,
                owner_id=prop.owner_id,
                occupancy_certificate_id=prop.occupancy_certificate_id,
                occupancy_status="issued",
            )
        )

    # Independent NPCs (all sighted by default: is_blind=False)
    state.npcs.register_npc(MarketNPC("npc_seller_1", "Sara Ahmadi", NPCRole.SELLER, Decimal("50000.00"), "Cedar Heights"))
    state.npcs.register_npc(MarketNPC("npc_seller_2", "Reza Karimi", NPCRole.SELLER, Decimal("40000.00"), "Harbor View"))
    state.npcs.register_npc(MarketNPC("npc_buyer_1", "Mina Moradi", NPCRole.BUYER, Decimal("400000.00"), "Harbor View"))
    state.npcs.register_npc(MarketNPC("npc_tenant_1", "Kaveh Nouri", NPCRole.TENANT, Decimal("25000.00"), "Cedar Heights"))

    # Sample brokerage
    office = state.brokerages.create_office("Paradise Realty", "npc_seller_1", "Paradise City")
    state.brokerages.hire_agent(office.office_id, "Niloofar Rad", commission_split_rate="0.5000")
    return state


def run_demo() -> dict[str, Any]:
    """Run the full end-to-end sample workflow and return a structured summary."""
    state = build_sample_market()
    baseline = state.to_dict()

    # 1. Player searches, inspects, negotiates, buys PROP-001 with mortgage
    matches = state.sales.search_properties(city="Paradise City", district="Cedar Heights")
    assert len(matches) == 1
    target = matches[0]
    state.sales.inspect_property(target.property_id)
    state.sales.schedule_viewing(target.property_id, "player_1", "2026-12-31T10:00:00Z")

    offer = state.sales.submit_offer(target.property_id, "player_1", Decimal("245000.00"))
    state.sales.counter_offer(offer.offer_id, target.owner_id, Decimal("250000.00"))
    state.sales.accept_offer(offer.offer_id, "player_1")

    loan = state.financing.originate_loan(
        borrower_id="player_1",
        property_id=target.property_id,
        loan_type=LoanType.HOME_MORTGAGE,
        property_price=Decimal("250000.00"),
        down_payment=Decimal("75000.00"),
        annual_interest_rate="0.0650",
        term_months=240,
        monthly_income=Decimal("9000.00"),
    )
    contract = state.sales.sign_and_settle(offer.offer_id)

    # 2. Register investment position, lease out, collect rent, pay maintenance & installment
    state.investments.register_position(target.property_id, "player_1", contract.total_buyer_cost)
    state.rentals.list_for_rent(target.property_id, "player_1", Decimal("1450.00"))
    lease = state.rentals.sign_lease(target.property_id, "npc_tenant_1", term_months=12)
    rent_receipt = state.rentals.pay_rent(lease.lease_id)
    state.investments.record_rental_income(target.property_id, rent_receipt["rent_paid"])
    maintenance_paid = state.investments.pay_recurring_maintenance(target.property_id, months=1)
    installment_receipt = state.financing.pay_installment(loan.loan_id)

    # 3. Autonomous NPC-to-NPC transaction
    npc_trades = state.npcs.run_autonomous_tick(max_trades=2)

    # 4. Verify delta JSON persistence round-trip
    delta = compute_delta(baseline, state.to_dict())
    rebuilt_from_delta = RealEstateMarketState.from_dict(apply_delta(baseline, delta))
    with tempfile.TemporaryDirectory() as tmpdir:
        save_path = Path(tmpdir) / "market_state.json"
        state.save_json(save_path)
        reloaded = RealEstateMarketState.load_json(save_path)

    player_balance = state.ledger.get_balance("player_1")
    portfolio = state.investments.get_portfolio_summary("player_1")

    return {
        "purchased_property": target.property_id,
        "contract_id": contract.contract_id,
        "loan_id": loan.loan_id,
        "lease_id": lease.lease_id,
        "rent_collected": decimal_to_str(rent_receipt["total_paid"]),
        "maintenance_paid": decimal_to_str(maintenance_paid),
        "installment_paid": decimal_to_str(installment_receipt["total_paid"]),
        "player_balance": decimal_to_str(player_balance),
        "portfolio": portfolio,
        "npc_trades": npc_trades,
        "market_index": str(state.pricing.market_index),
        "delta_verified": rebuilt_from_delta.to_dict() == reloaded.to_dict(),
    }


if __name__ == "__main__":
    summary = run_demo()
    for key, value in summary.items():
        print(f"{key}: {value}")
