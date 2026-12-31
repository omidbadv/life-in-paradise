"""Section E: Facility Management — Bookings, Capacity, Maintenance, Shifts, Peak Pricing, Revenue & Surveys."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import SportsAdapters
from .models import (
    BookingKind,
    BookingRecord,
    BookingStatus,
    MaintenanceLog,
    MaintenanceStatus,
    StaffShift,
    SurveyResponse,
    money,
)
from .venues import Venue, VenueRegistry


class FacilityManager:
    """Manages bookings, equipment, capacity enforcement, maintenance, staff shifts, revenue, and surveys."""

    def __init__(
        self,
        venue_registry: VenueRegistry,
        adapters: Optional[SportsAdapters] = None,
        peak_multiplier: Decimal = Decimal("1.50"),
    ) -> None:
        self.venue_registry = venue_registry
        self.adapters = adapters or SportsAdapters.default()
        self.peak_multiplier = peak_multiplier
        self.maintenance_logs: List[MaintenanceLog] = []
        self.staff_shifts: List[StaffShift] = []
        self.surveys: List[SurveyResponse] = []
        self._booking_seq = 0
        self._maint_seq = 0
        self._shift_seq = 0
        self._survey_seq = 0

    def _next_id(self, prefix: str, counter_attr: str) -> str:
        val = getattr(self, counter_attr) + 1
        setattr(self, counter_attr, val)
        return f"{prefix}-{val:05d}"

    def _require_venue(self, venue_id: str) -> Venue:
        venue = self.venue_registry.get(venue_id)
        if venue is None:
            raise KeyError(f"Venue not found: {venue_id}")
        return venue

    def _overlapping_bookings(
        self, venue: Venue, date: str, start_hour: int, end_hour: int
    ) -> List[BookingRecord]:
        return [
            b
            for b in venue.booking_schedule
            if b.status == BookingStatus.CONFIRMED
            and b.date == date
            and not (end_hour <= b.start_hour or start_hour >= b.end_hour)
        ]

    def book(
        self,
        venue_id: str,
        character_id: str,
        booking_kind: BookingKind,
        date: str,
        start_hour: int,
        end_hour: int,
        athletes_count: int = 1,
        spectators_count: int = 0,
        equipment_requests: Optional[Dict[str, int]] = None,
    ) -> BookingRecord:
        """Create a booking with full hours, maintenance, capacity, equipment, and peak-hour checks."""
        venue = self._require_venue(venue_id)

        if venue.maintenance_status != MaintenanceStatus.OPERATIONAL:
            raise ValueError(f"Venue {venue_id} is not operational ({venue.maintenance_status.value}).")

        if end_hour <= start_hour:
            raise ValueError("Booking end_hour must be greater than start_hour.")

        if not (venue.operating_hours.open_hour <= start_hour and end_hour <= venue.operating_hours.close_hour):
            raise ValueError(
                f"Requested window {start_hour:02d}:00-{end_hour:02d}:00 is outside operating hours "
                f"{venue.operating_hours.format_text()}."
            )

        # Capacity enforcement across overlapping confirmed bookings
        overlapping = self._overlapping_bookings(venue, date, start_hour, end_hour)
        used_athletes = sum(b.athletes_count for b in overlapping)
        used_spectators = sum(b.spectators_count for b in overlapping)
        if used_athletes + athletes_count > venue.athlete_capacity:
            raise ValueError(
                f"Athlete capacity exceeded at {venue_id}: "
                f"{used_athletes + athletes_count} > {venue.athlete_capacity}."
            )
        if used_spectators + spectators_count > venue.spectator_capacity:
            raise ValueError(
                f"Spectator capacity exceeded at {venue_id}: "
                f"{used_spectators + spectators_count} > {venue.spectator_capacity}."
            )

        # Equipment reservation check
        equipment_requests = equipment_requests or {}
        equipment_fee = money("0.00")
        for item_id, qty in equipment_requests.items():
            item = venue.get_equipment(item_id)
            if item is None:
                raise KeyError(f"Equipment item not found at {venue_id}: {item_id}")
            if qty <= 0 or qty > item.quantity_available:
                raise ValueError(
                    f"Insufficient equipment {item_id}: requested {qty}, available {item.quantity_available}."
                )
            equipment_fee = money(equipment_fee + item.rental_fee * Decimal(qty))

        # Apply equipment reservations now that all validations passed
        for item_id, qty in equipment_requests.items():
            item = venue.get_equipment(item_id)
            assert item is not None
            item.quantity_reserved += qty

        duration_hours = Decimal(end_hour - start_hour)
        base_fee = money(venue.usage_fee * duration_hours)
        is_peak = any(venue.operating_hours.is_peak_hour(h) for h in range(start_hour, end_hour))
        peak_surcharge = money(base_fee * (self.peak_multiplier - Decimal("1.00"))) if is_peak else money("0.00")
        total_fee = money(base_fee + peak_surcharge + equipment_fee)

        receipt = self.adapters.economy.charge(
            character_id, total_fee, f"Venue booking {venue_id} ({date} {start_hour:02d}-{end_hour:02d})"
        )
        if not receipt.success:
            raise RuntimeError(f"Payment failed for booking: {receipt.message}")
        self.adapters.economy.credit(venue_id, total_fee, f"Booking revenue from {character_id}")

        booking = BookingRecord(
            booking_id=self._next_id("BKG", "_booking_seq"),
            venue_id=venue_id,
            character_id=character_id,
            booking_kind=booking_kind,
            date=date,
            start_hour=start_hour,
            end_hour=end_hour,
            athletes_count=athletes_count,
            spectators_count=spectators_count,
            equipment_reserved=dict(equipment_requests),
            is_peak=is_peak,
            base_fee=base_fee,
            peak_surcharge=peak_surcharge,
            equipment_fee=equipment_fee,
            total_fee=total_fee,
            status=BookingStatus.CONFIRMED,
        )
        venue.booking_schedule.append(booking)
        self.adapters.qa.emit_event(
            "venue_booking_confirmed",
            {
                "booking_id": booking.booking_id,
                "venue_id": venue_id,
                "character_id": character_id,
                "total_fee": str(total_fee),
            },
        )
        return booking

    def book_hall(self, venue_id: str, character_id: str, date: str, start_hour: int, end_hour: int, **kwargs: Any) -> BookingRecord:
        return self.book(venue_id, character_id, BookingKind.HALL, date, start_hour, end_hour, **kwargs)

    def book_court_or_field(self, venue_id: str, character_id: str, date: str, start_hour: int, end_hour: int, **kwargs: Any) -> BookingRecord:
        return self.book(venue_id, character_id, BookingKind.COURT_FIELD, date, start_hour, end_hour, **kwargs)

    def book_pool(self, venue_id: str, character_id: str, date: str, start_hour: int, end_hour: int, **kwargs: Any) -> BookingRecord:
        return self.book(venue_id, character_id, BookingKind.POOL, date, start_hour, end_hour, **kwargs)

    def reserve_equipment(
        self,
        venue_id: str,
        character_id: str,
        date: str,
        start_hour: int,
        end_hour: int,
        equipment_requests: Dict[str, int],
    ) -> BookingRecord:
        return self.book(
            venue_id,
            character_id,
            BookingKind.EQUIPMENT,
            date,
            start_hour,
            end_hour,
            athletes_count=1,
            equipment_requests=equipment_requests,
        )

    def complete_booking(self, venue_id: str, booking_id: str) -> BookingRecord:
        """Mark booking completed and release reserved equipment back to inventory."""
        venue = self._require_venue(venue_id)
        for booking in venue.booking_schedule:
            if booking.booking_id == booking_id:
                if booking.status == BookingStatus.CONFIRMED:
                    for item_id, qty in booking.equipment_reserved.items():
                        item = venue.get_equipment(item_id)
                        if item is not None:
                            item.quantity_reserved = max(0, item.quantity_reserved - qty)
                booking.status = BookingStatus.COMPLETED
                return booking
        raise KeyError(f"Booking {booking_id} not found at {venue_id}")

    def log_maintenance(
        self,
        venue_id: str,
        date: str,
        description: str,
        cost: Decimal,
        status_after: MaintenanceStatus = MaintenanceStatus.OPERATIONAL,
        performed_by: str = "",
    ) -> MaintenanceLog:
        venue = self._require_venue(venue_id)
        amt = money(cost)
        if amt < Decimal("0.00"):
            raise ValueError("Maintenance cost cannot be negative.")
        venue.maintenance_status = status_after
        log = MaintenanceLog(
            log_id=self._next_id("MNT", "_maint_seq"),
            venue_id=venue_id,
            date=date,
            description=description,
            cost=amt,
            status_after=status_after,
            performed_by=performed_by,
        )
        self.maintenance_logs.append(log)
        self.adapters.economy.charge(venue_id, amt, f"Maintenance: {description}")
        return log

    def schedule_staff_shift(
        self, venue_id: str, staff_id: str, date: str, start_hour: int, end_hour: int, duty: str
    ) -> StaffShift:
        self._require_venue(venue_id)
        if end_hour <= start_hour:
            raise ValueError("Shift end_hour must be greater than start_hour.")
        for existing in self.staff_shifts:
            if (
                existing.staff_id == staff_id
                and existing.date == date
                and not (end_hour <= existing.start_hour or start_hour >= existing.end_hour)
            ):
                raise ValueError(f"Staff shift conflict for {staff_id} on {date}.")
        shift = StaffShift(
            shift_id=self._next_id("SHF", "_shift_seq"),
            venue_id=venue_id,
            staff_id=staff_id,
            date=date,
            start_hour=start_hour,
            end_hour=end_hour,
            duty=duty,
        )
        self.staff_shifts.append(shift)
        return shift

    def submit_survey(
        self, venue_id: str, character_id: str, rating: int, comment: str = "", date: str = ""
    ) -> SurveyResponse:
        self._require_venue(venue_id)
        survey = SurveyResponse(
            survey_id=self._next_id("SRV", "_survey_seq"),
            venue_id=venue_id,
            character_id=character_id,
            rating=rating,
            comment=comment,
            date=date,
        )
        self.surveys.append(survey)
        return survey

    def average_satisfaction(self, venue_id: Optional[str] = None) -> Optional[float]:
        relevant = [s for s in self.surveys if venue_id is None or s.venue_id == venue_id]
        if not relevant:
            return None
        return round(sum(s.rating for s in relevant) / len(relevant), 2)

    def revenue_report(self, venue_id: Optional[str] = None) -> Dict[str, Decimal]:
        """Compute Decimal booking revenue, peak surcharge, equipment fees, maintenance cost, and net."""
        booking_rev = Decimal("0.00")
        peak_rev = Decimal("0.00")
        equipment_rev = Decimal("0.00")
        venues = (
            [self._require_venue(venue_id)]
            if venue_id is not None
            else self.venue_registry.list_all()
        )
        for v in venues:
            for b in v.booking_schedule:
                if b.status in (BookingStatus.CONFIRMED, BookingStatus.COMPLETED):
                    booking_rev += b.base_fee
                    peak_rev += b.peak_surcharge
                    equipment_rev += b.equipment_fee
        maint_cost = sum(
            (m.cost for m in self.maintenance_logs if venue_id is None or m.venue_id == venue_id),
            Decimal("0.00"),
        )
        gross = money(booking_rev + peak_rev + equipment_rev)
        net = money(gross - maint_cost)
        return {
            "base_booking_revenue": money(booking_rev),
            "peak_surcharge_revenue": money(peak_rev),
            "equipment_rental_revenue": money(equipment_rev),
            "gross_revenue": gross,
            "maintenance_costs": money(maint_cost),
            "net_revenue": net,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "peak_multiplier": str(self.peak_multiplier),
            "maintenance_logs": [m.to_dict() for m in self.maintenance_logs],
            "staff_shifts": [s.to_dict() for s in self.staff_shifts],
            "surveys": [sr.to_dict() for sr in self.surveys],
            "counters": {
                "booking": self._booking_seq,
                "maint": self._maint_seq,
                "shift": self._shift_seq,
                "survey": self._survey_seq,
            },
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        venue_registry: VenueRegistry,
        adapters: Optional[SportsAdapters] = None,
    ) -> "FacilityManager":
        mgr = cls(
            venue_registry=venue_registry,
            adapters=adapters,
            peak_multiplier=Decimal(data.get("peak_multiplier", "1.50")),
        )
        mgr.maintenance_logs = [MaintenanceLog.from_dict(m) for m in data.get("maintenance_logs", [])]
        mgr.staff_shifts = [StaffShift.from_dict(s) for s in data.get("staff_shifts", [])]
        mgr.surveys = [SurveyResponse.from_dict(sr) for sr in data.get("surveys", [])]
        counters = data.get("counters", {})
        mgr._booking_seq = int(counters.get("booking", 0))
        mgr._maint_seq = int(counters.get("maint", 0))
        mgr._shift_seq = int(counters.get("shift", 0))
        mgr._survey_seq = int(counters.get("survey", 0))
        return mgr
