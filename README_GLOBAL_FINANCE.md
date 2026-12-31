# Global Civilization Master Mission — Package 05: `global_multinationals_finance/`

Pure Python standard-library simulation of **Multinational Corporations, Foreign Direct Investment & Global Finance** for `omidbadv/life-in-paradise` (Sections A–H).

> **Fictional Simulation Notice:** All stock markets, bonds, FX restrictions, and financial systems in this package are strictly fictional in-world simulation mechanics with realistic volatility, drawdowns, and anti-exploit guards. There is **no guaranteed profit**.

## Key Rules & Design
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` precision** for all capital, revenue, expenses, salaries, FX rates, transfer fees, shares, dividends, bonds, market share, P&L, and ROI.
- **`schema_version = 1`** with full JSON `to_dict()` / `from_dict()` and recursive delta diff/apply (`delta_from`, `load_with_delta`).
- **Clean adapter protocols** in `adapters.py` for:
  - `global_world_countries/`
  - `global_trade_customs/` (FX rates & supply chain/tariffs)
  - `global_travel_immigration/` (work permits & relocation)
  - Banking transfer hook
- **Bilingual Persian (`fa`) / English (`en`)** with `dir="rtl"` / `dir="ltr"`, `aria-live` (`polite` / `assertive`) metadata, and a keyboard-first text-first CLI compatible with NVDA and system screen readers (no forced custom TTS).
- **Sighted by default** (`is_blind=False`).

## Sections Implemented (A–H)
- **A. Multinational Corporations (`corporations.py`)**: Registration country, HQ, foreign branches, regional managers, org structure, shareholders, initial capital, sector, foreign assets, employees, per-country revenue/expenses, consolidated multi-currency financial report, market expansion, mergers, branch sales/acquisitions, and branch closure.
- **B. Industry Sectors — 18 Sectors (`sectors.py`)**: Technology, Automotive, Industrial Manufacturing, Food Industry, Agriculture, Transport, Aviation, Tourism, Hospitality, Construction & Real Estate, Banking & Insurance, Media, Publishing, Education, Healthcare Services, E-Commerce, Energy, Professional Services.
- **C. Foreign Direct Investment (`fdi.py`)**: Investment requests, economic opportunity check, required capital, local partner & joint ventures, foreign investors, factories/commercial hubs/branches/share purchases, income/expenses, P&L, and ROI report.
- **D. International Hiring & Transfers (`intl_hiring.py`)**: Foreign job postings, specialist search, international resumes, language/skill/work-permit checks, interview evaluation, employment contracts in destination currency, work shifts, relocation, intra-company transfers, and career history.
- **E. International Financial Market (`intl_finance.py`)**: World currencies, FX conversion, rate history, multi-currency accounts, cross-border transfers & fees, foreign asset report, FX gain/loss, fictional country capital restrictions, FX hedging, and banking adapter hook.
- **F. Fictional Stock Exchange & Investments (`stock_market.py`)**: Listed companies, IPOs, buy/sell orders, price history, market indices, investment funds/ETFs, corporate/sovereign bonds, earnings reports, performance-driven shifts, bounded volatility, anti-exploit guards (order-size cap, wash-trade cooldown, no-guaranteed-profit guard), and player portfolio.
- **G. Inter-Company Trade (`intercompany.py`)**: Multi-country contracts, foreign raw material purchases, transfer pricing, foreign warehouses, inter-branch inventory transfers, logistics costs, regional profitability, and multi-currency handling.
- **H. Global Competition (`competition.py`)**: Foreign competitor dynamics, price vs quality comparison, cross-border ad campaigns, brand reputation, shifting market share, solvency checks, bankruptcy, debt restructuring, and M&A.

## Quick Verification
```bash
python3 -m unittest discover -s tests -v
python3 -m global_multinationals_finance.demo
python3 -m global_multinationals_finance.cli en
```
