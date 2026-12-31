"""Section I — Acceptance City Demo ("Solstice Harbor").

Runs an end-to-end simulation tying together Sections A–H:
- Generates household & commercial waste across districts
- Dispatches trucks along routes honoring capacity limits & special pickup
- Processes materials through the 7 recycling plant types into the warehouse
- Reuses recycled feedstock in manufacturing, construction, and food/agriculture,
  lowering virgin raw-material cost (exact Decimal arithmetic)
- Repairs & harvests appliances/equipment in Reuse & Repair facilities
- Computes environmental indicators & monthly report
- Updates NPC citizen behavior and education programs
- Supports schema_version = 1 full and delta JSON save/load round-trip.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .circular_economy import CircularEconomyEngine, FeedstockSupplyContract
from .collection import (
    CollectionRoute,
    CollectionTruck,
    DropOffCenter,
    MunicipalContract,
    NeighborhoodBin,
    SpecialPickupRequest,
    WasteAuthority,
)
from .companies import WasteMarket
from .core import (
    AriaAnnouncement,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    kg,
    money,
    serialize_with_schema,
    validate_schema,
)
from .indicators import EnvironmentalIndicatorEngine, EnvironmentalMetrics
from .npc_behavior import CitizenBehaviorSimulator
from .recycling_plants import RecyclingNetwork
from .reuse_repair import RepairableItem, ReuseRepairNetwork
from .waste_types import WasteCatalog


@dataclass
class CitySimulationState:
    """Top-level aggregate state for Package 04."""

    city_name: str
    day_label: str
    catalog: WasteCatalog
    authority: WasteAuthority
    recycling: RecyclingNetwork
    circular: CircularEconomyEngine
    market: WasteMarket
    repair: ReuseRepairNetwork
    indicators: EnvironmentalIndicatorEngine
    citizens: CitizenBehaviorSimulator
    latest_metrics: EnvironmentalMetrics | None = None
    adapter_events: List[Dict[str, object]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "city_name": self.city_name,
                "day_label": self.day_label,
                "catalog": self.catalog.to_dict(),
                "authority": self.authority.to_dict(),
                "recycling": self.recycling.to_dict(),
                "circular": self.circular.to_dict(),
                "market": self.market.to_dict(),
                "repair": self.repair.to_dict(),
                "citizens": self.citizens.to_dict(),
                "latest_metrics": self.latest_metrics.to_dict() if self.latest_metrics else None,
                "adapter_events": list(self.adapter_events),
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CitySimulationState":
        validate_schema(data, SCHEMA_VERSION)
        latest = (
            EnvironmentalMetrics.from_dict(data["latest_metrics"])  # type: ignore[arg-type]
            if data.get("latest_metrics") is not None
            else None
        )
        return cls(
            city_name=str(data["city_name"]),
            day_label=str(data["day_label"]),
            catalog=WasteCatalog.from_dict(data["catalog"]),  # type: ignore[arg-type]
            authority=WasteAuthority.from_dict(data["authority"]),  # type: ignore[arg-type]
            recycling=RecyclingNetwork.from_dict(data["recycling"]),  # type: ignore[arg-type]
            circular=CircularEconomyEngine.from_dict(data["circular"]),  # type: ignore[arg-type]
            market=WasteMarket.from_dict(data["market"]),  # type: ignore[arg-type]
            repair=ReuseRepairNetwork.from_dict(data["repair"]),  # type: ignore[arg-type]
            indicators=EnvironmentalIndicatorEngine(),
            citizens=CitizenBehaviorSimulator.from_dict(data["citizens"]),  # type: ignore[arg-type]
            latest_metrics=latest,
            adapter_events=list(data.get("adapter_events", [])),  # type: ignore[arg-type]
        )


def build_solstice_harbor_state() -> CitySimulationState:
    """Create the fictional Solstice Harbor initial city state."""
    catalog = WasteCatalog()
    authority = WasteAuthority("Solstice Harbor Civic Waste Authority")

    # Neighborhood bins (household + commercial)
    authority.add_bin(NeighborhoodBin("bin_c_paper", "central", "paper_cardboard", Decimal("900.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_c_plastic", "central", "plastic", Decimal("700.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_c_organic", "central", "organic", Decimal("1200.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_h_glass", "harbor", "glass", Decimal("800.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_h_metal", "harbor", "metals", Decimal("800.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_h_comm", "harbor", "commercial", Decimal("1500.000"), source_separated=False))
    authority.add_bin(NeighborhoodBin("bin_o_ewaste", "old_quarter", "electronic", Decimal("400.000"), source_separated=True))
    authority.add_bin(NeighborhoodBin("bin_o_resid", "old_quarter", "non_recyclable", Decimal("600.000"), source_separated=False))

    # Drop-off center
    authority.add_dropoff_center(
        DropOffCenter(
            center_id="drop_01",
            name_en="Harbor Civic Drop-Off Hub",
            name_fa="مرکز تحویل پسماند هاربر",
            district="harbor",
            accepted_codes=["electronic", "paper_cardboard", "plastic", "glass", "metals", "textiles"],
            capacity_kg=Decimal("5000.000"),
        )
    )

    # Trucks
    authority.add_truck(CollectionTruck("trk_01", "central", Decimal("3500.000"), Decimal("20.000"), Decimal("85.00")))
    authority.add_truck(CollectionTruck("trk_02", "harbor", Decimal("4000.000"), Decimal("22.000"), Decimal("92.00")))
    authority.add_truck(CollectionTruck("trk_03", "old_quarter", Decimal("2500.000"), Decimal("14.000"), Decimal("74.00")))

    # Routes
    authority.add_route(CollectionRoute("rt_central", "central", ["bin_c_paper", "bin_c_plastic", "bin_c_organic"], ["Mon", "Wed", "Fri"], Decimal("14.20"), commercial_stops=6))
    authority.add_route(CollectionRoute("rt_harbor", "harbor", ["bin_h_glass", "bin_h_metal", "bin_h_comm"], ["Mon", "Thu"], Decimal("18.50"), commercial_stops=11))
    authority.add_route(CollectionRoute("rt_old", "old_quarter", ["bin_o_ewaste", "bin_o_resid"], ["Mon", "Fri"], Decimal("9.80"), commercial_stops=3))

    # Municipal contract
    authority.add_contract(MunicipalContract("mun_01", "HarborLine Civic Haulers", "central", Decimal("28500.00"), Decimal("94.00")))
    authority.add_contract(MunicipalContract("mun_02", "HarborLine Civic Haulers", "harbor", Decimal("24200.00"), Decimal("91.50")))

    # Recycling, Circular, Market, Repair, Citizens
    recycling = RecyclingNetwork()
    circular = CircularEconomyEngine()
    circular.add_supply_contract(
        FeedstockSupplyContract("fc_paper", "Northwind Packaging Co.", "supply_chain", "paper", Decimal("5000.000"), Decimal("0.90"))
    )
    circular.add_supply_contract(
        FeedstockSupplyContract("fc_plastic", "Bayline Molders Ltd.", "supply_chain", "plastic", Decimal("3000.000"), Decimal("1.15"))
    )
    circular.add_supply_contract(
        FeedstockSupplyContract("fc_glass", "HarborCrete Construction", "construction", "glass", Decimal("3500.000"), Decimal("0.56"))
    )
    circular.add_supply_contract(
        FeedstockSupplyContract("fc_metal", "Ironbridge Fabrication", "supply_chain", "metal", Decimal("3000.000"), Decimal("2.40"))
    )
    circular.add_supply_contract(
        FeedstockSupplyContract("fc_compost", "Solstice Valley Growers", "food_agriculture", "compost", Decimal("4000.000"), Decimal("0.28"))
    )

    market = WasteMarket()
    repair = ReuseRepairNetwork()
    repair.register_item(
        RepairableItem("itm_fridge_01", "appliance", "Refurbished Eco Fridge", "یخچال بازسازی‌شده", Decimal("62.000"), Decimal("95.00"), Decimal("240.00"))
    )
    repair.register_item(
        RepairableItem("itm_laptop_01", "electronics", "Civic Laptop Unit", "لپ‌تاپ اداری بازسازی‌شده", Decimal("2.400"), Decimal("70.00"), Decimal("195.00"))
    )
    repair.register_item(
        RepairableItem("itm_motor_01", "equipment", "Worn Industrial Motor", "موتور صنعتی فرسوده", Decimal("48.000"), Decimal("180.00"), Decimal("150.00"))
    )

    citizens = CitizenBehaviorSimulator()
    state = CitySimulationState(
        city_name="Solstice Harbor",
        day_label="2026-12-Mon",
        catalog=catalog,
        authority=authority,
        recycling=recycling,
        circular=circular,
        market=market,
        repair=repair,
        indicators=EnvironmentalIndicatorEngine(),
        citizens=citizens,
    )

    # Wire adapter hooks
    for domain in ("supply_chain", "construction", "food_agriculture", "urban_cleanliness"):
        def _make_hook(dom: str):
            def _hook(payload: Dict[str, object]) -> None:
                state.adapter_events.append({"domain": dom, "payload": payload})
            return _hook
        state.circular.register_hook(domain, _make_hook(domain))

    return state


def run_acceptance_demo() -> Dict[str, object]:
    """Execute the full Solstice Harbor acceptance demo and verify delta JSON round-trip."""
    state = build_solstice_harbor_state()
    baseline_snapshot = state.to_dict()

    # 1. Generate household & commercial waste into bins
    deposits = {
        "bin_c_paper": Decimal("680.000"),
        "bin_c_plastic": Decimal("440.000"),
        "bin_c_organic": Decimal("820.000"),
        "bin_h_glass": Decimal("510.000"),
        "bin_h_metal": Decimal("390.000"),
        "bin_h_comm": Decimal("920.000"),
        "bin_o_ewaste": Decimal("145.000"),
        "bin_o_resid": Decimal("310.000"),
    }
    for bin_id, amount in deposits.items():
        state.authority.bins[bin_id].deposit(amount)

    # Add a special pickup request
    state.authority.request_special_pickup(
        SpecialPickupRequest("sp_01", "central", "construction", Decimal("600.000"), Decimal("145.00"))
    )

    # 2. Trucks collect along routes
    r1 = state.authority.collect_route("rt_central", "trk_01", "Mon", state.catalog)
    r2 = state.authority.collect_route("rt_harbor", "trk_02", "Mon", state.catalog)
    r3 = state.authority.collect_route("rt_old", "trk_03", "Mon", state.catalog)
    sp_collected = state.authority.fulfill_special_pickup("sp_01", "trk_02", "Mon", state.catalog)

    collected_by_cat: Dict[str, Decimal] = {}
    for route_res in (r1, r2, r3):
        for cat_code, amount in route_res["by_category"].items():  # type: ignore[union-attr]
            collected_by_cat[cat_code] = kg(collected_by_cat.get(cat_code, Decimal("0.000")) + amount)

    # 3. Circular economy loop: collected materials -> sorting -> recycling -> factory reuse
    state.circular.run_cycle(state.recycling, "paper", collected_by_cat.get("paper_cardboard", Decimal("0")) + Decimal("200.000"), Decimal("0.92"), contract_id="fc_paper")
    state.circular.run_cycle(state.recycling, "plastic", collected_by_cat.get("plastic", Decimal("0")), Decimal("0.88"), contract_id="fc_plastic")
    state.circular.run_cycle(state.recycling, "glass", collected_by_cat.get("glass", Decimal("0")), Decimal("0.94"), contract_id="fc_glass")
    state.circular.run_cycle(state.recycling, "metal", collected_by_cat.get("metals", Decimal("0")), Decimal("0.95"), contract_id="fc_metal")
    state.circular.run_cycle(state.recycling, "ewaste", collected_by_cat.get("electronic", Decimal("0")), Decimal("0.85"), sector="supply_chain")
    state.circular.run_cycle(state.recycling, "organic_processing", collected_by_cat.get("organic", Decimal("0")), Decimal("0.90"), sector="food_agriculture")
    state.circular.run_cycle(state.recycling, "compost", Decimal("450.000"), Decimal("0.95"), contract_id="fc_compost")

    # 4. Reuse & repair
    state.repair.repair_and_resell("itm_fridge_01")
    state.repair.repair_and_resell("itm_laptop_01")
    state.repair.harvest_parts("itm_motor_01", Decimal("0.65"))

    # 5. Monthly company settlement
    for comp in state.market.companies.values():
        comp.settle_monthly_cycle(Decimal("120.00"), Decimal("210.00"))

    # 6. Environmental indicators
    total_generated = kg(sum(deposits.values(), Decimal("0.000")) + sp_collected + Decimal("450.000"))
    total_collected = kg(sum((l.collected_kg for l in state.authority.logs), Decimal("0.000")))
    source_sep_kg = kg(sum((l.collected_kg for l in state.authority.logs if l.source_separated), Decimal("0.000")))
    circ_totals = state.circular.totals()
    repair_summary = state.repair.summary()

    district_gen = {
        "central": kg(deposits["bin_c_paper"] + deposits["bin_c_plastic"] + deposits["bin_c_organic"] + sp_collected),
        "harbor": kg(deposits["bin_h_glass"] + deposits["bin_h_metal"] + deposits["bin_h_comm"]),
        "old_quarter": kg(deposits["bin_o_ewaste"] + deposits["bin_o_resid"]),
    }
    district_backlogs = {
        d: kg(sum((b.current_kg for b in state.authority.bins.values() if b.district == d), Decimal("0.000")))
        for d in district_gen
    }

    metrics = state.indicators.compute(
        period_label="2026-12",
        total_generated_kg=total_generated,
        total_collected_kg=total_collected,
        source_separated_kg=source_sep_kg,
        recycled_output_kg=circ_totals["total_reused_kg"],
        repair_diverted_kg=repair_summary["total_waste_diverted_kg"],
        processing_capacity_kg=state.recycling.total_daily_capacity_kg(),
        district_backlogs_kg=district_backlogs,
        district_generated_kg=district_gen,
    )
    state.latest_metrics = metrics
    adapter_snapshot = state.circular.export_adapter_snapshot(metrics.city_cleanliness_index)

    # 7. NPC behavior reactions & education program
    edu_ann = state.citizens.run_education_program("harbor", Decimal("1.00"))
    for district, idx in metrics.district_cleanliness_indices.items():
        state.citizens.evaluate_service_reaction(district, idx)

    # 8. Delta JSON round-trip
    final_snapshot = state.to_dict()
    delta = compute_delta(baseline_snapshot, final_snapshot)
    reconstructed = apply_delta(baseline_snapshot, delta)
    round_trip_ok = reconstructed == final_snapshot

    total_collection_cost = money(sum((l.collection_cost for l in state.authority.logs), Decimal("0.00")))

    return {
        "state": state,
        "metrics": metrics,
        "circular_totals": circ_totals,
        "repair_summary": repair_summary,
        "adapter_snapshot": adapter_snapshot,
        "total_collection_cost": total_collection_cost,
        "total_plant_operating_cost": state.recycling.total_operating_cost(),
        "education_announcement": edu_ann,
        "delta": delta,
        "delta_round_trip_ok": round_trip_ok,
    }
