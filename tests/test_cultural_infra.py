"""Unit tests for Creative Civilization Package 01: cultural_infrastructure."""

from __future__ import annotations

from decimal import Decimal
import unittest

from cultural_infrastructure import (
    SCHEMA_VERSION,
    ArtisticDiscipline,
    CalendarEntry,
    CenterPerformanceReport,
    CulturalCalendar,
    CulturalDevelopmentPlan,
    CulturalDistrict,
    CulturalDistrictCLI,
    CulturalEvent,
    CulturalGrant,
    CulturalInstitution,
    DevelopmentGoal,
    EquipmentItem,
    InstitutionType,
    LegalStreetArtActivity,
    LocalizedText,
    NPCArtist,
    StaffMember,
    VenueManager,
    VenueType,
    VisitorSurvey,
    announce,
    apply_delta,
    build_sample_district,
    collaborate,
    compute_delta,
    create_venue,
    default_ambient_cue_for_type,
    dumps_json,
    get_direction,
    loads_json,
    register_rivalry,
)


class TestInstitutionsSectionA(unittest.TestCase):
    def test_decimal_grants_budget_plan_report_and_calendar(self) -> None:
        plan = CulturalDevelopmentPlan(
            plan_id="p1",
            title=LocalizedText("Plan A", "برنامه الف"),
            fiscal_year_start=2026,
            fiscal_year_end=2030,
            goals=[
                DevelopmentGoal("g1", LocalizedText("Goal", "هدف"), "events", 10, 5, Decimal("12000.00"))
            ],
        )
        self.assertEqual(plan.total_allocated, Decimal("12000.00"))
        self.assertEqual(plan.average_completion, Decimal("0.50"))

        inst = CulturalInstitution(
            institution_id="inst_1",
            name=LocalizedText("Test Farhangsara", "فرهنگسرای آزمایشی"),
            institution_type=InstitutionType.COMMUNITY_CULTURE_CENTER,
            district_id="d1",
            annual_budget=Decimal("10000.00"),
            development_plan=plan,
        )
        grant = CulturalGrant(
            grant_id="gr_1",
            institution_id="inst_1",
            recipient_id="v1",
            recipient_type="venue",
            title=LocalizedText("Seed Grant", "کمک‌هزینه اولیه"),
            amount=Decimal("2500.50"),
            fiscal_year=2026,
        )
        inst.award_grant(grant)
        self.assertEqual(inst.remaining_budget, Decimal("7499.50"))
        inst.disburse_grant("gr_1")
        self.assertEqual(grant.status, "disbursed")

        with self.assertRaises(ValueError):
            inst.award_grant(
                CulturalGrant(
                    grant_id="gr_over",
                    institution_id="inst_1",
                    recipient_id="v1",
                    recipient_type="venue",
                    title=LocalizedText("Too Big", "بیش از بودجه"),
                    amount=Decimal("9000.00"),
                    fiscal_year=2026,
                )
            )

        report = CenterPerformanceReport(
            report_id="r1",
            institution_id="inst_1",
            period_label="2026-Q4",
            events_hosted=4,
            total_attendance=320,
            revenue=Decimal("8000.00"),
            expenses=Decimal("3000.00"),
            grants_distributed=Decimal("2500.50"),
            avg_satisfaction=Decimal("4.60"),
        )
        self.assertEqual(report.net_balance, Decimal("2499.50"))
        inst.add_report(report)

        cal = CulturalCalendar("c1", LocalizedText("City Cal", "تقویم شهر"))
        cal.add_entry(
            CalendarEntry("e1", LocalizedText("Opening", "افتتاحیه"), "2026-12-30", "v1", "inst_1", "concert")
        )
        self.assertEqual(len(cal.entries_for_date("2026-12-30")), 1)
        self.assertEqual(len(cal.entries_for_venue("v1")), 1)

        reloaded = CulturalInstitution.from_dict(loads_json(dumps_json(inst.to_dict())))
        self.assertEqual(reloaded.remaining_budget, Decimal("7499.50"))
        self.assertEqual(reloaded.grants[0].status, "disbursed")


