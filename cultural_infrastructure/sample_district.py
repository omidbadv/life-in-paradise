"""Section F: Complete Runnable Fictional Cultural District.

All institutions, venues, artistic works, and NPC artists in this sample
district are strictly fictional / in-world.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .artists import (
    ArtisticDiscipline,
    CollaborationProject,
    NPCArtist,
    WorkScheduleSlot,
    collaborate,
    register_rivalry,
)
from .i18n import LocalizedText
from .institutions import (
    CalendarEntry,
    CenterPerformanceReport,
    CulturalCalendar,
    CulturalDevelopmentPlan,
    CulturalGrant,
    CulturalInstitution,
    DevelopmentGoal,
    InstitutionType,
)
from .neighborhood_culture import (
    CulturalGroup,
    LegalStreetArtActivity,
    NeighborhoodCulture,
)
from .operations import CulturalEvent, EquipmentItem, VenueManager, VisitorSurvey
from .serialization import SCHEMA_VERSION, apply_delta, compute_delta, money
from .venues import VenueType, create_venue


@dataclass
class CulturalDistrict:
    """Aggregate root holding an entire simulated cultural district."""

    district_id: str
    name: LocalizedText
    neighborhood: NeighborhoodCulture
    institutions: List[CulturalInstitution] = field(default_factory=list)
    venue_managers: List[VenueManager] = field(default_factory=list)
    artists: List[NPCArtist] = field(default_factory=list)
    collaborations: List[CollaborationProject] = field(default_factory=list)
    calendar: CulturalCalendar = field(
        default_factory=lambda: CulturalCalendar(
            calendar_id="cal_default",
            title=LocalizedText(en="City Cultural Calendar", fa="تقویم فرهنگی شهر"),
        )
    )

    @property
    def total_revenue(self) -> Decimal:
        return money(sum((m.total_revenue for m in self.venue_managers), Decimal("0.00")))

    @property
    def total_expenses(self) -> Decimal:
        return money(sum((m.total_expenses for m in self.venue_managers), Decimal("0.00")))

    @property
    def total_attendance(self) -> int:
        return sum(m.total_attendance for m in self.venue_managers)

    def get_venue_manager(self, venue_id: str) -> VenueManager:
        for mgr in self.venue_managers:
            if mgr.venue.venue_id == venue_id:
                return mgr
        raise KeyError(f"Venue {venue_id!r} not found.")

    def get_artist(self, artist_id: str) -> NPCArtist:
        for artist in self.artists:
            if artist.artist_id == artist_id:
                return artist
        raise KeyError(f"Artist {artist_id!r} not found.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "district_id": self.district_id,
            "name": self.name.to_dict(),
            "neighborhood": self.neighborhood.to_dict(),
            "institutions": {inst.institution_id: inst.to_dict() for inst in self.institutions},
            "venue_managers": {mgr.venue.venue_id: mgr.to_dict() for mgr in self.venue_managers},
            "artists": {a.artist_id: a.to_dict() for a in self.artists},
            "collaborations": [c.to_dict() for c in self.collaborations],
            "calendar": self.calendar.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalDistrict":
        inst_map = data.get("institutions", {})
        mgr_map = data.get("venue_managers", {})
        art_map = data.get("artists", {})

        inst_list = (
            [CulturalInstitution.from_dict(v) for v in inst_map.values()]
            if isinstance(inst_map, dict)
            else [CulturalInstitution.from_dict(v) for v in inst_map]
        )
        mgr_list = (
            [VenueManager.from_dict(v) for v in mgr_map.values()]
            if isinstance(mgr_map, dict)
            else [VenueManager.from_dict(v) for v in mgr_map]
        )
        art_list = (
            [NPCArtist.from_dict(v) for v in art_map.values()]
            if isinstance(art_map, dict)
            else [NPCArtist.from_dict(v) for v in art_map]
        )
        return cls(
            district_id=data["district_id"],
            name=LocalizedText.from_dict(data["name"]),
            neighborhood=NeighborhoodCulture.from_dict(data["neighborhood"]),
            institutions=inst_list,
            venue_managers=mgr_list,
            artists=art_list,
            collaborations=[CollaborationProject.from_dict(c) for c in data.get("collaborations", [])],
            calendar=CulturalCalendar.from_dict(data["calendar"]),
        )

    def diff_from(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Return a JSON-serializable delta from `previous_snapshot` to current state."""
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def load_with_delta(cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]) -> "CulturalDistrict":
        """Reconstruct a CulturalDistrict by applying a delta to `base_snapshot`."""
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)


