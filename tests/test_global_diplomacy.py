"""Comprehensive unit tests for global_diplomacy (Sections A–H)."""

from __future__ import annotations

from decimal import Decimal
import unittest

from global_diplomacy import (
    AGREEMENT_TYPES,
    CAREER_ROLES,
    CountryAdapter,
    DiplomaticCharacter,
    DiplomaticDispute,
    DiplomaticEvent,
    DiplomaticOfficial,
    GlobalDiplomacyWorld,
    InternationalAgreement,
    InternationalOrganization,
    JointProject,
    LocalizedText,
    ORGANIZATION_TYPES,
    SCHEMA_VERSION,
    aria_live_payload,
    build_default_world,
    direction_for_lang,
    format_accessible_text,
    hire_for_role,
)
from global_diplomacy.cli import main as cli_main, render_mission_summary, run_demo_mission
from global_diplomacy.missions import ConsularRequest
from global_diplomacy.structure import DiplomaticRecord, DIPLOMATIC_RANKS


class TestGlobalDiplomacy(unittest.TestCase):
    def setUp(self) -> None:
        self.world = build_default_world()

    def test_country_adapter_compatibility(self) -> None:
        adapter = CountryAdapter()
        ref = adapter.register_external_record(
            {
                "id": "VER",
                "name": {"en": "Veridia", "fa": "وریدیا"},
                "currency_code": "VRD",
                "official_languages": ["en", "fa"],
                "primary_timezone": "UTC+02:00",
                "capital": {"en": "Verdant City", "fa": "شهر سبز"},
            }
        )
        self.assertEqual(ref.country_id, "VER")
        self.assertEqual(ref.currency, "VRD")
        self.assertEqual(ref.languages, ("en", "fa"))
        self.assertEqual(ref.timezone, "UTC+02:00")
        self.assertTrue(adapter.has("VER"))

    def test_diplomatic_structure_and_ranks(self) -> None:
        mfa = self.world.structure.get_ministry("PRD")
        self.assertIsNotNone(mfa.minister_id)
        for idx, rank in enumerate(DIPLOMATIC_RANKS):
            off = DiplomaticOfficial(
                official_id=f"test_rank_{idx}",
                name=LocalizedText(en=f"Official {rank}", fa=f"مقام {rank}"),
                country_id="PRD",
                rank=rank,
                title=LocalizedText(en=rank, fa=rank),
                languages={"en": 3},
            )
            self.assertFalse(off.is_blind)
            mfa.add_official(off)
        mfa.log_record(
            DiplomaticRecord(
                record_id="rec_test_01",
                country_id="PRD",
                category="cable",
                title=LocalizedText(en="Test Cable", fa="تلگرام آزمایشی"),
                summary=LocalizedText(en="Summary", fa="خلاصه"),
            )
        )
        snap = mfa.summary_snapshot()
        self.assertGreaterEqual(snap["total_officials"], len(DIPLOMATIC_RANKS))
        self.assertGreaterEqual(snap["records"], 1)

    def test_three_country_relations_disputes_drift_and_impacts(self) -> None:
        self.assertGreaterEqual(len(self.world.countries.all()), 3)
        rel_pa = self.world.relations.get("PRD", "AUR")
        rel_ps = self.world.relations.get("PRD", "SOL")
        rel_as = self.world.relations.get("AUR", "SOL")

        self.assertEqual(rel_pa.tier, "friendly")
        self.assertEqual(rel_ps.tier, "strategic")
        self.assertEqual(rel_as.tier, "neutral")

        imp_ps = rel_ps.compute_impacts()
        self.assertEqual(imp_ps.visa_regime, "visa_free")
        self.assertIsInstance(imp_ps.trade_multiplier, Decimal)
        self.assertIsInstance(imp_ps.tourism_multiplier, Decimal)
        self.assertIsInstance(imp_ps.travel_ease_score, Decimal)
        self.assertGreater(imp_ps.trade_multiplier, Decimal("1.0000"))

        before = rel_as.score
        rel_as.add_dispute(
            DiplomaticDispute(
                dispute_id="dsp_01",
                title=LocalizedText(en="Port Tariff Dispute", fa="اختلاف تعرفه بندری"),
                description=LocalizedText(en="Disagreement over harbor fees.", fa="اختلاف بر سر عوارض بندری."),
                severity=2,
            )
        )
        self.assertLess(rel_as.score, before)
        rel_as.apply_drift()
        rel_as.resolve_dispute("dsp_01", bonus=10)
        self.assertGreaterEqual(rel_as.score, 0)

    def test_embassy_consular_request_archive_and_dispatch(self) -> None:
        emb = self.world.missions.find_embassy("PRD", "AUR")
        self.assertIsNotNone(emb)
        assert emb is not None
        emb.file_request(
            ConsularRequest(
                request_id="req_test_02",
                mission_id=emb.mission_id,
                applicant_name=LocalizedText(en="Mina Azadi", fa="مینا آزادی"),
                service_type="visa_inquiry",
                details=LocalizedText(en="Student visa inquiry.", fa="استعلام روادید تحصیلی."),
            )
        )
        archived = emb.resolve_and_archive_request(
            "req_test_02",
            status="approved",
            note=LocalizedText(en="Approved and forwarded.", fa="تأیید و ارسال شد."),
        )
        self.assertEqual(archived.status, "approved")
        self.assertIn("req_test_02", [r.request_id for r in emb.request_archive])
        dsp = emb.send_dispatch(
            "dsp_test_01",
            subject=LocalizedText(en="Weekly Consular Brief", fa="گزارش هفتگی کنسولی"),
            body=LocalizedText(en="All cases processed.", fa="همه پرونده‌ها رسیدگی شد."),
        )
        self.assertEqual(dsp.home_country_id, "PRD")
        perf = emb.performance_report()
        self.assertEqual(perf.archived_requests, 1)
        self.assertGreaterEqual(perf.dispatches_count, 1)

    def test_all_ten_agreement_types_renewal_and_termination(self) -> None:
        self.assertEqual(len(AGREEMENT_TYPES), 10)
        created_ids: list[str] = []
        for idx, atype in enumerate(AGREEMENT_TYPES):
            agr = InternationalAgreement(
                agreement_id=f"agr_all_{idx}",
                agreement_type=atype,
                title=LocalizedText(en=f"{atype} agreement", fa=f"توافق‌نامه {atype}"),
                parties=["PRD", "SOL"],
                duration_months=12,
                estimated_annual_value=Decimal("1000000.50"),
                social_impact_score=50,
            )
            self.world.agreements.register(agr)
            created_ids.append(agr.agreement_id)

        sample = self.world.agreements.get(created_ids[0])
        sample.renew(12)
        self.assertEqual(sample.execution_status, "renewed")
        self.assertEqual(sample.duration_months, 24)
        self.assertEqual(sample.projected_total_value(), Decimal("2000001.00"))

        sample.terminate(LocalizedText(en="Replaced by wider treaty.", fa="با معاهده جامع‌تر جایگزین شد."))
        self.assertEqual(sample.execution_status, "terminated")
        self.assertGreaterEqual(len(sample.history), 3)

    def test_all_seven_organization_types_decimal_budget_and_projects(self) -> None:
        self.assertEqual(len(ORGANIZATION_TYPES), 7)
        for idx, otype in enumerate(ORGANIZATION_TYPES):
            org = InternationalOrganization(
                org_id=f"org_all_{idx}",
                org_type=otype,
                name=LocalizedText(en=f"{otype} Org", fa=f"سازمان {otype}"),
                hq_country_id="PRD",
                hq_city=LocalizedText(en="Paradise City", fa="شهر پارادایس"),
                secretariat_name=LocalizedText(en="Secretariat", fa="دبیرخانه"),
                annual_budget=Decimal("10000000.00"),
                currency="USD",
            )
            org.add_member("PRD")
            org.add_member("AUR")
            org.add_project(
                JointProject(
                    project_id=f"prj_{idx}",
                    title=LocalizedText(en=f"Project {otype}", fa=f"پروژه {otype}"),
                    participating_countries=["PRD", "AUR"],
                    budget=Decimal("2500000.25"),
                    status="active",
                )
            )
            self.world.organizations.register(org)
            report = org.performance_report()
            self.assertEqual(report["committed_project_budget"], "2500000.25")
            self.assertEqual(report["remaining_budget"], "7499999.75")

    def test_official_summit_produces_agreement_and_news(self) -> None:
        ev = DiplomaticEvent(
            event_id="evt_eco_02",
            event_type="economic_ministers_meeting",
            title=LocalizedText(en="Economic Ministers Forum", fa="نشست وزرای اقتصاد"),
            host_country_id="AUR",
            venue=LocalizedText(en="Aurelium Center", fa="مرکز اورلیوم"),
            scheduled_time="2026-12-30T15:00:00+00:00",
        )
        ev.register_delegation("PRD", ["off_prd_min_01"])
        ev.register_delegation("AUR", ["off_aur_min_01"])
        self.world.events.register_event(ev)

        agr = InternationalAgreement(
            agreement_id="agr_from_summit",
            agreement_type="tourism",
            title=LocalizedText(en="Joint Tourism Pact", fa="پیمان گردشگری مشترک"),
            parties=["PRD", "AUR"],
            duration_months=18,
            estimated_annual_value=Decimal("5000000.00"),
        )
        news = self.world.events.conclude_event("evt_eco_02", agreement=agr, agreements_registry=self.world.agreements)
        self.assertEqual(ev.status, "concluded")
        self.assertIn("agr_from_summit", ev.resulting_agreement_ids)
        self.assertIn("agr_from_summit", self.world.agreements.agreements)
        self.assertIn("Joint Tourism Pact", news.headline.en)

    def test_all_twelve_careers_language_check_and_promotion(self) -> None:
        self.assertEqual(len(CAREER_ROLES), 12)
        low_lang = DiplomaticCharacter(
            character_id="char_low",
            name=LocalizedText(en="Low Lang", fa="زبان کم"),
            nationality_id="PRD",
            languages={"en": 1},
        )
        self.assertFalse(low_lang.is_blind)
        with self.assertRaises(ValueError):
            hire_for_role(low_lang, "ambassador", LocalizedText(en="HQ", fa="ستاد"))

        candidate = DiplomaticCharacter(
            character_id="char_pro",
            name=LocalizedText(en="Pro Envoy", fa="فرستاده حرفه‌ای"),
            nationality_id="PRD",
            languages={"en": 5, "fa": 4},
        )
        record = hire_for_role(candidate, "mfa_clerk", LocalizedText(en="MFA HQ", fa="ستاد وزارت"))
        self.assertEqual(record.monthly_salary, Decimal("3200.00"))
        for mod in CAREER_ROLES["mfa_clerk"].training_modules:
            record.complete_training(mod)
        promoted = record.promote(candidate)
        self.assertEqual(promoted.role_id, "foreign_relations_specialist")
        self.assertEqual(record.monthly_salary, Decimal("4600.00"))

    def test_full_playable_player_mission_and_delta_json_roundtrip(self) -> None:
        baseline = self.world.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)

        impact = run_demo_mission(self.world, lang="en", dialogue_choice="ambitious", output_fn=lambda _: None)
        assert self.world.player_mission is not None
        self.assertEqual(self.world.player_mission.current_step, "completed")
        self.assertIsNotNone(self.world.player_mission.resulting_agreement_id)
        self.assertEqual(impact["visa_regime"], "e_visa")
        self.assertGreater(Decimal(impact["adjusted_annual_trade_value"]), Decimal("0.00"))

        # Delta diff & apply round-trip
        delta = self.world.diff_from(baseline)
        self.assertTrue(delta)
        restored = GlobalDiplomacyWorld.from_delta(baseline, delta)
        self.assertEqual(restored.schema_version, SCHEMA_VERSION)
        assert restored.player_mission is not None
        self.assertEqual(restored.player_mission.current_step, "completed")
        self.assertEqual(restored.player.is_blind, False)  # type: ignore[union-attr]
        self.assertEqual(restored.to_json(), self.world.to_json())

        # Full JSON round-trip
        full_restored = GlobalDiplomacyWorld.from_json(self.world.to_json())
        self.assertEqual(full_restored.agreements.total_active_annual_value(), self.world.agreements.total_active_annual_value())

    def test_bilingual_rtl_ltr_aria_live_and_sighted_default(self) -> None:
        self.assertEqual(direction_for_lang("en"), "ltr")
        self.assertEqual(direction_for_lang("fa"), "rtl")

        en_payload = aria_live_payload("Ready", lang="en", politeness="polite")
        fa_payload = aria_live_payload("آماده", lang="fa", politeness="assertive")
        self.assertEqual(en_payload["dir"], "ltr")
        self.assertEqual(en_payload["aria_live"], "polite")
        self.assertEqual(fa_payload["dir"], "rtl")
        self.assertEqual(fa_payload["aria_live"], "assertive")

        line_fa = format_accessible_text("اعلان مهم", lang="fa", politeness="assertive")
        self.assertIn("dir=rtl", line_fa)
        self.assertIn("aria-live=assertive", line_fa)

        default_char = DiplomaticCharacter(
            character_id="default_01",
            name=LocalizedText(en="Default", fa="پیش‌فرض"),
            nationality_id="PRD",
        )
        self.assertFalse(default_char.is_blind)

        summary_fa = render_mission_summary(self.world, lang="fa")
        self.assertIn("پارادایس", summary_fa)

    def test_cli_demo_modes(self) -> None:
        self.assertEqual(cli_main(["--demo", "--lang", "en", "--choice", "win_win"]), 0)
        self.assertEqual(cli_main(["--demo", "--lang", "fa", "--choice", "cautious"]), 0)


if __name__ == "__main__":
    unittest.main()
