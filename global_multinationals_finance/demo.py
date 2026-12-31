"""End-to-end demo for Package 05: global_multinationals_finance.

Builds a sample 3-country multinational corporation (US HQ, DE, JP),
hires local & international staff, executes an FDI joint venture,
trades inter-company goods, runs player investments (IPO/stock/fund/bond +
FX transfer), evaluates global competition, and prints a consolidated
multi-currency financial report.
"""

from __future__ import annotations

from decimal import Decimal
import json
from typing import Any, Dict

from .competition import CompetitorProfile
from .core import CharacterAccessibilityProfile, D, money, pct
from .corporations import EmployeeRecord, MultinationalCorp, Shareholder
from .fdi import ForeignInvestor, LocalPartner
from .intercompany import ForeignWarehouse
from .intl_finance import FXRestriction
from .intl_hiring import CareerEntry, InternationalResume, JobPosting
from .state import GlobalFinanceWorld
from .stock_market import Bond, InvestmentFund


def build_demo_world() -> GlobalFinanceWorld:
    """Create and run the complete fictional 3-country MNC scenario."""
    world = GlobalFinanceWorld()

    # Sighted-by-default character profile
    world.characters["player_1"] = CharacterAccessibilityProfile(
        character_id="player_1",
        name="Omid",
        is_blind=False,
        preferred_lang="en",
    )

    # A. Multinational Corporation operating in 3 countries (US, DE, JP)
    corp = MultinationalCorp(
        corp_id="mnc_paradise_tech",
        name="Paradise Global Tech",
        registration_country="US",
        reporting_currency="USD",
        sector_id="technology",
        initial_capital="10000000.00",
    )
    corp.add_branch("br_us_hq", "US", "New York", "USD", is_hq=True, initial_assets_local="2000000.00")
    corp.expand_to_market("br_de_ber", "DE", "Berlin", "1500000.00")
    corp.expand_to_market("br_jp_tyo", "JP", "Tokyo", "1200000.00")
    corp.assign_shareholder(Shareholder("sh_founder", "Founder Group", pct("0.60"), "US"))
    corp.assign_shareholder(Shareholder("sh_intl", "EuroAsia Capital", pct("0.40"), "DE"))

    corp.hire_employee(EmployeeRecord("emp_1", "Alice Chen", "US", "CFO", "finance", "br_us_hq", "USD", money("220000"), is_manager=True))
    corp.hire_employee(EmployeeRecord("emp_2", "Lukas Weber", "DE", "Regional Director", "operations", "br_de_ber", "EUR", money("165000"), is_manager=True))
    corp.hire_employee(EmployeeRecord("emp_3", "Kenji Sato", "JP", "Regional Director", "operations", "br_jp_tyo", "JPY", money("18000000"), is_manager=True))

    corp.record_branch_revenue("br_us_hq", "4200000.00")
    corp.record_branch_expense("br_us_hq", "2800000.00")
    corp.record_branch_revenue("br_de_ber", "2100000.00")
    corp.record_branch_expense("br_de_ber", "1450000.00")
    corp.record_branch_revenue("br_jp_tyo", "320000000.00")
    corp.record_branch_expense("br_jp_tyo", "245000000.00")
    world.mnc_registry.register(corp)

    # C. FDI & Joint Venture in Singapore
    proj = world.fdi.request_investment(
        project_id="fdi_sg_hub",
        investor_corp_id=corp.corp_id,
        target_country="SG",
        sector_id="e_commerce",
        project_type="commercial_hub",
        required_capital="1000000.00",
    )
    world.fdi.form_joint_venture(
        proj.project_id,
        LocalPartner("lp_sg", "Merlion Logistics Pte", "SG", pct("0.30"), money("300000")),
    )
    world.fdi.attract_foreign_investor(
        proj.project_id,
        ForeignInvestor("fi_ae", "Gulf Horizon Fund", "AE", money("400000"), pct("0.20")),
    )
    world.fdi.commit_capital(proj.project_id, "300000.00")
    world.fdi.setup_facility(proj.project_id, "commercial_hub")
    world.fdi.record_cashflows(proj.project_id, income="420000.00", expenses="210000.00")

    # D. International Hiring & Intra-Company Transfer
    world.hiring.add_posting(
        JobPosting(
            posting_id="job_de_arch",
            corp_id=corp.corp_id,
            branch_id="br_de_ber",
            country_code="DE",
            title="Cloud Architect",
            role_level="senior",
            required_languages=["en"],
            required_skills=["python", "cloud"],
            currency="EUR",
            salary_offered=money("115000.00"),
            work_shift="hybrid",
        )
    )
    world.hiring.add_resume(
        InternationalResume(
            candidate_id="cand_sara",
            name="Sara Rahimi",
            nationality="IR",
            languages={"fa": "native", "en": "C1"},
            skills=["python", "cloud", "finance"],
            years_experience=pct("7"),
            is_blind=False,
            career_history=[CareerEntry("Tehran Systems", "IR", "Backend Engineer", pct("4"))],
        )
    )
    contract = world.hiring.issue_contract("ctr_sara_de", "job_de_arch", "cand_sara")
    world.hiring.intra_company_transfer(
        contract.contract_id,
        new_branch_id="br_jp_tyo",
        new_country_code="JP",
        new_currency="JPY",
        new_salary="14500000.00",
        new_shift="day",
    )

    # E. International Financial Market, Multi-Currency Account & FX Transfer
    world.fx_market.set_restriction(
        FXRestriction(
            country_code="US",
            max_outbound_per_transfer_usd=money("500000.00"),
            outbound_fee_pct=pct("0.0020"),
        )
    )
    hq_acct = world.fx_market.create_account("acct_hq", corp.corp_id)
    de_acct = world.fx_market.create_account("acct_de", "br_de_ber")
    hq_acct.deposit("USD", "1000000.00", fx_to_usd="1.0")
    hq_acct.deposit("EUR", "200000.00", fx_to_usd=world.fx_market.get_fx_rate("EUR", "USD"))
    world.fx_market.cross_border_transfer(
        transfer_id="tx_us_de_1",
        from_account_id="acct_hq",
        to_account_id="acct_de",
        currency="EUR",
        amount="50000.00",
        origin_country="US",
        destination_country="DE",
    )
    world.fx_market.update_rate("EUR", "0.880000")

    # F. Fictional Stock Exchange (IPO, Stock, Fund, Bond, Earnings, Tick)
    ex = world.stock_exchange
    ex.launch_ipo("PGT", corp.corp_id, corp.name, "technology", "100.00", 100000)
    ex.register_fund(InvestmentFund("ETF_GLOB", "Paradise Global Tech ETF", {"PGT": pct("1.0")}, money("50.00")))
    ex.issue_bond(Bond("BND_PGT_1", corp.name, "corporate", money("1000.00"), money("995.00"), pct("0.0550"), "A", 12))
    ex.open_portfolio("player_1", "50000.00")
    ex.buy_stock("player_1", "PGT", 100)
    ex.buy_fund("player_1", "ETF_GLOB", 100)
    ex.buy_bond("player_1", "BND_PGT_1", 10)
    ex.submit_earnings_report("PGT", "3.40", "3.00")
    ex.advance_market_tick(seed=42)
    ex.sell_stock("player_1", "PGT", 20)

    # G. Inter-Company Trade & Warehouses
    world.intercompany.register_warehouse(ForeignWarehouse("wh_us", "br_us_hq", "US", 5000))
    world.intercompany.register_warehouse(ForeignWarehouse("wh_de", "br_de_ber", "DE", 3000))
    world.intercompany.purchase_raw_materials("po_1", "wh_us", "JP", "CHIP_A1", 1000, "120.00", "USD")
    world.intercompany.transfer_between_branches("ic_1", "wh_us", "wh_de", "CHIP_A1", 400, "180.00", "USD")

    # H. Global Competition & Restructuring
    world.competition.add_competitor(
        CompetitorProfile("mnc_paradise_tech", "Paradise Global Tech", "US", "technology", pct("1.00"), pct("1.20"), pct("0.75"), debt_usd=money("1200000"), equity_usd=money("4000000"))
    )
    world.competition.add_competitor(
        CompetitorProfile("comp_alpha", "AlphaEuro Systems", "DE", "technology", pct("1.10"), pct("1.05"), pct("0.68"), debt_usd=money("900000"), equity_usd=money("2500000"))
    )
    world.competition.run_ad_campaign("ad_eu_1", "mnc_paradise_tech", ["DE", "JP"], "300000.00")
    world.competition.recalculate_market_shares()

    return world


def run_demo() -> Dict[str, Any]:
    world = build_demo_world()
    corp = world.mnc_registry.get("mnc_paradise_tech")
    return {
        "schema_version": world.schema_version,
        "consolidated_report": corp.consolidated_financial_report(),
        "fdi_roi": world.fdi.projects["fdi_sg_hub"].roi_report(),
        "fx_asset_report_hq": world.fx_market.foreign_asset_report("acct_hq"),
        "player_portfolio": world.stock_exchange.portfolio_valuation("player_1"),
        "intercompany_report": world.intercompany.profitability_report(),
        "market_shares": {k: str(v.market_share) for k, v in world.competition.competitors.items()},
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2, ensure_ascii=False))