def build_sample_district() -> CulturalDistrict:
    """Build the complete fictional 'Amber Lantern Cultural Quarter' district."""
    district_id = "dist_amber_lantern"

    # --- Section B: Active Cultural Venues ---
    v_concert = create_venue(
        venue_id="v_saffron_hall",
        name=LocalizedText(en="Saffron Echoes Concert Hall", fa="تالار کنسرت پژواک زعفران"),
        venue_type=VenueType.CONCERT_HALL,
        district_id=district_id,
        capacity=400,
        service_price=Decimal("42.00"),
        operating_hours="10:00-23:00",
        amenities=["acoustic_shell", "tactile_map", "coat_check", "cafe"],
        is_flagship=True,
    )
    v_theater = create_venue(
        venue_id="v_lantern_theater",
        name=LocalizedText(en="Lantern Court Theater", fa="تئاتر حیاط فانوس"),
        venue_type=VenueType.THEATER,
        district_id=district_id,
        capacity=180,
        service_price=Decimal("28.50"),
        operating_hours="12:00-22:30",
        amenities=["revolving_stage", "hearing_loop", "green_room"],
        is_flagship=True,
    )
    v_gallery = create_venue(
        venue_id="v_cedar_gallery",
        name=LocalizedText(en="Cedarwind Art Gallery", fa="نگارخانه نسیم سرو"),
        venue_type=VenueType.ART_GALLERY,
        district_id=district_id,
        capacity=120,
        service_price=Decimal("12.00"),
        operating_hours="09:00-20:00",
        amenities=["daylight_atrium", "audio_guide_dock", "sculpture_court"],
    )
    v_farhangsara = create_venue(
        venue_id="v_amber_farhangsara",
        name=LocalizedText(en="Amber Quarter Farhangsara", fa="فرهنگسرای محله کهربا"),
        venue_type=VenueType.CULTURE_CENTER,
        district_id=district_id,
        capacity=250,
        service_price=Decimal("8.00"),
        operating_hours="08:00-21:00",
        amenities=["community_courtyard", "workshop_rooms", "tea_house"],
        is_flagship=True,
    )
    v_park = create_venue(
        venue_id="v_willow_park",
        name=LocalizedText(en="Willow Canal Cultural Park", fa="بوستان فرهنگی کانال بید"),
        venue_type=VenueType.CULTURAL_PARK,
        district_id=district_id,
        capacity=600,
        service_price=Decimal("0.00"),
        operating_hours="06:00-23:00",
        amenities=["stone_fountain", "open_pavilion", "shaded_benches"],
    )

    # --- Section A: Cultural Institutions, Budgets, Plans & Calendar ---
    dev_plan = CulturalDevelopmentPlan(
        plan_id="plan_2027_amber",
        title=LocalizedText(en="Amber Quarter 5-Year Cultural Plan", fa="برنامه پنج‌ساله فرهنگی محله کهربا"),
        fiscal_year_start=2026,
        fiscal_year_end=2031,
        goals=[
            DevelopmentGoal(
                goal_id="goal_attendance",
                title=LocalizedText(en="Expand Annual Attendance", fa="افزایش حضور سالانه مخاطبان"),
                target_metric="attendees",
                target_value=50000,
                current_value=18200,
                allocated_budget=Decimal("75000.00"),
            ),
            DevelopmentGoal(
                goal_id="goal_access",
                title=LocalizedText(en="Inclusive Venue Signage", fa="نشانه‌گذاری دسترس‌پذیر فضاها"),
                target_metric="venues_upgraded",
                target_value=5,
                current_value=4,
                allocated_budget=Decimal("22000.00"),
            ),
        ],
    )

    org_city = CulturalInstitution(
        institution_id="inst_city_cao",
        name=LocalizedText(en="Paradise Culture & Arts Organization", fa="سازمان فرهنگ و هنر بهشت"),
        institution_type=InstitutionType.CULTURE_ARTS_ORG,
        district_id=district_id,
        annual_budget=Decimal("250000.00"),
        managed_venue_ids=[v_concert.venue_id, v_theater.venue_id, v_gallery.venue_id],
        development_plan=dev_plan,
    )
    org_support = CulturalInstitution(
        institution_id="inst_artist_guild",
        name=LocalizedText(en="Amber Artists Support Circle", fa="نهاد حمایت از هنرمندان کهربا"),
        institution_type=InstitutionType.ARTIST_SUPPORT_ORG,
        district_id=district_id,
        annual_budget=Decimal("90000.00"),
        managed_venue_ids=[v_farhangsara.venue_id, v_park.venue_id],
    )

    grant_hall = CulturalGrant(
        grant_id="gr_hall_acoustics",
        institution_id=org_city.institution_id,
        recipient_id=v_concert.venue_id,
        recipient_type="venue",
        title=LocalizedText(en="Winter Acoustic Tuning Grant", fa="کمک‌هزینه تنظیم آکوستیک زمستانی"),
        amount=Decimal("18000.00"),
        fiscal_year=2026,
        purpose="Seasonal hall tuning and accessibility signage",
    )
    org_city.award_grant(grant_hall)
    org_city.disburse_grant(grant_hall.grant_id)

    grant_community = CulturalGrant(
        grant_id="gr_lantern_festival",
        institution_id=org_support.institution_id,
        recipient_id=v_farhangsara.venue_id,
        recipient_type="venue",
        title=LocalizedText(en="Neighborhood Lantern Showcase Grant", fa="کمک‌هزینه جشنواره فانوس محله"),
        amount=Decimal("9500.00"),
        fiscal_year=2026,
        purpose="Community crafts workshops and free courtyard concerts",
    )
    org_support.award_grant(grant_community)

    # --- Section D: Fictional NPC Artists (sighted by default: is_blind=False) ---
    art_dara = NPCArtist(
        artist_id="art_dara_rostami",
        name=LocalizedText(en="Dara Rostami", fa="دارا رستمی"),
        discipline=ArtisticDiscipline.MUSIC,
        skill=82,
        experience_points=260,
        fame=68,
        income=Decimal("14200.00"),
        interests=["acoustic_strings", "chamber_scoring", "public_workshops"],
        work_schedule=[
            WorkScheduleSlot(
                day_or_date="Saturday",
                start_time="14:00",
                end_time="18:00",
                venue_id=v_concert.venue_id,
                activity=LocalizedText(en="Ensemble rehearsal", fa="تمرین گروهی"),
            )
        ],
        portfolio_works=[
            LocalizedText(en="Nocturne for Three Santurs", fa="شبانه برای سه سنتور")
        ],
    )
    art_shirin = NPCArtist(
        artist_id="art_shirin_azari",
        name=LocalizedText(en="Shirin Azari", fa="شیرین آذری"),
        discipline=ArtisticDiscipline.THEATER,
        skill=79,
        experience_points=220,
        fame=61,
        income=Decimal("11800.00"),
        interests=["stage_lighting", "dramatic_soundscapes", "youth_theater"],
        work_schedule=[
            WorkScheduleSlot(
                day_or_date="Sunday",
                start_time="16:00",
                end_time="20:00",
                venue_id=v_theater.venue_id,
                activity=LocalizedText(en="Blocking and cue check", fa="میزانسن و هماهنگی صدا"),
            )
        ],
        portfolio_works=[
            LocalizedText(en="Glass Lanterns Over the Canal", fa="فانوس‌های شیشه‌ای بر فراز کانال")
        ],
    )
    art_kourosh = NPCArtist(
        artist_id="art_kourosh_parsi",
        name=LocalizedText(en="Kourosh Parsi", fa="کوروش پارسی"),
        discipline=ArtisticDiscipline.VISUAL_ARTS,
        skill=75,
        experience_points=140,
        fame=54,
        income=Decimal("8950.00"),
        interests=["light_installations", "botanical_sketching", "public_murals"],
        work_schedule=[
            WorkScheduleSlot(
                day_or_date="Monday",
                start_time="10:00",
                end_time="15:00",
                venue_id=v_gallery.venue_id,
                activity=LocalizedText(en="Gallery curatorial setup", fa="چیدمان نمایشگاه"),
            )
        ],
        portfolio_works=[
            LocalizedText(en="Twilight Study of Cedar Square", fa="مطالعه گرگ‌ومیش میدان سرو")
        ],
    )

    collab_1 = collaborate(
        art_dara,
        art_shirin,
        project_id="col_amber_courtyard",
        work_title=LocalizedText(
            en="Echoes of the Amber Courtyard",
            fa="پژواک‌های حیاط کهربا",
        ),
        venue_id=v_concert.venue_id,
        discipline=ArtisticDiscipline.MUSIC,
        total_fee=Decimal("4200.00"),
        xp_reward=60,
    )
    register_rivalry(
        art_shirin,
        art_kourosh,
        reason=LocalizedText(
            en="Competing headliner slots for the Autumn Lantern Festival",
            fa="رقابت برای نوبت اجرای اصلی جشنواره پاییزی فانوس",
        ),
        intensity=58,
    )

    # --- Section C: Venue Management, Events, Ticketing, Surveys & Maintenance ---
    mgr_concert = VenueManager(
        v_concert,
        manager_name=LocalizedText(en="Niloofar Saberi", fa="نیلوفر صابری"),
    )
    mgr_concert.hire_staff("stf_c1", LocalizedText(en="Peyman Darabi", fa="پیمان دارابی"), "sound_engineer", "3200.00")
    mgr_concert.hire_staff("stf_c2", LocalizedText(en="Setareh Moradi", fa="ستاره مرادی"), "box_office", "2100.00")
    mgr_concert.schedule_shift("stf_c1", "2026-12-30", "17:00", "23:00", "live_mix")
    mgr_concert.add_equipment(
        EquipmentItem(
            item_id="eq_mic_array",
            name=LocalizedText(en="Acoustic Condenser Array", fa="آرایه میکروفون آکوستیک"),
            category="audio",
            quantity=6,
            replacement_cost=Decimal("4800.00"),
        )
    )
    mgr_concert.record_revenue("grant", grant_hall.amount, "2026-12-01", "City winter acoustic grant")
    mgr_concert.run_payroll("2026-12-28")
    ev_concert = CulturalEvent(
        event_id="ev_amber_echoes",
        venue_id=v_concert.venue_id,
        title=LocalizedText(en="Amber Courtyard Premiere", fa="اجرای نخست حیاط کهربا"),
        work_title=collab_1.work_title,
        date="2026-12-30",
        start_time="19:30",
        end_time="21:30",
        ticket_price=Decimal("42.00"),
        capacity=400,
        artist_ids=[art_dara.artist_id, art_shirin.artist_id],
        category="concert",
    )
    mgr_concert.schedule_event(ev_concert, organizer_name="Paradise Culture & Arts Organization")
    mgr_concert.sell_tickets(ev_concert.event_id, 340, "2026-12-30")
    mgr_concert.record_survey(
        VisitorSurvey(
            survey_id="sv_c_01",
            venue_id=v_concert.venue_id,
            event_id=ev_concert.event_id,
            date="2026-12-30",
            overall_rating=5,
            acoustics_rating=5,
            accessibility_rating=5,
            comment=LocalizedText(
                en="Clear spatial acoustics and effortless entry.",
                fa="آکوستیک فضایی بسیار شفاف و ورود آسان.",
            ),
        )
    )
    mgr_concert.log_complaint(
        date="2026-12-30",
        category="queue",
        description=LocalizedText(en="West lobby line moved slowly at 19:15.", fa="صف ورودی غربی در ساعت ۱۹:۱۵ کند بود."),
        severity="low",
    )
    tkt_lighting = mgr_concert.open_maintenance_ticket(
        issue=LocalizedText(en="Replace balcony sconce dimmer", fa="تعویض دیمر چراغ‌های بالکن"),
        priority="medium",
        estimated_cost="650.00",
        reported_date="2026-12-20",
    )
    mgr_concert.complete_maintenance_ticket(tkt_lighting.ticket_id, "620.00", "2026-12-27")

    mgr_theater = VenueManager(
        v_theater,
        manager_name=LocalizedText(en="Ramin Mehrabi", fa="رامین مهرابی"),
    )
    mgr_theater.hire_staff("stf_t1", LocalizedText(en="Laleh Farhadi", fa="لاله فرهادی"), "curator", "2900.00")
    mgr_theater.run_payroll("2026-12-28")
    ev_theater = CulturalEvent(
        event_id="ev_glass_lanterns",
        venue_id=v_theater.venue_id,
        title=LocalizedText(en="Glass Lanterns Stage Night", fa="شب نمایش فانوس‌های شیشه‌ای"),
        work_title=LocalizedText(en="Glass Lanterns Over the Canal", fa="فانوس‌های شیشه‌ای بر فراز کانال"),
        date="2026-12-31",
        start_time="18:30",
        end_time="20:30",
        ticket_price=Decimal("28.50"),
        capacity=180,
        artist_ids=[art_shirin.artist_id],
        category="theater",
    )
    mgr_theater.schedule_event(ev_theater)
    mgr_theater.sell_tickets(ev_theater.event_id, 155, "2026-12-30")
    mgr_theater.record_survey(
        VisitorSurvey(
            survey_id="sv_t_01",
            venue_id=v_theater.venue_id,
            event_id=ev_theater.event_id,
            date="2026-12-30",
            overall_rating=4,
            acoustics_rating=5,
            accessibility_rating=4,
        )
    )

    mgr_gallery = VenueManager(v_gallery, manager_name=LocalizedText(en="Saba Karimi", fa="صبا کریمی"))
    ev_gallery = CulturalEvent(
        event_id="ev_cedar_twilight",
        venue_id=v_gallery.venue_id,
        title=LocalizedText(en="Twilight Studies Exhibition", fa="نمایشگاه مطالعات گرگ‌ومیش"),
        work_title=LocalizedText(en="Twilight Study of Cedar Square", fa="مطالعه گرگ‌ومیش میدان سرو"),
        date="2027-01-02",
        start_time="11:00",
        end_time="19:00",
        ticket_price=Decimal("12.00"),
        capacity=120,
        artist_ids=[art_kourosh.artist_id],
        category="exhibition",
    )
    mgr_gallery.schedule_event(ev_gallery)
    mgr_gallery.sell_tickets(ev_gallery.event_id, 95, "2026-12-30")

    mgr_farhangsara = VenueManager(v_farhangsara, manager_name=LocalizedText(en="Arash Navabi", fa="آرش نوابی"))
    mgr_farhangsara.record_revenue("grant", grant_community.amount, "2026-12-10", "Lantern showcase grant")

    mgr_park = VenueManager(v_park, manager_name=LocalizedText(en="Mina Dastgir", fa="مینا دستگیر"))

    managers = [mgr_concert, mgr_theater, mgr_gallery, mgr_farhangsara, mgr_park]

    # City Cultural Calendar
    calendar = CulturalCalendar(
        calendar_id="cal_amber_lantern",
        title=LocalizedText(en="Amber Lantern City Cultural Calendar", fa="تقویم فرهنگی فانوس کهربا"),
    )
    for ev, inst_id in (
        (ev_concert, org_city.institution_id),
        (ev_theater, org_city.institution_id),
        (ev_gallery, org_city.institution_id),
    ):
        calendar.add_entry(
            CalendarEntry(
                entry_id=f"cal_{ev.event_id}",
                title=ev.title,
                date=ev.date,
                venue_id=ev.venue_id,
                institution_id=inst_id,
                category=ev.category,
                start_time=ev.start_time,
                end_time=ev.end_time,
            )
        )

    # Performance report for City Organization
    org_city.add_report(
        CenterPerformanceReport(
            report_id="rep_2026_q4",
            institution_id=org_city.institution_id,
            period_label="2026-Q4",
            events_hosted=3,
            total_attendance=ev_concert.tickets_sold + ev_theater.tickets_sold + ev_gallery.tickets_sold,
            revenue=mgr_concert.total_revenue + mgr_theater.total_revenue + mgr_gallery.total_revenue,
            expenses=mgr_concert.total_expenses + mgr_theater.total_expenses + mgr_gallery.total_expenses,
            grants_distributed=grant_hall.amount,
            avg_satisfaction=Decimal("4.50"),
            notes=LocalizedText(
                en="Strong premiere turnout with high acoustic satisfaction.",
                fa="استقبال خوب از اجرای نخست با رضایت بالای آکوستیک.",
            ),
        )
    )

    # --- Section E: Neighborhood Cultural Identity ---
    neighborhood = NeighborhoodCulture(
        neighborhood_id="nbhd_amber_lantern",
        name=LocalizedText(en="Amber Lantern Cultural Quarter", fa="محله فرهنگی فانوس کهربا"),
        identity_tagline=LocalizedText(
            en="Acoustic courtyards, lantern theater, and living craft studios",
            fa="حیاط‌های آکوستیک، تئاتر فانوس و کارگاه‌های زنده صنایع دستی",
        ),
        popular_activities=[
            LocalizedText(en="Evening acoustic concerts", fa="کنسرت‌های آکوستیک شامگاهی"),
            LocalizedText(en="Lantern courtyard theater", fa="تئاتر حیاط فانوس"),
            LocalizedText(en="Botanical charcoal workshops", fa="کارگاه‌های طراحی گیاه‌شناسی با زغال"),
        ],
        flagship_venue_ids=[v_concert.venue_id, v_theater.venue_id, v_farhangsara.venue_id],
        local_event_ids=[ev_concert.event_id, ev_theater.event_id, ev_gallery.event_id],
        cultural_groups=[
            CulturalGroup(
                group_id="grp_canal_strings",
                name=LocalizedText(en="Canal Strings Collective", fa="همنوازان زهی کانال"),
                focus="chamber_music",
                member_count=18,
                home_venue_id=v_concert.venue_id,
            ),
            CulturalGroup(
                group_id="grp_lantern_makers",
                name=LocalizedText(en="Amber Lantern Crafters", fa="فانوس‌سازان کهربا"),
                focus="handicrafts",
                member_count=26,
                home_venue_id=v_farhangsara.venue_id,
            ),
        ],
        street_art_activities=[
            LegalStreetArtActivity(
                activity_id="sa_canal_chalk",
                title=LocalizedText(en="Seasonal Canal Chalk Plaza", fa="نقاشی گچی فصلی میدان کانال"),
                kind="chalk_plaza",
                location_label=LocalizedText(en="Willow Canal North Steps", fa="پله‌های شمالی کانال بید"),
                permit_code="PERMIT-2026-CL-104",
                lead_artist_id=art_kourosh.artist_id,
                estimated_viewers=420,
            ),
            LegalStreetArtActivity(
                activity_id="sa_acoustic_pavilion",
                title=LocalizedText(en="Twilight Pavilion Busking", fa="نوازندگی آکوستیک شامگاهی آلاچیق"),
                kind="acoustic_busking",
                location_label=LocalizedText(en="Willow Canal Cultural Park", fa="بوستان فرهنگی کانال بید"),
                permit_code="PERMIT-2026-AB-209",
                lead_artist_id=art_dara.artist_id,
                estimated_viewers=280,
            ),
        ],
    )

    return CulturalDistrict(
        district_id=district_id,
        name=LocalizedText(en="Amber Lantern Cultural Quarter", fa="محله فرهنگی فانوس کهربا"),
        neighborhood=neighborhood,
        institutions=[org_city, org_support],
        venue_managers=managers,
        artists=[art_dara, art_shirin, art_kourosh],
        collaborations=[collab_1],
        calendar=calendar,
    )
