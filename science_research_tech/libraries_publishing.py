"""Section E: Libraries & Publishing Industry (Strictly Fictional In-World Data).

Covers 7 library types (national, university, public, neighborhood, specialized,
digital, children's), study halls, membership, borrowing, renewal, reservation,
search, subject classification, periodical archive; plus publishers, NPC authors,
translators/editors, printing press, bookstores, online book sales, publishing
contracts, Decimal royalties, used book market, book launches, and book fairs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import BilingualText, D, money_from, money_str

LIBRARY_TYPES = (
    "national",
    "university",
    "public",
    "neighborhood",
    "specialized",
    "digital",
    "childrens",
)


@dataclass
class LibraryBookItem:
    item_id: str
    title: str
    author_name: str
    subject_code: str
    is_periodical: bool = False
    copies_total: int = 1
    copies_available: int = 1
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "title": self.title,
            "author_name": self.author_name,
            "subject_code": self.subject_code,
            "is_periodical": self.is_periodical,
            "copies_total": self.copies_total,
            "copies_available": self.copies_available,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LibraryBookItem":
        return cls(
            item_id=str(data["item_id"]),
            title=str(data["title"]),
            author_name=str(data["author_name"]),
            subject_code=str(data["subject_code"]),
            is_periodical=bool(data.get("is_periodical", False)),
            copies_total=int(data.get("copies_total", 1)),
            copies_available=int(data.get("copies_available", 1)),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class LoanRecord:
    loan_id: str
    member_id: str
    item_id: str
    due_day: int
    renewals_used: int = 0
    returned: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "loan_id": self.loan_id,
            "member_id": self.member_id,
            "item_id": self.item_id,
            "due_day": self.due_day,
            "renewals_used": self.renewals_used,
            "returned": self.returned,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LoanRecord":
        return cls(
            loan_id=str(data["loan_id"]),
            member_id=str(data["member_id"]),
            item_id=str(data["item_id"]),
            due_day=int(data["due_day"]),
            renewals_used=int(data.get("renewals_used", 0)),
            returned=bool(data.get("returned", False)),
        )


@dataclass
class Library:
    library_id: str
    name: BilingualText
    library_type: str
    study_hall_seats: int = 0
    study_hall_occupied: int = 0
    members: List[str] = field(default_factory=list)
    catalog: Dict[str, LibraryBookItem] = field(default_factory=dict)
    periodical_archive: List[str] = field(default_factory=list)
    loans: Dict[str, LoanRecord] = field(default_factory=dict)
    reservations: Dict[str, List[str]] = field(default_factory=dict)  # item_id -> [member_id]
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.library_type not in LIBRARY_TYPES:
            raise ValueError(f"Invalid library_type {self.library_type!r}; expected one of {LIBRARY_TYPES}")

    def register_member(self, member_id: str) -> None:
        if member_id not in self.members:
            self.members.append(member_id)

    def add_item(self, item: LibraryBookItem) -> None:
        self.catalog[item.item_id] = item
        if item.is_periodical and item.item_id not in self.periodical_archive:
            self.periodical_archive.append(item.item_id)

    def search(self, query: str = "", subject_code: str = "") -> List[LibraryBookItem]:
        q = query.strip().lower()
        sub = subject_code.strip().lower()
        results: List[LibraryBookItem] = []
        for item in self.catalog.values():
            if q and q not in item.title.lower() and q not in item.author_name.lower():
                continue
            if sub and sub != item.subject_code.lower():
                continue
            results.append(item)
        return results

    def borrow(self, loan_id: str, member_id: str, item_id: str, current_day: int = 1, duration_days: int = 14) -> LoanRecord:
        if member_id not in self.members:
            raise ValueError(f"Member '{member_id}' is not registered at library '{self.library_id}'.")
        if item_id not in self.catalog:
            raise KeyError(f"Item '{item_id}' not found in catalog.")
        item = self.catalog[item_id]
        if item.copies_available <= 0:
            raise ValueError(f"No copies available for '{item.title}'. Place a reservation instead.")
        item.copies_available -= 1
        loan = LoanRecord(
            loan_id=loan_id,
            member_id=member_id,
            item_id=item_id,
            due_day=current_day + duration_days,
        )
        self.loans[loan_id] = loan
        return loan

    def renew(self, loan_id: str, extra_days: int = 7, max_renewals: int = 2) -> LoanRecord:
        loan = self.loans[loan_id]
        if loan.returned:
            raise ValueError("Cannot renew a returned loan.")
        if loan.renewals_used >= max_renewals:
            raise ValueError("Maximum renewals reached.")
        loan.due_day += extra_days
        loan.renewals_used += 1
        return loan

    def reserve(self, member_id: str, item_id: str) -> List[str]:
        if member_id not in self.members:
            raise ValueError(f"Member '{member_id}' is not registered.")
        if item_id not in self.catalog:
            raise KeyError(f"Item '{item_id}' not found.")
        queue = self.reservations.setdefault(item_id, [])
        if member_id not in queue:
            queue.append(member_id)
        return list(queue)

    def return_item(self, loan_id: str) -> LoanRecord:
        loan = self.loans[loan_id]
        if not loan.returned:
            loan.returned = True
            self.catalog[loan.item_id].copies_available += 1
        return loan

    def to_dict(self) -> Dict[str, Any]:
        return {
            "library_id": self.library_id,
            "name": self.name.to_dict(),
            "library_type": self.library_type,
            "study_hall_seats": self.study_hall_seats,
            "study_hall_occupied": self.study_hall_occupied,
            "members": list(self.members),
            "catalog": {k: v.to_dict() for k, v in self.catalog.items()},
            "periodical_archive": list(self.periodical_archive),
            "loans": {k: v.to_dict() for k, v in self.loans.items()},
            "reservations": {k: list(v) for k, v in self.reservations.items()},
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Library":
        return cls(
            library_id=str(data["library_id"]),
            name=BilingualText.from_dict(data["name"]),
            library_type=str(data["library_type"]),
            study_hall_seats=int(data.get("study_hall_seats", 0)),
            study_hall_occupied=int(data.get("study_hall_occupied", 0)),
            members=list(data.get("members", [])),
            catalog={k: LibraryBookItem.from_dict(v) for k, v in data.get("catalog", {}).items()},
            periodical_archive=list(data.get("periodical_archive", [])),
            loans={k: LoanRecord.from_dict(v) for k, v in data.get("loans", {}).items()},
            reservations={k: list(v) for k, v in data.get("reservations", {}).items()},
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class PublishingContract:
    contract_id: str
    publisher_id: str
    author_id: str
    book_title: str
    royalty_rate: Decimal  # e.g. Decimal("0.15") = 15%
    advance_paid: Decimal = field(default_factory=lambda: D("0.00"))
    translator_id: Optional[str] = None
    editor_id: Optional[str] = None
    unit_price: Decimal = field(default_factory=lambda: D("25.00"))
    copies_printed: int = 0
    copies_sold: int = 0
    online_copies_sold: int = 0
    royalties_paid: Decimal = field(default_factory=lambda: D("0.00"))
    is_fictional: bool = True

    def record_sales(self, copies: int, online: bool = False) -> Dict[str, Decimal]:
        if copies <= 0:
            raise ValueError("copies must be positive.")
        gross = D(self.unit_price * Decimal(copies))
        royalty = D(gross * self.royalty_rate)
        publisher_share = D(gross - royalty)
        self.copies_sold += copies
        if online:
            self.online_copies_sold += copies
        self.royalties_paid = D(self.royalties_paid + royalty)
        return {
            "gross_revenue": gross,
            "author_royalty": royalty,
            "publisher_revenue": publisher_share,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "publisher_id": self.publisher_id,
            "author_id": self.author_id,
            "book_title": self.book_title,
            "royalty_rate": str(self.royalty_rate),
            "advance_paid": money_str(self.advance_paid),
            "translator_id": self.translator_id,
            "editor_id": self.editor_id,
            "unit_price": money_str(self.unit_price),
            "copies_printed": self.copies_printed,
            "copies_sold": self.copies_sold,
            "online_copies_sold": self.online_copies_sold,
            "royalties_paid": money_str(self.royalties_paid),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublishingContract":
        return cls(
            contract_id=str(data["contract_id"]),
            publisher_id=str(data["publisher_id"]),
            author_id=str(data["author_id"]),
            book_title=str(data["book_title"]),
            royalty_rate=Decimal(str(data["royalty_rate"])),
            advance_paid=money_from(data.get("advance_paid", "0.00")),
            translator_id=data.get("translator_id"),
            editor_id=data.get("editor_id"),
            unit_price=money_from(data.get("unit_price", "25.00")),
            copies_printed=int(data.get("copies_printed", 0)),
            copies_sold=int(data.get("copies_sold", 0)),
            online_copies_sold=int(data.get("online_copies_sold", 0)),
            royalties_paid=money_from(data.get("royalties_paid", "0.00")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class Publisher:
    publisher_id: str
    name: str
    printing_press_capacity: int = 5000
    revenue: Decimal = field(default_factory=lambda: D("0.00"))
    npc_authors: List[str] = field(default_factory=list)
    translators_editors: List[str] = field(default_factory=list)
    bookstores: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "publisher_id": self.publisher_id,
            "name": self.name,
            "printing_press_capacity": self.printing_press_capacity,
            "revenue": money_str(self.revenue),
            "npc_authors": list(self.npc_authors),
            "translators_editors": list(self.translators_editors),
            "bookstores": list(self.bookstores),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Publisher":
        return cls(
            publisher_id=str(data["publisher_id"]),
            name=str(data["name"]),
            printing_press_capacity=int(data.get("printing_press_capacity", 5000)),
            revenue=money_from(data.get("revenue", "0.00")),
            npc_authors=list(data.get("npc_authors", [])),
            translators_editors=list(data.get("translators_editors", [])),
            bookstores=list(data.get("bookstores", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class LibraryAndPublishingSystem:
    """Unified manager for libraries, publishers, contracts, used book market, and fairs."""

    def __init__(self) -> None:
        self.libraries: Dict[str, Library] = {}
        self.publishers: Dict[str, Publisher] = {}
        self.contracts: Dict[str, PublishingContract] = {}
        self.used_book_listings: List[Dict[str, Any]] = []
        self.book_events: List[Dict[str, Any]] = []  # launches & book fairs
        self.used_book_market_value: Decimal = D("0.00")

    def register_library(self, library: Library) -> Library:
        self.libraries[library.library_id] = library
        return library

    def register_publisher(self, publisher: Publisher) -> Publisher:
        self.publishers[publisher.publisher_id] = publisher
        return publisher

    def create_contract(self, contract: PublishingContract) -> PublishingContract:
        self.contracts[contract.contract_id] = contract
        return contract

    def sell_books(self, contract_id: str, copies: int, online: bool = False) -> Dict[str, Decimal]:
        contract = self.contracts[contract_id]
        result = contract.record_sales(copies=copies, online=online)
        if contract.publisher_id in self.publishers:
            pub = self.publishers[contract.publisher_id]
            pub.revenue = D(pub.revenue + result["publisher_revenue"])
        return result

    def list_used_book(self, title: str, seller_id: str, price: Decimal) -> Dict[str, Any]:
        p = D(price)
        listing = {"title": title, "seller_id": seller_id, "price": money_str(p), "sold": False}
        self.used_book_listings.append(listing)
        self.used_book_market_value = D(self.used_book_market_value + p)
        return listing

    def schedule_book_event(self, event_type: str, title: str, host: str) -> Dict[str, Any]:
        ev = {"event_type": event_type, "title": title, "host": host, "is_fictional": True}
        self.book_events.append(ev)
        return ev

    def total_publisher_revenue(self) -> Decimal:
        total = D("0.00")
        for p in self.publishers.values():
            total = D(total + p.revenue)
        return total

    def total_royalties_paid(self) -> Decimal:
        total = D("0.00")
        for c in self.contracts.values():
            total = D(total + c.royalties_paid)
        return total

    def book_market_valuation(self) -> Decimal:
        gross_sales = D("0.00")
        for c in self.contracts.values():
            gross_sales = D(gross_sales + c.unit_price * Decimal(c.copies_sold))
        return D(gross_sales + self.used_book_market_value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "libraries": {k: v.to_dict() for k, v in self.libraries.items()},
            "publishers": {k: v.to_dict() for k, v in self.publishers.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "used_book_listings": list(self.used_book_listings),
            "book_events": list(self.book_events),
            "used_book_market_value": money_str(self.used_book_market_value),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LibraryAndPublishingSystem":
        sys = cls()
        sys.libraries = {k: Library.from_dict(v) for k, v in data.get("libraries", {}).items()}
        sys.publishers = {k: Publisher.from_dict(v) for k, v in data.get("publishers", {}).items()}
        sys.contracts = {k: PublishingContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        sys.used_book_listings = list(data.get("used_book_listings", []))
        sys.book_events = list(data.get("book_events", []))
        sys.used_book_market_value = money_from(data.get("used_book_market_value", "0.00"))
        return sys
