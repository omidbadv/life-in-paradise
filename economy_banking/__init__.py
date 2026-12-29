"""Accessible nationwide economy, banking, tax, currency, and marketplace package
for ``omidbadv/life-in-paradise``.

Pure Python, zero external dependencies, deterministic seed support,
bilingual ``fa``/``en`` ``aria-live`` announcements, and ``schema_version = 1`` JSON persistence.
"""

from .accessibility import Announcement, AnnouncementQueue, SOUND_EVENTS, build_announcement
from .banking import (
    AutoPayMandate,
    Bank,
    BankAccount,
    BankingSystem,
    CentralBank,
    CreditCard,
    CreditCardStatement,
    DebitCard,
    Loan,
    Transaction,
)
from .currency import (
    CashWallet,
    CurrencySpec,
    DEFAULT_CURRENCIES,
    ExchangeRateTable,
    InflationIndex,
    Money,
    get_currency_spec,
)
from .economy_engine import EconomyManager
from .income_tax import (
    DEFAULT_PROGRESSIVE_BRACKETS,
    INCOME_TYPES,
    IncomeRecord,
    TaxBracket,
    TaxCredit,
    TaxDeduction,
    TaxReceipt,
    TaxSystem,
)
from .marketplace import (
    EscrowOrder,
    Marketplace,
    OrderReceipt,
    PRODUCT_CATEGORIES,
    Product,
    RegionalMarketState,
    TradeOffer,
    default_catalog,
)

SCHEMA_VERSION = 1

__all__ = [
    "SCHEMA_VERSION",
    "Announcement",
    "AnnouncementQueue",
    "AutoPayMandate",
    "Bank",
    "BankAccount",
    "BankingSystem",
    "CashWallet",
    "CentralBank",
    "CreditCard",
    "CreditCardStatement",
    "CurrencySpec",
    "DEFAULT_CURRENCIES",
    "DEFAULT_PROGRESSIVE_BRACKETS",
    "DebitCard",
    "EconomyManager",
    "EscrowOrder",
    "ExchangeRateTable",
    "INCOME_TYPES",
    "IncomeRecord",
    "InflationIndex",
    "Loan",
    "Marketplace",
    "Money",
    "OrderReceipt",
    "PRODUCT_CATEGORIES",
    "Product",
    "RegionalMarketState",
    "SOUND_EVENTS",
    "TaxBracket",
    "TaxCredit",
    "TaxDeduction",
    "TaxReceipt",
    "TaxSystem",
    "TradeOffer",
    "Transaction",
    "build_announcement",
    "default_catalog",
    "get_currency_spec",
]
