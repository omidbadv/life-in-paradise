"""Section A: Sports Businesses (12 types) and player ownership / CEO management."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping
import uuid

from .ledger import AccountType, AccountingLedger, LedgerLine, ZERO, money


class BusinessType(str, Enum):
    CLUB_MANAGEMENT_FIRM = "club_management_firm"
    EVENT_ORGANIZER_FIRM = "event_organizer_firm"
    SPORTS_AD_AGENCY = "sports_ad_agency"
    EQUIPMENT_MANUFACTURER = "equipment_manufacturer"
    SPORTSWEAR_BRAND = "sportswear_brand"
    SPORTS_RETAIL_STORE = "sports_retail_store"
    COACHING_SERVICES_FIRM = "coaching_services_firm"
    ATHLETE_MANAGEMENT_AGENCY = "athlete_management_agency"
    SPORTS_TOURISM_FIRM = "sports_tourism_firm"
    EQUIPMENT_RENTAL_CENTER = "equipment_rental_center"
    FACILITY_MAINTENANCE_COMPANY = "facility_maintenance_company"
    STADIUM_RENOVATION_COMPANY = "stadium_renovation_company"


BUSINESS_TYPE_LABELS: dict[BusinessType, dict[str, str]] = {
    BusinessType.CLUB_MANAGEMENT_FIRM: {"en": "Club Management Firm", "fa": "شرکت مدیریت باشگاه"},
    BusinessType.EVENT_ORGANIZER_FIRM: {"en": "Event Organizer Firm", "fa": "شرکت برگزاری رویدادهای ورزشی"},
    BusinessType.SPORTS_AD_AGENCY: {"en": "Sports Ad Agency", "fa": "آژانس تبلیغات ورزشی"},
    BusinessType.EQUIPMENT_MANUFACTURER: {"en": "Equipment Manufacturer", "fa": "کارخانه تولید تجهیزات ورزشی"},
    BusinessType.SPORTSWEAR_BRAND: {"en": "Sportswear Brand", "fa": "برند پوشاک ورزشی"},
    BusinessType.SPORTS_RETAIL_STORE: {"en": "Sports Retail Store", "fa": "فروشگاه خرده‌فروشی ورزشی"},
    BusinessType.COACHING_SERVICES_FIRM: {"en": "Coaching Services Firm", "fa": "شرکت خدمات مربیگری"},
    BusinessType.ATHLETE_MANAGEMENT_AGENCY: {"en": "Athlete Management Agency", "fa": "آژانس مدیریت ورزشکاران"},
    BusinessType.SPORTS_TOURISM_FIRM: {"en": "Sports Tourism Firm", "fa": "شرکت گردشگری ورزشی"},
    BusinessType.EQUIPMENT_RENTAL_CENTER: {"en": "Equipment Rental Center", "fa": "مرکز اجاره تجهیزات ورزشی"},
    BusinessType.FACILITY_MAINTENANCE_COMPANY: {"en": "Facility Maintenance Company", "fa": "شرکت نگهداری تأسیسات ورزشی"},
    BusinessType.STADIUM_RENOVATION_COMPANY: {"en": "Stadium Renovation Company", "fa": "شرکت بازسازی ورزشگاه"},
}


@dataclass
class CharacterProfile:
    """In-world character or player. Sighted by default (is_blind=False)."""

    character_id: str
    name: str
    is_player: bool = False
    is_blind: bool = False
    personal_cash: Decimal = Decimal("500000.00")

    def __post_init__(self) -> None:
        self.personal_cash = money(self.personal_cash)

    def to_dict(self) -> dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_player": self.is_player,
            "is_blind": self.is_blind,
            "personal_cash": str(self.personal_cash),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CharacterProfile:
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_player=bool(data.get("is_player", False)),
            is_blind=bool(data.get("is_blind", False)),
            personal_cash=money(data.get("personal_cash", "0.00")),
        )


@dataclass
class SportsBusiness:
    business_id: str
    name: str
    business_type: BusinessType
    owner_id: str
    ceo_id: str
    initial_capital: Decimal
    ownership_share_pct: Decimal = Decimal("100.00")
    employees: int = 10
    reputation: int = 60
    active: bool = True
    city: str = "New Parsia"
    branches: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.initial_capital = money(self.initial_capital)
        self.ownership_share_pct = money(self.ownership_share_pct)
        if not (Decimal("0.00") <= self.ownership_share_pct <= Decimal("100.00")):
            raise ValueError("Ownership share percentage must be between 0 and 100.")
        if not self.branches:
            self.branches.append(f"{self.city} HQ")

    def to_dict(self) -> dict[str, Any]:
        return {
            "business_id": self.business_id,
            "name": self.name,
            "business_type": self.business_type.value,
            "owner_id": self.owner_id,
            "ceo_id": self.ceo_id,
            "initial_capital": str(self.initial_capital),
            "ownership_share_pct": str(self.ownership_share_pct),
            "employees": self.employees,
            "reputation": self.reputation,
            "active": self.active,
            "city": self.city,
            "branches": list(self.branches),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SportsBusiness:
        return cls(
            business_id=str(data["business_id"]),
            name=str(data["name"]),
            business_type=BusinessType(data["business_type"]),
            owner_id=str(data["owner_id"]),
            ceo_id=str(data["ceo_id"]),
            initial_capital=money(data["initial_capital"]),
            ownership_share_pct=money(data.get("ownership_share_pct", "100.00")),
            employees=int(data.get("employees", 10)),
            reputation=int(data.get("reputation", 60)),
            active=bool(data.get("active", True)),
            city=str(data.get("city", "New Parsia")),
            branches=list(data.get("branches", [])),
        )


class BusinessRegistry:
    """Registry and CEO management engine for all 12 sports business types."""

    def __init__(self, ledger: AccountingLedger) -> None:
        self.ledger = ledger
        self.characters: dict[str, CharacterProfile] = {}
        self.businesses: dict[str, SportsBusiness] = {}

    def register_character(
        self,
        *,
        name: str,
        is_player: bool = False,
        is_blind: bool = False,
        personal_cash: Any = "500000.00",
        character_id: str | None = None,
    ) -> CharacterProfile:
        cid = character_id or f"CHR-{uuid.uuid4().hex[:8].upper()}"
        profile = CharacterProfile(
            character_id=cid,
            name=name,
            is_player=is_player,
            is_blind=is_blind,
            personal_cash=money(personal_cash),
        )
        self.characters[cid] = profile
        return profile

    def create_business(
        self,
        *,
        name: str,
        business_type: BusinessType,
        owner_id: str,
        initial_capital: Any,
        ceo_id: str | None = None,
        city: str = "New Parsia",
        employees: int = 10,
        reputation: int = 60,
        business_id: str | None = None,
    ) -> SportsBusiness:
        if owner_id not in self.characters:
            raise KeyError(f"Unknown owner character_id: {owner_id}")
        capital = money(initial_capital)
        if capital <= ZERO:
            raise ValueError("Initial business capital must be positive.")
        owner = self.characters[owner_id]
        if owner.personal_cash < capital:
            raise ValueError(f"Insufficient personal cash for {owner.name}: {owner.personal_cash} < {capital}")
        owner.personal_cash = money(owner.personal_cash - capital)

        bid = business_id or f"BIZ-{uuid.uuid4().hex[:8].upper()}"
        biz = SportsBusiness(
            business_id=bid,
            name=name,
            business_type=business_type,
            owner_id=owner_id,
            ceo_id=ceo_id or owner_id,
            initial_capital=capital,
            employees=employees,
            reputation=reputation,
            city=city,
        )
        self.businesses[bid] = biz
        self.ledger.post(
            entity_id=bid,
            description=f"Initial capital contribution for {name}",
            category="capital_injection",
            lines=[
                LedgerLine("cash", AccountType.ASSET, debit=capital, memo="Owner capital"),
                LedgerLine("owner_equity", AccountType.EQUITY, credit=capital, memo="Owner equity"),
            ],
        )
        return biz

    def appoint_ceo(self, business_id: str, new_ceo_id: str) -> SportsBusiness:
        biz = self.businesses[business_id]
        if new_ceo_id not in self.characters:
            raise KeyError(f"Unknown CEO character_id: {new_ceo_id}")
        biz.ceo_id = new_ceo_id
        return biz

    def hire_staff(self, business_id: str, count: int, onboarding_cost_per_hire: Any = "1200.00") -> Decimal:
        if count <= 0:
            raise ValueError("Hire count must be positive.")
        biz = self.businesses[business_id]
        total_cost = money(money(onboarding_cost_per_hire) * count)
        self.ledger.record_cash_expense(
            entity_id=business_id,
            expense_account="hiring_onboarding_expense",
            amount=total_cost,
            description=f"Hired {count} staff for {biz.name}",
            category="hr",
        )
        biz.employees += count
        return total_cost

    def open_branch(self, business_id: str, branch_name: str, setup_cost: Any) -> Decimal:
        biz = self.businesses[business_id]
        cost = money(setup_cost)
        self.ledger.record_cash_expense(
            entity_id=business_id,
            expense_account="branch_expansion_expense",
            amount=cost,
            description=f"Opened branch {branch_name} for {biz.name}",
            category="expansion",
        )
        biz.branches.append(branch_name)
        biz.reputation = min(100, biz.reputation + 3)
        return cost

    def calculate_valuation(self, business_id: str) -> Decimal:
        biz = self.businesses[business_id]
        pnl = self.ledger.profit_and_loss(business_id)
        cash = self.ledger.account_balance(business_id, "cash")
        earnings_multiple = max(ZERO, pnl["net_income"]) * Decimal("3.5")
        reputation_bonus = money(Decimal(biz.reputation) * Decimal("500"))
        branch_bonus = money(Decimal(len(biz.branches)) * Decimal("15000"))
        return money(cash + earnings_multiple + reputation_bonus + branch_bonus)

    def to_dict(self) -> dict[str, Any]:
        return {
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "businesses": {k: v.to_dict() for k, v in self.businesses.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.characters = {
            k: CharacterProfile.from_dict(v) for k, v in data.get("characters", {}).items()
        }
        self.businesses = {
            k: SportsBusiness.from_dict(v) for k, v in data.get("businesses", {}).items()
        }
