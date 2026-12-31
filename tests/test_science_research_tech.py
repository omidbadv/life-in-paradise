"""Unit tests for Package 05: science_research_tech (Sections A–K)."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from science_research_tech import (
    SCHEMA_VERSION,
    BilingualText,
    Character,
    D,
    ScienceWorld,
    announce,
    text_direction,
)
from science_research_tech.cli import run_cli
from science_research_tech.companies import TechCompany, TechProduct
from science_research_tech.demo import run_end_to_end_demo
from science_research_tech.infrastructure import ResearchCenter
from science_research_tech.ip_patents import IPRecord
from science_research_tech.libraries_publishing import (
    Library,
    LibraryBookItem,
    Publisher,
    PublishingContract,
)
from science_research_tech.publications import (
    FictionalJournal,
    Publication,
    ResearcherProfile,
)


class TestScienceResearchTech(unittest.TestCase):
    def setUp(self) -> None:
        self.world = ScienceWorld(populate_defaults=True)
        self.center = self.world.nro.register_center(
            ResearchCenter(
                center_id="ctr_01",
                name=BilingualText(en="Paradise Test Lab (Fictional)", fa="آزمایشگاه آزمایشی پردیس (تخیلی)"),
                center_type="university_lab",
                field_ids=["ai", "clean_energy"],
                annual_budget=D("500000.00"),
                available_funds=D("100000.00"),
            )
        )

    def test_18_scientific_fields_and_14_technologies(self) -> None:
        self.assertEqual(len(self.world.fields.fields), 18)
        self.assertEqual(len(self.world.technologies.domains), 14)
        self.assertIn("linguistics", self.world.fields.fields)
        self.assertIn("transportation_sciences", self.world.fields.fields)
        self.assertIn("information_security", self.world.technologies.domains)
        self.assertIn("medtech_equipment", self.world.technologies.domains)

    def test_sighted_by_default(self) -> None:
        char = Character(character_id="c1", name="Omid")
        self.assertFalse(char.is_blind)
        restored = Character.from_dict(char.to_dict())
        self.assertFalse(restored.is_blind)

    def test_research_creation_team_grant_and_deduction_decimal(self) -> None:
        proj = self.world.research.create_project(
            project_id="p1",
            title="Fictional Sensor Study",
            topic="Synthetic air-quality modeling",
            problem_statement="Evaluate simulated variance.",
            field_id="environment",
            center_id=self.center.center_id,
            project_manager_id="pm_1",
        )
        proj.form_team(advisor_id="adv_1", member_ids=["m1", "m2"])
        self.assertEqual(proj.advisor_id, "adv_1")
        self.assertEqual(proj.team_member_ids, ["m1", "m2"])

        before_national = self.world.nro.national_budget
        grant = self.world.nro.award_grant(
            grant_id="g1",
            title="Fictional Env Grant",
            recipient_project_id=proj.project_id,
            center_id=self.center.center_id,
            field_id="environment",
            amount=D("50000.00"),
        )
        self.assertEqual(self.world.nro.national_budget, D(before_national - D("50000.00")))
        proj.attach_grant(grant.grant_id, grant.amount)
        rem = proj.spend_budget(D("12345.67"), "Synthetic tooling")
        self.assertEqual(rem, D("37654.33"))
        self.assertIsInstance(rem, Decimal)

        with self.assertRaises(ValueError):
            proj.spend_budget(D("99999.00"), "Over budget")

    def test_milestones_fictional_data_and_abstract_peer_review(self) -> None:
        proj = self.world.research.create_project(
            project_id="p2",
            title="Fictional Algorithm Bench",
            topic="Synthetic scheduling",
            problem_statement="Compare simulated runtime.",
            field_id="computer_science",
            center_id=self.center.center_id,
            project_manager_id="pm_2",
        )
        proj.add_milestone("ms1", "Data prep", 10)
        proj.add_milestone("ms2", "Analysis", 20)
        self.assertFalse(proj.all_milestones_completed())
        proj.complete_milestone("ms1")
        proj.complete_milestone("ms2")
        self.assertTrue(proj.all_milestones_completed())

        rows = proj.generate_fictional_data(sample_size=6, seed=7)
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(r["is_fictional"] for r in rows))
        analysis = proj.run_simulation_analysis()
        self.assertTrue(analysis["is_fictional"])
        self.assertIn("dataset_checksum_sha256_prefix", proj.reproducibility_metadata)

        proj.draft_report("Fictional abstract", "Fictional report body")
        proj.submit_peer_review("r1", "adv_1", D("8.50"), "accept", "Clear fictional study.")
        self.assertTrue(proj.peer_review_passed())
        proj.archive_project()
        self.assertTrue(proj.archived)

    def test_publishing_library_borrow_renew_reserve_and_royalty(self) -> None:
        jrn = self.world.publications.register_journal(
            FictionalJournal("j1", "Fictional Journal of Paradise Science", "ai", self.center.center_id)
        )
        self.world.publications.register_researcher(
            ResearcherProfile("auth_1", "Dr. Mina", self.center.center_id, ["ai"])
        )
        pub = self.world.publications.submit_publication(
            Publication("pub1", "Fictional Paper One", "research_paper", "ai", ["auth_1"], "Abstract", jrn.journal_id)
        )
        self.world.publications.complete_peer_review_and_publish(pub.pub_id, accepted=True)
        self.assertEqual(pub.peer_review_status, "published")
        self.assertIn(pub.pub_id, self.world.publications.paper_archive)

        lib = self.world.libraries.register_library(
            Library("lib1", BilingualText("City Library", "کتابخانه شهری"), "public", study_hall_seats=100)
        )
        lib.register_member("u1")
        lib.register_member("u2")
        lib.add_item(LibraryBookItem("b1", "Fictional Handbook", "Dr. Mina", "QA-10", copies_total=1, copies_available=1))

        loan = lib.borrow("l1", "u1", "b1", current_day=1, duration_days=14)
        self.assertEqual(lib.catalog["b1"].copies_available, 0)
        lib.renew(loan.loan_id, extra_days=7)
        self.assertEqual(loan.due_day, 22)
        self.assertEqual(loan.renewals_used, 1)

        with self.assertRaises(ValueError):
            lib.borrow("l2", "u2", "b1")
        queue = lib.reserve("u2", "b1")
        self.assertEqual(queue, ["u2"])

        publisher = self.world.libraries.register_publisher(Publisher("ph1", "Paradise Press"))
        contract = self.world.libraries.create_contract(
            PublishingContract(
                "ct1",
                publisher.publisher_id,
                "auth_1",
                "Fictional Handbook",
                royalty_rate=Decimal("0.20"),
                unit_price=D("50.00"),
                copies_printed=100,
            )
        )
        res = self.world.libraries.sell_books(contract.contract_id, copies=10, online=True)
        self.assertEqual(res["gross_revenue"], D("500.00"))
        self.assertEqual(res["author_royalty"], D("100.00"))
        self.assertEqual(res["publisher_revenue"], D("400.00"))
        self.assertEqual(publisher.revenue, D("400.00"))

    def test_fictional_patent_and_tech_transfer_license(self) -> None:
        pat = self.world.ip_office.register_ip(
            IPRecord("ip1", "Fictional Solar Mesh", "patent", self.center.center_id, "energy", "clean_energy")
        )
        lic = self.world.ip_office.create_license(
            "lic1", pat.ip_id, "cmp1", upfront_fee=D("10000.00"), royalty_rate=Decimal("0.05")
        )
        self.assertEqual(pat.status, "licensed")
        royalty = self.world.ip_office.settle_royalty(lic.license_id, D("200000.00"))
        self.assertEqual(royalty, D("10000.00"))
        self.assertEqual(pat.total_royalty_revenue, D("20000.00"))
        self.assertTrue(pat.is_fictional)

    def test_company_lifecycle_profit_loss_and_bankruptcy(self) -> None:
        cmp_ok = self.world.companies.register_company(
            TechCompany("c_ok", "OkTech (Fictional)", "Test", "software", ["f1"], "REG-1", initial_capital=D("50000.00"))
        )
        cmp_ok.raise_investment(D("20000.00"))
        cmp_ok.develop_product(TechProduct("pr1", "App v1", "software", unit_price=D("100.00"), unit_cost=D("30.00")), dev_cost=D("5000.00"))
        cmp_ok.launch_product("pr1", units_sold=200)
        self.assertEqual(cmp_ok.total_revenue, D("20000.00"))
        self.assertEqual(cmp_ok.net_profit_loss, D("9000.00"))
        self.assertEqual(cmp_ok.status, "active")

        cmp_fail = self.world.companies.register_company(
            TechCompany("c_fail", "FailTech (Fictional)", "Risky", "hardware", ["f2"], "REG-2", initial_capital=D("10000.00"))
        )
        cmp_fail.record_expense(D("15000.00"))
        self.assertEqual(cmp_fail.status, "bankrupt")
        self.assertLess(cmp_fail.cash_balance, Decimal("0.00"))
        with self.assertRaises(ValueError):
            cmp_fail.hire_employee("late_hire")

    def test_end_to_end_demo_and_economy_bridge(self) -> None:
        result = run_end_to_end_demo()
        summary = result["summary"]
        self.assertEqual(summary["company_status"], "active")
        self.assertEqual(D(summary["grant_amount"]), D("150000.00"))
        self.assertGreater(D(summary["company_revenue"]), Decimal("0.00"))
        self.assertGreater(summary["economy"]["jobs_created_by_inventions"], 0)
        self.assertGreater(summary["economy"]["researchers_hired_by_industry"], 0)

    def test_delta_json_save_load_roundtrip(self) -> None:
        baseline = self.world.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)

        self.world.add_character(Character("c_new", "Dara", role="researcher"))
        self.world.fields.require("ai").allocate_budget(D("12345.00"))

        with tempfile.TemporaryDirectory() as tmp:
            delta_path = Path(tmp) / "delta.json"
            self.world.save_delta(baseline, delta_path)
            payload = json.loads(delta_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema_version"], SCHEMA_VERSION)
            self.assertTrue(payload["is_delta"])

            reconstructed = ScienceWorld.load_delta(baseline, delta_path)
            self.assertIn("c_new", reconstructed.characters)
            self.assertFalse(reconstructed.characters["c_new"].is_blind)
            self.assertEqual(
                reconstructed.fields.require("ai").budget,
                self.world.fields.require("ai").budget,
            )

    def test_bilingual_fa_en_rtl_ltr_and_aria_live_cli(self) -> None:
        self.assertEqual(text_direction("fa"), "rtl")
        self.assertEqual(text_direction("en"), "ltr")

        msg_fa = announce("Ready", "آماده", lang="fa", politeness="assertive")
        self.assertEqual(msg_fa.direction, "rtl")
        self.assertIn('dir="rtl"', msg_fa.to_html_region())
        self.assertIn('aria-live="assertive"', msg_fa.to_html_region())

        msg_en = announce("Saved", "ذخیره شد", lang="en", politeness="polite")
        self.assertEqual(msg_en.direction, "ltr")
        self.assertIn('dir="ltr"', msg_en.to_html_region())
        self.assertIn('aria-live="polite"', msg_en.to_html_region())

        inputs = iter(["5", "1", "0"])
        outputs: list[str] = []
        run_cli(self.world, lang="en", input_fn=lambda _: next(inputs), output_fn=outputs.append)
        joined = "\n".join(outputs)
        self.assertIn("dir=rtl", joined)
        self.assertIn("aria-live=assertive", joined)
        self.assertIn("aria-live=polite", joined)


if __name__ == "__main__":
    unittest.main()
