"""Section C: School Buildings, Facilities, Maintenance & Fault Repair Tickets."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal


class FacilityType(str, Enum):
    CLASSROOMS_BUILDING = "classrooms_building"
    PRINCIPAL_OFFICE = "principal_office"
    VICE_PRINCIPAL_OFFICE = "vice_principal_office"
    TEACHERS_ROOM = "teachers_room"
    LIBRARY = "library"
    LABORATORY = "laboratory"
    TECHNICAL_WORKSHOP = "technical_workshop"
    AUDITORIUM = "auditorium"
    COURTYARD = "courtyard"
    GYMNASIUM = "gymnasium"
    CAFETERIA = "cafeteria"
    CULTURAL_PRAYER_SPACE = "cultural_prayer_space"
    COUNSELING_ROOM = "counseling_room"
    EQUIPMENT_STORAGE = "equipment_storage"
    PUBLIC_RESTROOMS = "public_restrooms"


class FacilityStatus(str, Enum):
    OPERATIONAL = "operational"
    UNDER_MAINTENANCE = "under_maintenance"
    OUT_OF_SERVICE = "out_of_service"


class FaultPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FaultTicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


@dataclass
class Facility:
    id: str
    school_id: str
    facility_type: FacilityType
    name: BilingualText
    capacity: int
    room_count: int = 1
    equipment: list[str] = field(default_factory=list)
    status: FacilityStatus = FacilityStatus.OPERATIONAL
    last_cleaned_date: str | None = None
    cleaning_frequency_days: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "facility_type": self.facility_type.value,
            "name": self.name.to_dict(),
            "capacity": self.capacity,
            "room_count": self.room_count,
            "equipment": list(self.equipment),
            "status": self.status.value,
            "last_cleaned_date": self.last_cleaned_date,
            "cleaning_frequency_days": self.cleaning_frequency_days,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Facility":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            facility_type=FacilityType(data["facility_type"]),
            name=BilingualText.from_dict(data["name"]),
            capacity=int(data["capacity"]),
            room_count=int(data.get("room_count", 1)),
            equipment=list(data.get("equipment", [])),
            status=FacilityStatus(data.get("status", FacilityStatus.OPERATIONAL.value)),
            last_cleaned_date=data.get("last_cleaned_date"),
            cleaning_frequency_days=int(data.get("cleaning_frequency_days", 1)),
        )


@dataclass
class CleaningLog:
    id: str
    facility_id: str
    school_id: str
    staff_id: str
    cleaned_date: str
    checklist_passed: bool = True
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "facility_id": self.facility_id,
            "school_id": self.school_id,
            "staff_id": self.staff_id,
            "cleaned_date": self.cleaned_date,
            "checklist_passed": self.checklist_passed,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CleaningLog":
        return cls(
            id=data["id"],
            facility_id=data["facility_id"],
            school_id=data["school_id"],
            staff_id=data["staff_id"],
            cleaned_date=data["cleaned_date"],
            checklist_passed=bool(data.get("checklist_passed", True)),
            notes=data.get("notes", ""),
        )


@dataclass
class MaintenanceTask:
    id: str
    school_id: str
    facility_id: str
    title: BilingualText
    scheduled_date: str
    frequency_days: int = 30
    assigned_staff_id: str | None = None
    completed: bool = False
    completed_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "facility_id": self.facility_id,
            "title": self.title.to_dict(),
            "scheduled_date": self.scheduled_date,
            "frequency_days": self.frequency_days,
            "assigned_staff_id": self.assigned_staff_id,
            "completed": self.completed,
            "completed_date": self.completed_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MaintenanceTask":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            facility_id=data["facility_id"],
            title=BilingualText.from_dict(data["title"]),
            scheduled_date=data["scheduled_date"],
            frequency_days=int(data.get("frequency_days", 30)),
            assigned_staff_id=data.get("assigned_staff_id"),
            completed=bool(data.get("completed", False)),
            completed_date=data.get("completed_date"),
        )


@dataclass
class FaultTicket:
    id: str
    school_id: str
    facility_id: str
    equipment_name: str
    description: str
    reported_by_id: str
    reported_date: str
    priority: FaultPriority = FaultPriority.MEDIUM
    status: FaultTicketStatus = FaultTicketStatus.OPEN
    assigned_to_id: str | None = None
    resolution_notes: str = ""
    repair_cost: Decimal = Decimal("0.00")
    resolved_date: str | None = None

    def __post_init__(self) -> None:
        self.repair_cost = to_decimal(self.repair_cost, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "facility_id": self.facility_id,
            "equipment_name": self.equipment_name,
            "description": self.description,
            "reported_by_id": self.reported_by_id,
            "reported_date": self.reported_date,
            "priority": self.priority.value,
            "status": self.status.value,
            "assigned_to_id": self.assigned_to_id,
            "resolution_notes": self.resolution_notes,
            "repair_cost": decimal_to_str(self.repair_cost),
            "resolved_date": self.resolved_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FaultTicket":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            facility_id=data["facility_id"],
            equipment_name=data["equipment_name"],
            description=data["description"],
            reported_by_id=data["reported_by_id"],
            reported_date=data["reported_date"],
            priority=FaultPriority(data.get("priority", FaultPriority.MEDIUM.value)),
            status=FaultTicketStatus(data.get("status", FaultTicketStatus.OPEN.value)),
            assigned_to_id=data.get("assigned_to_id"),
            resolution_notes=data.get("resolution_notes", ""),
            repair_cost=to_decimal(data.get("repair_cost", "0.00"), "0.01"),
            resolved_date=data.get("resolved_date"),
        )


class FacilitiesManager:
    """Manages buildings, facilities, cleaning, preventive maintenance, and repair tickets."""

    def __init__(self) -> None:
        self.facilities: dict[str, Facility] = {}
        self.cleaning_logs: list[CleaningLog] = []
        self.maintenance_tasks: dict[str, MaintenanceTask] = {}
        self.fault_tickets: dict[str, FaultTicket] = {}

    def add_facility(self, facility: Facility) -> Facility:
        self.facilities[facility.id] = facility
        return facility

    def list_by_school(self, school_id: str) -> list[Facility]:
        return [f for f in self.facilities.values() if f.school_id == school_id]

    def log_cleaning(
        self,
        log_id: str,
        facility_id: str,
        staff_id: str,
        cleaned_date: str,
        checklist_passed: bool = True,
        notes: str = "",
    ) -> CleaningLog:
        facility = self.facilities[facility_id]
        facility.last_cleaned_date = cleaned_date
        log = CleaningLog(
            id=log_id,
            facility_id=facility_id,
            school_id=facility.school_id,
            staff_id=staff_id,
            cleaned_date=cleaned_date,
            checklist_passed=checklist_passed,
            notes=notes,
        )
        self.cleaning_logs.append(log)
        return log

    def schedule_maintenance(self, task: MaintenanceTask) -> MaintenanceTask:
        if task.facility_id not in self.facilities:
            raise KeyError(f"Facility not found: {task.facility_id}")
        self.maintenance_tasks[task.id] = task
        return task

    def complete_maintenance(self, task_id: str, completed_date: str) -> MaintenanceTask:
        task = self.maintenance_tasks[task_id]
        task.completed = True
        task.completed_date = completed_date
        return task

    def open_fault_ticket(
        self,
        ticket_id: str,
        facility_id: str,
        equipment_name: str,
        description: str,
        reported_by_id: str,
        reported_date: str,
        priority: FaultPriority = FaultPriority.MEDIUM,
    ) -> FaultTicket:
        facility = self.facilities[facility_id]
        ticket = FaultTicket(
            id=ticket_id,
            school_id=facility.school_id,
            facility_id=facility_id,
            equipment_name=equipment_name,
            description=description,
            reported_by_id=reported_by_id,
            reported_date=reported_date,
            priority=priority,
            status=FaultTicketStatus.OPEN,
        )
        self.fault_tickets[ticket.id] = ticket
        if priority == FaultPriority.CRITICAL:
            facility.status = FacilityStatus.OUT_OF_SERVICE
        return ticket

    def start_repair(self, ticket_id: str, assigned_to_id: str) -> FaultTicket:
        ticket = self.fault_tickets[ticket_id]
        ticket.assigned_to_id = assigned_to_id
        ticket.status = FaultTicketStatus.IN_PROGRESS
        facility = self.facilities[ticket.facility_id]
        if ticket.priority in (FaultPriority.HIGH, FaultPriority.CRITICAL):
            facility.status = FacilityStatus.UNDER_MAINTENANCE
        return ticket

    def resolve_ticket(
        self,
        ticket_id: str,
        resolution_notes: str,
        resolved_date: str,
        repair_cost: Decimal | str | int | float = Decimal("0.00"),
    ) -> FaultTicket:
        ticket = self.fault_tickets[ticket_id]
        ticket.resolution_notes = resolution_notes
        ticket.resolved_date = resolved_date
        ticket.repair_cost = to_decimal(repair_cost, "0.01")
        ticket.status = FaultTicketStatus.RESOLVED
        facility = self.facilities[ticket.facility_id]
        # Restore operational if no other active high/critical tickets remain on this facility
        has_blocking = any(
            t.facility_id == facility.id
            and t.id != ticket.id
            and t.status in (FaultTicketStatus.OPEN, FaultTicketStatus.IN_PROGRESS)
            and t.priority in (FaultPriority.HIGH, FaultPriority.CRITICAL)
            for t in self.fault_tickets.values()
        )
        if not has_blocking:
            facility.status = FacilityStatus.OPERATIONAL
        return ticket

    def close_ticket(self, ticket_id: str) -> FaultTicket:
        ticket = self.fault_tickets[ticket_id]
        if ticket.status != FaultTicketStatus.RESOLVED:
            raise ValueError("Ticket must be resolved before closing")
        ticket.status = FaultTicketStatus.CLOSED
        return ticket

    def open_tickets_for_school(self, school_id: str) -> list[FaultTicket]:
        return [
            t
            for t in self.fault_tickets.values()
            if t.school_id == school_id
            and t.status in (FaultTicketStatus.OPEN, FaultTicketStatus.IN_PROGRESS)
        ]

    def total_repair_cost(self, school_id: str | None = None) -> Decimal:
        total = Decimal("0.00")
        for ticket in self.fault_tickets.values():
            if school_id is None or ticket.school_id == school_id:
                total += ticket.repair_cost
        return total.quantize(Decimal("0.01"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "facilities": {k: v.to_dict() for k, v in self.facilities.items()},
            "cleaning_logs": [c.to_dict() for c in self.cleaning_logs],
            "maintenance_tasks": {k: v.to_dict() for k, v in self.maintenance_tasks.items()},
            "fault_tickets": {k: v.to_dict() for k, v in self.fault_tickets.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FacilitiesManager":
        mgr = cls()
        mgr.facilities = {k: Facility.from_dict(v) for k, v in data.get("facilities", {}).items()}
        mgr.cleaning_logs = [CleaningLog.from_dict(c) for c in data.get("cleaning_logs", [])]
        mgr.maintenance_tasks = {
            k: MaintenanceTask.from_dict(v) for k, v in data.get("maintenance_tasks", {}).items()
        }
        mgr.fault_tickets = {
            k: FaultTicket.from_dict(v) for k, v in data.get("fault_tickets", {}).items()
        }
        return mgr
