"""Section F: Residential Complexes / HOA — units, fees, elevator, notices, disputes."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from .core import money, money_to_str


@dataclass
class ComplexUnit:
    unit_id: str
    unit_number: str
    floor: int
    owner_name: str
    monthly_hoa_fee: Decimal
    parking_slot: Optional[str] = None
    paid_months: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.monthly_hoa_fee = money(self.monthly_hoa_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "unit_id": self.unit_id,
            "unit_number": self.unit_number,
            "floor": self.floor,
            "owner_name": self.owner_name,
            "monthly_hoa_fee": money_to_str(self.monthly_hoa_fee),
            "parking_slot": self.parking_slot,
            "paid_months": list(self.paid_months),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ComplexUnit":
        return cls(
            unit_id=data["unit_id"],
            unit_number=data["unit_number"],
            floor=int(data.get("floor", 1)),
            owner_name=data.get("owner_name", ""),
            monthly_hoa_fee=money(data.get("monthly_hoa_fee", "120.00")),
            parking_slot=data.get("parking_slot"),
            paid_months=list(data.get("paid_months", [])),
        )


@dataclass
class RepairTicket:
    ticket_id: str
    area: str
    description: str
    reported_by: str
    priority: str = "normal"  # low, normal, high, urgent
    status: str = "open"  # open, in_progress, resolved
    cost: Decimal = field(default_factory=lambda: money("0.00"))

    def __post_init__(self) -> None:
        self.cost = money(self.cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "area": self.area,
            "description": self.description,
            "reported_by": self.reported_by,
            "priority": self.priority,
            "status": self.status,
            "cost": money_to_str(self.cost),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RepairTicket":
        return cls(
            ticket_id=data["ticket_id"],
            area=data["area"],
            description=data["description"],
            reported_by=data["reported_by"],
            priority=data.get("priority", "normal"),
            status=data.get("status", "open"),
            cost=money(data.get("cost", "0.00")),
        )


@dataclass
class NoticeBoardPost:
    post_id: str
    title_en: str
    title_fa: str
    body_en: str
    body_fa: str
    posted_day: int
    urgent: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "post_id": self.post_id,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "body_en": self.body_en,
            "body_fa": self.body_fa,
            "posted_day": self.posted_day,
            "urgent": self.urgent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NoticeBoardPost":
        return cls(
            post_id=data["post_id"],
            title_en=data["title_en"],
            title_fa=data.get("title_fa", data["title_en"]),
            body_en=data["body_en"],
            body_fa=data.get("body_fa", data["body_en"]),
            posted_day=int(data.get("posted_day", 1)),
            urgent=bool(data.get("urgent", False)),
        )


@dataclass
class DisputeCase:
    case_id: str
    complainant_unit: str
    respondent_unit: str
    topic: str
    status: str = "open"  # open, mediated, resolved
    resolution: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "complainant_unit": self.complainant_unit,
            "respondent_unit": self.respondent_unit,
            "topic": self.topic,
            "status": self.status,
            "resolution": self.resolution,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DisputeCase":
        return cls(**data)


@dataclass
class SharedExpense:
    expense_id: str
    category: str
    description: str
    amount: Decimal
    day: int

    def __post_init__(self) -> None:
        self.amount = money(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "description": self.description,
            "amount": money_to_str(self.amount),
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SharedExpense":
        return cls(
            expense_id=data["expense_id"],
            category=data["category"],
            description=data["description"],
            amount=money(data["amount"]),
            day=int(data["day"]),
        )


class ResidentialComplex:
    """Models residential building/HOA management, shared amenities, and notices."""

    def __init__(
        self,
        complex_id: str,
        name_en: str,
        name_fa: str,
        building_manager: str = "Mr. Karimi",
        monthly_hoa_fee: Decimal = Decimal("145.00"),
    ) -> None:
        self.complex_id = complex_id
        self.name_en = name_en
        self.name_fa = name_fa
        self.building_manager = building_manager
        self.monthly_hoa_fee = money(monthly_hoa_fee)
        self.hoa_fund: Decimal = money("3200.00")
        self.units: Dict[str, ComplexUnit] = {}
        self.common_area_cleanliness: float = 88.0
        self.elevator_health: float = 92.0
        self.shared_parking_slots: Dict[str, Optional[str]] = {
            "P1": None, "P2": None, "P3": None, "P4": None
        }
        self.green_space_condition: float = 85.0
        self.assembly_hall_bookings: List[Dict[str, Any]] = []
        self.sports_amenities: List[str] = ["fitness_room", "table_tennis", "walking_track"]
        self.security_booth_staffed: bool = True
        self.repair_tickets: Dict[str, RepairTicket] = {}
        self.resident_meetings: List[Dict[str, Any]] = []
        self.disputes: Dict[str, DisputeCase] = {}
        self.shared_expenses: List[SharedExpense] = []
        self.notice_board: List[NoticeBoardPost] = []

    def add_unit(self, unit: ComplexUnit) -> None:
        self.units[unit.unit_id] = unit
        if unit.parking_slot and unit.parking_slot in self.shared_parking_slots:
            self.shared_parking_slots[unit.parking_slot] = unit.unit_id

    def pay_hoa_fee(self, unit_id: str, period_month: str) -> Decimal:
        unit = self.units[unit_id]
        if period_month not in unit.paid_months:
            unit.paid_months.append(period_month)
            self.hoa_fund = money(self.hoa_fund + unit.monthly_hoa_fee)
        return unit.monthly_hoa_fee

    def record_common_cleaning(self, cost: Decimal = Decimal("85.00"), day: int = 1) -> float:
        amt = money(cost)
        self.common_area_cleanliness = 98.0
        self.hoa_fund = money(self.hoa_fund - amt)
        self.shared_expenses.append(
            SharedExpense(f"sexp_{uuid.uuid4().hex[:6]}", "cleaning", "Common-area cleaning", amt, day)
        )
        return self.common_area_cleanliness

    def service_elevator(self, cost: Decimal = Decimal("220.00"), day: int = 1) -> float:
        amt = money(cost)
        self.elevator_health = 99.0
        self.hoa_fund = money(self.hoa_fund - amt)
        self.shared_expenses.append(
            SharedExpense(f"sexp_{uuid.uuid4().hex[:6]}", "elevator", "Periodic elevator maintenance", amt, day)
        )
        return self.elevator_health

    def book_assembly_hall(self, unit_id: str, event_title: str, day: int) -> Dict[str, Any]:
        booking = {"unit_id": unit_id, "event_title": event_title, "day": day}
        self.assembly_hall_bookings.append(booking)
        return booking

    def open_repair_ticket(
        self, area: str, description: str, reported_by: str, priority: str = "normal"
    ) -> RepairTicket:
        tid = f"htkt_{uuid.uuid4().hex[:6]}"
        ticket = RepairTicket(tid, area, description, reported_by, priority)
        self.repair_tickets[tid] = ticket
        return ticket

    def resolve_repair_ticket(self, ticket_id: str, cost: Decimal, day: int = 1) -> RepairTicket:
        ticket = self.repair_tickets[ticket_id]
        ticket.status = "resolved"
        ticket.cost = money(cost)
        if ticket.cost > Decimal("0.00"):
            self.hoa_fund = money(self.hoa_fund - ticket.cost)
            self.shared_expenses.append(
                SharedExpense(
                    f"sexp_{uuid.uuid4().hex[:6]}", "repair",
                    f"Resolved ticket {ticket_id}: {ticket.area}", ticket.cost, day,
                )
            )
        return ticket

    def schedule_resident_meeting(self, agenda: str, day: int) -> Dict[str, Any]:
        meeting = {"meeting_id": f"mtg_{uuid.uuid4().hex[:6]}", "agenda": agenda, "day": day}
        self.resident_meetings.append(meeting)
        return meeting

    def file_dispute(self, complainant_unit: str, respondent_unit: str, topic: str) -> DisputeCase:
        cid = f"disp_{uuid.uuid4().hex[:6]}"
        case = DisputeCase(cid, complainant_unit, respondent_unit, topic)
        self.disputes[cid] = case
        return case

    def resolve_dispute(self, case_id: str, resolution: str) -> DisputeCase:
        case = self.disputes[case_id]
        case.status = "resolved"
        case.resolution = resolution
        return case

    def post_notice(
        self, title_en: str, title_fa: str, body_en: str, body_fa: str, day: int = 1, urgent: bool = False
    ) -> NoticeBoardPost:
        post = NoticeBoardPost(
            post_id=f"ntc_{uuid.uuid4().hex[:6]}",
            title_en=title_en,
            title_fa=title_fa,
            body_en=body_en,
            body_fa=body_fa,
            posted_day=day,
            urgent=urgent,
        )
        self.notice_board.append(post)
        return post

    def to_dict(self) -> Dict[str, Any]:
        return {
            "complex_id": self.complex_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "building_manager": self.building_manager,
            "monthly_hoa_fee": money_to_str(self.monthly_hoa_fee),
            "hoa_fund": money_to_str(self.hoa_fund),
            "units": {uid: u.to_dict() for uid, u in self.units.items()},
            "common_area_cleanliness": self.common_area_cleanliness,
            "elevator_health": self.elevator_health,
            "shared_parking_slots": dict(self.shared_parking_slots),
            "green_space_condition": self.green_space_condition,
            "assembly_hall_bookings": list(self.assembly_hall_bookings),
            "sports_amenities": list(self.sports_amenities),
            "security_booth_staffed": self.security_booth_staffed,
            "repair_tickets": {tid: t.to_dict() for tid, t in self.repair_tickets.items()},
            "resident_meetings": list(self.resident_meetings),
            "disputes": {cid: d.to_dict() for cid, d in self.disputes.items()},
            "shared_expenses": [e.to_dict() for e in self.shared_expenses],
            "notice_board": [n.to_dict() for n in self.notice_board],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResidentialComplex":
        cx = cls(
            complex_id=data["complex_id"],
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            building_manager=data.get("building_manager", "Mr. Karimi"),
            monthly_hoa_fee=money(data.get("monthly_hoa_fee", "145.00")),
        )
        cx.hoa_fund = money(data.get("hoa_fund", "0.00"))
        cx.units = {uid: ComplexUnit.from_dict(u) for uid, u in data.get("units", {}).items()}
        cx.common_area_cleanliness = float(data.get("common_area_cleanliness", 88.0))
        cx.elevator_health = float(data.get("elevator_health", 92.0))
        cx.shared_parking_slots = dict(data.get("shared_parking_slots", {}))
        cx.green_space_condition = float(data.get("green_space_condition", 85.0))
        cx.assembly_hall_bookings = list(data.get("assembly_hall_bookings", []))
        cx.sports_amenities = list(data.get("sports_amenities", []))
        cx.security_booth_staffed = bool(data.get("security_booth_staffed", True))
        cx.repair_tickets = {
            tid: RepairTicket.from_dict(t) for tid, t in data.get("repair_tickets", {}).items()
        }
        cx.resident_meetings = list(data.get("resident_meetings", []))
        cx.disputes = {cid: DisputeCase.from_dict(d) for cid, d in data.get("disputes", {}).items()}
        cx.shared_expenses = [SharedExpense.from_dict(e) for e in data.get("shared_expenses", [])]
        cx.notice_board = [NoticeBoardPost.from_dict(n) for n in data.get("notice_board", [])]
        return cx
