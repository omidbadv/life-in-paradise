"""Section K: End-to-End Fictional Simulation Cycle Demo."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .companies import TechCompany, TechProduct
from .core import BilingualText, Character, D, money_str
from .infrastructure import ResearchCenter
from .innovation import InnovationFacility, StartupIdea, UniversityIndustryPartnership
from .ip_patents import IPRecord
from .libraries_publishing import Library, LibraryBookItem, Publisher, PublishingContract
from .publications import FictionalJournal, Publication, ResearcherProfile, ScientificAward, ScientificEvent
from .world import ScienceWorld


def run_end_to_end_demo() -> Dict[str, Any]:
    """Execute the complete A-to-J fictional science-to-market simulation cycle."""
    world = ScienceWorld(populate_defaults=True)

    # Characters (sighted by default: is_blind=False)
    pm = world.add_character(Character("chr_pm", "Dr. Sara Nouri", role="project_manager", affiliation="ctr_ai_lab"))
    advisor = world.add_character(Character("chr_adv", "Prof. Kaveh Darabi", role="advisor", affiliation="ctr_ai_lab"))
    member = world.add_character(Character("chr_dev", "Nima Farhadi", role="researcher", affiliation="ctr_ai_lab"))
    founder = world.add_character(Character("chr_ceo", "Laleh Rastegar", role="founder", affiliation="cmp_helios"))

    # A. National Science Structure
    lab = world.nro.register_center(
        ResearchCenter(
            center_id="ctr_ai_lab",
            name=BilingualText(en="Paradise Applied AI Lab (Fictional)", fa="آزمایشگاه هوش مصنوعی کاربردی پردیس (تخیلی)"),
            center_type="university_lab",
            field_ids=["ai", "clean_energy"],
            university_id="uni_paradise",
            annual_budget=D("800000.00"),
            available_funds=D("200000.00"),
            ranking_score=D("78.50"),
            researcher_ids=[pm.character_id, advisor.character_id, member.character_id],
        )
    )
    eco_center = world.nro.register_center(
        ResearchCenter(
            center_id="ctr_env_inst",
            name=BilingualText(en="Paradise Green Systems Institute (Fictional)", fa="مؤسسه سامانه‌های سبز پردیس (تخیلی)"),
            center_type="environmental",
            field_ids=["environment", "energy"],
            university_id="uni_north",
            annual_budget=D("500000.00"),
            available_funds=D("120000.00"),
            ranking_score=D("72.00"),
        )
    )
    world.nro.academy.induct_fellow(advisor.character_id)
    world.nro.create_collaboration(
        collab_id="col_01",
        title="Joint Fictional Grid-Efficiency Initiative",
        partner_center_ids=[lab.center_id, eco_center.center_id],
        field_id="clean_energy",
        shared_budget=D("90000.00"),
    )

    # C. Register center & researcher in Scientific Field
    ai_field = world.fields.require("ai")
    ai_field.register_center(lab.center_id)
    ai_field.register_researcher(pm.character_id)

    # B. Research Lifecycle
    project = world.research.create_project(
        project_id="prj_01",
        title="Fictional Adaptive Microgrid Controller",
        topic="Adaptive scheduling of simulated community solar storage",
        problem_statement="Reduce simulated peak-load variance using a fictional lightweight heuristic.",
        field_id="ai",
        center_id=lab.center_id,
        project_manager_id=pm.character_id,
    )
    ai_field.register_project(project.project_id)
    project.form_team(advisor_id=advisor.character_id, member_ids=[member.character_id])

    grant = world.nro.award_grant(
        grant_id="grt_01",
        title="National Fictional Clean-AI Grant",
        recipient_project_id=project.project_id,
        center_id=lab.center_id,
        field_id="ai",
        amount=D("150000.00"),
    )
    project.attach_grant(grant.grant_id, grant.amount)
    project.add_resource("Simulated Microgrid Sandbox Cluster")
    project.add_milestone("ms_1", "Baseline simulation setup", due_day=15)
    project.add_milestone("ms_2", "Heuristic evaluation", due_day=45)
    project.spend_budget(D("45000.00"), "Compute simulation & lab tooling")
    project.complete_milestone("ms_1", "Baseline complete")
    project.complete_milestone("ms_2", "Evaluation complete")
    project.generate_fictional_data(sample_size=10, seed=2026)
    project.run_simulation_analysis()
    project.draft_report(
        abstract_text="Fictional study showing positive simulated variance reduction in community storage.",
        report_draft="Full in-world fictional technical report describing synthetic trial results.",
    )
    project.submit_peer_review(
        review_id="rev_01",
        reviewer_id=advisor.character_id,
        score=D("8.75"),
        decision="accept",
        comments="Strong reproducible fictional methodology.",
    )
    project.present_results("Paradise Annual Fictional Science Symposium")
    project.archive_project()
    world.nro.academy.endorse_project(project.project_id)
    ai_field.record_output(project.project_id)

    # D. Publications & Scientific Events
    journal = world.publications.register_journal(
        FictionalJournal(
            journal_id="jrn_01",
            title="Journal of Fictional Paradise Informatics",
            field_id="ai",
            publisher_center_id=lab.center_id,
            impact_index=D("3.40"),
        )
    )
    world.publications.register_researcher(
        ResearcherProfile(
            researcher_id=pm.character_id,
            name=pm.name,
            affiliation_center_id=lab.center_id,
            field_ids=["ai", "energy"],
        )
    )
    pub = world.publications.submit_publication(
        Publication(
            pub_id="pub_01",
            title="Simulated Adaptive Microgrid Control (Fictional Study)",
            pub_type="research_paper",
            field_id="ai",
            author_ids=[pm.character_id, member.character_id],
            abstract=project.abstract_text,
            journal_id=journal.journal_id,
            source_project_id=project.project_id,
        )
    )
    world.publications.complete_peer_review_and_publish(pub.pub_id, accepted=True)
    world.publications.register_event(
        ScientificEvent(
            event_id="evt_01",
            title="Paradise Annual Fictional Science Symposium",
            event_type="symposium",
            field_id="ai",
            host_center_ids=[lab.center_id, eco_center.center_id],
            presented_pub_ids=[pub.pub_id],
            attendee_ids=[pm.character_id, advisor.character_id, member.character_id],
        )
    )
    world.publications.grant_award(
        ScientificAward(
            award_id="awd_01",
            title="Paradise Fictional Innovation Medal",
            recipient_id=pm.character_id,
            field_id="ai",
            prize_amount=D("10000.00"),
            reason="Outstanding fictional simulation research.",
        )
    )

    # E. Libraries & Publishing Industry
    lib = world.libraries.register_library(
        Library(
            library_id="lib_uni_01",
            name=BilingualText(en="Paradise University Central Library", fa="کتابخانه مرکزی دانشگاه پردیس"),
            library_type="university",
            study_hall_seats=240,
        )
    )
    lib.register_member(pm.character_id)
    lib.register_member(member.character_id)
    lib.add_item(
        LibraryBookItem(
            item_id="bk_01",
            title="Foundations of Fictional Microgrid Heuristics",
            author_name=pm.name,
            subject_code="AI-401",
            copies_total=2,
            copies_available=2,
        )
    )
    loan = lib.borrow("ln_01", pm.character_id, "bk_01", current_day=1, duration_days=14)
    lib.renew(loan.loan_id, extra_days=7)
    lib.reserve(member.character_id, "bk_01")

    publisher = world.libraries.register_publisher(
        Publisher(
            publisher_id="pub_house_01",
            name="Paradise Academic Press (Fictional)",
            npc_authors=[pm.name],
            translators_editors=["Editor Mina Soltani"],
            bookstores=["Central Campus Bookstore"],
        )
    )
    contract = world.libraries.create_contract(
        PublishingContract(
            contract_id="ctr_bk_01",
            publisher_id=publisher.publisher_id,
            author_id=pm.character_id,
            book_title="Foundations of Fictional Microgrid Heuristics",
            royalty_rate=Decimal("0.15"),
            advance_paid=D("2000.00"),
            unit_price=D("40.00"),
            copies_printed=500,
        )
    )
    book_sales = world.libraries.sell_books(contract.contract_id, copies=120, online=True)
    world.libraries.list_used_book("Foundations of Fictional Microgrid Heuristics", member.character_id, D("18.00"))
    world.libraries.schedule_book_event("book_fair", "Paradise Fictional Science Book Fair", publisher.name)

    # F. Tech & Innovation Ecosystem
    park = world.innovation.register_facility(
        InnovationFacility(
            facility_id="fac_park_01",
            name="Paradise Science & Tech Park (Fictional)",
            facility_type="science_tech_park",
            capacity=50,
        )
    )
    startup = world.innovation.register_startup(
        StartupIdea(
            idea_id="st_01",
            title="HelioGrid SimTech",
            tech_domain_id="clean_energy",
            team_ids=[founder.character_id, member.character_id],
            business_plan_summary="Commercialize fictional microgrid controller for simulated districts.",
            fundraising_target=D("250000.00"),
        )
    )
    startup.evaluate(D("8.50"), D("8.00"), D("9.00"))
    startup.record_fundraising(D("250000.00"))
    park.admit(startup.idea_id)

    # I. IP / Fictional Patent Registration
    patent = world.ip_office.register_ip(
        IPRecord(
            ip_id="pat_01",
            title="Fictional Adaptive Microgrid Scheduling Method",
            ip_type="patent",
            owner_id=lab.center_id,
            field_id="ai",
            tech_domain_id="clean_energy",
            source_project_id=project.project_id,
        )
    )

    # G. Tech Company Founding, Licensing, Launch, Profit/Loss
    company = world.companies.register_company(
        TechCompany(
            company_id="cmp_helios",
            name="HelioGrid SimTech Corp (Fictional)",
            idea_summary=startup.business_plan_summary,
            tech_domain_id="clean_energy",
            founder_ids=[founder.character_id],
            registration_number="PR-SIM-00501",
            initial_capital=D("100000.00"),
        )
    )
    company.raise_investment(D("250000.00"), "Paradise Fictional Ventures")
    company.lease_office("Paradise Tech Park Bldg B", D("8000.00"))
    company.hire_employee(member.character_id, onboarding_cost=D("5000.00"))
    company.hire_employee("chr_eng_02", onboarding_cost=D("5000.00"))
    company.hire_employee("chr_ops_03", onboarding_cost=D("4000.00"))

    license_agreement = world.ip_office.create_license(
        license_id="lic_01",
        ip_id=patent.ip_id,
        licensee_company_id=company.company_id,
        upfront_fee=D("25000.00"),
        royalty_rate=Decimal("0.05"),
        agreement_type="tech_transfer",
    )
    company.record_expense(license_agreement.upfront_fee)
    lab.credit_funds(license_agreement.upfront_fee, as_revenue=True)
    project.link_industry_partner(company.company_id)

    product = company.develop_product(
        TechProduct(
            product_id="prd_01",
            name="HelioGrid Controller v1 (Fictional)",
            tech_domain_id="clean_energy",
            unit_price=D("500.00"),
            unit_cost=D("220.00"),
            licensed_ip_ids=[patent.ip_id],
        ),
        dev_cost=D("35000.00"),
    )
    company.test_product(product.product_id)
    launch_result = company.launch_product(product.product_id, units_sold=300)
    royalty_paid = world.ip_office.settle_royalty(license_agreement.license_id, launch_result["revenue"])
    company.record_expense(royalty_paid)
    lab.credit_funds(royalty_paid, as_revenue=True)
    company.collect_feedback(product.product_id, "Smooth fictional simulation throughput.")
    company.redesign_product(product.product_id, "1.1", redesign_cost=D("8000.00"))
    company.expand_service("Managed Fictional Microgrid Analytics")
    company.open_branch("North Paradise Branch", setup_cost=D("12000.00"))

    # H. Update Tech Domain
    clean_energy = world.technologies.require("clean_energy")
    clean_energy.advance_maturity(2)
    clean_energy.add_market_value(launch_result["revenue"])
    clean_energy.active_companies.append(company.company_id)
    clean_energy.linked_patent_ids.append(patent.ip_id)
    clean_energy.jobs_created += 3

    # F. University-Industry Partnership
    world.innovation.register_partnership(
        UniversityIndustryPartnership(
            partnership_id="prt_01",
            title="HelioGrid–Paradise Lab Joint R&D",
            university_center_id=lab.center_id,
            company_id=company.company_id,
            investment_amount=D("40000.00"),
        )
    )

    # J. Economy & Jobs Bridge
    world.economy.record_corporate_investment(D("250000.00"))
    world.economy.record_commissioned_order(
        order_id="ord_01",
        buyer_company_id=company.company_id,
        center_id=lab.center_id,
        field_id="ai",
        description="Commissioned fictional stress-test benchmark",
        contract_value=D("30000.00"),
    )
    world.economy.record_researcher_hire(count=1)
    world.economy.record_invention_jobs(count=3, product_id=product.product_id)
    econ_summary = world.sync_economy_bridge()

    return {
        "world": world,
        "summary": {
            "project_id": project.project_id,
            "grant_amount": money_str(grant.amount),
            "published_paper_id": pub.pub_id,
            "patent_id": patent.ip_id,
            "royalty_paid": money_str(royalty_paid),
            "book_royalty_paid": money_str(book_sales["author_royalty"]),
            "company_revenue": money_str(company.total_revenue),
            "company_net_profit_loss": money_str(company.net_profit_loss),
            "company_cash_balance": money_str(company.cash_balance),
            "company_status": company.status,
            "economy": econ_summary,
        },
    }


if __name__ == "__main__":
    result = run_end_to_end_demo()
    print("=== Life in Paradise: Package 05 End-to-End Fictional Demo ===")
    for k, v in result["summary"].items():
        print(f"  {k}: {v}")