class TestVenuesSectionB(unittest.TestCase):
    def test_all_20_venue_types_and_ambient_audio_cues(self) -> None:
        all_types = list(VenueType)
        self.assertEqual(len(all_types), 20)
        for vtype in all_types:
            cue = default_ambient_cue_for_type(vtype)
            self.assertTrue(cue.cue_id.startswith("amb_"))
            self.assertEqual(cue.engine_channel, "audio_sfx_engine.ambient")
            venue = create_venue(
                venue_id=f"v_{vtype.value}",
                name=LocalizedText(en=f"Fictional {vtype.value}", fa=f"فضای {vtype.value}"),
                venue_type=vtype,
                district_id="dist_test",
                capacity=100,
                service_price=Decimal("15.25"),
            )
            self.assertEqual(venue.ambient_cue.cue_id, cue.cue_id)
            self.assertIn("layers:", venue.spatial_summary("en"))
            self.assertIn("لایه‌ها:", venue.spatial_summary("fa"))
            reloaded = venue.from_dict(venue.to_dict())
            self.assertEqual(reloaded.service_price, Decimal("15.25"))
            self.assertEqual(reloaded.venue_type, vtype)


class TestOperationsSectionC(unittest.TestCase):
    def test_booking_ticketing_capacity_ledger_complaints_surveys_maintenance(self) -> None:
        venue = create_venue(
            venue_id="v_op",
            name=LocalizedText("Test Hall", "تالار تست"),
            venue_type=VenueType.CONCERT_HALL,
            district_id="d1",
            capacity=50,
            service_price=Decimal("20.00"),
        )
        mgr = VenueManager(venue)
        staff = mgr.hire_staff("s1", LocalizedText("Ali", "علی"), "sound_engineer", Decimal("1500.00"))
        self.assertFalse(staff.is_blind)
        mgr.schedule_shift("s1", "2026-12-30", "17:00", "22:00", "mix")
        mgr.add_equipment(EquipmentItem("eq1", LocalizedText("Mixer", "میکسر"), "audio", 1, replacement_cost=Decimal("900.00")))

        ev = CulturalEvent(
            event_id="ev1",
            venue_id="v_op",
            title=LocalizedText("Winter Recital", "رسیتال زمستانی"),
            work_title=LocalizedText("Amber Study", "اتود کهربا"),
            date="2026-12-30",
            start_time="19:00",
            end_time="21:00",
            ticket_price=Decimal("20.00"),
            capacity=50,
        )
        mgr.schedule_event(ev)

        # Overlapping booking must be rejected
        with self.assertRaises(ValueError):
            mgr.book_hall("ev2", "Outside Group", "2026-12-30", "20:00", "22:00")

        rev = mgr.sell_tickets("ev1", 40, "2026-12-30")
        self.assertEqual(rev, Decimal("800.00"))
        self.assertEqual(ev.seats_remaining, 10)

        # Over-capacity sale must be rejected
        with self.assertRaises(ValueError):
            mgr.sell_tickets("ev1", 11, "2026-12-30")

        mgr.run_payroll("2026-12-30")
        tkt = mgr.open_maintenance_ticket(LocalizedText("Door hinge", "لولای در"), "low", "120.00")
        mgr.complete_maintenance_ticket(tkt.ticket_id, "110.50", "2026-12-30")
        self.assertEqual(tkt.status, "completed")
        self.assertEqual(mgr.total_revenue, Decimal("800.00"))
        self.assertEqual(mgr.total_expenses, Decimal("1610.50"))
        self.assertEqual(mgr.net_income, Decimal("-810.50"))

        cmp_rec = mgr.log_complaint("2026-12-30", "seating", LocalizedText("Cool draft", "جریان هوای سرد"))
        mgr.resolve_complaint(cmp_rec.complaint_id)
        self.assertEqual(cmp_rec.status, "resolved")

        mgr.record_survey(VisitorSurvey("sv1", "v_op", "ev1", "2026-12-30", 5, 4, 5))
        self.assertEqual(mgr.average_satisfaction, Decimal("5.00"))


class TestArtistsSectionD(unittest.TestCase):
    def test_collaboration_rivalry_income_career_and_sighted_default(self) -> None:
        a = NPCArtist("a1", LocalizedText("Artist One", "هنرمند یک"), ArtisticDiscipline.MUSIC, 60, 80, 30, Decimal("500.00"))
        b = NPCArtist("a2", LocalizedText("Artist Two", "هنرمند دو"), ArtisticDiscipline.THEATER, 65, 90, 35, Decimal("700.00"))
        c = NPCArtist("a3", LocalizedText("Artist Three", "هنرمند سه"), ArtisticDiscipline.VISUAL_ARTS, 70, 120, 40, Decimal("300.00"))

        self.assertFalse(a.is_blind)
        self.assertFalse(b.is_blind)
        self.assertEqual(a.career_stage, "emerging")

        collab = collaborate(
            a,
            b,
            project_id="col1",
            work_title=LocalizedText("Lantern Suite", "سوئیت فانوس"),
            venue_id="v1",
            discipline=ArtisticDiscipline.MUSIC,
            total_fee=Decimal("1000.00"),
            xp_reward=40,
        )
        self.assertEqual(collab.payout_per_artist, Decimal("500.00"))
        self.assertEqual(a.income, Decimal("1000.00"))
        self.assertEqual(b.income, Decimal("1200.00"))
        self.assertEqual(a.career_stage, "established")
        self.assertIn("a2", a.collaborators)
        self.assertIn("a1", b.collaborators)

        register_rivalry(b, c, LocalizedText("Festival slot", "نوبت جشنواره"), intensity=70)
        self.assertIn("a3", b.rivals)
        self.assertIn("a2", c.rivals)


