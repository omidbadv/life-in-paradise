"""Section I: Acceptance Demo for ecology_protection_policy.

Demonstrates:
1. A protected area with wildlife, NPC rangers, and a nature restoration
   project that measurably improves environmental indices over ticks.
2. A fictional polluting factory wired to monitoring + laws/inspections +
   Decimal fine + remediation so management decisions produce measurable
   air/water/soil index improvements.
3. Full schema_version=1 delta JSON save/load round-trip.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .common import CharacterProfile, dec
from .monitoring import PollutionSource
from .simulation import EcologyProtectionPolicyState


def run_acceptance_demo() -> Dict[str, Any]:
    """Execute the full Section I acceptance scenario and return metrics."""
    base_state = EcologyProtectionPolicyState()
    state = EcologyProtectionPolicyState.from_dict(base_state.to_dict())

    # Sighted-by-default character profile
    inspector = CharacterProfile(
        character_id="char_lead_inspector",
        name="Omid Inspector",
        preferred_lang="en",
        role_id="environmental_engineer",
        skills={"inspection": 8, "remediation": 7},
    )
    state.register_character(inspector)

    # 1. Protected area with wildlife, NPC rangers, and staffed restoration project
    sanctuary = state.protected_areas.get("pa_wildlife_sanctuary")
    assert sanctuary is not None
    fox_before = sanctuary.species["sp_silver_fox"].population
    health_before = sanctuary.habitat_health_index

    habitat_proj = state.restoration.get("rest_habitat")
    assert habitat_proj is not None
    habitat_proj.hire_workers(12)
    sanctuary.link_restoration_project(habitat_proj.project_id)

    north_zone = state.monitoring.get_zone("north_valley")
    assert north_zone is not None
    north_air_before = north_zone.air_quality_index
    north_water_before = north_zone.water_quality_index
    north_soil_before = north_zone.soil_quality_index

    # 2. Fictional polluting factory in central_basin
    factory = PollutionSource(
        source_id="fac_ironworks_fictional",
        name_en="Ironworks Smelter #4 (Fictional)",
        name_fa="کارخانه ذوب آهن شماره ۴ (داستانی)",
        zone_id="central_basin",
        source_type="factory",
        air_emission=dec("55.00"),
        water_emission=dec("42.00"),
        soil_emission=dec("38.00"),
        noise_emission=dec("48.00"),
    )
    state.monitoring.register_source(factory)
    central_zone = state.monitoring.get_zone("central_basin")
    assert central_zone is not None

    # Let the factory pollute for 4 ticks before enforcement
    for _ in range(4):
        state.tick()

    polluted_air = central_zone.air_quality_index
    polluted_water = central_zone.water_quality_index
    polluted_soil = central_zone.soil_quality_index

    # Inspect, levy Decimal fine, collect into EPA budget, and install scrubber remediation
    compliance = state.run_factory_compliance_cycle(
        factory_id=factory.source_id,
        law_id="law_emissions",
        collect_and_remediate=True,
    )

    # Also staff soil restoration in central_basin to accelerate recovery
    soil_proj = state.restoration.get("rest_soil")
    assert soil_proj is not None
    soil_proj.hire_workers(10)

    # Run 4 more ticks post-remediation
    for _ in range(4):
        state.tick()

    recovered_air = central_zone.air_quality_index
    recovered_water = central_zone.water_quality_index
    recovered_soil = central_zone.soil_quality_index

    fox_after = sanctuary.species["sp_silver_fox"].population
    health_after = sanctuary.habitat_health_index

    # 3. Delta JSON round-trip (schema_version=1)
    delta_json = state.save_delta_json(base_state)
    restored = EcologyProtectionPolicyState.load_delta_json(base_state, delta_json)

    # Generate annual sustainability report
    report = state.green_policies.generate_annual_report(
        year=2026,
        total_fines_collected=state.laws.total_fines_collected,
    )

    return {
        "schema_version": restored.schema_version,
        "ticks_run": state.tick_count,
        "character_is_blind": inspector.is_blind,
        "restoration": {
            "project_id": habitat_proj.project_id,
            "progress_pct": str(habitat_proj.progress_pct),
            "habitat_health_before": str(health_before),
            "habitat_health_after": str(health_after),
            "silver_fox_before": fox_before,
            "silver_fox_after": fox_after,
            "north_valley_air": f"{north_air_before} -> {north_zone.air_quality_index}",
            "north_valley_water": f"{north_water_before} -> {north_zone.water_quality_index}",
            "north_valley_soil": f"{north_soil_before} -> {north_zone.soil_quality_index}",
        },
        "factory_compliance": {
            "factory_id": factory.source_id,
            "violation_issued": compliance["violation_issued"],
            "fine_amount": compliance.get("fine_amount", "0.00"),
            "fine_collected": compliance.get("fine_collected", "0.00"),
            "pre_remediation_emissions": compliance["measured_emission_units"],
            "post_remediation_emissions": compliance.get("post_remediation_emissions", "0.00"),
            "central_air": f"{polluted_air} -> {recovered_air}",
            "central_water": f"{polluted_water} -> {recovered_water}",
            "central_soil": f"{polluted_soil} -> {recovered_soil}",
        },
        "delta_json_bytes": len(delta_json.encode("utf-8")),
        "roundtrip_ticks_match": restored.tick_count == state.tick_count,
        "roundtrip_fines_match": restored.laws.total_fines_collected == state.laws.total_fines_collected,
        "annual_report": report.to_dict(),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_acceptance_demo(), indent=2, ensure_ascii=False))
