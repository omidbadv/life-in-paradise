"""Section L: Real Extracted Statistics & Metrics Report Generator."""

from __future__ import annotations

from typing import Any, Dict

from .acceptance_scenario import run_acceptance_scenario
from .benchmarks import run_benchmarks
from .business_types import PROPERTY_BUSINESS_TYPES
from .complexes import COMPLEX_TYPES
from .hospitality import HOTEL_TYPES
from .missions import DEFAULT_MISSION_SPECS


CONTRACT_TYPES = (
    "commercial_build",
    "public_works",
    "long_term_lease",
    "exclusive_sale",
    "active_construction",
    "demolition",
    "hotel_operation",
)


def extract_live_metrics(tests_passed: int = 0, tests_total: int = 0) -> Dict[str, Any]:
    """Run the acceptance scenario and benchmarks to extract real live counts."""
    scenario = run_acceptance_scenario()
    bench = run_benchmarks()
    econ = scenario.ecosystem.city_economic_report(scenario.adapters)

    return {
        "registered_parcels": len(scenario.adapters.planning.list_parcels()),
        "zones": len(scenario.adapters.planning.list_zones()),
        "interactive_buildings": len(scenario.portfolio.assets) + len(scenario.complex_obj.units) + len(scenario.hotel.rooms),
        "construction_projects": len(scenario.company.projects) + len(scenario.adapters.construction.projects),
        "companies": 1 + len(scenario.businesses),
        "contract_types": len(CONTRACT_TYPES),
        "property_business_types": len(PROPERTY_BUSINESS_TYPES),
        "complex_types": len(COMPLEX_TYPES),
        "hotel_types": len(HOTEL_TYPES),
        "market_activities": econ["market_activities"],
        "jobs_created": econ["hired_jobs_count"],
        "missions_total": len(DEFAULT_MISSION_SPECS),
        "missions_completed_in_scenario": scenario.missions.completed_count(),
        "npc_trades_completed": scenario.npc_trades_completed,
        "player_sale_price": str(scenario.player_sale_price),
        "roundtrip_persistence_verified": scenario.roundtrip_verified,
        "delta_keys_changed": scenario.delta_keys_changed,
        "tests_passed": tests_passed,
        "tests_total": tests_total,
        "accessibility_status": "bilingual fa/en, dir=rtl/ltr, aria-live polite/assertive, keyboard-first NVDA-friendly, no custom TTS forced, is_blind=False default",
        "benchmarks": bench,
    }
