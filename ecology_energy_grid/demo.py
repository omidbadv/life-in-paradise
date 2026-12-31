"""Section H: Acceptance City Demo.

Builds a multi-source sample city (solar, wind, hydro, gas + grid battery storage),
computes district consumption and Decimal billing, demonstrates a peak-demand surge
activating storage discharge + load management, builds and connects a brand-new
power plant to the live grid, tracks utility Decimal revenue/P&L and renewable share,
and verifies schema_version = 1 delta JSON round-trip persistence.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, Dict

from .adapters import WeatherSnapshot
from .companies import CompanyType, EnergyCompany, PowerPurchaseContract
from .consumers import ConsumerAccount, ConsumerSector
from .engine import EnergySimulationEngine
from .grid import ElectricityGrid, GridNode, TransmissionLine
from .i18n import format_aria_announcement
from .power_plants import PlantType, create_power_plant
from .storage import EnergyStorageUnit, StorageTier
from .types_and_decimal import Character, dec_str, q_money


def build_sample_city_engine() -> EnergySimulationEngine:
    """Create the multi-source fictional city 'Solara Bay'."""
    grid = ElectricityGrid(
        grid_id="grid_solara",
        name="Solara Bay Smart Grid",
        default_loss_percent="4.0000",
        spinning_reserve_ratio="0.1000",
    )
    # Topology: generation node -> substation -> consumption zones
    grid.add_node(GridNode("node_gen_main", "Main Generation Hub", "generation", "Solara Bay", Decimal("500.000"), priority=1))
    grid.add_node(GridNode("node_sub_central", "Central Substation", "substation", "Solara Bay", Decimal("500.000"), priority=1))
    grid.add_node(GridNode("zone_res", "Harbor Residential", "consumption_zone", "Solara Bay", Decimal("180.000"), priority=2))
    grid.add_node(GridNode("zone_com", "Market Commercial", "consumption_zone", "Solara Bay", Decimal("150.000"), priority=3))
    grid.add_node(GridNode("zone_ind", "East Industrial Park", "consumption_zone", "Solara Bay", Decimal("140.000"), priority=3))
    grid.add_node(GridNode("zone_med", "Solara General Hospital", "consumption_zone", "Solara Bay", Decimal("60.000"), priority=1))

    grid.add_line(TransmissionLine("line_main_sub", "node_gen_main", "node_sub_central", Decimal("450.000"), Decimal("3.5000")))
    grid.add_line(TransmissionLine("line_sub_res", "node_sub_central", "zone_res", Decimal("200.000"), Decimal("4.0000")))
    grid.add_line(TransmissionLine("line_sub_com", "node_sub_central", "zone_com", Decimal("160.000"), Decimal("4.2000")))
    grid.add_line(TransmissionLine("line_sub_ind", "node_sub_central", "zone_ind", Decimal("160.000"), Decimal("4.5000")))
    grid.add_line(TransmissionLine("line_sub_med", "node_sub_central", "zone_med", Decimal("80.000"), Decimal("2.5000")))

    engine = EnergySimulationEngine(grid=grid)

    # Sighted-by-default character
    engine.add_character(Character("char_director", "Dara", is_blind=False, preferred_locale="en", role_id="utility_director"))
    engine.add_character(Character("char_mgr_solar", "Mina", is_blind=False, preferred_locale="fa", role_id="plant_manager"))

    # Fictional energy companies
    gen_co = EnergyCompany("co_sunwind", "SunWind Generation Corp", CompanyType.GENERATION, Decimal("25000000.00"), tariff_per_kwh=Decimal("0.11"))
    util_co = EnergyCompany("co_solara_util", "Solara Metro Utility", CompanyType.DISTRIBUTION, Decimal("18000000.00"), tariff_per_kwh=Decimal("0.14"))
    gen_co.hire_staff("char_mgr_solar", "plant_manager", Decimal("9200.00"))
    util_co.hire_staff("char_director", "utility_director", Decimal("12500.00"))
    engine.add_company(gen_co)
    engine.add_company(util_co)

    # PPA contract
    engine.add_contract(PowerPurchaseContract("ppa_01", "co_sunwind", "co_solara_util", Decimal("120.000"), Decimal("58.00"), term_months=24))

    # Multi-source plants: solar, wind, hydro, gas
    engine.add_plant(create_power_plant("pl_solar_1", "Solara South PV", PlantType.SOLAR, "90", owner_company_id="co_sunwind", node_id="node_gen_main", manager_id="char_mgr_solar"))
    engine.add_plant(create_power_plant("pl_wind_1", "Breeze Ridge Wind", PlantType.WIND, "80", owner_company_id="co_sunwind", node_id="node_gen_main"))
    engine.add_plant(create_power_plant("pl_hydro_1", "Cascadia Dam", PlantType.HYDROELECTRIC, "70", owner_company_id="co_sunwind", node_id="node_gen_main"))
    engine.add_plant(create_power_plant("pl_gas_1", "Harbor Combined Gas", PlantType.GAS, "95", owner_company_id="co_sunwind", node_id="node_gen_main"))

    # Grid battery storage
    engine.add_storage(
        EnergyStorageUnit(
            storage_id="st_grid_1",
            name="Solara Grid Battery A",
            tier=StorageTier.GRID_SCALE,
            capacity_mwh=Decimal("240.000"),
            stored_mwh=Decimal("180.000"),
            max_charge_mw=Decimal("70.000"),
            max_discharge_mw=Decimal("85.000"),
            round_trip_efficiency=Decimal("0.9100"),
            maintenance_cost_monthly=Decimal("4500.00"),
        )
    )

    # District consumers across all 7 sectors
    engine.add_consumer(ConsumerAccount("c_res", "Harbor Homes", ConsumerSector.RESIDENTIAL, Decimal("55"), zone_node_id="zone_res"))
    engine.add_consumer(ConsumerAccount("c_com", "Downtown Shops", ConsumerSector.COMMERCIAL, Decimal("38"), zone_node_id="zone_com"))
    engine.add_consumer(ConsumerAccount("c_ind", "Foundry District", ConsumerSector.INDUSTRIAL, Decimal("42"), zone_node_id="zone_ind"))
    engine.add_consumer(ConsumerAccount("c_med", "Solara Hospital", ConsumerSector.HEALTHCARE, Decimal("18"), zone_node_id="zone_med"))
    engine.add_consumer(ConsumerAccount("c_uni", "Solara University", ConsumerSector.UNIVERSITY, Decimal("14"), zone_node_id="zone_com"))
    engine.add_consumer(ConsumerAccount("c_trn", "Electric Metro", ConsumerSector.ELECTRIC_TRANSIT, Decimal("16"), zone_node_id="zone_res"))
    engine.add_consumer(ConsumerAccount("c_pub", "Civic Hall", ConsumerSector.PUBLIC_BUILDINGS, Decimal("11"), zone_node_id="zone_com"))

    # Default sunny breezy spring weather via climate adapter
    engine.climate_adapter.set_snapshot(
        WeatherSnapshot(
            temperature_c=Decimal("24.0"),
            solar_irradiance_ratio=Decimal("0.88"),
            wind_speed_ms=Decimal("9.5"),
            hydro_inflow_ratio=Decimal("0.92"),
            season="spring",
            condition="sunny_breeze",
        )
    )
    engine.clean_tracker.enroll_reduction_program("Solara Green Grid Initiative", Decimal("0.08"))
    return engine


def run_acceptance_demo(locale: str = "en") -> Dict[str, Any]:
    """Execute the full acceptance city workflow and return structured results."""
    engine = build_sample_city_engine()
    baseline_state = engine.to_dict()

    # Step 1: Normal midday operation + district billing
    normal_tick = engine.simulate_hour(hour=12, surge_multiplier="1.0", locale=locale, period_label="midday_normal")
    util = engine.companies["co_solara_util"]
    total_billed = Decimal("0.00")
    for consumer in engine.consumers.values():
        demand_mwh = consumer.current_demand_mw(hour=12, weather=engine.climate_adapter.last_snapshot)
        bill = consumer.generate_bill(
            bill_id=f"bill_{consumer.consumer_id}_01",
            period_label="month_1",
            consumption_mwh=demand_mwh,
            base_tariff_per_kwh=util.tariff_per_kwh,
        )
        paid = consumer.pay_bill(bill.bill_id, payment_date="day-1")
        util.record_energy_sale(demand_mwh, tariff_per_kwh=bill.unit_rate_per_kwh)
        total_billed = q_money(total_billed + paid)
    util.record_expense(util.monthly_payroll())

    # Step 2: Peak-demand surge (hot summer evening, weaker solar/wind) activating storage + DSM
    engine.climate_adapter.set_snapshot(
        WeatherSnapshot(
            temperature_c=Decimal("37.0"),
            solar_irradiance_ratio=Decimal("0.28"),
            wind_speed_ms=Decimal("5.2"),
            hydro_inflow_ratio=Decimal("0.85"),
            season="summer",
            condition="heatwave_peak",
        )
    )
    peak_tick = engine.simulate_hour(
        hour=19,
        surge_multiplier="1.15",
        auto_load_shed_ratio="0.12",
        locale=locale,
        period_label="evening_peak_surge",
    )

    # Step 3: Build and connect a brand-new geothermal power plant to the live grid
    new_plant = create_power_plant(
        "pl_geo_new",
        "Solara North Geothermal",
        PlantType.GEOTHERMAL,
        "45",
        owner_company_id="co_sunwind",
        node_id="node_gen_main",
    )
    engine.add_plant(new_plant)
    engine.grid.nodes["node_gen_main"].capacity_mw += new_plant.capacity_mw
    new_plant_announcement = format_aria_announcement(
        "plant_connected",
        locale=locale,
        politeness="polite",
        name=new_plant.name,
        mw=str(new_plant.capacity_mw),
    )
    engine.city_adapter.emit("new_plant_connected", {"plant_id": new_plant.plant_id, "mw": str(new_plant.capacity_mw)})

    # Re-evaluate post-expansion with clean energy boost
    post_plant_tick = engine.simulate_hour(
        hour=19,
        surge_multiplier="1.05",
        auto_load_shed_ratio="0.0",
        locale=locale,
        period_label="post_new_plant",
    )

    # Step 4: schema_version = 1 delta JSON round-trip
    delta = engine.export_delta(baseline_state)
    delta_json = json.dumps(delta, ensure_ascii=False)
    restored = engine.restore_from_delta(baseline_state, json.loads(delta_json))
    delta_roundtrip_ok = (
        "pl_geo_new" in restored.plants
        and restored.to_dict()["schema_version"] == 1
        and restored.companies["co_solara_util"].revenue_total == util.revenue_total
    )

    return {
        "city": engine.grid.name,
        "normal_renewable_share_percent": normal_tick["energy_mix"]["renewable_share_percent"],
        "total_billed_decimal": dec_str(total_billed),
        "utility_pnl": util.pnl_report(),
        "peak_demand_mw": dec_str(peak_tick["grid_report"].demand_mw),
        "peak_storage_discharged_mw": dec_str(peak_tick["storage_discharged_mw"]),
        "peak_blackout_active": peak_tick["grid_report"].rolling_blackout_active,
        "new_plant_id": new_plant.plant_id,
        "new_plant_capacity_mw": dec_str(new_plant.capacity_mw),
        "new_plant_announcement": new_plant_announcement,
        "post_plant_renewable_share_percent": post_plant_tick["energy_mix"]["renewable_share_percent"],
        "post_plant_balance_mw": dec_str(post_plant_tick["grid_report"].balance_mw),
        "delta_bytes": len(delta_json.encode("utf-8")),
        "delta_roundtrip_ok": delta_roundtrip_ok,
    }


if __name__ == "__main__":
    summary = run_acceptance_demo(locale="en")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
