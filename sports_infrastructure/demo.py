"""Acceptance Scenario Demo: Paradise Sports District.

A sighted player (is_blind=False) finds a venue, joins a club, books a session
with equipment, participates in an activity, completes a survey, and verifies
schema_version=1 delta JSON save/load.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .cli import AccessibleSportsCLI
from .clubs import ClubBranch, SportsClub
from .models import (
    ActiveEvent,
    BookingKind,
    CalendarEvent,
    CharacterProfile,
    ClubType,
    Coordinates,
    EquipmentItem,
    MaintenanceStatus,
    MembershipCycle,
    OperatingHours,
    OrganizationType,
    StaffMember,
    VenueType,
    money,
)
from .organizations import SportsOrganization, generate_canonical_regions
from .state import SportsInfrastructureWorld
from .venues import Venue, default_audio_profile


def build_paradise_sports_district() -> SportsInfrastructureWorld:
    """Construct the sample Paradise Sports District (strictly fictional / in-world)."""
    world = SportsInfrastructureWorld()

    # Load 500 provinces + 500 states + Paradise Province hierarchy
    for region in generate_canonical_regions().values():
        world.organizations.register_region(region)

    # Fictional national & Paradise Province sports organizations
    nat_org = SportsOrganization(
        org_id="ORG-NAT-001",
        name="Paradise National Athletic Council",
        org_type=OrganizationType.NATIONAL_SPORTS_ORG,
        region_id="NAT-001",
        budget_allocated=money("5000000.00"),
    )
    nat_org.assign_director(
        StaffMember("STF-DIR-01", "Darius Farhadi", "director", money("8500.00")),
        adapters=world.adapters,
    )
    nat_org.add_calendar_event(
        CalendarEvent(
            event_id="CAL-001",
            org_id="ORG-NAT-001",
            title="Paradise Open Athletics Cup",
            sport_type="athletics",
            date="2026-09-15",
            location="Paradise Central Complex",
            budget_allocated=money("120000.00"),
        )
    )
    world.organizations.register_organization(nat_org)

    prov_org = SportsOrganization(
        org_id="ORG-PRV-001",
        name="Paradise Province Sports Department",
        org_type=OrganizationType.PROVINCIAL_SPORTS_DEPT,
        region_id="PRV-PARADISE",
        parent_org_id="ORG-NAT-001",
        budget_allocated=money("750000.00"),
    )
    prov_org.assign_director(
        StaffMember("STF-DIR-02", "Nila Moradi", "director", money("6200.00")),
        adapters=world.adapters,
    )
    world.organizations.register_organization(prov_org)

    # Venues in Paradise Sports District
    arena = Venue(
        venue_id="VEN-PAR-001",
        name="Sunburst Multipurpose Complex",
        coordinates=Coordinates(35.6910, 51.3915),
        city="Paradise City",
        district="Central Sports District",
        venue_type=VenueType.MULTIPURPOSE_COMPLEX,
        sport_type="basketball",
        spectator_capacity=1200,
        athlete_capacity=40,
        equipment_inventory=[
            EquipmentItem("EQ-BALL-01", "Match Basketball", quantity_total=20, rental_fee=money("5.00")),
            EquipmentItem("EQ-BIB-01", "Training Bibs Set", quantity_total=10, rental_fee=money("3.50")),
        ],
        assigned_staff=[
            StaffMember("STF-VEN-01", "Kamran Sabet", "manager", money("3200.00")),
            StaffMember("STF-VEN-02", "Sara Rahimi", "receptionist", money("2100.00")),
        ],
        operating_hours=OperatingHours(open_hour=6, close_hour=23, peak_start_hour=17, peak_end_hour=21),
        usage_fee=money("30.00"),
        maintenance_status=MaintenanceStatus.OPERATIONAL,
        active_events=[
            ActiveEvent(
                event_id="EVT-001",
                title="District Hoop Showcase",
                sport_type="basketball",
                start_date="2026-06-10",
                end_date="2026-06-12",
                expected_attendees=650,
            )
        ],
        ambient_audio_profile=default_audio_profile(VenueType.MULTIPURPOSE_COMPLEX),
    )
    pool = Venue(
        venue_id="VEN-PAR-002",
        name="Azure Wave Competition Pool",
        coordinates=Coordinates(35.6950, 51.3980),
        city="Paradise City",
        district="Waterfront District",
        venue_type=VenueType.COMPETITION_POOL,
        sport_type="swimming",
        spectator_capacity=800,
        athlete_capacity=30,
        equipment_inventory=[
            EquipmentItem("EQ-KICK-01", "Kickboard", quantity_total=25, rental_fee=money("2.50")),
        ],
        assigned_staff=[
            StaffMember("STF-VEN-03", "Ramin Tavakoli", "lifeguard", money("2500.00")),
        ],
        operating_hours=OperatingHours(open_hour=7, close_hour=22),
        usage_fee=money("22.00"),
        maintenance_status=MaintenanceStatus.OPERATIONAL,
        ambient_audio_profile=default_audio_profile(VenueType.COMPETITION_POOL),
    )
    world.venues.register_venue(arena)
    world.venues.register_venue(pool)

    # Sports club with multiple branches
    club = SportsClub(
        club_id="CLB-PAR-001",
        name="Horizon Athletic Club",
        club_type=ClubType.PROFESSIONAL,
        sport_focus="basketball",
        monthly_tuition=money("45.00"),
        annual_tuition=money("450.00"),
        facilities=["Main Court", "Strength Lab", "Recovery Lounge"],
        daily_schedule=["08:00 Open Shootaround", "17:00 Team Scrimmage", "19:30 Conditioning"],
    )
    club.add_branch(
        ClubBranch(
            branch_id="BR-001",
            name="Central Sports District Branch",
            city="Paradise City",
            district="Central Sports District",
            venue_ids=["VEN-PAR-001"],
            daily_schedule=["08:00-22:00"],
        )
    )
    club.add_branch(
        ClubBranch(
            branch_id="BR-002",
            name="Waterfront Conditioning Branch",
            city="Paradise City",
            district="Waterfront District",
            venue_ids=["VEN-PAR-002"],
            daily_schedule=["09:00-21:00"],
        )
    )
    club.assign_manager(StaffMember("STF-CLB-01", "Leila Hosseini", "manager", money("4000.00")), world.adapters)
    club.hire_coach(StaffMember("STF-CLB-02", "Navid Karimi", "coach", money("3500.00")), world.adapters)
    club.hire_staff(StaffMember("STF-CLB-03", "Mina Jafari", "coordinator", money("2200.00")), world.adapters)
    world.clubs.register_club(club)

    return world


def run_acceptance_scenario() -> Dict[str, Any]:
    """Run the full Paradise Sports District acceptance scenario and return highlights."""
    world = build_paradise_sports_district()
    base_snapshot = world.to_dict()

    # Player is sighted by default (is_blind=False)
    player = CharacterProfile(
        character_id="PLY-001",
        name="Omid Explorer",
        location_lat=35.6892,
        location_lon=51.3890,
    )
    assert player.is_blind is False

    logs: list[str] = []
    cli = AccessibleSportsCLI(
        venue_registry=world.venues,
        club_registry=world.clubs,
        facility_manager=world.facility_manager,
        character=player,
        lang="en",
        printer=logs.append,
    )

    # 1. Player searches for a basketball venue
    search_anns = cli.voice_ready_search("basketball")

    # 2. Player joins Horizon Athletic Club
    club = world.clubs.get("CLB-PAR-001")
    assert club is not None
    membership = club.signup_member(
        membership_id="MEM-001",
        member_id=player.character_id,
        member_name=player.name,
        cycle=MembershipCycle.MONTHLY,
        start_date="2026-06-01",
        branch_id="BR-001",
        adapters=world.adapters,
    )

    # 3. Player books a peak-hour session with equipment
    booking = world.facility_manager.book_hall(
        venue_id="VEN-PAR-001",
        character_id=player.character_id,
        date="2026-06-05",
        start_hour=17,
        end_hour=19,
        athletes_count=2,
        spectators_count=4,
        equipment_requests={"EQ-BALL-01": 2},
    )

    # 4. Player participates and completes session, releases equipment, submits survey
    world.facility_manager.complete_booking("VEN-PAR-001", booking.booking_id)
    survey = world.facility_manager.submit_survey(
        venue_id="VEN-PAR-001",
        character_id=player.character_id,
        rating=5,
        comment="Great court surface and smooth check-in.",
        date="2026-06-05",
    )

    # 5. Maintenance log & staff shift for revenue report
    world.facility_manager.log_maintenance(
        venue_id="VEN-PAR-001",
        date="2026-06-06",
        description="Floor polish and hoop tension check",
        cost=money("20.00"),
        status_after=MaintenanceStatus.OPERATIONAL,
        performed_by="STF-VEN-01",
    )
    world.facility_manager.schedule_staff_shift(
        venue_id="VEN-PAR-001",
        staff_id="STF-VEN-02",
        date="2026-06-05",
        start_hour=15,
        end_hour=21,
        duty="front_desk",
    )

    # 6. Delta JSON round-trip check
    delta_env = world.compute_delta_from(base_snapshot)
    restored = SportsInfrastructureWorld.from_delta(base_snapshot, delta_env)
    rev = world.facility_manager.revenue_report("VEN-PAR-001")

    return {
        "player_name": player.name,
        "player_is_blind": player.is_blind,
        "regions_count": len(world.organizations.regions),
        "search_announcements": len(search_anns),
        "membership_id": membership.membership_id,
        "club_revenue": str(club.total_revenue),
        "booking_id": booking.booking_id,
        "booking_total_fee": str(booking.total_fee),
        "survey_rating": survey.rating,
        "avg_satisfaction": world.facility_manager.average_satisfaction("VEN-PAR-001"),
        "venue_revenue_report": {k: str(v) for k, v in rev.items()},
        "delta_keys": sorted(delta_env["delta"].keys()),
        "restored_booking_count": len(restored.venues.get("VEN-PAR-001").booking_schedule),
        "cli_logs_sample": logs[:3],
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_acceptance_scenario(), indent=2, ensure_ascii=False))
