"""Comprehensive unittest suite for Global Sports Master Mission — Package 01: sports_infrastructure."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from sports_infrastructure import (
    SCHEMA_VERSION,
    AccessibleSportsCLI,
    ActiveEvent,
    AriaLive,
    BookingKind,
    BookingStatus,
    CalendarEvent,
    CharacterProfile,
    ClubBranch,
    ClubType,
    Coordinates,
    EquipmentItem,
    FacilityManager,
    MaintenanceStatus,
    MembershipCycle,
    MembershipStatus,
    OperatingHours,
    OrganizationType,
    RegionKind,
    SportsAdapters,
    SportsClub,
    SportsInfrastructureWorld,
    SportsOrganization,
    StaffMember,
    Venue,
    VenueType,
    announce,
    build_region_hierarchy_counts,
    default_audio_profile,
    generate_canonical_regions,
    get_dir,
    money,
)
from sports_infrastructure.demo import build_paradise_sports_district, run_acceptance_scenario


class TestSportsInfrastructure(unittest.TestCase):
    def test_all_10_organization_types_and_region_hierarchy(self) -> None:
        self.assertEqual(len(OrganizationType), 10)
        counts = build_region_hierarchy_counts()
        self.assertEqual(counts["provinces"], 500)
        self.assertEqual(counts["states"], 500)
        self.assertEqual(counts["paradise_province"], 1)

        regions = generate_canonical_regions()
        # 1 national + 1 paradise province + 500 provinces + 500 states = 1002
        self.assertEqual(len(regions), 1002)
        self.assertEqual(regions["PRV-PARADISE"].kind, RegionKind.PARADISE_PROVINCE)

        adapters = SportsAdapters.default()
        world = SportsInfrastructureWorld(adapters=adapters)
        for idx, org_type in enumerate(OrganizationType, start=1):
            org = SportsOrganization(
                org_id=f"ORG-{idx:02d}",
                name=f"Fictional {org_type.value.replace('_', ' ').title()}",
                org_type=org_type,
                region_id="PRV-PARADISE",
                budget_allocated=money("100000.00"),
            )
            org.assign_director(StaffMember(f"DIR-{idx:02d}", f"Director {idx}", "director", money("5000.00")), adapters)
            org.add_staff(StaffMember(f"STF-{idx:02d}", f"Staff {idx}", "coordinator", money("2500.00")), adapters)
            org.add_calendar_event(
                CalendarEvent(f"CAL-{idx:02d}", org.org_id, f"Annual Event {idx}", "general", "2026-10-01", "Paradise", money("10000.00"))
            )
            org.spend_budget(money("10000.00"), "event")
            report = org.generate_performance_report(f"RPT-{idx:02d}", "2026", 150)
            self.assertEqual(report.budget_remaining, money("90000.00"))
            self.assertEqual(org.total_payroll(), money("7500.00"))
            world.organizations.register_organization(org)

        self.assertEqual(len(world.organizations.organizations), 10)
        for org_type in OrganizationType:
            self.assertEqual(len(world.organizations.list_by_type(org_type)), 1)

        # Budget transfer with Decimal precision
        world.organizations.transfer_budget("ORG-01", "ORG-02", money("5000.25"), "grant")
        self.assertEqual(world.organizations.get("ORG-01").budget_remaining, money("84999.75"))
        self.assertEqual(world.organizations.get("ORG-02").budget_remaining, money("95000.25"))

    def test_all_21_venue_types_and_all_14_spec_fields(self) -> None:
        self.assertEqual(len(VenueType), 21)
        world = SportsInfrastructureWorld()

        for idx, vtype in enumerate(VenueType, start=1):
            venue = Venue(
                venue_id=f"VEN-{idx:02d}",
                name=f"Paradise {vtype.value.replace('_', ' ').title()}",
                coordinates=Coordinates(35.68 + idx * 0.001, 51.38 + idx * 0.001),
                city="Paradise City",
                district=f"District {(idx % 3) + 1}",
                venue_type=vtype,
                sport_type=vtype.value.split("_")[0],
                spectator_capacity=100 * idx,
                athlete_capacity=10 + idx,
                equipment_inventory=[
                    EquipmentItem(f"EQ-{idx:02d}", "Standard Gear", quantity_total=10, rental_fee=money("4.50"))
                ],
                assigned_staff=[
                    StaffMember(f"VSTF-{idx:02d}", f"Operator {idx}", "operator", money("2000.00"))
                ],
                operating_hours=OperatingHours(6, 22),
                usage_fee=money("15.00") + Decimal(idx),
                maintenance_status=MaintenanceStatus.OPERATIONAL,
                booking_schedule=[],
                active_events=[
                    ActiveEvent(f"EVT-{idx:02d}", f"Open {idx}", vtype.value, "2026-07-01", "2026-07-02", 50)
                ],
                ambient_audio_profile=default_audio_profile(vtype),
            )
            world.venues.register_venue(venue)

            # Verify all 14 spec fields exist and are populated
            d = venue.to_dict()
            required_keys = [
                "venue_id",
                "name",
                "coordinates",
                "city",
                "district",
                "sport_type",
                "spectator_capacity",
                "athlete_capacity",
                "equipment_inventory",
                "assigned_staff",
                "operating_hours",
                "usage_fee",
                "maintenance_status",
                "booking_schedule",
                "active_events",
                "ambient_audio_profile",
            ]
            for key in required_keys:
                self.assertIn(key, d)
            self.assertTrue(venue.ambient_audio_profile.describe("en"))
            self.assertTrue(venue.ambient_audio_profile.describe("fa"))

        self.assertEqual(len(world.venues.list_all()), 21)
        results = world.venues.search(query="pool", near=Coordinates(35.68, 51.38))
        self.assertEqual(len(results), 2)
        self.assertIsNotNone(results[0][1])

    def test_all_5_club_types_branches_and_membership_lifecycle(self) -> None:
        self.assertEqual(len(ClubType), 5)
        adapters = SportsAdapters.default()
        world = SportsInfrastructureWorld(adapters=adapters)

        for idx, ctype in enumerate(ClubType, start=1):
            club = SportsClub(
                club_id=f"CLB-{idx:02d}",
                name=f"Starlight {ctype.value.title()} Club",
                club_type=ctype,
                sport_focus="athletics",
                monthly_tuition=money("30.00"),
                annual_tuition=money("300.00"),
                facilities=["Track", "Gym"],
                daily_schedule=["07:00 Morning Run", "18:00 Drills"],
            )
            club.add_branch(ClubBranch(f"BR-{idx}-1", "Main Branch", "Paradise City", "North"))
            club.add_branch(ClubBranch(f"BR-{idx}-2", "East Branch", "Paradise City", "East"))
            club.assign_manager(StaffMember(f"MGR-{idx}", "Manager", "manager", money("3500.00")), adapters)
            club.hire_coach(StaffMember(f"CCH-{idx}", "Coach", "coach", money("2800.00")), adapters)
            club.hire_staff(StaffMember(f"CST-{idx}", "Attendant", "staff", money("1800.00")), adapters)

            # Signup (monthly), renew (annual), cancel
            m = club.signup_member(f"MEM-{idx}", f"PLY-{idx}", "Player", MembershipCycle.MONTHLY, "2026-01-01", f"BR-{idx}-1", adapters)
            self.assertEqual(m.status, MembershipStatus.ACTIVE)
            self.assertEqual(club.total_revenue, money("30.00"))

            club.renew_membership(m.membership_id, new_cycle=MembershipCycle.ANNUAL, adapters=adapters)
            self.assertEqual(m.renewal_count, 1)
            self.assertEqual(club.total_revenue, money("330.00"))
            self.assertEqual(club.active_member_count(), 1)

            club.cancel_membership(m.membership_id, adapters=adapters)
            self.assertEqual(m.status, MembershipStatus.CANCELLED)
            self.assertEqual(club.active_member_count(), 0)

            self.assertEqual(club.total_payroll(), money("8100.00"))
            world.clubs.register_club(club)

        self.assertEqual(world.clubs.total_club_revenue(), money("1650.00"))

    def test_facility_management_booking_capacity_maintenance_revenue_surveys(self) -> None:
        world = build_paradise_sports_district()
        mgr = world.facility_manager

        # Off-peak hall booking (10-12 => 2h * 30.00 = 60.00)
        b1 = mgr.book_hall("VEN-PAR-001", "P1", "2026-06-10", 10, 12, athletes_count=35, spectators_count=100)
        self.assertFalse(b1.is_peak)
        self.assertEqual(b1.total_fee, money("60.00"))

        # Capacity exceeded (35 + 10 > 40)
        with self.assertRaises(ValueError):
            mgr.book_court_or_field("VEN-PAR-001", "P2", "2026-06-10", 11, 13, athletes_count=10)

        # Peak pool booking + equipment (18-20 => 2h * 22 = 44 base + 22 peak + 5 eq = 71.00)
        b2 = mgr.book_pool("VEN-PAR-002", "P3", "2026-06-10", 18, 20, athletes_count=2, equipment_requests={"EQ-KICK-01": 2})
        self.assertTrue(b2.is_peak)
        self.assertEqual(b2.base_fee, money("44.00"))
        self.assertEqual(b2.peak_surcharge, money("22.00"))
        self.assertEqual(b2.equipment_fee, money("5.00"))
        self.assertEqual(b2.total_fee, money("71.00"))

        # Equipment reservation release on completion
        pool = world.venues.get("VEN-PAR-002")
        self.assertEqual(pool.get_equipment("EQ-KICK-01").quantity_reserved, 2)
        mgr.complete_booking("VEN-PAR-002", b2.booking_id)
        self.assertEqual(b2.status, BookingStatus.COMPLETED)
        self.assertEqual(pool.get_equipment("EQ-KICK-01").quantity_reserved, 0)

        # Equipment-only booking
        b3 = mgr.reserve_equipment("VEN-PAR-001", "P4", "2026-06-11", 8, 9, {"EQ-BALL-01": 1})
        self.assertEqual(b3.booking_kind, BookingKind.EQUIPMENT)

        # Maintenance log + closed venue enforcement
        mgr.log_maintenance("VEN-PAR-002", "2026-06-12", "Filter replacement", money("25.00"), MaintenanceStatus.UNDER_REPAIR)
        with self.assertRaises(ValueError):
            mgr.book_pool("VEN-PAR-002", "P5", "2026-06-13", 9, 10)

        # Staff shift + conflict detection
        mgr.schedule_staff_shift("VEN-PAR-001", "STF-VEN-02", "2026-06-10", 8, 16, "desk")
        with self.assertRaises(ValueError):
            mgr.schedule_staff_shift("VEN-PAR-001", "STF-VEN-02", "2026-06-10", 14, 18, "overlap")

        # Surveys
        mgr.submit_survey("VEN-PAR-001", "P1", 5, "Excellent", "2026-06-10")
        mgr.submit_survey("VEN-PAR-001", "P4", 4, "Very good", "2026-06-11")
        self.assertEqual(mgr.average_satisfaction("VEN-PAR-001"), 4.5)

        # Revenue report
        rep = mgr.revenue_report("VEN-PAR-002")
        self.assertEqual(rep["gross_revenue"], money("71.00"))
        self.assertEqual(rep["maintenance_costs"], money("25.00"))
        self.assertEqual(rep["net_revenue"], money("46.00"))

    def test_accessibility_cli_bilingual_rtl_ltr_and_aria_live(self) -> None:
        world = build_paradise_sports_district()
        player = CharacterProfile("PLY-A11Y", "Sighted User")
        self.assertFalse(player.is_blind)

        lines: list[str] = []
        inputs = iter(["1", "swimming", "l", "2", "q"])
        cli = AccessibleSportsCLI(
            venue_registry=world.venues,
            club_registry=world.clubs,
            facility_manager=world.facility_manager,
            character=player,
            lang="en",
            printer=lines.append,
            prompter=lambda _p: next(inputs),
        )
        self.assertEqual(cli.direction, "ltr")
        cli.run_interactive()

        self.assertEqual(cli.lang, "fa")
        self.assertEqual(cli.direction, "rtl")
        self.assertTrue(any('dir="ltr"' in ln and 'aria-live="polite"' in ln for ln in lines))
        self.assertTrue(any('dir="rtl"' in ln and 'aria-live="assertive"' in ln for ln in lines))

        # Direct announcement helpers
        venue = world.venues.get("VEN-PAR-001")
        self.assertIn("کیلومتر", cli.announce_distance_and_location(venue).text)
        self.assertEqual(cli.announce_sport_type(venue).lang, "fa")
        self.assertEqual(cli.announce_capacity_and_hours(venue).direction, "rtl")
        self.assertEqual(cli.announce_ambient_audio(venue).aria_live, AriaLive.POLITE.value)

        # Voice-ready booking failure triggers assertive alert
        fail = cli.voice_ready_book("VEN-MISSING", "2026-06-10", 10, 11)
        self.assertEqual(fail.aria_live, "assertive")
        self.assertEqual(get_dir("fa"), "rtl")
        self.assertEqual(get_dir("en"), "ltr")
        self.assertEqual(announce("cli_welcome", "fa", AriaLive.POLITE).direction, "rtl")

    def test_schema_version_1_and_delta_json_round_trip(self) -> None:
        world = build_paradise_sports_district()
        base = world.to_dict()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)
        self.assertEqual(SCHEMA_VERSION, 1)

        # Mutate state
        world.facility_manager.book_hall("VEN-PAR-001", "PLY-D1", "2026-06-20", 10, 11, athletes_count=2)
        world.clubs.get("CLB-PAR-001").signup_member(
            "MEM-D1", "PLY-D1", "Delta Player", MembershipCycle.ANNUAL, "2026-06-20", adapters=world.adapters
        )

        delta_env = world.compute_delta_from(base)
        self.assertEqual(delta_env["schema_version"], 1)
        self.assertEqual(delta_env["kind"], "delta")
        self.assertTrue(len(delta_env["delta"]) > 0)

        restored = SportsInfrastructureWorld.from_delta(base, delta_env)
        self.assertEqual(restored.to_dict(), world.to_dict())

        # File save/load round-trip
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "sports_state.json"
            world.save_json(p)
            loaded = SportsInfrastructureWorld.load_json(p)
            self.assertEqual(loaded.to_dict(), world.to_dict())

        # Unsupported schema_version rejected
        bad = json.loads(json.dumps(base))
        bad["schema_version"] = 99
        with self.assertRaises(ValueError):
            SportsInfrastructureWorld.from_dict(bad)

    def test_acceptance_demo(self) -> None:
        summary = run_acceptance_scenario()
        self.assertFalse(summary["player_is_blind"])
        self.assertEqual(summary["regions_count"], 1002)
        self.assertEqual(summary["booking_id"], "BKG-00001")
        self.assertEqual(summary["club_revenue"], "45.00")
        self.assertEqual(summary["booking_total_fee"], "100.00")  # 2h*30=60 base + 30 peak + 2*5=10 eq
        self.assertEqual(summary["survey_rating"], 5)
        self.assertEqual(summary["restored_booking_count"], 1)


if __name__ == "__main__":
    unittest.main()
