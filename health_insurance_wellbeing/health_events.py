"""Section B: Fictional Health Events, Appointments, Follow-Ups & Recovery Cycles.

STRICTLY fictional and non-educational game events.
NO real medical diagnosis, clinical treatment, or medication dosing instructions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .models import LocalizedText, decimal_to_str, to_decimal
from .personal_health import HealthDossier, HealthVisitRecord


@dataclass(frozen=True)
class FictionalEventTemplate:
    """Non-educational, purely fictional game health event template."""

    code: str
    title: LocalizedText
    category: str  # "general", "preventive", "elder", "child", "occupational", "sports"
    health_delta: float
    energy_delta: float
    fatigue_delta: float
    recovery_days: int
    visit_recommended: bool
    service_type: str
    economic_access_sensitivity: Decimal = Decimal("1.00")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "title": self.title.to_dict(),
            "category": self.category,
            "health_delta": self.health_delta,
            "energy_delta": self.energy_delta,
            "fatigue_delta": self.fatigue_delta,
            "recovery_days": self.recovery_days,
            "visit_recommended": self.visit_recommended,
            "service_type": self.service_type,
            "economic_access_sensitivity": decimal_to_str(self.economic_access_sensitivity),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FictionalEventTemplate":
        return cls(
            code=str(data["code"]),
            title=LocalizedText.from_dict(data["title"]),
            category=str(data["category"]),
            health_delta=float(data["health_delta"]),
            energy_delta=float(data["energy_delta"]),
            fatigue_delta=float(data["fatigue_delta"]),
            recovery_days=int(data["recovery_days"]),
            visit_recommended=bool(data["visit_recommended"]),
            service_type=str(data["service_type"]),
            economic_access_sensitivity=to_decimal(data.get("economic_access_sensitivity", "1.00")),
        )


DEFAULT_FICTIONAL_EVENTS: Dict[str, FictionalEventTemplate] = {
    "cloud_day_sluggishness": FictionalEventTemplate(
        code="cloud_day_sluggishness",
        title=LocalizedText(
            en="Cloud-Day Sluggishness (Fictional)",
            fa="کسالت روز ابری (تخیلی)",
        ),
        category="general",
        health_delta=-10.0,
        energy_delta=-16.0,
        fatigue_delta=18.0,
        recovery_days=3,
        visit_recommended=True,
        service_type="general_visit",
        economic_access_sensitivity=Decimal("1.00"),
    ),
    "breeze_fatigue": FictionalEventTemplate(
        code="breeze_fatigue",
        title=LocalizedText(
            en="Harbor Breeze Fatigue (Fictional)",
            fa="خستگی نسیم بندر (تخیلی)",
        ),
        category="sports",
        health_delta=-7.0,
        energy_delta=-12.0,
        fatigue_delta=14.0,
        recovery_days=2,
        visit_recommended=True,
        service_type="sports_service",
        economic_access_sensitivity=Decimal("0.85"),
    ),
    "desk_drift_dip": FictionalEventTemplate(
        code="desk_drift_dip",
        title=LocalizedText(
            en="Desk-Drift Energy Dip (Fictional)",
            fa="افت انرژی پشت‌میز (تخیلی)",
        ),
        category="occupational",
        health_delta=-6.0,
        energy_delta=-10.0,
        fatigue_delta=12.0,
        recovery_days=2,
        visit_recommended=False,
        service_type="occupational_service",
        economic_access_sensitivity=Decimal("0.90"),
    ),
    "amber_rest_checkup": FictionalEventTemplate(
        code="amber_rest_checkup",
        title=LocalizedText(
            en="Periodic Amber Wellness Check-in (Fictional)",
            fa="چکاپ دوره‌ای کهربایی (تخیلی)",
        ),
        category="preventive",
        health_delta=3.0,
        energy_delta=2.0,
        fatigue_delta=-3.0,
        recovery_days=0,
        visit_recommended=True,
        service_type="preventive_checkup",
        economic_access_sensitivity=Decimal("0.50"),
    ),
    "elder_pacing_support": FictionalEventTemplate(
        code="elder_pacing_support",
        title=LocalizedText(
            en="Elder Pacing Service Session (Fictional)",
            fa="جلسه پشتیبانی آرامش سالمندان (تخیلی)",
        ),
        category="elder",
        health_delta=2.0,
        energy_delta=4.0,
        fatigue_delta=-5.0,
        recovery_days=1,
        visit_recommended=True,
        service_type="elder_health_service",
        economic_access_sensitivity=Decimal("0.40"),
    ),
    "child_growth_check": FictionalEventTemplate(
        code="child_growth_check",
        title=LocalizedText(
            en="Youth Activity Check-in (Fictional)",
            fa="بررسی دوره‌ای فعالیت نوجوانان (تخیلی)",
        ),
        category="child",
        health_delta=2.0,
        energy_delta=3.0,
        fatigue_delta=-2.0,
        recovery_days=0,
        visit_recommended=True,
        service_type="child_health_service",
        economic_access_sensitivity=Decimal("0.35"),
    ),
}


@dataclass
class HealthEventInstance:
    """An active or resolved fictional health event for a character."""

    event_id: str
    character_id: str
    template_code: str
    title: LocalizedText
    category: str
    service_type: str
    start_day: int
    remaining_recovery_days: int
    visit_required: bool
    visit_completed: bool = False
    follow_up_day: Optional[int] = None
    follow_up_completed: bool = False
    status: str = "active"  # "active", "recovering", "resolved"
    economic_access_note: str = "normal"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "character_id": self.character_id,
            "template_code": self.template_code,
            "title": self.title.to_dict(),
            "category": self.category,
            "service_type": self.service_type,
            "start_day": self.start_day,
            "remaining_recovery_days": self.remaining_recovery_days,
            "visit_required": self.visit_required,
            "visit_completed": self.visit_completed,
            "follow_up_day": self.follow_up_day,
            "follow_up_completed": self.follow_up_completed,
            "status": self.status,
            "economic_access_note": self.economic_access_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthEventInstance":
        return cls(
            event_id=str(data["event_id"]),
            character_id=str(data["character_id"]),
            template_code=str(data["template_code"]),
            title=LocalizedText.from_dict(data["title"]),
            category=str(data["category"]),
            service_type=str(data["service_type"]),
            start_day=int(data["start_day"]),
            remaining_recovery_days=int(data["remaining_recovery_days"]),
            visit_required=bool(data["visit_required"]),
            visit_completed=bool(data.get("visit_completed", False)),
            follow_up_day=data.get("follow_up_day"),
            follow_up_completed=bool(data.get("follow_up_completed", False)),
            status=str(data.get("status", "active")),
            economic_access_note=str(data.get("economic_access_note", "normal")),
        )


@dataclass
class Appointment:
    """Scheduled in-game health center appointment."""

    appointment_id: str
    character_id: str
    facility_id: str
    service_type: str
    scheduled_day: int
    related_event_id: Optional[str] = None
    is_follow_up: bool = False
    status: str = "booked"  # "booked", "completed", "cancelled"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "appointment_id": self.appointment_id,
            "character_id": self.character_id,
            "facility_id": self.facility_id,
            "service_type": self.service_type,
            "scheduled_day": self.scheduled_day,
            "related_event_id": self.related_event_id,
            "is_follow_up": self.is_follow_up,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Appointment":
        return cls(
            appointment_id=str(data["appointment_id"]),
            character_id=str(data["character_id"]),
            facility_id=str(data["facility_id"]),
            service_type=str(data["service_type"]),
            scheduled_day=int(data["scheduled_day"]),
            related_event_id=data.get("related_event_id"),
            is_follow_up=bool(data.get("is_follow_up", False)),
            status=str(data.get("status", "booked")),
        )


class HealthEventManager:
    """Manages fictional health events, appointments, preventive care, and recovery."""

    def __init__(self) -> None:
        self.catalog: Dict[str, FictionalEventTemplate] = dict(DEFAULT_FICTIONAL_EVENTS)
        self.events: Dict[str, HealthEventInstance] = {}
        self.appointments: Dict[str, Appointment] = {}
        self._event_seq = 0
        self._appt_seq = 0
        self._visit_seq = 0

    def trigger_event(
        self,
        dossier: HealthDossier,
        template_code: str,
        day: int,
        available_budget: Optional[Decimal] = None,
        estimated_visit_cost: Decimal = Decimal("100.00"),
    ) -> HealthEventInstance:
        """Apply a fictional health event to a character and determine visit/access impact."""
        if template_code not in self.catalog:
            raise KeyError(f"Unknown fictional event template: {template_code}")
        tmpl = self.catalog[template_code]
        self._event_seq += 1
        event_id = f"evt-{self._event_seq:04d}"

        dossier.apply_temporary_dip(
            health_delta=tmpl.health_delta,
            energy_delta=tmpl.energy_delta,
            fatigue_delta=tmpl.fatigue_delta,
        )
        if tmpl.code not in dossier.active_fictional_tags:
            dossier.active_fictional_tags.append(tmpl.code)

        # Economic access check: if low budget relative to estimated cost, lengthen recovery by 1 day
        access_note = "normal"
        extra_days = 0
        if available_budget is not None and tmpl.visit_recommended:
            if to_decimal(available_budget) < to_decimal(estimated_visit_cost):
                access_note = "delayed_by_cost_barrier"
                extra_days = 1

        event = HealthEventInstance(
            event_id=event_id,
            character_id=dossier.character_id,
            template_code=tmpl.code,
            title=tmpl.title,
            category=tmpl.category,
            service_type=tmpl.service_type,
            start_day=day,
            remaining_recovery_days=tmpl.recovery_days + extra_days,
            visit_required=tmpl.visit_recommended,
            follow_up_day=(day + max(2, tmpl.recovery_days)) if tmpl.visit_recommended and tmpl.recovery_days > 0 else None,
            status="active",
            economic_access_note=access_note,
        )
        self.events[event_id] = event
        return event

    def book_appointment(
        self,
        character_id: str,
        facility_id: str,
        service_type: str,
        scheduled_day: int,
        related_event_id: Optional[str] = None,
        is_follow_up: bool = False,
    ) -> Appointment:
        self._appt_seq += 1
        appt_id = f"apt-{self._appt_seq:04d}"
        appt = Appointment(
            appointment_id=appt_id,
            character_id=character_id,
            facility_id=facility_id,
            service_type=service_type,
            scheduled_day=scheduled_day,
            related_event_id=related_event_id,
            is_follow_up=is_follow_up,
            status="booked",
        )
        self.appointments[appt_id] = appt
        return appt

    def complete_appointment(
        self,
        appointment_id: str,
        dossier: HealthDossier,
        day: int,
    ) -> HealthVisitRecord:
        """Complete a booked visit, record history, and accelerate recovery."""
        if appointment_id not in self.appointments:
            raise KeyError(f"Unknown appointment_id: {appointment_id}")
        appt = self.appointments[appointment_id]
        if appt.status == "completed":
            raise ValueError(f"Appointment {appointment_id} is already completed")

        appt.status = "completed"
        self._visit_seq += 1
        visit_id = f"vis-{self._visit_seq:04d}"

        follow_up_day: Optional[int] = None
        if appt.related_event_id and appt.related_event_id in self.events:
            evt = self.events[appt.related_event_id]
            if appt.is_follow_up:
                evt.follow_up_completed = True
            else:
                evt.visit_completed = True
                evt.status = "recovering"
                follow_up_day = evt.follow_up_day
            dossier.apply_recovery_step(health_gain=4.5, energy_gain=6.0, fatigue_relief=7.0)
        else:
            dossier.apply_recovery_step(health_gain=3.0, energy_gain=3.0, fatigue_relief=4.0)

        visit = HealthVisitRecord(
            visit_id=visit_id,
            day=day,
            facility_id=appt.facility_id,
            service_type=appt.service_type,
            summary_en=f"Completed fictional service '{appt.service_type}' at {appt.facility_id}.",
            summary_fa=f"خدمت تخیلی «{appt.service_type}» در مرکز {appt.facility_id} انجام شد.",
            related_event_id=appt.related_event_id,
            follow_up_day=follow_up_day,
        )
        dossier.record_visit(visit)
        return visit

    def advance_recovery_day(self, dossier: HealthDossier, current_day: int) -> List[HealthEventInstance]:
        """Advance recovery counters for all active/recovering events of the given character."""
        resolved: List[HealthEventInstance] = []
        for evt in self.events.values():
            if evt.character_id != dossier.character_id or evt.status == "resolved":
                continue
            step = 1 if evt.visit_completed else 1
            evt.remaining_recovery_days = max(0, evt.remaining_recovery_days - step)
            gain = 3.5 if evt.visit_completed else 1.5
            dossier.apply_recovery_step(health_gain=gain, energy_gain=gain * 1.2, fatigue_relief=gain * 1.4)
            if evt.remaining_recovery_days == 0:
                evt.status = "resolved"
                if evt.template_code in dossier.active_fictional_tags:
                    dossier.active_fictional_tags.remove(evt.template_code)
                resolved.append(evt)
        return resolved

    def list_appointments(self, character_id: str) -> List[Appointment]:
        return [a for a in self.appointments.values() if a.character_id == character_id]

    def list_events(self, character_id: str) -> List[HealthEventInstance]:
        return [e for e in self.events.values() if e.character_id == character_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_seq": self._event_seq,
            "appt_seq": self._appt_seq,
            "visit_seq": self._visit_seq,
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "appointments": {k: v.to_dict() for k, v in self.appointments.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthEventManager":
        m = cls()
        m._event_seq = int(data.get("event_seq", 0))
        m._appt_seq = int(data.get("appt_seq", 0))
        m._visit_seq = int(data.get("visit_seq", 0))
        m.events = {k: HealthEventInstance.from_dict(v) for k, v in data.get("events", {}).items()}
        m.appointments = {k: Appointment.from_dict(v) for k, v in data.get("appointments", {}).items()}
        return m
