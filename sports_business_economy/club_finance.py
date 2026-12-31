"""Section E: Club Economy, P&L Statements, Debt Management & Automatic Bankruptcy Trigger."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping
import uuid

from .adapters import SportsInfrastructureAdapter, SportsLeaguesProAdapter
from .ledger import AccountType, AccountingLedger, LedgerLine, ZERO, money


@dataclass
class ClubAccount:
    club_id: str
    name: str
    city: str
    venue_id: str
    total_debt: Decimal = ZERO
    investments_value: Decimal = ZERO
    bankruptcy_threshold: Decimal = Decimal("-250000.00")
    is_bankrupt: bool = False
    bankruptcy_reason: str = ""

    def __post_init__(self) -> None:
        self.total_debt = money(self.total_debt)
        self.investments_value = money(self.investments_value)
        self.bankruptcy_threshold = money(self.bankruptcy_threshold)

    def to_dict(self) -> dict[str, Any]:
        return {
            "club_id": self.club_id,
            "name": self.name,
            "city": self.city,
            "venue_id": self.venue_id,
            "total_debt": str(self.total_debt),
            "investments_value": str(self.investments_value),
            "bankruptcy_threshold": str(self.bankruptcy_threshold),
            "is_bankrupt": self.is_bankrupt,
            "bankruptcy_reason": self.bankruptcy_reason,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ClubAccount:
        return cls(
            club_id=str(data["club_id"]),
            name=str(data["name"]),
            city=str(data["city"]),
            venue_id=str(data["venue_id"]),
            total_debt=money(data.get("total_debt", "0.00")),
            investments_value=money(data.get("investments_value", "0.00")),
            bankruptcy_threshold=money(data.get("bankruptcy_threshold", "-250000.00")),
            is_bankrupt=bool(data.get("is_bankrupt", False)),
            bankruptcy_reason=str(data.get("bankruptcy_reason", "")),
        )


@dataclass
class ClubPLStatement:
    club_id: str
    club_name: str
    revenues: dict[str, Decimal]
    expenses: dict[str, Decimal]
    total_revenue: Decimal
    total_expense: Decimal
    net_income: Decimal
    cash_balance: Decimal
    total_debt: Decimal
    investments_value: Decimal
    net_equity: Decimal
    is_bankrupt: bool
    bankruptcy_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "club_id": self.club_id,
            "club_name": self.club_name,
            "revenues": {k: str(v) for k, v in self.revenues.items()},
            "expenses": {k: str(v) for k, v in self.expenses.items()},
            "total_revenue": str(self.total_revenue),
            "total_expense": str(self.total_expense),
            "net_income": str(self.net_income),
            "cash_balance": str(self.cash_balance),
            "total_debt": str(self.total_debt),
            "investments_value": str(self.investments_value),
            "net_equity": str(self.net_equity),
            "is_bankrupt": self.is_bankrupt,
            "bankruptcy_reason": self.bankruptcy_reason,
        }


class ClubFinanceEngine:
    """Manages club revenues, expenses, debt, investments, P&L statements, and solvency."""

    def __init__(
        self,
        ledger: AccountingLedger,
        infrastructure_adapter: SportsInfrastructureAdapter | None = None,
        leagues_adapter: SportsLeaguesProAdapter | None = None,
    ) -> None:
        self.ledger = ledger
        self.infrastructure_adapter = infrastructure_adapter
        self.leagues_adapter = leagues_adapter
        self.clubs: dict[str, ClubAccount] = {}

    def register_club(
        self,
        *,
        name: str,
        city: str,
        initial_cash: Any,
        venue_id: str = "VEN-001",
        bankruptcy_threshold: Any = "-250000.00",
        club_id: str | None = None,
    ) -> ClubAccount:
        cid = club_id or f"CLB-{uuid.uuid4().hex[:8].upper()}"
        cash = money(initial_cash)
        club = ClubAccount(
            club_id=cid,
            name=name,
            city=city,
            venue_id=venue_id,
            bankruptcy_threshold=money(bankruptcy_threshold),
        )
        self.clubs[cid] = club
        if cash > ZERO:
            self.ledger.post(
                entity_id=cid,
                description=f"Initial funding for club {name}",
                category="capital_injection",
                lines=[
                    LedgerLine("cash", AccountType.ASSET, debit=cash, memo="Opening cash"),
                    LedgerLine("club_equity", AccountType.EQUITY, credit=cash, memo="Opening equity"),
                ],
            )
        return club

    # --- Revenues ---
    def record_ticket_revenue(self, club_id: str, amount: Any, description: str = "Match ticket sales") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=club_id, revenue_account="ticket_revenue", amount=amt, description=description, category="tickets"
        )
        return amt

    def record_membership_revenue(self, club_id: str, amount: Any, description: str = "Club memberships") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=club_id, revenue_account="membership_revenue", amount=amt, description=description, category="memberships"
        )
        return amt

    def record_merch_revenue(self, club_id: str, amount: Any, description: str = "Club merchandise sales") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=club_id, revenue_account="merchandise_revenue", amount=amt, description=description, category="merch"
        )
        return amt

    def record_ad_revenue(self, club_id: str, amount: Any, description: str = "Club advertising revenue") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=club_id, revenue_account="advertising_revenue", amount=amt, description=description, category="ads"
        )
        return amt

    def record_transfer_revenue(self, club_id: str, amount: Any, player_name: str) -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=club_id,
            revenue_account="player_transfer_revenue",
            amount=amt,
            description=f"Transfer fee received for {player_name}",
            category="transfers",
        )
        return amt

    # --- Expenses ---
    def record_salaries_expense(self, club_id: str, amount: Any, description: str = "Player salaries") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=club_id, expense_account="player_salaries_expense", amount=amt, description=description, category="payroll"
        )
        self.check_solvency(club_id)
        return amt

    def record_coaching_expense(self, club_id: str, amount: Any, description: str = "Coaching staff salaries") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=club_id, expense_account="coaching_expense", amount=amt, description=description, category="coaching"
        )
        self.check_solvency(club_id)
        return amt

    def record_travel_expense(self, club_id: str, amount: Any, description: str = "Team travel expense") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=club_id, expense_account="travel_expense", amount=amt, description=description, category="travel"
        )
        self.check_solvency(club_id)
        return amt

    def record_stadium_maintenance(self, club_id: str, amount: Any, scope: str = "Pitch & seating maintenance") -> Decimal:
        amt = money(amount)
        club = self.clubs[club_id]
        if self.infrastructure_adapter:
            self.infrastructure_adapter.book_venue_maintenance(club.venue_id, scope, amt)
        self.ledger.record_cash_expense(
            entity_id=club_id,
            expense_account="stadium_maintenance_expense",
            amount=amt,
            description=scope,
            category="maintenance",
        )
        self.check_solvency(club_id)
        return amt

    def record_equipment_expense(self, club_id: str, amount: Any, description: str = "Club equipment purchase") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=club_id, expense_account="equipment_expense", amount=amt, description=description, category="equipment"
        )
        self.check_solvency(club_id)
        return amt

    def host_match(
        self,
        *,
        club_id: str,
        match_id: str,
        attendance: int,
        avg_ticket_price: Any,
        merch_per_fan: Any = "6.50",
        ad_revenue: Any = "25000.00",
        match_ops_cost: Any = "18000.00",
    ) -> dict[str, Decimal]:
        club = self.clubs[club_id]
        if self.leagues_adapter:
            self.leagues_adapter.register_match_event(match_id, club_id, club.venue_id, attendance)
        tickets = self.record_ticket_revenue(club_id, money(avg_ticket_price) * attendance, f"Tickets for {match_id}")
        merch = self.record_merch_revenue(club_id, money(merch_per_fan) * attendance, f"Matchday merch for {match_id}")
        ads = self.record_ad_revenue(club_id, ad_revenue, f"Matchday ads for {match_id}")
        ops = self.record_stadium_maintenance(club_id, match_ops_cost, f"Matchday operations for {match_id}")
        return {
            "tickets": tickets,
            "merch": merch,
            "ads": ads,
            "ops_cost": ops,
            "match_net": money(tickets + merch + ads - ops),
        }

    # --- Debt & Investments ---
    def take_loan(self, club_id: str, principal: Any, lender: str = "Parsia Commercial Bank") -> Decimal:
        amt = money(principal)
        club = self.clubs[club_id]
        club.total_debt = money(club.total_debt + amt)
        self.ledger.post(
            entity_id=club_id,
            description=f"Loan issued by {lender}",
            category="debt_issuance",
            lines=[
                LedgerLine("cash", AccountType.ASSET, debit=amt, memo=lender),
                LedgerLine("debt_payable", AccountType.LIABILITY, credit=amt, memo=lender),
            ],
        )
        self.check_solvency(club_id)
        return amt

    def repay_loan(self, club_id: str, amount: Any) -> Decimal:
        amt = money(amount)
        club = self.clubs[club_id]
        repay = min(amt, club.total_debt)
        if repay <= ZERO:
            return ZERO
        club.total_debt = money(club.total_debt - repay)
        self.ledger.post(
            entity_id=club_id,
            description="Loan principal repayment",
            category="debt_repayment",
            lines=[
                LedgerLine("debt_payable", AccountType.LIABILITY, debit=repay, memo="Debt repaid"),
                LedgerLine("cash", AccountType.ASSET, credit=repay, memo="Cash outflow"),
            ],
        )
        self.check_solvency(club_id)
        return repay

    def record_club_investment(self, club_id: str, amount: Any, description: str) -> Decimal:
        amt = money(amount)
        club = self.clubs[club_id]
        club.investments_value = money(club.investments_value + amt)
        self.ledger.record_asset_purchase(
            entity_id=club_id,
            asset_account="club_investments_asset",
            amount=amt,
            description=description,
            category="investment",
        )
        self.check_solvency(club_id)
        return amt

    def check_solvency(self, club_id: str) -> bool:
        """Automatically trigger bankruptcy on severe insolvency or negative equity below threshold."""
        club = self.clubs[club_id]
        cash = self.ledger.account_balance(club_id, "cash")
        net_equity = money(cash + club.investments_value - club.total_debt)
        if net_equity < club.bankruptcy_threshold:
            club.is_bankrupt = True
            club.bankruptcy_reason = (
                f"Net equity {net_equity} fell below bankruptcy threshold {club.bankruptcy_threshold}"
            )
        elif cash < club.bankruptcy_threshold:
            club.is_bankrupt = True
            club.bankruptcy_reason = (
                f"Severe cash insolvency: cash {cash} < threshold {club.bankruptcy_threshold}"
            )
        return not club.is_bankrupt

    def generate_pl_statement(self, club_id: str) -> ClubPLStatement:
        club = self.clubs[club_id]
        self.check_solvency(club_id)
        pnl = self.ledger.profit_and_loss(club_id)
        cash = self.ledger.account_balance(club_id, "cash")
        net_equity = money(cash + club.investments_value - club.total_debt)
        return ClubPLStatement(
            club_id=club_id,
            club_name=club.name,
            revenues=pnl["revenues"],
            expenses=pnl["expenses"],
            total_revenue=pnl["total_revenue"],
            total_expense=pnl["total_expense"],
            net_income=pnl["net_income"],
            cash_balance=cash,
            total_debt=club.total_debt,
            investments_value=club.investments_value,
            net_equity=net_equity,
            is_bankrupt=club.is_bankrupt,
            bankruptcy_reason=club.bankruptcy_reason,
        )

    def to_dict(self) -> dict[str, Any]:
        return {"clubs": {k: v.to_dict() for k, v in self.clubs.items()}}

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.clubs = {k: ClubAccount.from_dict(v) for k, v in data.get("clubs", {}).items()}
