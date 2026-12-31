"""Section C: Venue Management, Staffing, Shifts, Ledgers, Bookings, Ticketing,
Capacity Enforcement, Complaints, Surveys, and Maintenance Tickets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .i18n import LocalizedText
from .serialization import SCHEMA_VERSION, decimal_to_str, money, to_decimal
from .venues import CulturalVenue


@dataclass
class StaffMember:
    """A venue manager or staff employee (sighted by default: `is_blind=False`)."""

    staff_id: str
    name: LocalizedText
    role: str  # "manager" | "curator" | "sound_engineer" | "usher" | "box_office" | "technician"
    venue_id: str
    monthly_salary: Decimal
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.monthly_salary = money(self.monthly_salary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name.to_dict(),
            "role": self.role,
            "venue_id": self.venue_id,
            "monthly_salary": decimal_to_str(self.monthly_salary),
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffMember":
        return cls(
            staff_id=data["staff_id"],
            name=LocalizedText.from_dict(data["name"]),
            role=data["role"],
            venue_id=data["venue_id"],
            monthly_salary=to_decimal(data["monthly_salary"]),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class ShiftSchedule:
    """Assigned working shift for a staff member."""

    shift_id: str
    staff_id: str
    venue_id: str
    date: str  # YYYY-MM-DD
    start_time: str
    end_time: str
    duty: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shift_id": self.shift_id,
            "staff_id": self.staff_id,
            "venue_id": self.venue_id,
            "date": self.date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duty": self.duty,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShiftSchedule":
        return cls(**data)


@dataclass
class LedgerEntry:
    """Decimal revenue or expense booking line."""

    entry_id: str
    venue_id: str
    entry_type: str  # "revenue" | "expense"
    category: str  # "tickets" | "grant" | "rental" | "salary" | "maintenance" | "utilities" | "equipment"
    amount: Decimal
    date: str
    description: str

    def __post_init__(self) -> None:
        self.amount = money(self.amount)
        if self.entry_type not in ("revenue", "expense"):
            raise ValueError(f"Invalid entry_type: {self.entry_type!r}")
        if self.amount < Decimal("0.00"):
            raise ValueError("Ledger amount must be non-negative.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "venue_id": self.venue_id,
            "entry_type": self.entry_type,
            "category": self.category,
            "amount": decimal_to_str(self.amount),
            "date": self.date,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=data["entry_id"],
            venue_id=data["venue_id"],
            entry_type=data["entry_type"],
            category=data["category"],
            amount=to_decimal(data["amount"]),
            date=data["date"],
            description=data["description"],
        )


@dataclass
class EquipmentItem:
    """Tracked technical or stage equipment item."""

    item_id: str
    name: LocalizedText
    category: str  # "audio" | "lighting" | "projection" | "stage" | "instrument" | "security"
    quantity: int
    condition: str = "good"  # "excellent" | "good" | "needs_service" | "out_of_order"
    replacement_cost: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.replacement_cost = money(self.replacement_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name": self.name.to_dict(),
            "category": self.category,
            "quantity": self.quantity,
            "condition": self.condition,
            "replacement_cost": decimal_to_str(self.replacement_cost),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquipmentItem":
        return cls(
            item_id=data["item_id"],
            name=LocalizedText.from_dict(data["name"]),
            category=data["category"],
            quantity=int(data["quantity"]),
            condition=data.get("condition", "good"),
            replacement_cost=to_decimal(data.get("replacement_cost", "0.00")),
        )


@dataclass
class HallBooking:
    """Hall reservation preventing overlapping bookings on the same date/window."""

    booking_id: str
    venue_id: str
    event_id: str
    organizer_name: str
    date: str
    start_time: str
    end_time: str
    rental_fee: Decimal = Decimal("0.00")
    status: str = "confirmed"  # "confirmed" | "cancelled"

    def __post_init__(self) -> None:
        self.rental_fee = money(self.rental_fee)

    def overlaps(self, date: str, start_time: str, end_time: str) -> bool:
        if self.status != "confirmed" or self.date != date:
            return False
        return not (end_time <= self.start_time or start_time >= self.end_time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "venue_id": self.venue_id,
            "event_id": self.event_id,
            "organizer_name": self.organizer_name,
            "date": self.date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "rental_fee": decimal_to_str(self.rental_fee),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HallBooking":
        return cls(
            booking_id=data["booking_id"],
            venue_id=data["venue_id"],
            event_id=data["event_id"],
            organizer_name=data["organizer_name"],
            date=data["date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            rental_fee=to_decimal(data.get("rental_fee", "0.00")),
            status=data.get("status", "confirmed"),
        )


@dataclass
class CulturalEvent:
    """Scheduled event with strict audience capacity enforcement and ticket sales."""

    event_id: str
    venue_id: str
    title: LocalizedText
    work_title: LocalizedText
    date: str
    start_time: str
    end_time: str
    ticket_price: Decimal
    capacity: int
    tickets_sold: int = 0
    artist_ids: List[str] = field(default_factory=list)
    category: str = "performance"

    def __post_init__(self) -> None:
        self.ticket_price = money(self.ticket_price)
        if self.capacity <= 0:
            raise ValueError("Event capacity must be positive.")

    @property
    def seats_remaining(self) -> int:
        return max(0, self.capacity - self.tickets_sold)

    @property
    def gross_ticket_revenue(self) -> Decimal:
        return money(self.ticket_price * Decimal(self.tickets_sold))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "venue_id": self.venue_id,
            "title": self.title.to_dict(),
            "work_title": self.work_title.to_dict(),
            "date": self.date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "ticket_price": decimal_to_str(self.ticket_price),
            "capacity": self.capacity,
            "tickets_sold": self.tickets_sold,
            "artist_ids": list(self.artist_ids),
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalEvent":
        return cls(
            event_id=data["event_id"],
            venue_id=data["venue_id"],
            title=LocalizedText.from_dict(data["title"]),
            work_title=LocalizedText.from_dict(data["work_title"]),
            date=data["date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            ticket_price=to_decimal(data["ticket_price"]),
            capacity=int(data["capacity"]),
            tickets_sold=int(data.get("tickets_sold", 0)),
            artist_ids=list(data.get("artist_ids", [])),
            category=data.get("category", "performance"),
        )


@dataclass
class ComplaintRecord:
    """Visitor complaint log entry."""

    complaint_id: str
    venue_id: str
    date: str
    category: str  # "acoustics" | "seating" | "queue" | "accessibility" | "cleanliness" | "ticketing"
    description: LocalizedText
    severity: str = "medium"  # "low" | "medium" | "high"
    status: str = "open"  # "open" | "in_review" | "resolved"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "complaint_id": self.complaint_id,
            "venue_id": self.venue_id,
            "date": self.date,
            "category": self.category,
            "description": self.description.to_dict(),
            "severity": self.severity,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ComplaintRecord":
        return cls(
            complaint_id=data["complaint_id"],
            venue_id=data["venue_id"],
            date=data["date"],
            category=data["category"],
            description=LocalizedText.from_dict(data["description"]),
            severity=data.get("severity", "medium"),
            status=data.get("status", "open"),
        )


@dataclass
class VisitorSurvey:
    """Post-event visitor satisfaction survey (1-5 integer ratings)."""

    survey_id: str
    venue_id: str
    event_id: str
    date: str
    overall_rating: int
    acoustics_rating: int
    accessibility_rating: int
    comment: LocalizedText = field(default_factory=lambda: LocalizedText(en="", fa=""))

    def __post_init__(self) -> None:
        for rating in (self.overall_rating, self.acoustics_rating, self.accessibility_rating):
            if not (1 <= rating <= 5):
                raise ValueError("Survey ratings must be between 1 and 5.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "survey_id": self.survey_id,
            "venue_id": self.venue_id,
            "event_id": self.event_id,
            "date": self.date,
            "overall_rating": self.overall_rating,
            "acoustics_rating": self.acoustics_rating,
            "accessibility_rating": self.accessibility_rating,
            "comment": self.comment.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VisitorSurvey":
        return cls(
            survey_id=data["survey_id"],
            venue_id=data["venue_id"],
            event_id=data["event_id"],
            date=data["date"],
            overall_rating=int(data["overall_rating"]),
            acoustics_rating=int(data["acoustics_rating"]),
            accessibility_rating=int(data["accessibility_rating"]),
            comment=LocalizedText.from_dict(data.get("comment", "")),
        )


@dataclass
class MaintenanceTicket:
    """Building maintenance or repair work order with Decimal cost tracking."""

    ticket_id: str
    venue_id: str
    issue: LocalizedText
    priority: str  # "low" | "medium" | "high" | "critical"
    estimated_cost: Decimal
    actual_cost: Decimal = Decimal("0.00")
    status: str = "open"  # "open" | "scheduled" | "in_progress" | "completed"
    reported_date: str = "2026-12-30"

    def __post_init__(self) -> None:
        self.estimated_cost = money(self.estimated_cost)
        self.actual_cost = money(self.actual_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "venue_id": self.venue_id,
            "issue": self.issue.to_dict(),
            "priority": self.priority,
            "estimated_cost": decimal_to_str(self.estimated_cost),
            "actual_cost": decimal_to_str(self.actual_cost),
            "status": self.status,
            "reported_date": self.reported_date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceTicket":
        return cls(
            ticket_id=data["ticket_id"],
            venue_id=data["venue_id"],
            issue=LocalizedText.from_dict(data["issue"]),
            priority=data["priority"],
            estimated_cost=to_decimal(data["estimated_cost"]),
            actual_cost=to_decimal(data.get("actual_cost", "0.00")),
            status=data.get("status", "open"),
            reported_date=data.get("reported_date", "2026-12-30"),
        )


class VenueManager:
    """Operational controller for a single `CulturalVenue`."""

    def __init__(self, venue: CulturalVenue, manager_name: LocalizedText | None = None) -> None:
        self.venue = venue
        self.manager_name = manager_name or LocalizedText(en="District Venue Manager", fa="مدیر فضای فرهنگی")
        self.staff: List[StaffMember] = []
        self.shifts: List[ShiftSchedule] = []
        self.ledger: List[LedgerEntry] = []
        self.equipment: List[EquipmentItem] = []
        self.bookings: List[HallBooking] = []
        self.events: List[CulturalEvent] = []
        self.complaints: List[ComplaintRecord] = []
        self.surveys: List[VisitorSurvey] = []
        self.maintenance_tickets: List[MaintenanceTicket] = []
        self._seq = 1

    def _next_id(self, prefix: str) -> str:
        val = f"{self.venue.venue_id}_{prefix}_{self._seq:03d}"
        self._seq += 1
        return val

    def hire_staff(
        self,
        staff_id: str,
        name: LocalizedText,
        role: str,
        monthly_salary: Decimal | int | str,
        is_blind: bool = False,
    ) -> StaffMember:
        member = StaffMember(
            staff_id=staff_id,
            name=name,
            role=role,
            venue_id=self.venue.venue_id,
            monthly_salary=money(monthly_salary),
            is_blind=is_blind,
        )
        self.staff.append(member)
        if staff_id not in self.venue.staff_ids:
            self.venue.staff_ids.append(staff_id)
        return member

    def schedule_shift(
        self,
        staff_id: str,
        date: str,
        start_time: str,
        end_time: str,
        duty: str,
    ) -> ShiftSchedule:
        if not any(s.staff_id == staff_id for s in self.staff):
            raise ValueError(f"Staff member {staff_id!r} is not employed at {self.venue.venue_id}.")
        shift = ShiftSchedule(
            shift_id=self._next_id("shift"),
            staff_id=staff_id,
            venue_id=self.venue.venue_id,
            date=date,
            start_time=start_time,
            end_time=end_time,
            duty=duty,
        )
        self.shifts.append(shift)
        return shift

    def add_equipment(self, item: EquipmentItem) -> None:
        self.equipment.append(item)

    def record_revenue(self, category: str, amount: Decimal | int | str, date: str, description: str) -> LedgerEntry:
        entry = LedgerEntry(
            entry_id=self._next_id("rev"),
            venue_id=self.venue.venue_id,
            entry_type="revenue",
            category=category,
            amount=money(amount),
            date=date,
            description=description,
        )
        self.ledger.append(entry)
        return entry

    def record_expense(self, category: str, amount: Decimal | int | str, date: str, description: str) -> LedgerEntry:
        entry = LedgerEntry(
            entry_id=self._next_id("exp"),
            venue_id=self.venue.venue_id,
            entry_type="expense",
            category=category,
            amount=money(amount),
            date=date,
            description=description,
        )
        self.ledger.append(entry)
        return entry

    def run_payroll(self, date: str) -> Decimal:
        """Book monthly payroll expenses for all hired staff."""
        total = money(sum((s.monthly_salary for s in self.staff), Decimal("0.00")))
        if total > Decimal("0.00"):
            self.record_expense("salary", total, date, f"Monthly payroll for {len(self.staff)} staff")
        return total

    def book_hall(
        self,
        event_id: str,
        organizer_name: str,
        date: str,
        start_time: str,
        end_time: str,
        rental_fee: Decimal | int | str = "0.00",
    ) -> HallBooking:
        if end_time <= start_time:
            raise ValueError("end_time must be after start_time.")
        for existing in self.bookings:
            if existing.overlaps(date, start_time, end_time):
                raise ValueError(
                    f"Booking conflict on {date} ({start_time}-{end_time}) with {existing.booking_id}."
                )
        fee = money(rental_fee)
        booking = HallBooking(
            booking_id=self._next_id("book"),
            venue_id=self.venue.venue_id,
            event_id=event_id,
            organizer_name=organizer_name,
            date=date,
            start_time=start_time,
            end_time=end_time,
            rental_fee=fee,
        )
        self.bookings.append(booking)
        if fee > Decimal("0.00"):
            self.record_revenue("rental", fee, date, f"Hall booking {booking.booking_id} ({organizer_name})")
        return booking

    def schedule_event(self, event: CulturalEvent, organizer_name: str = "In-House Programming") -> CulturalEvent:
        if event.venue_id != self.venue.venue_id:
            raise ValueError("Event venue_id does not match manager venue.")
        if event.capacity > self.venue.capacity:
            raise ValueError(
                f"Event capacity ({event.capacity}) exceeds venue capacity ({self.venue.capacity})."
            )
        self.book_hall(event.event_id, organizer_name, event.date, event.start_time, event.end_time)
        self.events.append(event)
        if event.event_id not in self.venue.event_ids:
            self.venue.event_ids.append(event.event_id)
        return event

    def sell_tickets(self, event_id: str, quantity: int, sale_date: str) -> Decimal:
        """Sell tickets enforcing strict audience capacity limits and booking Decimal revenue."""
        if quantity <= 0:
            raise ValueError("Ticket quantity must be positive.")
        event = self._get_event(event_id)
        if quantity > event.seats_remaining:
            raise ValueError(
                f"Over capacity: requested {quantity} tickets, only {event.seats_remaining} seats remain."
            )
        event.tickets_sold += quantity
        revenue = money(event.ticket_price * Decimal(quantity))
        if revenue > Decimal("0.00"):
            self.record_revenue(
                "tickets",
                revenue,
                sale_date,
                f"Sold {quantity} tickets for {event.title.en}",
            )
        return revenue

    def _get_event(self, event_id: str) -> CulturalEvent:
        for ev in self.events:
            if ev.event_id == event_id:
                return ev
        raise KeyError(f"Event {event_id!r} not found in venue {self.venue.venue_id}.")

    def log_complaint(
        self,
        date: str,
        category: str,
        description: LocalizedText,
        severity: str = "medium",
    ) -> ComplaintRecord:
        record = ComplaintRecord(
            complaint_id=self._next_id("cmp"),
            venue_id=self.venue.venue_id,
            date=date,
            category=category,
            description=description,
            severity=severity,
        )
        self.complaints.append(record)
        return record

    def resolve_complaint(self, complaint_id: str) -> ComplaintRecord:
        for c in self.complaints:
            if c.complaint_id == complaint_id:
                c.status = "resolved"
                return c
        raise KeyError(f"Complaint {complaint_id!r} not found.")

    def record_survey(self, survey: VisitorSurvey) -> VisitorSurvey:
        self.surveys.append(survey)
        return survey

    def open_maintenance_ticket(
        self,
        issue: LocalizedText,
        priority: str,
        estimated_cost: Decimal | int | str,
        reported_date: str = "2026-12-30",
    ) -> MaintenanceTicket:
        ticket = MaintenanceTicket(
            ticket_id=self._next_id("mnt"),
            venue_id=self.venue.venue_id,
            issue=issue,
            priority=priority,
            estimated_cost=money(estimated_cost),
            reported_date=reported_date,
        )
        self.maintenance_tickets.append(ticket)
        return ticket

    def complete_maintenance_ticket(
        self,
        ticket_id: str,
        actual_cost: Decimal | int | str,
        completion_date: str,
    ) -> MaintenanceTicket:
        for ticket in self.maintenance_tickets:
            if ticket.ticket_id == ticket_id:
                cost = money(actual_cost)
                ticket.actual_cost = cost
                ticket.status = "completed"
                if cost > Decimal("0.00"):
                    self.record_expense(
                        "maintenance",
                        cost,
                        completion_date,
                        f"Maintenance {ticket.ticket_id}: {ticket.issue.en}",
                    )
                return ticket
        raise KeyError(f"Maintenance ticket {ticket_id!r} not found.")

    @property
    def total_revenue(self) -> Decimal:
        return money(sum((e.amount for e in self.ledger if e.entry_type == "revenue"), Decimal("0.00")))

    @property
    def total_expenses(self) -> Decimal:
        return money(sum((e.amount for e in self.ledger if e.entry_type == "expense"), Decimal("0.00")))

    @property
    def net_income(self) -> Decimal:
        return money(self.total_revenue - self.total_expenses)

    @property
    def total_attendance(self) -> int:
        return sum(e.tickets_sold for e in self.events)

    @property
    def average_satisfaction(self) -> Decimal:
        if not self.surveys:
            return Decimal("0.00")
        total = sum(s.overall_rating for s in self.surveys)
        return (Decimal(total) / Decimal(len(self.surveys))).quantize(Decimal("0.01"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "venue": self.venue.to_dict(),
            "manager_name": self.manager_name.to_dict(),
            "staff": [s.to_dict() for s in self.staff],
            "shifts": [sh.to_dict() for sh in self.shifts],
            "ledger": [l.to_dict() for l in self.ledger],
            "equipment": [eq.to_dict() for eq in self.equipment],
            "bookings": [b.to_dict() for b in self.bookings],
            "events": [ev.to_dict() for ev in self.events],
            "complaints": [c.to_dict() for c in self.complaints],
            "surveys": [sv.to_dict() for sv in self.surveys],
            "maintenance_tickets": [m.to_dict() for m in self.maintenance_tickets],
            "seq": self._seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VenueManager":
        venue = CulturalVenue.from_dict(data["venue"])
        mgr = cls(venue=venue, manager_name=LocalizedText.from_dict(data.get("manager_name", "")))
        mgr.staff = [StaffMember.from_dict(s) for s in data.get("staff", [])]
        mgr.shifts = [ShiftSchedule.from_dict(sh) for sh in data.get("shifts", [])]
        mgr.ledger = [LedgerEntry.from_dict(l) for l in data.get("ledger", [])]
        mgr.equipment = [EquipmentItem.from_dict(eq) for eq in data.get("equipment", [])]
        mgr.bookings = [HallBooking.from_dict(b) for b in data.get("bookings", [])]
        mgr.events = [CulturalEvent.from_dict(ev) for ev in data.get("events", [])]
        mgr.complaints = [ComplaintRecord.from_dict(c) for c in data.get("complaints", [])]
        mgr.surveys = [VisitorSurvey.from_dict(sv) for sv in data.get("surveys", [])]
        mgr.maintenance_tickets = [MaintenanceTicket.from_dict(m) for m in data.get("maintenance_tickets", [])]
        mgr._seq = int(data.get("seq", 1))
        return mgr
