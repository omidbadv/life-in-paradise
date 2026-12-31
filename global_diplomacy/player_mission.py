"""Section H: GlobalDiplomacyWorld orchestrator and complete playable fictional diplomatic mission."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .agreements import AgreementsRegistry, InternationalAgreement
from .careers import CareerRecord, CareersRegistry, hire_for_role
from .common import (
    CountryAdapter,
    CountryRef,
    DiplomaticCharacter,
    LocalizedText,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    decimal_to_str,
    dumps_json,
    loads_json,
    to_decimal,
    utc_now_iso,
)
from .events import DiplomaticEvent, EventsRegistry
from .missions import ConsularRequest, DiplomaticMission, MissionMeeting, MissionNetwork
from .organizations import InternationalOrganization, JointProject, OrganizationsRegistry
from .relations import BilateralRelation, NegotiationLog, RelationsRegistry
from .structure import (
    DiplomaticOfficial,
    DiplomaticRecord,
    DiplomaticStructureRegistry,
    EmbassyActivityReport,
    ForeignRelationsOffice,
    MinistryOfForeignAffairs,
    MissionScheduleItem,
)

MISSION_STEPS = (
    "not_started",
    "job_accepted",
    "mission_assigned",
    "traveled",
    "checked_in",
    "meeting_attended",
    "negotiated",
    "outcome_logged",
    "report_written",
    "impact_tracked",
    "completed",
)


@dataclass(frozen=True)
class DialogueChoice:
    """Negotiation dialogue option with concrete diplomatic and economic effects."""

    choice_id: str
    label: LocalizedText
    relation_delta: int
    annual_trade_bonus: Decimal
    social_impact_delta: int
    outcome_summary: LocalizedText

    def to_dict(self) -> dict[str, Any]:
        return {
            "choice_id": self.choice_id,
            "label": self.label.to_dict(),
            "relation_delta": self.relation_delta,
            "annual_trade_bonus": decimal_to_str(self.annual_trade_bonus),
            "social_impact_delta": self.social_impact_delta,
            "outcome_summary": self.outcome_summary.to_dict(),
        }


DEFAULT_NEGOTIATION_CHOICES: dict[str, DialogueChoice] = {
    "win_win": DialogueChoice(
        choice_id="win_win",
        label=LocalizedText(
            en="Propose balanced tariff reduction and joint university exchange.",
            fa="پیشنهاد کاهش متوازن تعرفه‌ها و تبادل مشترک دانشگاهی.",
        ),
        relation_delta=12,
        annual_trade_bonus=Decimal("4500000.00"),
        social_impact_delta=18,
        outcome_summary=LocalizedText(
            en="Both delegations praised the balanced trade-and-education package.",
            fa="هر دو هیئت از بسته متوازن تجارت و آموزش استقبال کردند.",
        ),
    ),
    "ambitious": DialogueChoice(
        choice_id="ambitious",
        label=LocalizedText(
            en="Push for a strategic zero-tariff corridor and open skies.",
            fa="پیشنهاد کریدور راهبردی بدون تعرفه و آسمان باز.",
        ),
        relation_delta=18,
        annual_trade_bonus=Decimal("8200000.00"),
        social_impact_delta=12,
        outcome_summary=LocalizedText(
            en="Delegates endorsed an ambitious strategic economic corridor roadmap.",
            fa="نمایندگان نقشه راه کریدور اقتصادی راهبردی را تأیید کردند.",
        ),
    ),
    "cautious": DialogueChoice(
        choice_id="cautious",
        label=LocalizedText(
            en="Offer a limited pilot quota pending quarterly review.",
            fa="ارائه سهمیه آزمایشی محدود با بازبینی فصلی.",
        ),
        relation_delta=4,
        annual_trade_bonus=Decimal("1200000.00"),
        social_impact_delta=6,
        outcome_summary=LocalizedText(
            en="Parties agreed to a cautious pilot phase with low risk.",
            fa="طرفین بر سر اجرای مرحله آزمایشی محتاطانه و کم‌ریسک توافق کردند.",
        ),
    ),
}


@dataclass
class PlayerDiplomaticMission:
    """State machine for the playable fictional diplomatic mission."""

    mission_code: str
    title: LocalizedText
    home_country_id: str
    host_country_id: str
    target_embassy_id: str
    player_id: str
    current_step: str = "not_started"
    chosen_dialogue_id: str | None = None
    resulting_agreement_id: str | None = None
    logged_outcome: LocalizedText | None = None
    report_id: str | None = None
    tracked_impact: dict[str, str] = field(default_factory=dict)
    completed_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "mission_code": self.mission_code,
            "title": self.title.to_dict(),
            "home_country_id": self.home_country_id,
            "host_country_id": self.host_country_id,
            "target_embassy_id": self.target_embassy_id,
            "player_id": self.player_id,
            "current_step": self.current_step,
            "chosen_dialogue_id": self.chosen_dialogue_id,
            "resulting_agreement_id": self.resulting_agreement_id,
            "logged_outcome": self.logged_outcome.to_dict() if self.logged_outcome else None,
            "report_id": self.report_id,
            "tracked_impact": dict(self.tracked_impact),
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PlayerDiplomaticMission":
        out_raw = data.get("logged_outcome")
        return cls(
            mission_code=str(data["mission_code"]),
            title=LocalizedText.from_dict(data["title"]),
            home_country_id=str(data["home_country_id"]),
            host_country_id=str(data["host_country_id"]),
            target_embassy_id=str(data["target_embassy_id"]),
            player_id=str(data["player_id"]),
            current_step=str(data.get("current_step", "not_started")),
            chosen_dialogue_id=data.get("chosen_dialogue_id"),
            resulting_agreement_id=data.get("resulting_agreement_id"),
            logged_outcome=LocalizedText.from_dict(out_raw) if out_raw else None,
            report_id=data.get("report_id"),
            tracked_impact={str(k): str(v) for k, v in data.get("tracked_impact", {}).items()},
            completed_at=data.get("completed_at"),
        )


class GlobalDiplomacyWorld:
    """Unified simulation state connecting Sections A through H with delta JSON persistence."""

    def __init__(self, country_adapter: CountryAdapter | None = None) -> None:
        self.schema_version = SCHEMA_VERSION
        self.countries = country_adapter or CountryAdapter()
        self.structure = DiplomaticStructureRegistry()
        self.missions = MissionNetwork()
        self.relations = RelationsRegistry()
        self.agreements = AgreementsRegistry()
        self.organizations = OrganizationsRegistry()
        self.events = EventsRegistry()
        self.careers = CareersRegistry()
        self.player: DiplomaticCharacter | None = None
        self.player_mission: PlayerDiplomaticMission | None = None

    # --- Playable mission step methods (Section H) ---

    def take_diplomatic_job(
        self,
        player: DiplomaticCharacter,
        role_id: str = "diplomat",
        posting_location: LocalizedText | None = None,
    ) -> CareerRecord:
        self.player = player
        posting = posting_location or LocalizedText(
            en="Ministry of Foreign Affairs — Paradise City",
            fa="وزارت امور خارجه — شهر پارادایس",
        )
        record = hire_for_role(player, role_id=role_id, posting_location=posting)
        self.careers.register(record)
        if self.player_mission is None:
            self.player_mission = PlayerDiplomaticMission(
                mission_code="MSN-PRD-AUR-001",
                title=LocalizedText(
                    en="Paradise–Aurelia Green Trade & Academic Protocol",
                    fa="پروتکل تجارت سبز و همکاری دانشگاهی پارادایس و اورلیا",
                ),
                home_country_id="PRD",
                host_country_id="AUR",
                target_embassy_id="emb_prd_in_aur",
                player_id=player.character_id,
            )
        self.player_mission.current_step = "job_accepted"
        return record

    def receive_mission(self) -> PlayerDiplomaticMission:
        msn = self._require_mission()
        mfa = self.structure.get_ministry(msn.home_country_id)
        mfa.schedule_mission(
            MissionScheduleItem(
                schedule_id=f"sch_{msn.mission_code}",
                country_id=msn.home_country_id,
                host_country_id=msn.host_country_id,
                purpose=msn.title,
                scheduled_date="2026-12-30",
                lead_official_id=msn.player_id,
                status="planned",
            )
        )
        msn.current_step = "mission_assigned"
        return msn

    def travel_to_host(self) -> str:
        msn = self._require_mission()
        msn.current_step = "traveled"
        host = self.countries.get(msn.host_country_id)
        return host.capital.en

    def check_in_embassy(self) -> DiplomaticMission:
        msn = self._require_mission()
        embassy = self.missions.get(msn.target_embassy_id)
        if msn.player_id not in embassy.staff_ids:
            embassy.staff_ids.append(msn.player_id)
        msn.current_step = "checked_in"
        return embassy

    def attend_meeting(self) -> MissionMeeting:
        msn = self._require_mission()
        embassy = self.missions.get(msn.target_embassy_id)
        meeting = MissionMeeting(
            meeting_id=f"mtg_{msn.mission_code}",
            mission_id=embassy.mission_id,
            topic=msn.title,
            participants=[msn.player_id, "off_aur_amb_01", "off_prd_amb_01"],
            scheduled_time="2026-12-30T10:00:00+00:00",
        )
        embassy.record_meeting(meeting)
        msn.current_step = "meeting_attended"
        return meeting

    def negotiate(self, choice_id: str) -> DialogueChoice:
        msn = self._require_mission()
        if choice_id not in DEFAULT_NEGOTIATION_CHOICES:
            raise ValueError(f"Unknown dialogue choice: {choice_id}")
        choice = DEFAULT_NEGOTIATION_CHOICES[choice_id]
        msn.chosen_dialogue_id = choice_id
        msn.logged_outcome = choice.outcome_summary

        rel = self.relations.get(msn.home_country_id, msn.host_country_id)
        rel.log_negotiation(
            NegotiationLog(
                negotiation_id=f"neg_{msn.mission_code}_{choice_id}",
                topic=msn.title,
                outcome=choice.outcome_summary,
                score_delta=choice.relation_delta,
            )
        )
        msn.current_step = "negotiated"
        return choice

    def log_outcomes(self) -> InternationalAgreement:
        msn = self._require_mission()
        choice = DEFAULT_NEGOTIATION_CHOICES[msn.chosen_dialogue_id or "win_win"]
        agreement_id = f"agr_{msn.mission_code.lower()}"
        base_value = Decimal("12000000.00")
        agreement = InternationalAgreement(
            agreement_id=agreement_id,
            agreement_type="trade",
            title=msn.title,
            parties=[msn.home_country_id, msn.host_country_id],
            duration_months=36,
            obligations=[
                LocalizedText(
                    en="Reduce bilateral green-tech tariffs in phased tranches.",
                    fa="کاهش مرحله‌ای تعرفه‌های فناوری سبز دوجانبه.",
                ),
                LocalizedText(
                    en="Publish quarterly joint trade compliance metrics.",
                    fa="انتشار فصلی شاخص‌های مشترک اجرای توافق تجاری.",
                ),
            ],
            estimated_annual_value=base_value + choice.annual_trade_bonus,
            social_impact_score=min(100, 60 + choice.social_impact_delta),
            execution_status="active",
        )
        self.agreements.register(agreement)
        rel = self.relations.get(msn.home_country_id, msn.host_country_id)
        rel.link_agreement(agreement_id, is_treaty=True)
        msn.resulting_agreement_id = agreement_id

        mfa = self.structure.get_ministry(msn.home_country_id)
        mfa.log_record(
            DiplomaticRecord(
                record_id=f"rec_{msn.mission_code}",
                country_id=msn.home_country_id,
                related_country_id=msn.host_country_id,
                category="briefing",
                title=msn.title,
                summary=choice.outcome_summary,
            )
        )
        msn.current_step = "outcome_logged"
        return agreement

    def write_mission_report(self, report_note: LocalizedText | None = None) -> EmbassyActivityReport:
        msn = self._require_mission()
        embassy = self.missions.get(msn.target_embassy_id)
        mfa = self.structure.get_ministry(msn.home_country_id)
        summary = report_note or (
            msn.logged_outcome
            or LocalizedText(
                en="Mission concluded successfully with signed bilateral protocol.",
                fa="مأموریت با موفقیت و امضای پروتکل دوجانبه پایان یافت.",
            )
        )
        report = EmbassyActivityReport(
            report_id=f"rpt_{msn.mission_code}",
            mission_id=embassy.mission_id,
            country_id=msn.home_country_id,
            period="2026-Q4",
            summary=summary,
            meetings_held=len(embassy.meetings),
            citizen_cases_handled=len(embassy.request_archive),
            author_id=msn.player_id,
        )
        mfa.submit_activity_report(report)
        embassy.send_dispatch(
            dispatch_id=f"dsp_{msn.mission_code}",
            subject=msn.title,
            body=summary,
            priority="urgent",
        )
        msn.report_id = report.report_id
        msn.current_step = "report_written"
        return report

    def track_agreement_impact(self) -> dict[str, str]:
        msn = self._require_mission()
        if not msn.resulting_agreement_id:
            raise ValueError("No resulting agreement logged yet.")
        agreement = self.agreements.get(msn.resulting_agreement_id)
        rel = self.relations.get(msn.home_country_id, msn.host_country_id)
        impacts = rel.compute_impacts()
        adjusted_trade = to_decimal(agreement.estimated_annual_value * impacts.trade_multiplier)
        msn.tracked_impact = {
            "agreement_id": agreement.agreement_id,
            "relation_score": str(rel.score),
            "relation_tier": rel.tier,
            "trade_multiplier": decimal_to_str(impacts.trade_multiplier),
            "adjusted_annual_trade_value": decimal_to_str(adjusted_trade),
            "tourism_multiplier": decimal_to_str(impacts.tourism_multiplier),
            "visa_regime": impacts.visa_regime,
            "social_impact_score": str(agreement.social_impact_score),
        }
        msn.current_step = "impact_tracked"
        return dict(msn.tracked_impact)

    def complete_and_update_career(self) -> CareerRecord:
        msn = self._require_mission()
        record = self.careers.get(msn.player_id)
        record.log_mission_completion(
            mission_code=msn.mission_code,
            note=f"Delivered {msn.resulting_agreement_id or 'diplomatic briefing'}",
            commendation=True,
        )
        msn.current_step = "completed"
        msn.completed_at = utc_now_iso()
        return record

    def _require_mission(self) -> PlayerDiplomaticMission:
        if self.player_mission is None:
            raise ValueError("No active player mission. Call take_diplomatic_job() first.")
        return self.player_mission

    # --- Serialization & delta JSON save/load ---

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "countries": self.countries.to_dict(),
            "structure": self.structure.to_dict(),
            "missions": self.missions.to_dict(),
            "relations": self.relations.to_dict(),
            "agreements": self.agreements.to_dict(),
            "organizations": self.organizations.to_dict(),
            "events": self.events.to_dict(),
            "careers": self.careers.to_dict(),
            "player": self.player.to_dict() if self.player else None,
            "player_mission": self.player_mission.to_dict() if self.player_mission else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GlobalDiplomacyWorld":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        world = cls(country_adapter=CountryAdapter.from_dict(data.get("countries", {})))
        world.structure = DiplomaticStructureRegistry.from_dict(data.get("structure", {}))
        world.missions = MissionNetwork.from_dict(data.get("missions", {}))
        world.relations = RelationsRegistry.from_dict(data.get("relations", {}))
        world.agreements = AgreementsRegistry.from_dict(data.get("agreements", {}))
        world.organizations = OrganizationsRegistry.from_dict(data.get("organizations", {}))
        world.events = EventsRegistry.from_dict(data.get("events", {}))
        world.careers = CareersRegistry.from_dict(data.get("careers", {}))
        if data.get("player"):
            world.player = DiplomaticCharacter.from_dict(data["player"])
        if data.get("player_mission"):
            world.player_mission = PlayerDiplomaticMission.from_dict(data["player_mission"])
        return world

    def to_json(self) -> str:
        return dumps_json(self.to_dict())

    @classmethod
    def from_json(cls, raw: str) -> "GlobalDiplomacyWorld":
        return cls.from_dict(loads_json(raw))

    def diff_from(self, baseline_state: Mapping[str, Any]) -> dict[str, Any]:
        return compute_delta(baseline_state, self.to_dict())

    @classmethod
    def from_delta(cls, baseline_state: Mapping[str, Any], delta: Mapping[str, Any]) -> "GlobalDiplomacyWorld":
        merged = apply_delta(baseline_state, delta)
        return cls.from_dict(merged)


def build_default_world() -> GlobalDiplomacyWorld:
    """Create a connected 3-country diplomatic world: Paradise (PRD), Aurelia (AUR), Solaria (SOL)."""
    world = GlobalDiplomacyWorld()

    # Countries (adapter-compatible with global_world_countries/)
    countries = [
        CountryRef(
            country_id="PRD",
            name=LocalizedText(en="Paradise", fa="پارادایس"),
            currency="PRD",
            languages=("en", "fa"),
            timezone="UTC+03:30",
            capital=LocalizedText(en="Paradise City", fa="شهر پارادایس"),
        ),
        CountryRef(
            country_id="AUR",
            name=LocalizedText(en="Aurelia", fa="اورلیا"),
            currency="AUR",
            languages=("en",),
            timezone="UTC+01:00",
            capital=LocalizedText(en="Aurelium", fa="اورلیوم"),
        ),
        CountryRef(
            country_id="SOL",
            name=LocalizedText(en="Solaria", fa="سولاریا"),
            currency="SOL",
            languages=("en", "fa"),
            timezone="UTC+04:00",
            capital=LocalizedText(en="Helios Harbor", fa="بندر هلیوس"),
        ),
    ]
    for c in countries:
        world.countries.register(c)

    # Section A: MFAs, officials, offices
    mfa_specs = [
        ("PRD", "Ministry of Foreign Affairs of Paradise", "وزارت امور خارجه پارادایس", "off_prd_min_01", "Dara", "دارا"),
        ("AUR", "Ministry of Foreign Affairs of Aurelia", "وزارت امور خارجه اورلیا", "off_aur_min_01", "Elena", "النا"),
        ("SOL", "Ministry of Foreign Affairs of Solaria", "وزارت امور خارجه سولاریا", "off_sol_min_01", "Nima", "نیما"),
    ]
    for cid, en_name, fa_name, min_id, min_en, min_fa in mfa_specs:
        mfa = MinistryOfForeignAffairs(
            country_id=cid,
            name=LocalizedText(en=en_name, fa=fa_name),
        )
        mfa.add_official(
            DiplomaticOfficial(
                official_id=min_id,
                name=LocalizedText(en=f"Minister {min_en}", fa=f"وزیر {min_fa}"),
                country_id=cid,
                rank="minister",
                title=LocalizedText(en="Foreign Minister", fa="وزیر امور خارجه"),
                languages={"en": 5, "fa": 4},
            )
        )
        mfa.add_official(
            DiplomaticOfficial(
                official_id=f"off_{cid.lower()}_amb_01",
                name=LocalizedText(en=f"Ambassador {cid}", fa=f"سفیر {fa_name}"),
                country_id=cid,
                rank="ambassador",
                title=LocalizedText(en="Ambassador Extraordinary", fa="سفیر فوق‌العاده"),
                languages={"en": 5, "fa": 3},
            )
        )
        mfa.add_office(
            ForeignRelationsOffice(
                office_id=f"office_{cid.lower()}_bilateral",
                name=LocalizedText(en=f"{cid} Bilateral Desk", fa=f"میز روابط دوجانبه {cid}"),
                focus_region="regional",
                head_official_id=min_id,
            )
        )
        world.structure.register_ministry(mfa)

    # Section B: Embassies abroad linking all 3 countries
    embassy_specs = [
        ("emb_prd_in_aur", "PRD", "AUR", "Aurelium", "اورلیوم", "off_prd_amb_01"),
        ("emb_aur_in_prd", "AUR", "PRD", "Paradise City", "شهر پارادایس", "off_aur_amb_01"),
        ("emb_prd_in_sol", "PRD", "SOL", "Helios Harbor", "بندر هلیوس", "off_prd_amb_01"),
        ("emb_sol_in_prd", "SOL", "PRD", "Paradise City", "شهر پارادایس", "off_sol_amb_01"),
        ("emb_aur_in_sol", "AUR", "SOL", "Helios Harbor", "بندر هلیوس", "off_aur_amb_01"),
    ]
    for mid, home, host, city_en, city_fa, head in embassy_specs:
        emb = DiplomaticMission(
            mission_id=mid,
            mission_type="embassy",
            name=LocalizedText(en=f"Embassy of {home} in {host}", fa=f"سفارت {home} در {host}"),
            home_country_id=home,
            host_country_id=host,
            city=LocalizedText(en=city_en, fa=city_fa),
            address=LocalizedText(en=f"10 Diplomatic Ave, {city_en}", fa=f"خیابان دیپلماتیک ۱۰، {city_fa}"),
            operating_hours="Mon-Fri 08:30-16:30",
            head_of_mission_id=head,
            staff_ids=[head],
            citizen_services=["passport_renewal", "visa_inquiry", "citizen_assistance"],
            cultural_services=["cultural_exchange_desk", "language_center"],
            commercial_services=["trade_certification", "business_matchmaking"],
        )
        world.missions.register(emb)

    # Seed one fictional consular request
    world.missions.get("emb_prd_in_aur").file_request(
        ConsularRequest(
            request_id="req_001",
            mission_id="emb_prd_in_aur",
            applicant_name=LocalizedText(en="Sina Rahimi", fa="سینا رحیمی"),
            service_type="passport_renewal",
            details=LocalizedText(
                en="Routine passport renewal for Paradise citizen residing in Aurelium.",
                fa="تمدید عادی گذرنامه شهروند پارادایس مقیم اورلیوم.",
            ),
        )
    )

    # Section C: Bilateral relations connecting all 3 countries
    world.relations.set_relation(BilateralRelation("PRD", "AUR", score=52, commercial_ties=70, tourism_cooperation=65))
    world.relations.set_relation(BilateralRelation("PRD", "SOL", score=78, commercial_ties=82, tourism_cooperation=74))
    world.relations.set_relation(BilateralRelation("AUR", "SOL", score=24, commercial_ties=48, tourism_cooperation=45))

    # Section D: Active initial trade agreement connecting PRD and AUR
    initial_trade = InternationalAgreement(
        agreement_id="agr_prd_aur_trade_001",
        agreement_type="trade",
        title=LocalizedText(
            en="Paradise–Aurelia Maritime Trade Agreement",
            fa="توافق‌نامه تجارت دریایی پارادایس و اورلیا",
        ),
        parties=["PRD", "AUR"],
        duration_months=24,
        obligations=[
            LocalizedText(en="Standardize customs clearance within 48 hours.", fa="استانداردسازی ترخیص گمرکی در ۴۸ ساعت.")
        ],
        estimated_annual_value=Decimal("25000000.00"),
        social_impact_score=64,
        execution_status="active",
    )
    world.agreements.register(initial_trade)
    world.relations.get("PRD", "AUR").link_agreement(initial_trade.agreement_id, is_treaty=True)

    # Section E: Sample International Organization
    org = InternationalOrganization(
        org_id="org_eco_global",
        org_type="economic",
        name=LocalizedText(en="Global Prosperity Council", fa="شورای شکوفایی جهانی"),
        hq_country_id="PRD",
        hq_city=LocalizedText(en="Paradise City", fa="شهر پارادایس"),
        secretariat_name=LocalizedText(en="GPC Secretariat", fa="دبیرخانه شورای شکوفایی"),
        annual_budget=Decimal("50000000.00"),
        currency="USD",
    )
    org.add_member("PRD", "off_prd_amb_01")
    org.add_member("AUR", "off_aur_amb_01")
    org.add_member("SOL", "off_sol_amb_01")
    org.add_project(
        JointProject(
            project_id="prj_corridor_01",
            title=LocalizedText(en="Tri-Nation Customs Digital Corridor", fa="کریدور دیجیتال گمرکی سه‌جانبه"),
            participating_countries=["PRD", "AUR", "SOL"],
            budget=Decimal("8500000.00"),
            status="active",
        )
    )
    world.organizations.register(org)

    # Section F: Sample Official Event
    summit = DiplomaticEvent(
        event_id="evt_summit_001",
        event_type="leaders_summit",
        title=LocalizedText(en="Tri-Nation Leaders' Summit", fa="اجلاس سران سه کشور"),
        host_country_id="PRD",
        venue=LocalizedText(en="Paradise Grand Hall", fa="تالار بزرگ پارادایس"),
        scheduled_time="2026-12-30T14:00:00+00:00",
        invited_delegations=["PRD", "AUR", "SOL"],
    )
    summit.register_delegation("PRD", ["off_prd_min_01"])
    summit.register_delegation("AUR", ["off_aur_min_01"])
    summit.register_delegation("SOL", ["off_sol_min_01"])
    world.events.register_event(summit)

    return world
