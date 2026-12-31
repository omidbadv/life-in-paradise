"""Section K: End-to-End Acceptance Scenario & Long-Run Performance Benchmarks."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
import time
import tracemalloc
from typing import Any, Dict

from .accessibility import UnifiedAccessibilityManager
from .athletes import AthleteProfile, AthleticsLeagueManager, CoachProfile, SportsClub
from .dashboards import DeveloperDashboards
from .ecosystem_bridge import EcosystemBridge
from .facilities import SportsInfrastructureManager
from .models import CharacterState, money
from .npc_roles_ai import RoleBasedNPCScheduler, RoleNPC
from .persistence import UnifiedPersistenceManager
from .recreation import PublicRecreationManager


def run_acceptance_scenario(save_dir: str | Path | None = None) -> Dict[str, Any]:
    """Full lifecycle: university -> graduate -> job -> income -> healthcare/insurance -> sports -> research/startup -> save/reload."""
    player = CharacterState(
        character_id="player_001",
        name="Omid",
        age=20,
        is_blind=False,
        locale="en",
        health=72,
        energy=78,
        stress=35,
        cash=money("2500.00"),
    )

    bridge = EcosystemBridge()
    facilities = SportsInfrastructureManager()
    facilities.seed_default_city_facilities()
    athletics = AthleticsLeagueManager()
    recreation = PublicRecreationManager()
    scheduler = RoleBasedNPCScheduler()
    a11y = UnifiedAccessibilityManager(lang="en", image_free_mode=True)
    persistence = UnifiedPersistenceManager()

    # 1. University enrollment & graduation
    bridge.education.enroll_university(player, "Computer Engineering")
    bridge.education.assign_internship(player, "Paradise Labs", money("800.00"))
    bridge.education.graduate(player, "BSc Computer Engineering", {"programming": 65, "research": 50, "analytics": 55})

    # 2. Job offer & Decimal income
    job = bridge.education.evaluate_job_offer(
        player,
        role="Software Engineer",
        base_salary=money("4500.00"),
        required_degree="BSc Computer Engineering",
    )
    player.cash = money(player.cash + player.monthly_income)

    # 3. Healthcare service covered by insurance
    player.insurance_active = True
    player.insurance_plan = "paradise_gold"
    bridge.health.allocate_hospital_budget("hosp_central", money("250000.00"))
    bridge.health.assign_healthcare_staff("doc_01", "doctor", money("7200.00"))
    bridge.health.book_clinic_appointment(player.character_id, "clinic_main", "Annual checkup")
    claim = bridge.health.process_insurance_claim(player, money("400.00"), Decimal("0.80"))

    # 4. Sports infrastructure, club, and recreation
    fee = facilities.enroll_member("fac_gym", player.character_id)
    player.cash = money(player.cash - fee)
    ticket = facilities.create_maintenance_ticket("fac_pool", "Filter pressure check", "320.00", severity="low")
    facilities.resolve_ticket(ticket.ticket_id, "300.00")

    athletics.register_coach(CoachProfile("coach_01", "Coach Reza", "soccer", certification_level=3))
    athletics.register_club(SportsClub("club_a", "Paradise FC", "soccer", money("100000.00"), coach_id="coach_01"))
    athletics.register_club(SportsClub("club_b", "Lakeside United", "soccer", money("90000.00")))
    athletics.register_athlete(AthleteProfile("ath_p1", "Omid", "soccer", club_id="club_a", is_player=True, skill_level=58))
    athletics.sign_contract("ath_p1", "club_a", "1200.00", "500.00", 12)
    athletics.record_match("city_league", "club_a", "club_b", 2, 1)

    recreation.log_activity(player, "swimming", duration_minutes=60, location="fac_pool")
    recreation.log_activity(player, "running", duration_minutes=45, location="central_park")

    # 5. Research project -> Patent -> Tech Venture
    bridge.research.register_research_center("rc_ai", "uni_paradise", money("150000.00"))
    bridge.research.launch_project(player, "prj_001", "Accessible Sports Analytics", money("25000.00"))
    bridge.research.publish_output("prj_001", "Adaptive Telemetry for Urban Sports", "paradise_press")
    patent = bridge.research.file_patent(player, "prj_001", "Real-Time Motion Guidance Engine")
    company = bridge.research.launch_company(player, patent["patent_id"], "SenseMotion Tech", money("120000.00"), hires=5)

    # 6. NPC AI tick & accessibility announcement
    scheduler.register_npc(RoleNPC("npc_d1", "Dr. Sara", "doctor", energy=80))
    scheduler.register_distant_cohort("student", 1200)
    scheduler.tick_hour(10)
    a11y.announce(f"Venture {company['name']} launched.", priority="high", category="startup")

    # 7. Dashboards
    dashboards = DeveloperDashboards(bridge, facilities, athletics, recreation, lang="en")
    all_dash = dashboards.all_dashboards()

    # 8. Save & reload cleanly
    snapshot = persistence.build_snapshot(
        character=player.to_dict(),
        education=all_dash["education"]["metrics"],
        health=all_dash["health"]["metrics"],
        research=all_dash["science_tech"]["metrics"],
        sports=all_dash["sports"]["metrics"],
    )

    if save_dir is None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acceptance_save.json"
            size_bytes = persistence.save_to_file(snapshot, path)
            reloaded, recovered = persistence.load_with_recovery(path)
    else:
        path = Path(save_dir) / "acceptance_save.json"
        size_bytes = persistence.save_to_file(snapshot, path)
        reloaded, recovered = persistence.load_with_recovery(path)

    return {
        "player_job": job,
        "insurance_claim": claim,
        "company": company,
        "save_size_bytes": size_bytes,
        "recovered_from_backup": recovered,
        "data_integrity_ok": reloaded["character"] == snapshot["character"],
        "dashboards": all_dash,
        "reloaded_snapshot": reloaded,
    }


def run_benchmark(ticks: int = 240, active_npcs: int = 40, distant_population: int = 5000) -> Dict[str, Any]:
    """Run long-run simulation stress test and report CPU ms, peak RAM KB, and save size bytes."""
    scheduler = RoleBasedNPCScheduler()
    roles = ("student", "university_student", "professor", "doctor", "healthcare_staff", "researcher", "athlete", "facility_manager")
    for i in range(active_npcs):
        scheduler.register_npc(RoleNPC(f"npc_{i:03d}", f"NPC {i}", roles[i % len(roles)], is_blind=False))  # type: ignore[arg-type]
    per_role = max(1, distant_population // len(roles))
    for role in roles:
        scheduler.register_distant_cohort(role, per_role)  # type: ignore[arg-type]

    player = CharacterState("bench_player", "Bench", is_blind=False)
    recreation = PublicRecreationManager()
    persistence = UnifiedPersistenceManager()

    tracemalloc.start()
    t0 = time.perf_counter()
    for step in range(ticks):
        scheduler.tick_hour(step % 24)
        if step % 6 == 0:
            recreation.log_activity(player, "walking", duration_minutes=30)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    snapshot = persistence.build_snapshot(
        character=player.to_dict(),
        sports=recreation.summary(),
        metadata={"ticks": ticks, "active_npcs": active_npcs, "distant_population": distant_population},
    )
    with tempfile.TemporaryDirectory() as tmp:
        save_bytes = persistence.save_to_file(snapshot, Path(tmp) / "bench_save.json")

    return {
        "ticks": ticks,
        "active_npcs": active_npcs,
        "distant_population": per_role * len(roles),
        "cpu_time_ms": round(elapsed_ms, 2),
        "ram_peak_kb": round(peak_bytes / 1024.0, 2),
        "save_size_bytes": save_bytes,
    }
