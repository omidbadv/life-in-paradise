"""Section A: Sports Infrastructure, facility management, equipment, and maintenance."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Literal

from .models import decimal_to_str, money

FacilityType = Literal[
    "gym",
    "sports_hall",
    "swimming_pool",
    "stadium",
    "soccer_field",
    "futsal_hall",
    "volleyball_hall",
    "basketball_hall",
    "tennis_court",
    "public_sports_center",
    "sports_school",
    "talent_scouting_center",
]

ALL_FACILITY_TYPES: tuple[FacilityType, ...] = (
    "gym",
    "sports_hall",
    "swimming_pool",
    "stadium",
    "soccer_field",
    "futsal_hall",
    "volleyball_hall",
    "basketball_hall",
    "tennis_court",
    "public_sports_center",
    "sports_school",
    "talent_scouting_center",
)

TicketStatus = Literal["open", "in_progress", "resolved"]


@dataclass
class MaintenanceTicket:
    ticket_id: str
    facility_id: str
    issue: str
    estimated_cost: Decimal
    severity: Literal["low", "medium", "high"] = "medium"
    status: TicketStatus = "open"
    resolved_cost: Decimal = field(default_factory=lambda: money("0.00"))

    def to_dict(self) -> dict:
        return {
            "ticket_id": self.ticket_id,
            "facility_id": self.facility_id,
            "issue": self.issue,
            "estimated_cost": decimal_to_str(self.estimated_cost),
            "severity": self.severity,
            "status": self.status,
            "resolved_cost": decimal_to_str(self.resolved_cost),
        }


@dataclass
class SportsFacility:
    facility_id: str
    name_en: str
    name_fa: str
    facility_type: FacilityType
    district: str
    capacity: int
    membership_fee: Decimal
    monthly_operating_cost: Decimal
    condition_score: int = 100
    manager_id: str | None = None
    equipment_inventory: Dict[str, int] = field(default_factory=dict)
    members: List[str] = field(default_factory=list)
    open_for_public: bool = True

    def is_operational(self) -> bool:
        return self.open_for_public and self.condition_score >= 30

    def to_dict(self) -> dict:
        return {
            "facility_id": self.facility_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "facility_type": self.facility_type,
            "district": self.district,
            "capacity": self.capacity,
            "membership_fee": decimal_to_str(self.membership_fee),
            "monthly_operating_cost": decimal_to_str(self.monthly_operating_cost),
            "condition_score": self.condition_score,
            "manager_id": self.manager_id,
            "equipment_inventory": dict(self.equipment_inventory),
            "members": list(self.members),
            "open_for_public": self.open_for_public,
        }


class SportsInfrastructureManager:
    """Manages all city sports facilities, memberships, equipment, and repair tickets."""

    def __init__(self) -> None:
        self.facilities: Dict[str, SportsFacility] = {}
        self.tickets: Dict[str, MaintenanceTicket] = {}
        self.revenue_collected: Decimal = money("0.00")
        self.maintenance_spend: Decimal = money("0.00")
        self._ticket_seq = 0

    def add_facility(self, facility: SportsFacility) -> None:
        facility.membership_fee = money(facility.membership_fee)
        facility.monthly_operating_cost = money(facility.monthly_operating_cost)
        self.facilities[facility.facility_id] = facility

    def seed_default_city_facilities(self) -> None:
        defaults = [
            ("fac_gym", "Central Fitness Gym", "باشگاه بدنسازی مرکزی", "gym", "downtown", 120, "35.00", "2200.00", {"treadmill": 12, "barbell": 20}),
            ("fac_hall", "Municipal Sports Hall", "سالن ورزشی شهرداری", "sports_hall", "midtown", 400, "20.00", "3500.00", {"mat": 40, "scoreboard": 2}),
            ("fac_pool", "Paradise Swimming Pool", "استخر پردیس", "swimming_pool", "lakeside", 180, "45.00", "4800.00", {"kickboard": 30, "lane_rope": 8}),
            ("fac_stadium", "City Grand Stadium", "استادیوم بزرگ شهر", "stadium", "westside", 15000, "15.00", "25000.00", {"floodlight": 4, "stretcher": 6}),
            ("fac_soccer", "Green Soccer Field", "زمین فوتبال چمن", "soccer_field", "northside", 220, "18.00", "1800.00", {"soccer_ball": 25, "cone": 60}),
            ("fac_futsal", "Indoor Futsal Hall", "سالن فوتسال سرپوشیده", "futsal_hall", "eastside", 160, "22.00", "1900.00", {"futsal_ball": 18, "bib": 30}),
            ("fac_volley", "Volleyball Hall", "سالن والیبال", "volleyball_hall", "midtown", 140, "20.00", "1600.00", {"volleyball": 20, "net": 4}),
            ("fac_basket", "Basketball Hall", "سالن بسکتبال", "basketball_hall", "downtown", 180, "24.00", "1750.00", {"basketball": 22, "hoop_pad": 4}),
            ("fac_tennis", "Sunlit Tennis Courts", "زمین‌های تنیس آفتاب", "tennis_court", "lakeside", 64, "50.00", "2100.00", {"racket": 16, "tennis_ball": 80}),
            ("fac_public", "Neighborhood Public Sports Center", "مرکز ورزش همگانی محله", "public_sports_center", "eastside", 300, "0.00", "1400.00", {"jump_rope": 50, "yoga_mat": 45}),
            ("fac_school", "Youth Sports School", "مدرسه ورزش نوجوانان", "sports_school", "northside", 200, "10.00", "3200.00", {"hurdle": 20, "stopwatch": 12}),
            ("fac_scout", "Talent Scouting Center", "مرکز استعدادیابی ورزشی", "talent_scouting_center", "westside", 90, "0.00", "4100.00", {"timing_gate": 4, "heart_monitor": 15}),
        ]
        for fid, en, fa, ftype, dist, cap, fee, cost, inv in defaults:
            self.add_facility(
                SportsFacility(
                    facility_id=fid,
                    name_en=en,
                    name_fa=fa,
                    facility_type=ftype,  # type: ignore[arg-type]
                    district=dist,
                    capacity=cap,
                    membership_fee=money(fee),
                    monthly_operating_cost=money(cost),
                    equipment_inventory=dict(inv),
                )
            )

    def enroll_member(self, facility_id: str, member_id: str) -> Decimal:
        fac = self.facilities[facility_id]
        if not fac.is_operational():
            raise ValueError(f"Facility {facility_id} is currently closed or below operational condition")
        if member_id not in fac.members:
            if len(fac.members) >= fac.capacity:
                raise ValueError(f"Facility {facility_id} is at full capacity")
            fac.members.append(member_id)
        fee = money(fac.membership_fee)
        self.revenue_collected = money(self.revenue_collected + fee)
        return fee

    def add_equipment(self, facility_id: str, item: str, qty: int) -> int:
        fac = self.facilities[facility_id]
        new_qty = max(0, fac.equipment_inventory.get(item, 0) + qty)
        fac.equipment_inventory[item] = new_qty
        return new_qty

    def create_maintenance_ticket(
        self,
        facility_id: str,
        issue: str,
        estimated_cost: Decimal | str,
        severity: Literal["low", "medium", "high"] = "medium",
    ) -> MaintenanceTicket:
        fac = self.facilities[facility_id]
        self._ticket_seq += 1
        tid = f"mnt_{self._ticket_seq:04d}"
        damage = {"low": 5, "medium": 15, "high": 35}[severity]
        fac.condition_score = max(0, fac.condition_score - damage)
        ticket = MaintenanceTicket(
            ticket_id=tid,
            facility_id=facility_id,
            issue=issue,
            estimated_cost=money(estimated_cost),
            severity=severity,
        )
        self.tickets[tid] = ticket
        return ticket

    def resolve_ticket(self, ticket_id: str, actual_cost: Decimal | str | None = None) -> MaintenanceTicket:
        ticket = self.tickets[ticket_id]
        if ticket.status == "resolved":
            return ticket
        cost = money(ticket.estimated_cost if actual_cost is None else actual_cost)
        ticket.status = "resolved"
        ticket.resolved_cost = cost
        fac = self.facilities[ticket.facility_id]
        restore = {"low": 5, "medium": 15, "high": 35}[ticket.severity]
        fac.condition_score = min(100, fac.condition_score + restore)
        self.maintenance_spend = money(self.maintenance_spend + cost)
        return ticket

    def summary(self) -> dict:
        total_operating = money(sum((f.monthly_operating_cost for f in self.facilities.values()), Decimal("0.00")))
        open_tickets = sum(1 for t in self.tickets.values() if t.status != "resolved")
        return {
            "facility_count": len(self.facilities),
            "facility_types_covered": len({f.facility_type for f in self.facilities.values()}),
            "total_members": sum(len(f.members) for f in self.facilities.values()),
            "total_equipment_units": sum(sum(f.equipment_inventory.values()) for f in self.facilities.values()),
            "open_maintenance_tickets": open_tickets,
            "revenue_collected": decimal_to_str(self.revenue_collected),
            "maintenance_spend": decimal_to_str(self.maintenance_spend),
            "monthly_operating_cost": decimal_to_str(total_operating),
        }

    def to_dict(self) -> dict:
        return {
            "facilities": {k: v.to_dict() for k, v in self.facilities.items()},
            "tickets": {k: v.to_dict() for k, v in self.tickets.items()},
            "revenue_collected": decimal_to_str(self.revenue_collected),
            "maintenance_spend": decimal_to_str(self.maintenance_spend),
        }
