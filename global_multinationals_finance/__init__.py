"""Package 05: global_multinationals_finance.

Multinational Corporations, Foreign Direct Investment & Global Finance
(strictly fictional in-world simulation for omidbadv/life-in-paradise).
"""

from .core import (
    SCHEMA_VERSION,
    CharacterAccessibilityProfile,
    D,
    apply_delta,
    compute_delta,
    format_accessible_message,
    get_aria_live_attrs,
    get_lang_dir,
    money,
    pct,
    rate,
    t,
)
from .sectors import SECTORS, IndustrySector, get_sector, list_sectors
from .corporations import BranchOffice, EmployeeRecord, MNCRegistry, MultinationalCorp, Shareholder
from .fdi import FDIManager, FDIProject, ForeignInvestor, LocalPartner
from .intl_hiring import CareerEntry, EmploymentContract, InternationalResume, IntlHiringManager, JobPosting
from .intl_finance import FXHedgeContract, FXRestriction, IntlFinanceMarket, MultiCurrencyAccount
from .stock_market import Bond, FictionalStockExchange, InvestmentFund, ListedCompany, Portfolio
from .intercompany import ForeignWarehouse, InterCompanyContract, InterCompanyManager
from .competition import AdCampaign, CompetitionEngine, CompetitorProfile
from .state import GlobalFinanceWorld

__all__ = [
    "SCHEMA_VERSION",
    "CharacterAccessibilityProfile",
    "D",
    "money",
    "pct",
    "rate",
    "compute_delta",
    "apply_delta",
    "get_lang_dir",
    "get_aria_live_attrs",
    "format_accessible_message",
    "t",
    "SECTORS",
    "IndustrySector",
    "get_sector",
    "list_sectors",
    "BranchOffice",
    "EmployeeRecord",
    "MNCRegistry",
    "MultinationalCorp",
    "Shareholder",
    "FDIManager",
    "FDIProject",
    "ForeignInvestor",
    "LocalPartner",
    "CareerEntry",
    "EmploymentContract",
    "InternationalResume",
    "IntlHiringManager",
    "JobPosting",
    "FXHedgeContract",
    "FXRestriction",
    "IntlFinanceMarket",
    "MultiCurrencyAccount",
    "Bond",
    "FictionalStockExchange",
    "InvestmentFund",
    "ListedCompany",
    "Portfolio",
    "ForeignWarehouse",
    "InterCompanyContract",
    "InterCompanyManager",
    "AdCampaign",
    "CompetitionEngine",
    "CompetitorProfile",
    "GlobalFinanceWorld",
]
