"""Strictly fictional in-world seed universe for Life in Paradise Capital Markets.

All exchanges, regulators, brokers, companies, tickers, bonds, funds, currencies,
and NPC investors are completely fictional. Zero real-world market data or tickers.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict

from .adapters import (
    InMemoryBankAccountAdapter,
    InMemoryCentralBankRateAdapter,
    InMemoryCurrencyAdapter,
    InMemoryNewsEventAdapter,
    InMemoryPaymentNetworkAdapter,
)
from .bonds_and_funds import BondsAndFundsManager
from .equities import EquitiesManager
from .investors import InvestorManager
from .market_structure import MarketStructureRegistry
from .matching_engine import MatchingEngine
from .models import (
    Bond,
    BondIssuerType,
    Broker,
    Company,
    EquityListing,
    Exchange,
    FundType,
    GeoRef,
    HoldingPosition,
    InvestmentFund,
    InvestorAccount,
    InvestorStrategy,
    ListingStatus,
    MarketTier,
    NewsCategory,
    PARADISE_PROVINCE_ID,
    Regulator,
    TradingSchedule,
)
from .news_and_reports import NewsAndReportsService


def build_seed_components() -> Dict[str, object]:
    """Build a ready-to-play fictional capital markets world."""
    currency_adapter = InMemoryCurrencyAdapter(
        rates_to_base={
            "PRD": Decimal("1.000000"),  # Paradise Dinar
            "AUR": Decimal("1.250000"),  # Aurelian Crown
            "SLN": Decimal("0.800000"),  # Solanian Mark
        },
        base="PRD",
    )
    central_bank = InMemoryCentralBankRateAdapter(
        policy_rates={
            "PRD": Decimal("0.045000"),
            "AUR": Decimal("0.037500"),
            "SLN": Decimal("0.055000"),
        }
    )
    bank = InMemoryBankAccountAdapter(
        initial_balances={
            "acct_player": Decimal("250000.00"),
            "acct_npc_cons": Decimal("500000.00"),
            "acct_npc_bal": Decimal("750000.00"),
            "acct_npc_grow": Decimal("600000.00"),
            "acct_npc_inst": Decimal("2500000.00"),
            "acct_treasury_paradise": Decimal("50000000.00"),
            "acct_corp_shen": Decimal("10000000.00"),
            "acct_corp_cama": Decimal("8000000.00"),
            "acct_corp_loph": Decimal("9000000.00"),
            "acct_brk_meridian": Decimal("100000.00"),
            "acct_brk_solaris": Decimal("100000.00"),
            "acct_ex_pgx": Decimal("0.00"),
            "acct_ex_asx": Decimal("0.00"),
            "acct_reg_pcma": Decimal("0.00"),
            "acct_reg_afsa": Decimal("0.00"),
            "acct_tax_treasury": Decimal("0.00"),
        }
    )
    payment_net = InMemoryPaymentNetworkAdapter(bank)
    news_adapter = InMemoryNewsEventAdapter()

    market = MarketStructureRegistry()
    # Regulators
    market.register_regulator(
        Regulator(
            regulator_id="reg_pcma",
            name_en="Paradise Capital Markets Authority",
            name_fa="سازمان بازار سرمایه بهشت",
            geo=GeoRef(country_code="PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True),
            fee_rate=Decimal("0.000200"),
            min_paid_in_capital=Decimal("1000000.00"),
            min_free_float_ratio=Decimal("0.150000"),
            circuit_breaker_drop_pct=Decimal("0.070000"),
            price_band_pct=Decimal("0.100000"),
        )
    )
    market.register_regulator(
        Regulator(
            regulator_id="reg_afsa",
            name_en="Aurelia Financial Supervision Agency",
            name_fa="نهاد نظارت مالی اورلیا",
            geo=GeoRef(country_code="AUR_REP", province_id="province_142", state_id="state_205"),
            fee_rate=Decimal("0.000250"),
            min_paid_in_capital=Decimal("1500000.00"),
            min_free_float_ratio=Decimal("0.200000"),
            circuit_breaker_drop_pct=Decimal("0.080000"),
            price_band_pct=Decimal("0.120000"),
        )
    )

    # Exchanges
    market.register_exchange(
        Exchange(
            exchange_id="ex_pgx",
            code="PGX",
            name_en="Paradise Grand Exchange",
            name_fa="بورس بزرگ بهشت",
            currency_code="PRD",
            regulator_id="reg_pcma",
            geo=GeoRef(country_code="PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True),
            tiers=[MarketTier.EQUITIES, MarketTier.BONDS, MarketTier.FUNDS],
            schedule=TradingSchedule(holidays=["2027-01-01", "2027-03-21"]),
            fee_rate=Decimal("0.000500"),
        )
    )
    market.register_exchange(
        Exchange(
            exchange_id="ex_asx_f",
            code="ARX",
            name_en="Aurelia Republic Exchange",
            name_fa="بورس جمهوری اورلیا",
            currency_code="AUR",
            regulator_id="reg_afsa",
            geo=GeoRef(country_code="AUR_REP", province_id="province_142", state_id="state_205"),
            tiers=[MarketTier.EQUITIES, MarketTier.BONDS, MarketTier.FUNDS],
            schedule=TradingSchedule(holidays=["2027-01-01"]),
            fee_rate=Decimal("0.000600"),
        )
    )

    # Brokers
    market.register_broker(
        Broker(
            broker_id="brk_meridian",
            license_number="PCMA-BRK-1001",
            name_en="Meridian Crest Brokerage",
            name_fa="کارگزاری مریدین کرست",
            regulator_id="reg_pcma",
            exchange_ids=["ex_pgx", "ex_asx_f"],
            settlement_account_id="acct_brk_meridian",
            commission_rate=Decimal("0.001500"),
            min_commission=Decimal("1.00"),
        )
    )
    market.register_broker(
        Broker(
            broker_id="brk_solaris",
            license_number="AFSA-BRK-2040",
            name_en="Solaris Harbor Securities",
            name_fa="اوراق بهادار بندر سولاریس",
            regulator_id="reg_afsa",
            exchange_ids=["ex_pgx", "ex_asx_f"],
            settlement_account_id="acct_brk_solaris",
            commission_rate=Decimal("0.001200"),
            min_commission=Decimal("1.50"),
        )
    )

    equities = EquitiesManager(market)
    # Fictional Companies
    companies = [
        Company(
            company_id="co_shen",
            name_en="Saffron Horizon Energy",
            name_fa="انرژی افق زعفرانی",
            sector_en="Clean Energy",
            sector_fa="انرژی پاک",
            geo=GeoRef(country_code="PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True),
            enterprise_value=Decimal("42000000.00"),
            assets=Decimal("51000000.00"),
            revenue=Decimal("14500000.00"),
            expenses=Decimal("10800000.00"),
            debt=Decimal("9000000.00"),
            paid_in_capital=Decimal("12000000.00"),
        ),
        Company(
            company_id="co_cama",
            name_en="Cobalt Archipelago Marine",
            name_fa="دریایی مجمع‌الجزایر کبالت",
            sector_en="Shipping & Ports",
            sector_fa="حمل‌ونقل دریایی و بنادر",
            geo=GeoRef(country_code="PRD_FED", province_id="province_017", state_id="state_088"),
            enterprise_value=Decimal("28500000.00"),
            assets=Decimal("36000000.00"),
            revenue=Decimal("9800000.00"),
            expenses=Decimal("8100000.00"),
            debt=Decimal("7500000.00"),
            paid_in_capital=Decimal("8000000.00"),
        ),
        Company(
            company_id="co_loph",
            name_en="Luminous Oasis Pharma",
            name_fa="داروسازی واحه روشن",
            sector_en="Biotech & Health",
            sector_fa="زیست‌فناوری و سلامت",
            geo=GeoRef(country_code="AUR_REP", province_id="province_142", state_id="state_205"),
            enterprise_value=Decimal("55000000.00"),
            assets=Decimal("61000000.00"),
            revenue=Decimal("19200000.00"),
            expenses=Decimal("13400000.00"),
            debt=Decimal("6000000.00"),
            paid_in_capital=Decimal("15000000.00"),
        ),
    ]
    for c in companies:
        equities.register_company(c)

    listings = [
        EquityListing(
            ticker="SHEN",
            company_id="co_shen",
            exchange_id="ex_pgx",
            currency_code="PRD",
            par_value=Decimal("1.0000"),
            total_shares_outstanding=1_000_000,
            free_float_shares=400_000,
            reference_price=Decimal("42.0000"),
            last_price=Decimal("42.0000"),
            status=ListingStatus.LISTED,
            ipo_price=Decimal("35.0000"),
            price_history=["35.0000", "40.5000", "42.0000"],
        ),
        EquityListing(
            ticker="CAMA",
            company_id="co_cama",
            exchange_id="ex_pgx",
            currency_code="PRD",
            par_value=Decimal("1.0000"),
            total_shares_outstanding=800_000,
            free_float_shares=320_000,
            reference_price=Decimal("28.5000"),
            last_price=Decimal("28.5000"),
            status=ListingStatus.LISTED,
            ipo_price=Decimal("24.0000"),
            price_history=["24.0000", "27.2500", "28.5000"],
        ),
        EquityListing(
            ticker="LOPH",
            company_id="co_loph",
            exchange_id="ex_asx_f",
            currency_code="AUR",
            par_value=Decimal("2.0000"),
            total_shares_outstanding=500_000,
            free_float_shares=250_000,
            reference_price=Decimal("110.0000"),
            last_price=Decimal("110.0000"),
            status=ListingStatus.LISTED,
            ipo_price=Decimal("95.0000"),
            price_history=["95.0000", "104.0000", "110.0000"],
        ),
    ]
    for lst in listings:
        equities.register_listing(lst)

    bonds_funds = BondsAndFundsManager(equities)
    bonds_funds.register_bond(
        Bond(
            bond_id="bond_prd_2031",
            symbol="PRDT31",
            name_en="Paradise Treasury Bond 2031",
            name_fa="اوراق خزانه بهشت ۲۰۳۱",
            issuer_type=BondIssuerType.GOVERNMENT,
            issuer_name_en="Treasury of Paradise Federation",
            issuer_name_fa="خزانه‌داری فدراسیون بهشت",
            exchange_id="ex_pgx",
            currency_code="PRD",
            face_value=Decimal("1000.00"),
            market_price=Decimal("980.0000"),
            coupon_rate=Decimal("0.065000"),
            coupons_per_year=2,
            issue_date="2026-01-01",
            maturity_date="2031-01-01",
            credit_rating="P-AAA",
            total_units_issued=10_000,
            units_available=9_500,
            coupon_dates=["2026-07-01", "2027-01-01", "2027-07-01", "2028-01-01"],
            holders={"inv_npc_cons": 500},
        )
    )
    bonds_funds.register_bond(
        Bond(
            bond_id="bond_shen_2029",
            symbol="SHNB29",
            name_en="Saffron Horizon Green Bond 2029",
            name_fa="اوراق سبز افق زعفرانی ۲۰۲۹",
            issuer_type=BondIssuerType.CORPORATE,
            issuer_name_en="Saffron Horizon Energy",
            issuer_name_fa="انرژی افق زعفرانی",
            exchange_id="ex_pgx",
            currency_code="PRD",
            face_value=Decimal("500.00"),
            market_price=Decimal("490.0000"),
            coupon_rate=Decimal("0.082500"),
            coupons_per_year=2,
            issue_date="2026-06-01",
            maturity_date="2029-06-01",
            credit_rating="P-AA",
            total_units_issued=4_000,
            units_available=3_800,
            coupon_dates=["2026-12-01", "2027-06-01", "2027-12-01"],
            holders={"inv_npc_inst": 200},
        )
    )

    bonds_funds.register_fund(
        InvestmentFund(
            fund_id="fund_prd_eq",
            symbol="PRDEQ",
            name_en="Paradise Growth Equity Fund",
            name_fa="صندوق سهامی رشد بهشت",
            fund_type=FundType.EQUITY,
            exchange_id="ex_pgx",
            currency_code="PRD",
            annual_management_fee_rate=Decimal("0.015000"),
            total_units=Decimal("10000.0000"),
            cash_reserve=Decimal("50000.00"),
            equity_holdings={"SHEN": 2000, "CAMA": 1500},
            bond_holdings={},
            liabilities=Decimal("1250.00"),
            unitholders={"inv_npc_grow": "6000.0000", "inv_npc_bal": "4000.0000"},
        )
    )
    bonds_funds.register_fund(
        InvestmentFund(
            fund_id="fund_prd_mm",
            symbol="PRDMM",
            name_en="Paradise Liquidity Money-Market Fund",
            name_fa="صندوق بازار پول نقدینگی بهشت",
            fund_type=FundType.MONEY_MARKET,
            exchange_id="ex_pgx",
            currency_code="PRD",
            annual_management_fee_rate=Decimal("0.004000"),
            total_units=Decimal("50000.0000"),
            cash_reserve=Decimal("250000.00"),
            equity_holdings={},
            bond_holdings={"bond_prd_2031": 250},
            liabilities=Decimal("0.00"),
            unitholders={"inv_npc_cons": "50000.0000"},
        )
    )

    investors = InvestorManager()
    investors.register_investor(
        InvestorAccount(
            investor_id="inv_player",
            name_en="Player Investor",
            name_fa="سرمایه‌گذار بازیکن",
            strategy=InvestorStrategy.PLAYER,
            bank_account_id="acct_player",
            broker_id="brk_meridian",
            currency_code="PRD",
            geo=GeoRef(country_code="PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True),
            holdings={
                "SHEN": HoldingPosition(ticker="SHEN", quantity=200, avg_cost_basis=Decimal("39.5000")),
                "CAMA": HoldingPosition(ticker="CAMA", quantity=150, avg_cost_basis=Decimal("26.0000")),
            },
        )
    )
    investors.register_investor(
        InvestorAccount(
            investor_id="inv_npc_cons",
            name_en="Breeze Harbor Reserve",
            name_fa="ذخیره بندر نسیم",
            strategy=InvestorStrategy.CONSERVATIVE,
            bank_account_id="acct_npc_cons",
            broker_id="brk_meridian",
            currency_code="PRD",
            geo=GeoRef(country_code="PRD_FED", province_id="province_001", state_id="state_001"),
            holdings={"SHEN": HoldingPosition(ticker="SHEN", quantity=500, avg_cost_basis=Decimal("40.0000"))},
        )
    )
    investors.register_investor(
        InvestorAccount(
            investor_id="inv_npc_bal",
            name_en="Cedar Valley Balanced Capital",
            name_fa="سرمایه متوازن دره سدر",
            strategy=InvestorStrategy.BALANCED,
            bank_account_id="acct_npc_bal",
            broker_id="brk_meridian",
            currency_code="PRD",
            geo=GeoRef(country_code="PRD_FED", province_id="province_250", state_id="state_250"),
            holdings={
                "SHEN": HoldingPosition(ticker="SHEN", quantity=400, avg_cost_basis=Decimal("41.0000")),
                "CAMA": HoldingPosition(ticker="CAMA", quantity=600, avg_cost_basis=Decimal("27.0000")),
            },
        )
    )
    investors.register_investor(
        InvestorAccount(
            investor_id="inv_npc_grow",
            name_en="Prism Peak Growth Partners",
            name_fa="شرکای رشد قله منشور",
            strategy=InvestorStrategy.GROWTH,
            bank_account_id="acct_npc_grow",
            broker_id="brk_solaris",
            currency_code="PRD",
            geo=GeoRef(country_code="PRD_FED", province_id="province_500", state_id="state_500"),
            holdings={
                "SHEN": HoldingPosition(ticker="SHEN", quantity=800, avg_cost_basis=Decimal("38.0000")),
                "LOPH": HoldingPosition(ticker="LOPH", quantity=100, avg_cost_basis=Decimal("102.0000")),
            },
        )
    )
    investors.register_investor(
        InvestorAccount(
            investor_id="inv_npc_inst",
            name_en="Paradise Sovereign Endowment",
            name_fa="صندوق وقف حاکمیتی بهشت",
            strategy=InvestorStrategy.INSTITUTIONAL,
            bank_account_id="acct_npc_inst",
            broker_id="brk_meridian",
            currency_code="PRD",
            geo=GeoRef(country_code="PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True),
            holdings={
                "SHEN": HoldingPosition(ticker="SHEN", quantity=2500, avg_cost_basis=Decimal("36.5000")),
                "CAMA": HoldingPosition(ticker="CAMA", quantity=2000, avg_cost_basis=Decimal("25.0000")),
            },
        )
    )

    matching = MatchingEngine(
        market_structure=market,
        equities=equities,
        investors=investors,
        bank_adapter=bank,
        payment_network=payment_net,
        exchange_clearing_accounts={"ex_pgx": "acct_ex_pgx", "ex_asx_f": "acct_ex_asx"},
        regulator_fee_accounts={"reg_pcma": "acct_reg_pcma", "reg_afsa": "acct_reg_afsa"},
    )

    news = NewsAndReportsService(news_adapter=news_adapter)
    news.publish_news(
        category=NewsCategory.EARNINGS,
        date_iso="2026-12-30",
        title_en="Saffron Horizon Energy reports strong quarterly surplus",
        title_fa="انرژی افق زعفرانی مازاد فصلی قدرتمندی گزارش کرد",
        body_en="Net earnings rose on higher solar grid output across Paradise Province.",
        body_fa="سود خالص با افزایش تولید شبکه خورشیدی در استان بهشت رشد یافت.",
        ticker="SHEN",
        exchange_id="ex_pgx",
        sentiment=Decimal("0.450000"),
        priority="polite",
    )
    news.publish_news(
        category=NewsCategory.BOND_ISSUANCE,
        date_iso="2026-12-28",
        title_en="Treasury opens Paradise Treasury Bond 2031 tranche",
        title_fa="خزانه‌داری عرضه اوراق خزانه بهشت ۲۰۳۱ را آغاز کرد",
        body_en="Rated P-AAA with semi-annual 6.5% coupon payments.",
        body_fa="دارای رتبه اعتباری P-AAA با سود کوپن ۶.۵ درصد شش‌ماهه.",
        exchange_id="ex_pgx",
        sentiment=Decimal("0.150000"),
        priority="polite",
    )

    return {
        "currency_adapter": currency_adapter,
        "central_bank": central_bank,
        "bank": bank,
        "payment_net": payment_net,
        "news_adapter": news_adapter,
        "market_structure": market,
        "equities": equities,
        "bonds_and_funds": bonds_funds,
        "investors": investors,
        "matching_engine": matching,
        "news_and_reports": news,
    }
