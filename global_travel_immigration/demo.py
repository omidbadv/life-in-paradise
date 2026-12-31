"""Section H: Complete End-to-End Playable Scenario Demo."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .i18n import make_aria_announcement, t
from .models import CitizenProfile, FICTIONAL_DISCLAIMER_EN, FICTIONAL_DISCLAIMER_FA
from .simulation import GlobalTravelImmigrationSystem


def run_end_to_end_demo(locale: str = "en") -> Dict[str, Any]:
    """Run a full interconnected player & autonomous NPC scenario.

    Player travels to Veridia (Novapolis), applies for a fictional work permit,
    receives fictional residency, registers a home, completes expat onboarding,
    and lands an international role — while autonomous NPCs migrate across
    borders and visibly shift population, housing demand, and labor supply.
    """
    sim = GlobalTravelImmigrationSystem()
    sim.npc_migration.seed_default_cohorts()

    novapolis_before = sim.world.get_city("ver_nov")
    before_snapshot = {
        "population": novapolis_before.population,
        "housing_demand": novapolis_before.housing_demand,
        "labor_supply": novapolis_before.labor_supply,
        "avg_monthly_rent": str(novapolis_before.avg_monthly_rent),
    }

    player = CitizenProfile(
        citizen_id="player_01",
        full_name="Omid Global",
        origin_country_id="AUR",
        current_country_id="AUR",
        current_city_id="aur_sol",
        languages=["en", "fa"],
        funds=Decimal("12000.00"),
        currency="AUR",
        is_blind=False,
        preferred_locale=locale,
    )
    sim.register_citizen(player)

    # 1. Fictional work permit lifecycle (request more docs -> resubmit -> approve)
    permit = sim.permits.submit_application(
        citizen=player,
        destination_country_id="VER",
        permit_type="work",
        provided_documents=["fictional_pass", "guild_offer_letter"],
        current_day=1,
    )
    if permit.status == "more_docs_requested":
        sim.permits.resubmit_documents(permit.app_id, ["skill_dossier"])
    permit = sim.permits.review_application(permit.app_id, current_day=11)

    # 2. Plan & execute trip
    quotes = sim.travel.compare_transport_modes("aur_sol", "ver_nov")
    ticket = sim.travel.book_ticket(player, "ver_nov", mode="air", departure_day=12, purpose="work")
    hotel = sim.travel.book_accommodation(player, "ver_nov", nights=5, check_in_day=12)
    itinerary = sim.travel.save_itinerary(
        player,
        destination_city_id="ver_nov",
        purpose="work",
        activities=["Harbor Walk", "Civic Welcome Center", "Tech District Interview"],
        ticket_id=ticket.ticket_id,
        booking_id=hotel.booking_id,
        saved_day=12,
    )
    trip_result = sim.travel.execute_trip(player, ticket.ticket_id, day=12, create_memory=True)

    # 3. Grant fictional residency & register home
    dossier = sim.immigration.grant_residency(
        citizen=player,
        country_id="VER",
        city_id="ver_nov",
        residency_type="work_migration",
        entry_day=13,
        duration_days=365,
    )
    housing_options = sim.expat_life.search_housing("ver_nov")
    chosen_home = housing_options[0]
    sim.immigration.register_address(
        dossier.dossier_id,
        address=chosen_home["address"],
        monthly_rent=Decimal(chosen_home["monthly_rent"]),
        day=15,
    )

    # 4. Expat life settlement
    expat = sim.expat_life.onboard_citizen(player, "ver_nov")
    sim.expat_life.complete_orientation(player.citizen_id)
    sim.expat_life.lease_housing(player.citizen_id, chosen_home["address"], Decimal(chosen_home["monthly_rent"]))
    sim.expat_life.open_bank_account(player.citizen_id)
    sim.expat_life.activate_transit_pass(player)
    sim.expat_life.attend_community_event(player.citizen_id, "Newcomer Welcome Mixer", new_contact="Dr. Layla N.")

    # 5. International education short-track (optional credit transfer / exchange)
    enrollment = sim.intl_education.admit_student(
        player, "ver_nov", "Novapolis Global Institute", "Executive Cross-Border Certificate", Decimal("2000.00")
    )
    sim.intl_education.award_scholarship(enrollment.enrollment_id, "Exchange Merit Grant", Decimal("800.00"), "exchange")
    sim.intl_education.transfer_credits(enrollment.enrollment_id, 20)

    # 6. Land an international career role
    job = sim.careers.hire_citizen(player, "cross_border_project_manager", "ver_nov", start_day=20)
    sim.expat_life.record_local_job(player.citizen_id, job.role_key)

    # 7. Autonomous NPC migration wave
    npc_step = sim.npc_migration.step_migration(day=25, allow_return=False)
    novapolis_after = sim.world.get_city("ver_nov")
    after_snapshot = {
        "population": novapolis_after.population,
        "housing_demand": novapolis_after.housing_demand,
        "labor_supply": novapolis_after.labor_supply,
        "avg_monthly_rent": str(novapolis_after.avg_monthly_rent),
    }

    announcements = [
        make_aria_announcement(t("permit_status", locale, app_id=permit.app_id, permit_type=permit.permit_type, status=permit.status), locale),
        make_aria_announcement(t("residency_status", locale, dossier_id=dossier.dossier_id, residency_type=dossier.residency_type, country="VER", status=dossier.status), locale),
        make_aria_announcement(t("home_registered", locale, address=chosen_home["address"], city="Novapolis", rent=chosen_home["monthly_rent"], currency="VRD"), locale),
        make_aria_announcement(t("job_hired", locale, role=job.role_key, city="Novapolis", salary=str(job.annual_salary), currency=job.currency), locale),
        make_aria_announcement(t("npc_migration_summary", locale, moved=npc_step["moved"], returned=npc_step["returned"]), locale),
    ]

    return {
        "disclaimer": FICTIONAL_DISCLAIMER_FA if locale.startswith("fa") else FICTIONAL_DISCLAIMER_EN,
        "player": player.to_dict(),
        "quotes_count": len(quotes),
        "ticket": ticket.to_dict(),
        "hotel": hotel.to_dict(),
        "itinerary": itinerary.to_dict(),
        "entry_stamp": trip_result["entry_stamp"].to_dict(),
        "permit": permit.to_dict(),
        "dossier": dossier.to_dict(),
        "expat_profile": expat.to_dict(),
        "enrollment": enrollment.to_dict(),
        "job": job.to_dict(),
        "npc_migration": npc_step,
        "novapolis_before": before_snapshot,
        "novapolis_after": after_snapshot,
        "announcements": announcements,
        "simulation": sim,
    }


if __name__ == "__main__":
    result = run_end_to_end_demo("en")
    for ann in result["announcements"]:
        print(f"[{ann['dir']} | aria-live={ann['aria-live']}] {ann['text']}")
