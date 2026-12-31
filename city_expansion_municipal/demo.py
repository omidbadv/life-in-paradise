"""Section I: Complete Simulated Neighborhood Expansion — East Meadow / چمنزار شرقی."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Any

from .impacts import BeforeAfterReport, ImpactAnalyzer, NeighborhoodMetricsSnapshot
from .master_plan import (
    ExpansionBoundary,
    GrowthZone,
    MasterPlan,
    PlanHorizon,
    SatelliteTownship,
    TransitLinkage,
    ZoneType,
)
from .municipality import Municipality, TenderBid
from .npc_developers import (
    NPCDeveloperCompany,
    NPCDeveloperEngine,
    PrivateProject,
    PrivateProjectKind,
)
from .public_spaces import (
    LocalEvent,
    PublicSpace,
    PublicSpaceManager,
    PublicSpaceType,
    SpaceAmenities,
)
from .public_works import PublicWorkType, create_public_work
from .renewal import (
    ParcelCondition,
    RenewalPlan,
    RenewalTarget,
    RenewalType,
    UrbanRenewalManager,
)
from .state import CityExpansionState
from .timeline import (
    DevelopmentTimeline,
    ExecutionStage,
    ResourceBoundGuard,
    TimelineEntry,
)
from .types import (
    AccessibilityAnnouncement,
    CharacterProfile,
    LocalizedText,
    NullConstructionIndustryAdapter,
    NullRealEstateMarketAdapter,
    NullUrbanPlanningAdapter,
    ResourcePool,
)


def run_east_meadow_simulation(
    locale: str = "en",
) -> Dict[str, Any]:
    """Run full East Meadow / چمنزار شرقی expansion from planning to opening ceremony."""
    nbhd_id = "east_meadow"
    start = date(2026, 3, 1)

    # Adapters
    planning_adapter = NullUrbanPlanningAdapter(
        parcels={
            "EM-101": {"parcel_id": "EM-101", "neighborhood_id": nbhd_id, "zone_type": "vacant"},
            "EM-102": {"parcel_id": "EM-102", "neighborhood_id": nbhd_id, "zone_type": "vacant"},
            "EM-103": {"parcel_id": "EM-103", "neighborhood_id": nbhd_id, "zone_type": "vacant"},
        }
    )
    construction_adapter = NullConstructionIndustryAdapter(
        contractors={
            "ctr_atlas": {"name": "Atlas Civil", "available_workforce": 120},
            "ctr_pars": {"name": "Pars Builders", "available_workforce": 100},
        }
    )
    market_adapter = NullRealEstateMarketAdapter(
        land_values={nbhd_id: Decimal("420.00")},
        rents={nbhd_id: Decimal("650.00")},
    )

    # Player profile (sighted by default: is_blind=False)
    player = CharacterProfile(
        character_id="mayor_01",
        name="Omid",
        is_blind=False,
        preferred_locale=locale,
    )

    # Bounded municipal resource pool
    resources = ResourcePool(
        budget=Decimal("3500000.00"),
        materials={
            "asphalt": 600,
            "concrete": 900,
            "steel": 500,
            "soil": 400,
            "timber": 250,
            "brick": 400,
            "stone": 200,
        },
        workforce=150,
    )

    # A. Master Plan
    boundary = ExpansionBoundary(
        boundary_id="ugb_paradise",
        name=LocalizedText("Paradise Urban Growth Boundary", "محدوده توسعه شهری پردیس"),
        area_hectares=Decimal("1200.00"),
        max_buildable_hectares=Decimal("1800.00"),
        effective_date=start,
    )
    master_plan = MasterPlan(
        plan_id="mp_2026",
        city_name=LocalizedText("Paradise City", "شهر پردیس"),
        boundary=boundary,
        base_population=42000,
    )
    zone = GrowthZone(
        zone_id="zone_east_meadow",
        name=LocalizedText("East Meadow", "چمنزار شرقی"),
        zone_type=ZoneType.MIXED,
        horizon=PlanHorizon.SHORT,
        area_hectares=Decimal("85.00"),
        target_population=3200,
        parcel_ids=["EM-101", "EM-102", "EM-103"],
    )
    master_plan.add_growth_zone(zone, planning_adapter=planning_adapter)
    master_plan.add_satellite_township(
        SatelliteTownship(
            township_id="sat_north_ridge",
            name=LocalizedText("North Ridge Township", "شهرک شمال‌کوه"),
            distance_km=Decimal("14.50"),
            target_population=8500,
            horizon=PlanHorizon.MEDIUM,
            transit_corridor_id="tl_east_brt",
            estimated_budget=Decimal("12500000.00"),
        )
    )
    master_plan.add_transit_linkage(
        TransitLinkage(
            linkage_id="tl_east_brt",
            name=LocalizedText("East Meadow BRT Line", "خط بی‌آرتی چمنزار شرقی"),
            source_zone_id=zone.zone_id,
            transit_mode="brt",
            capacity_per_hour=1200,
            linked_services=["school", "park", "clinic"],
        )
    )
    forecast = master_plan.forecast_population_needs(
        horizon=PlanHorizon.SHORT,
        annual_growth_rate=Decimal("0.04"),
        years=3,
    )

    # F. Initialize Before Metrics
    impacts = ImpactAnalyzer()
    impacts.initialize_neighborhood(
        NeighborhoodMetricsSnapshot(
            neighborhood_id=nbhd_id,
            label="before_expansion",
            land_value_per_sqm=Decimal("420.00"),
            avg_monthly_rent=Decimal("650.00"),
            cost_of_living_index=Decimal("100.00"),
            population=1400,
            housing_capacity=520,
            housing_demand_index=Decimal("78.00"),
            construction_jobs=0,
            permanent_jobs=310,
            commercial_activity_index=Decimal("40.00"),
            transit_demand_per_hour=250,
            service_capacity_score=Decimal("38.00"),
        )
    )

    # B. Urban Renewal on one deteriorated adjacent block
    renewal = UrbanRenewalManager()
    old_block = renewal.register_target(
        RenewalTarget(
            target_id="rt_em_old",
            parcel_id="EM-099",
            neighborhood_id=nbhd_id,
            name=LocalizedText("Old Depot Block", "بلوک انبار قدیمی"),
            condition=ParcelCondition.DETERIORATED,
            current_value=Decimal("300000.00"),
            residents_count=45,
            service_score=Decimal("32.00"),
        )
    )
    renewal.create_plan(
        RenewalPlan(
            plan_id="rp_em_01",
            target_id=old_block.target_id,
            neighborhood_id=nbhd_id,
            renewal_type=RenewalType.RESIDENTIAL_COMPLEX,
            title=LocalizedText("Depot Block Renewal", "بازآفرینی بلوک انبار"),
            budget=Decimal("180000.00"),
            contractor_id="ctr_pars",
            duration_days=90,
            start_date=start,
            expected_value_lift_pct=Decimal("25.00"),
        )
    )
    renewal.relocate_residents("rp_em_01", "rel_01", "west_heights", Decimal("800.00"), start)
    renewal.start_plan("rp_em_01")

    # C & D. Municipality + Public Works (Park, New Street, School)
    municipality = Municipality(
        city_name=LocalizedText("Paradise City", "شهر پردیس"),
        capital_budget=Decimal("2800000.00"),
    )
    park_proj = municipality.register_project(
        create_public_work(
            "pw_em_park",
            PublicWorkType.PARK,
            nbhd_id,
            name=LocalizedText("East Meadow Park", "پارک چمنزار شرقی"),
            priority=2,
        )
    )
    street_proj = municipality.register_project(
        create_public_work(
            "pw_em_street",
            PublicWorkType.NEW_STREET,
            nbhd_id,
            name=LocalizedText("Meadow Boulevard", "بلوار چمنزار"),
            priority=1,
        )
    )
    school_proj = municipality.register_project(
        create_public_work(
            "pw_em_school",
            PublicWorkType.SCHOOL,
            nbhd_id,
            name=LocalizedText("East Meadow Primary School", "مدرسه ابتدایی چمنزار شرقی"),
            priority=1,
        )
    )

    timeline = DevelopmentTimeline(current_date=start)
    announcements = []

    # Tender -> Bid -> Award/Contract -> Resource Guard -> Construction -> صورت‌وضعیت -> Handover
    for idx, proj in enumerate([street_proj, park_proj, school_proj], start=1):
        tid = f"tnd_{proj.project_id}"
        cid = f"cnt_{proj.project_id}"
        municipality.open_tender(tid, proj.project_id, start)
        municipality.submit_bid(
            tid,
            TenderBid("ctr_atlas", "Atlas Civil", proj.budget * Decimal("0.94"), proj.duration_days, Decimal("90.00")),
        )
        municipality.submit_bid(
            tid,
            TenderBid("ctr_pars", "Pars Builders", proj.budget * Decimal("0.98"), proj.duration_days - 5, Decimal("85.00")),
        )
        contract = municipality.award_tender_and_sign_contract(tid, cid, start + timedelta(days=5))

        # Resource-bound guard consumes real budget, materials & workforce
        ResourceBoundGuard.validate_and_reserve(
            pool=resources,
            required_budget=contract.contract_amount,
            required_materials=proj.resources,
            required_workforce=proj.workforce,
            project_label=proj.name.en,
        )
        construction_adapter.reserve_workforce(contract.contractor_id, proj.workforce)

        tl_entry = timeline.add_entry(
            TimelineEntry(
                entry_id=f"tl_{proj.project_id}",
                project_id=proj.project_id,
                neighborhood_id=nbhd_id,
                stage=ExecutionStage.CONSTRUCTION,
                start_date=start + timedelta(days=6),
                planned_end_date=start + timedelta(days=6 + contract.duration_days),
            )
        )

        # Progress & Inspection
        proj.advance_progress(Decimal("50.00"))
        construction_adapter.record_stage_progress(proj.project_id, "midpoint", proj.progress_pct)
        municipality.record_supervision(
            f"ins_{idx}_mid",
            proj.project_id,
            start + timedelta(days=45),
            "Eng. Rahimi",
            Decimal("50.00"),
            True,
            LocalizedText("Midpoint structure passed.", "بازرسی میانی تأیید شد."),
        )
        # First progress payment certificate (صورت‌وضعیت)
        cert_id = f"cert_{proj.project_id}_1"
        municipality.submit_progress_payment_certificate(
            cert_id, cid, Decimal("50.00"), start + timedelta(days=46)
        )
        municipality.approve_progress_payment_certificate(cert_id, start + timedelta(days=48))

        # Finish project
        proj.advance_progress(Decimal("50.00"))
        construction_adapter.record_stage_progress(proj.project_id, "completed", proj.progress_pct)
        cert_id_2 = f"cert_{proj.project_id}_2"
        municipality.submit_progress_payment_certificate(
            cert_id_2, cid, Decimal("50.00"), start + timedelta(days=contract.duration_days)
        )
        municipality.approve_progress_payment_certificate(cert_id_2, start + timedelta(days=contract.duration_days + 2))

        opening_dt = start + timedelta(days=6 + contract.duration_days)
        municipality.handover_and_archive_project(proj.project_id, opening_dt)
        timeline.hold_opening_ceremony(tl_entry.entry_id, opening_dt, proj.name)
        resources.release_workforce(proj.workforce)
        construction_adapter.release_workforce(contract.contractor_id, proj.workforce)

        announcements.append(
            AccessibilityAnnouncement(
                message=LocalizedText(
                    en=f"Opened {proj.name.en} in East Meadow.",
                    fa=f"{proj.name.fa} در چمنزار شرقی افتتاح شد.",
                ),
                politeness="assertive",
                category="opening",
            )
        )

    # Complete Urban Renewal
    renewal.complete_plan("rp_em_01", start + timedelta(days=95), market_adapter=market_adapter)

    # E. Public Space creation & dynamic footfall
    public_spaces = PublicSpaceManager()
    meadow_park = public_spaces.add_space(
        PublicSpace(
            space_id="ps_em_park",
            space_type=PublicSpaceType.NEIGHBORHOOD_PARK,
            name=LocalizedText("East Meadow Park", "پارک چمنزار شرقی"),
            neighborhood_id=nbhd_id,
            base_capacity=300,
            amenities=SpaceAmenities(
                seating_areas=18,
                public_restrooms=2,
                childrens_playground=True,
                lighting=True,
                water_fountain=True,
                shaded_canopy=True,
            ),
            maintenance_level=Decimal("92.00"),
        )
    )
    public_spaces.schedule_event(
        meadow_park.space_id,
        LocalEvent(
            event_id="evt_opening_fair",
            title=LocalizedText("East Meadow Opening Fair", "جشن افتتاح چمنزار شرقی"),
            event_date=start + timedelta(days=100),
            activity_type="festival",
            footfall_multiplier=Decimal("1.65"),
        ),
    )
    evening_footfall = public_spaces.simulate_footfall(
        hour_of_day=18, weather="clear", is_weekend=True, event_active=True
    )

    # G. Autonomous NPC Developers (1 successful residential complex, 1 underfunded)
    npc_engine = NPCDeveloperEngine()
    npc_engine.register_company(
        NPCDeveloperCompany(
            company_id="dev_horizon",
            name=LocalizedText("Horizon Urban Dev", "توسعه شهری افق"),
            capital=Decimal("1500000.00"),
            reputation=Decimal("82.00"),
        )
    )
    npc_engine.register_company(
        NPCDeveloperCompany(
            company_id="dev_fragile",
            name=LocalizedText("QuickBuild Ventures", "سرمایه‌گذاری سریع‌ساز"),
            capital=Decimal("120000.00"),
            reputation=Decimal("55.00"),
        )
    )
    npc_engine.run_land_competition(
        "EM-101",
        {"dev_horizon": Decimal("220000.00"), "dev_fragile": Decimal("100000.00")},
    )
    npc_engine.launch_project(
        PrivateProject(
            project_id="npcp_res_01",
            company_id="dev_horizon",
            neighborhood_id=nbhd_id,
            parcel_id="EM-101",
            kind=PrivateProjectKind.RESIDENTIAL_COMPLEX,
            name=LocalizedText("Meadow Heights Residences", "مجتمع مسکونی چمنزار"),
            land_cost=Decimal("220000.00"),
            build_cost=Decimal("640000.00"),
            expected_revenue=Decimal("1120000.00"),
            units=120,
        ),
        start_date=start + timedelta(days=20),
    )
    npc_engine.launch_project(
        PrivateProject(
            project_id="npcp_com_02",
            company_id="dev_fragile",
            neighborhood_id=nbhd_id,
            parcel_id="EM-102",
            kind=PrivateProjectKind.COMMERCIAL_CENTER,
            name=LocalizedText("Corner Strip Mall", "مجتمع تجاری کوچک"),
            land_cost=Decimal("100000.00"),
            build_cost=Decimal("400000.00"),
            expected_revenue=Decimal("520000.00"),
            units=16,
        ),
        start_date=start + timedelta(days=22),
    )
    npc_engine.advance_autonomous_tick(Decimal("50.00"))
    npc_engine.advance_autonomous_tick(Decimal("50.00"))

    # F. Apply cumulative neighborhood impacts
    impacts.apply_project_impact(
        neighborhood_id=nbhd_id,
        label="after_expansion",
        land_value_delta=Decimal("145.00"),
        rent_delta=Decimal("160.00"),
        cost_of_living_delta=Decimal("6.50"),
        migration_population=920,
        new_housing_units=120,
        construction_jobs_added=84,
        permanent_jobs_added=95,
        commercial_boost=Decimal("24.00"),
        service_capacity_boost=Decimal("34.00"),
        market_adapter=market_adapter,
    )
    report: BeforeAfterReport = impacts.before_after_report(nbhd_id)

    # H. Offline catch-up report
    away_report = timeline.advance_offline(start + timedelta(days=175))

    state = CityExpansionState(
        master_plan=master_plan,
        municipality=municipality,
        renewal=renewal,
        public_spaces=public_spaces,
        impacts=impacts,
        npc_developers=npc_engine,
        timeline=timeline,
        resources=resources,
        player=player,
    )

    return {
        "state": state,
        "forecast": forecast,
        "before_after_report": report,
        "away_report": away_report,
        "evening_footfall": evening_footfall,
        "announcements": announcements,
        "financial_report": municipality.financial_report(),
        "performance_report": municipality.performance_report(),
    }
