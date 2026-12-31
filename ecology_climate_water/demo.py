"""Section H: Cascading drought acceptance scenario & schema_version=1 delta JSON round-trip."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .schema import LocalizedText, dumps_canonical_json, loads_canonical_json
from .simulation import EcologyClimateWaterSimulation


def run_drought_cascade_demo(days: int = 12, region_id: str = "marj_basin") -> Dict[str, Any]:
    """Execute the complete cascading drought acceptance scenario.

    Chain verified:
    1. Trigger fictional drought in Marj Basin.
    2. Lower river, reservoir, dam, and deep aquifer levels over multi-day progression.
    3. Reduce crop yields in the affected region.
    4. Spike Decimal crop prices coupled to water shortage and yield loss.
    5. Trigger urban water authority shortage policies, surcharge, and assertive alerts.
    6. Persist and restore exact state through schema_version=1 delta JSON round-trip.
    """
    sim = EcologyClimateWaterSimulation()
    base_state = sim.to_dict()

    river_before = sim.water_resources.bodies["zayandeh_marj_river"].current_level_ml
    dam_before = sim.water_resources.bodies["golestan_dam"].current_level_ml
    aquifer_before = sim.water_resources.bodies["marj_deep_aquifer"].current_level_ml
    wheat_yield_before = sim.agriculture.crops["golden_wheat"].yield_index_pct
    wheat_price_before = sim.agriculture.crops["golden_wheat"].current_price_per_kg
    tariff_before = sim.urban_water.effective_tariff_per_m3()

    drought_alert = sim.trigger_weather_event(
        event_type="drought",
        region_id=region_id,
        duration_days=days + 4,
        severity=5,
        notes=LocalizedText(
            en="Severe fictional dry-ridge anomaly across Marj Basin.",
            fa="ناهنجاری شدید خشک‌سالی تخیلی در حوضه مرج.",
        ),
    )

    for _ in range(days):
        sim.advance_day()

    # Demonstrate urban billing & pipe repair workflow in Decimal
    bill = sim.urban_water.record_district_consumption("Central Plaza", Decimal("250.00"))
    sim.urban_water.open_pipe_repair("rep-001", "Garden Quarter", Decimal("6.50"), Decimal("4200.00"))
    sim.urban_water.complete_pipe_repair("rep-001")

    # Delta JSON round-trip verification
    delta = sim.diff_from(base_state)
    delta_json = dumps_canonical_json(delta)
    parsed_delta = loads_canonical_json(delta_json)
    restored = EcologyClimateWaterSimulation.restore_from_delta(base_state, parsed_delta)

    assert restored.to_dict() == sim.to_dict(), "Delta JSON round-trip mismatch!"

    river_after = restored.water_resources.bodies["zayandeh_marj_river"].current_level_ml
    dam_after = restored.water_resources.bodies["golestan_dam"].current_level_ml
    aquifer_after = restored.water_resources.bodies["marj_deep_aquifer"].current_level_ml
    wheat_yield_after = restored.agriculture.crops["golden_wheat"].yield_index_pct
    wheat_price_after = restored.agriculture.crops["golden_wheat"].current_price_per_kg
    tariff_after = restored.urban_water.effective_tariff_per_m3()

    return {
        "days_simulated": days,
        "region_id": region_id,
        "schema_version": restored.to_dict()["schema_version"],
        "drought_alert_en": drought_alert.render("en"),
        "drought_alert_fa": drought_alert.render("fa"),
        "river_ml": (str(river_before), str(river_after)),
        "dam_ml": (str(dam_before), str(dam_after)),
        "aquifer_ml": (str(aquifer_before), str(aquifer_after)),
        "overall_fill_pct": str(restored.water_resources.overall_fill_pct()),
        "wheat_yield_pct": (str(wheat_yield_before), str(wheat_yield_after)),
        "wheat_price_per_kg": (str(wheat_price_before), str(wheat_price_after)),
        "urban_tariff_per_m3": (str(tariff_before), str(tariff_after)),
        "urban_shortage_level": restored.urban_water.shortage_level,
        "conservation_policies": list(restored.urban_water.active_conservation_policies),
        "sample_bill": str(bill),
        "delta_json_bytes": len(delta_json.encode("utf-8")),
        "round_trip_exact": restored.to_dict() == sim.to_dict(),
    }


if __name__ == "__main__":
    summary = run_drought_cascade_demo()
    for k, v in summary.items():
        print(f"{k}: {v}")
