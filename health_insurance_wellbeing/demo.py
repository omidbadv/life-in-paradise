"""Section I: End-to-End Demo Cycle (Event -> Visit -> Claim -> Ledger -> Bilingual Announcements)."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, Dict

from .models import AccessContext, AccessRole
from .simulation import HealthWellbeingWorld


def build_demo_world() -> HealthWellbeingWorld:
    """Create a populated demo world and execute one full interconnected cycle."""
    world = HealthWellbeingWorld(default_lang="en")
    dossier = world.register_character(
        character_id="aria",
        age=29,
        district_id="harbor",
        is_blind=False,  # Sighted by default
        preferred_lang="en",
        monthly_health_budget=Decimal("500.00"),
        opening_bank_balance=Decimal("1200.00"),
    )
    dossier.update_daily_routine(
        sleep_quality=72.0,
        nutrition=78.0,
        physical_activity=64.0,
        environment_score=2.0,
        job_load_score=-4.0,
        sports_bonus=3.0,
    )

    # Enroll in stacked Basic + Supplemental insurance plans
    basic = world.insurance.enroll("aria", "plan-basic", start_day=1, duration_days=30)
    supp = world.insurance.enroll("aria", "plan-supp", start_day=1, duration_days=30)
    world.economy.pay_premium("aria", world.insurance.plans[basic.plan_id].monthly_premium, day=1)
    world.economy.pay_premium("aria", world.insurance.plans[supp.plan_id].monthly_premium, day=1)

    # Snapshot before care cycle for delta JSON demonstration
    base_snapshot = world.to_dict()

    # Run complete fictional event -> visit -> claim -> reimbursement cycle
    world.run_care_and_claim_cycle(
        character_id="aria",
        template_code="cloud_day_sluggishness",
        facility_id="clinic-harbor",
        reimburse_after_approval=True,
    )

    # Advance recovery & verify delta serialization round-trip
    world.day += 1
    world.events.advance_recovery_day(dossier, current_day=world.day)
    _delta = world.export_delta(base_snapshot)
    rebuilt = HealthWellbeingWorld.from_delta(base_snapshot, _delta)
    assert rebuilt.economy.ledger.balance_of("aria") == world.economy.ledger.balance_of("aria")

    return world


def run_demo() -> Dict[str, Any]:
    world = build_demo_world()
    print("=== English (LTR) Screen-Reader Announcements ===")
    for ann in world.broadcaster.latest(5):
        print(ann.render_text("en"))
        print("  ARIA:", ann.render_aria_html("en"))

    print("\n=== Persian (RTL) Screen-Reader Announcements ===")
    for ann in world.broadcaster.latest(5):
        print(ann.render_text("fa"))
        print("  ARIA:", ann.render_aria_html("fa"))

    rep = world.economy.citizen_expenditure_report("aria")
    print("\n=== Household Expenditure & Ledger Report ===")
    print(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    run_demo()