class TestNeighborhoodAndSampleDistrictSectionsEF(unittest.TestCase):
    def test_legal_street_art_constraint(self) -> None:
        with self.assertRaises(ValueError):
            LegalStreetArtActivity(
                activity_id="bad_sa",
                title=LocalizedText("Illegal tag", "دیوارنویسی غیرمجاز"),
                kind="permitted_mural",
                location_label=LocalizedText("Wall", "دیوار"),
                permit_code="NONE",
                is_legal=False,
            )

    def test_sample_district_economy_and_delta_json_roundtrip(self) -> None:
        district = build_sample_district()
        self.assertGreaterEqual(len(district.venue_managers), 5)
        self.assertGreaterEqual(len(district.artists), 3)
        self.assertGreater(district.total_attendance, 0)
        self.assertGreater(district.total_revenue, Decimal("0.00"))

        # All characters sighted by default
        for artist in district.artists:
            self.assertFalse(artist.is_blind)
        for mgr in district.venue_managers:
            for member in mgr.staff:
                self.assertFalse(member.is_blind)

        # Neighborhood attractiveness & economic impact
        score = district.neighborhood.compute_attractiveness_score(district.venue_managers)
        impact = district.neighborhood.compute_economic_impact(district.venue_managers)
        self.assertGreater(score, Decimal("50.00"))
        self.assertLessEqual(score, Decimal("100.00"))
        self.assertGreater(impact.total_economic_impact, impact.direct_ticket_revenue)

        # Base snapshot & delta JSON round-trip with schema_version = 1
        base_snapshot = district.to_dict()
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)
        base_json = loads_json(dumps_json(base_snapshot))

        # Mutate state: sell 10 more tickets at concert hall & boost artist income
        concert_mgr = district.get_venue_manager("v_saffron_hall")
        concert_mgr.sell_tickets("ev_amber_echoes", 10, "2026-12-30")
        district.get_artist("art_dara_rostami").earn_income(Decimal("250.00"))

        delta = district.diff_from(base_json)
        self.assertEqual(delta["schema_version"], SCHEMA_VERSION)
        delta_json = loads_json(dumps_json(delta))
        rebuilt = CulturalDistrict.load_with_delta(base_json, delta_json)

        self.assertEqual(rebuilt.total_attendance, district.total_attendance)
        self.assertEqual(rebuilt.total_revenue, district.total_revenue)
        self.assertEqual(
            rebuilt.get_artist("art_dara_rostami").income,
            district.get_artist("art_dara_rostami").income,
        )

        # Full compute_delta / apply_delta sanity check with deletion
        d_raw = compute_delta({"schema_version": 1, "a": 1, "b": 2}, {"schema_version": 1, "a": 3, "c": 4})
        self.assertEqual(apply_delta({"schema_version": 1, "a": 1, "b": 2}, d_raw), {"schema_version": 1, "a": 3, "c": 4})

    def test_bilingual_rtl_ltr_aria_live_and_cli(self) -> None:
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")

        en_note = announce("Ticket sold", "بلیت فروخته شد", lang="en", aria_live="polite")
        fa_alert = announce("Over capacity", "ظرفیت تکمیل است", lang="fa", aria_live="assertive")
        self.assertIn("dir=ltr", en_note.format_cli())
        self.assertIn("aria-live=polite", en_note.format_cli())
        self.assertIn("dir=rtl", fa_alert.format_cli())
        self.assertIn("aria-live=assertive", fa_alert.format_cli())
        self.assertEqual(fa_alert.role, "alert")

        captured: list[str] = []
        cli = CulturalDistrictCLI(lang="en", input_fn=lambda _: "q", output_fn=captured.append)
        for key in ("1", "2", "3", "4", "5", "6", "l", "1", "3", "s", "x", "q"):
            cli.handle_choice(key)
        joined = "\n".join(captured)
        self.assertIn("dir=ltr", joined)
        self.assertIn("dir=rtl", joined)
        self.assertIn("aria-live=assertive", joined)
        self.assertIn("amb_concert_hall", joined)


if __name__ == "__main__":
    unittest.main()
