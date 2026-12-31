"""Section G: Maintenance, Breakdowns & Renovation — wear, NPC technician, value lift."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from .appliances import Appliance, ApplianceManager
from .architecture import BuildingPlan
from .core import RealEstateHook, money, money_to_str


@dataclass
class RepairTechnicianNPC:
    tech_id: str
    name_en: str
    name_fa: str
    specialty: str
    hourly_rate: Decimal
    response_wait_hours: int = 4
    skill_level: float = 0.9

    def __post_init__(self) -> None:
        self.hourly_rate = money(self.hourly_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tech_id": self.tech_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "specialty": self.specialty,
            "hourly_rate": money_to_str(self.hourly_rate),
            "response_wait_hours": self.response_wait_hours,
            "skill_level": self.skill_level,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RepairTechnicianNPC":
        return cls(
            tech_id=data["tech_id"],
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            specialty=data.get("specialty", "general"),
            hourly_rate=money(data.get("hourly_rate", "55.00")),
            response_wait_hours=int(data.get("response_wait_hours", 4)),
            skill_level=float(data.get("skill_level", 0.9)),
        )


@dataclass
class RepairRequest:
    request_id: str
    target_id: str  # appliance_id or room_id
    issue_description: str
    technician: RepairTechnicianNPC
    wait_hours: int
    service_cost: Decimal
    parts_cost: Decimal
    status: str = "requested"  # requested, in_progress, completed

    def __post_init__(self) -> None:
        self.service_cost = money(self.service_cost)
        self.parts_cost = money(self.parts_cost)

    @property
    def total_cost(self) -> Decimal:
        return money(self.service_cost + self.parts_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "target_id": self.target_id,
            "issue_description": self.issue_description,
            "technician": self.technician.to_dict(),
            "wait_hours": self.wait_hours,
            "service_cost": money_to_str(self.service_cost),
            "parts_cost": money_to_str(self.parts_cost),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RepairRequest":
        return cls(
            request_id=data["request_id"],
            target_id=data["target_id"],
            issue_description=data["issue_description"],
            technician=RepairTechnicianNPC.from_dict(data["technician"]),
            wait_hours=int(data["wait_hours"]),
            service_cost=money(data["service_cost"]),
            parts_cost=money(data["parts_cost"]),
            status=data.get("status", "requested"),
        )


@dataclass
class ServiceScheduleItem:
    schedule_id: str
    target_id: str
    service_name: str
    interval_days: int
    next_due_day: int
    estimated_cost: Decimal

    def __post_init__(self) -> None:
        self.estimated_cost = money(self.estimated_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schedule_id": self.schedule_id,
            "target_id": self.target_id,
            "service_name": self.service_name,
            "interval_days": self.interval_days,
            "next_due_day": self.next_due_day,
            "estimated_cost": money_to_str(self.estimated_cost),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ServiceScheduleItem":
        return cls(
            schedule_id=data["schedule_id"],
            target_id=data["target_id"],
            service_name=data["service_name"],
            interval_days=int(data["interval_days"]),
            next_due_day=int(data["next_due_day"]),
            estimated_cost=money(data["estimated_cost"]),
        )


@dataclass
class RenovationProject:
    renovation_id: str
    title_en: str
    title_fa: str
    target_room_ids: List[str]
    material_cost: Decimal
    labor_cost: Decimal
    quality_lift: float
    estimated_value_lift: Decimal
    completed: bool = False

    def __post_init__(self) -> None:
        self.material_cost = money(self.material_cost)
        self.labor_cost = money(self.labor_cost)
        self.estimated_value_lift = money(self.estimated_value_lift)

    @property
    def total_cost(self) -> Decimal:
        return money(self.material_cost + self.labor_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "renovation_id": self.renovation_id,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "target_room_ids": list(self.target_room_ids),
            "material_cost": money_to_str(self.material_cost),
            "labor_cost": money_to_str(self.labor_cost),
            "quality_lift": self.quality_lift,
            "estimated_value_lift": money_to_str(self.estimated_value_lift),
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RenovationProject":
        return cls(
            renovation_id=data["renovation_id"],
            title_en=data["title_en"],
            title_fa=data.get("title_fa", data["title_en"]),
            target_room_ids=list(data.get("target_room_ids", [])),
            material_cost=money(data["material_cost"]),
            labor_cost=money(data["labor_cost"]),
            quality_lift=float(data.get("quality_lift", 8.0)),
            estimated_value_lift=money(data.get("estimated_value_lift", "0.00")),
            completed=bool(data.get("completed", False)),
        )


DEFAULT_TECHNICIANS: List[RepairTechnicianNPC] = [
    RepairTechnicianNPC("tech_hvac", "Reza Mohammadi", "رضا محمدی", "hvac", money("65.00"), 3, 0.94),
    RepairTechnicianNPC("tech_appliance", "Sara Nouri", "سارا نوری", "appliance", money("55.00"), 2, 0.92),
    RepairTechnicianNPC("tech_general", "Ali Rahimi", "علی رحیمی", "general", money("48.00"), 4, 0.88),
]


class MaintenanceManager:
    """Tracks appliance wear, periodic service, NPC repairs, renovations, and history."""

    def __init__(self) -> None:
        self.technicians: List[RepairTechnicianNPC] = list(DEFAULT_TECHNICIANS)
        self.repair_requests: Dict[str, RepairRequest] = {}
        self.service_schedule: List[ServiceScheduleItem] = []
        self.renovations: Dict[str, RenovationProject] = {}
        self.history_log: List[Dict[str, Any]] = []

    def tick_usage_and_wear(
        self, app_mgr: ApplianceManager, hours: float, wear_multiplier: float = 1.0
    ) -> Dict[str, Any]:
        """Advance appliance usage hours and detect newly broken appliances."""
        total_kwh = Decimal("0.00")
        broken_ids: List[str] = []
        for app in app_mgr.appliances.values():
            was_broken = app.is_broken
            kwh = app.use(hours, wear_multiplier=wear_multiplier)
            total_kwh = (total_kwh + kwh).quantize(Decimal("0.01"))
            if app.is_broken and not was_broken:
                broken_ids.append(app.appliance_id)
                self.history_log.append({
                    "event": "breakdown",
                    "target_id": app.appliance_id,
                    "detail": f"{app.name_en} broke down after {app.hours_used}h usage.",
                })
        return {"total_kwh": total_kwh, "new_breakdowns": broken_ids}

    def schedule_periodic_service(
        self, target_id: str, service_name: str, interval_days: int, current_day: int, cost: Decimal
    ) -> ServiceScheduleItem:
        item = ServiceScheduleItem(
            schedule_id=f"svc_{uuid.uuid4().hex[:6]}",
            target_id=target_id,
            service_name=service_name,
            interval_days=interval_days,
            next_due_day=current_day + interval_days,
            estimated_cost=money(cost),
        )
        self.service_schedule.append(item)
        return item

    def request_technician_repair(
        self,
        appliance: Appliance,
        issue_description: str,
        parts_cost: Optional[Decimal] = None,
        specialty: str = "appliance",
    ) -> RepairRequest:
        tech = next(
            (t for t in self.technicians if t.specialty == specialty),
            self.technicians[0],
        )
        service_cost = money(tech.hourly_rate * Decimal("1.5"))
        p_cost = money(parts_cost) if parts_cost is not None else money(appliance.maintenance_cost * Decimal("0.45"))
        req = RepairRequest(
            request_id=f"rep_{uuid.uuid4().hex[:6]}",
            target_id=appliance.appliance_id,
            issue_description=issue_description,
            technician=tech,
            wait_hours=tech.response_wait_hours,
            service_cost=service_cost,
            parts_cost=p_cost,
            status="requested",
        )
        self.repair_requests[req.request_id] = req
        self.history_log.append({
            "event": "repair_requested",
            "request_id": req.request_id,
            "target_id": appliance.appliance_id,
            "technician": tech.name_en,
            "estimated_total": money_to_str(req.total_cost),
        })
        return req

    def complete_repair(self, request_id: str, appliance: Appliance) -> RepairRequest:
        req = self.repair_requests[request_id]
        req.status = "completed"
        target_health = round(85.0 + (req.technician.skill_level * 12.0), 1)
        appliance.repair(target_health=min(99.0, target_health))
        self.history_log.append({
            "event": "repair_completed",
            "request_id": req.request_id,
            "target_id": appliance.appliance_id,
            "total_cost": money_to_str(req.total_cost),
            "new_health": appliance.health,
        })
        return req

    def plan_renovation(
        self,
        title_en: str,
        title_fa: str,
        target_room_ids: List[str],
        material_cost: Decimal,
        labor_cost: Decimal,
        quality_lift: float = 12.0,
        value_lift_multiplier: Decimal = Decimal("1.65"),
    ) -> RenovationProject:
        mat = money(material_cost)
        lab = money(labor_cost)
        est_lift = money((mat + lab) * value_lift_multiplier)
        proj = RenovationProject(
            renovation_id=f"reno_{uuid.uuid4().hex[:6]}",
            title_en=title_en,
            title_fa=title_fa,
            target_room_ids=list(target_room_ids),
            material_cost=mat,
            labor_cost=lab,
            quality_lift=quality_lift,
            estimated_value_lift=est_lift,
        )
        self.renovations[proj.renovation_id] = proj
        return proj

    def complete_renovation(
        self,
        renovation_id: str,
        building: BuildingPlan,
        real_estate_hook: Optional[RealEstateHook] = None,
    ) -> Dict[str, Any]:
        proj = self.renovations[renovation_id]
        proj.completed = True
        for rid in proj.target_room_ids:
            if rid in building.rooms:
                building.rooms[rid].condition = min(
                    100.0, round(building.rooms[rid].condition + proj.quality_lift, 2)
                )
        re_update: Optional[Dict[str, Any]] = None
        if real_estate_hook is not None:
            re_update = real_estate_hook.apply_renovation_lift(
                renovation_id=proj.renovation_id,
                quality_delta=proj.quality_lift,
                value_lift=proj.estimated_value_lift,
                summary=proj.title_en,
            )
        self.history_log.append({
            "event": "renovation_completed",
            "renovation_id": proj.renovation_id,
            "rooms": list(proj.target_room_ids),
            "total_cost": money_to_str(proj.total_cost),
            "value_lift": money_to_str(proj.estimated_value_lift),
        })
        return {
            "renovation_id": proj.renovation_id,
            "completed": True,
            "total_cost": proj.total_cost,
            "quality_lift": proj.quality_lift,
            "estimated_value_lift": proj.estimated_value_lift,
            "real_estate_update": re_update,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "technicians": [t.to_dict() for t in self.technicians],
            "repair_requests": {k: v.to_dict() for k, v in self.repair_requests.items()},
            "service_schedule": [s.to_dict() for s in self.service_schedule],
            "renovations": {k: v.to_dict() for k, v in self.renovations.items()},
            "history_log": list(self.history_log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceManager":
        mgr = cls()
        if "technicians" in data:
            mgr.technicians = [RepairTechnicianNPC.from_dict(t) for t in data["technicians"]]
        mgr.repair_requests = {
            k: RepairRequest.from_dict(v) for k, v in data.get("repair_requests", {}).items()
        }
        mgr.service_schedule = [
            ServiceScheduleItem.from_dict(s) for s in data.get("service_schedule", [])
        ]
        mgr.renovations = {
            k: RenovationProject.from_dict(v) for k, v in data.get("renovations", {}).items()
        }
        mgr.history_log = list(data.get("history_log", []))
        return mgr
