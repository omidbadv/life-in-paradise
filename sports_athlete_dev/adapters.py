"""Clean adapter hooks for cross-package integration.

Connects ``sports_athlete_dev`` to:
1. ``sports_infrastructure`` (venues, booking slots, academy campuses)
2. ``sports_leagues_pro`` (competitions, pro club roster referrals, tournament payouts)
3. Existing health system (``health_insurance_wellbeing`` / ``healthcare_network``)

All health adapter calls represent strictly fictional/general game mechanics
and never provide real medical diagnosis, clinical treatment, or dosing advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol

from .models import D, new_id, today_iso


class SportsInfrastructurePort(Protocol):
    """Port for sports_infrastructure venues and campus bookings."""

    def book_facility(self, facility_id: str, session_date: str, purpose: str) -> dict[str, Any]:
        ...

    def check_academy_campus(self, academy_id: str) -> dict[str, Any]:
        ...


class SportsLeaguesProPort(Protocol):
    """Port for sports_leagues_pro competitions, transfers, and prize feeds."""

    def register_athlete_for_competition(
        self, athlete_id: str, competition_id: str, discipline: str
    ) -> dict[str, Any]:
        ...

    def submit_club_referral(
        self, athlete_id: str, club_name: str, readiness_score: float
    ) -> dict[str, Any]:
        ...

    def record_tournament_payout(
        self, athlete_id: str, competition_id: str, amount: Decimal
    ) -> dict[str, Any]:
        ...


class HealthSystemPort(Protocol):
    """Port for health_insurance_wellbeing / healthcare_network (fictional game layer)."""

    def check_coverage_status(self, athlete_id: str) -> dict[str, Any]:
        ...

    def log_generic_clinic_visit(
        self, athlete_id: str, reason: str, visit_date: str
    ) -> dict[str, Any]:
        ...

    def record_wellbeing_flag(
        self, athlete_id: str, flag: str, severity: str
    ) -> dict[str, Any]:
        ...


@dataclass
class DefaultSportsInfrastructureAdapter:
    """In-memory stub adapter for ``sports_infrastructure/``."""

    bookings: list[dict[str, Any]] = field(default_factory=list)

    def book_facility(self, facility_id: str, session_date: str, purpose: str) -> dict[str, Any]:
        record = {
            "booking_id": new_id("infra_bk"),
            "facility_id": facility_id,
            "session_date": session_date,
            "purpose": purpose,
            "status": "confirmed",
            "adapter": "sports_infrastructure",
        }
        self.bookings.append(record)
        return record

    def check_academy_campus(self, academy_id: str) -> dict[str, Any]:
        return {
            "academy_id": academy_id,
            "campus_ready": True,
            "accessibility": {"keyboard_signage": True, "screen_reader_directory": True},
            "adapter": "sports_infrastructure",
        }


@dataclass
class DefaultSportsLeaguesProAdapter:
    """In-memory stub adapter for ``sports_leagues_pro/``."""

    registrations: list[dict[str, Any]] = field(default_factory=list)
    referrals: list[dict[str, Any]] = field(default_factory=list)
    payouts: list[dict[str, Any]] = field(default_factory=list)

    def register_athlete_for_competition(
        self, athlete_id: str, competition_id: str, discipline: str
    ) -> dict[str, Any]:
        record = {
            "registration_id": new_id("lg_reg"),
            "athlete_id": athlete_id,
            "competition_id": competition_id,
            "discipline": discipline,
            "status": "registered",
            "adapter": "sports_leagues_pro",
        }
        self.registrations.append(record)
        return record

    def submit_club_referral(
        self, athlete_id: str, club_name: str, readiness_score: float
    ) -> dict[str, Any]:
        status = "invited_to_trial" if readiness_score >= 60.0 else "watchlisted"
        record = {
            "referral_id": new_id("lg_ref"),
            "athlete_id": athlete_id,
            "club_name": club_name,
            "readiness_score": round(readiness_score, 2),
            "status": status,
            "adapter": "sports_leagues_pro",
        }
        self.referrals.append(record)
        return record

    def record_tournament_payout(
        self, athlete_id: str, competition_id: str, amount: Decimal
    ) -> dict[str, Any]:
        record = {
            "payout_id": new_id("lg_pay"),
            "athlete_id": athlete_id,
            "competition_id": competition_id,
            "amount": str(D(amount)),
            "date": today_iso(),
            "adapter": "sports_leagues_pro",
        }
        self.payouts.append(record)
        return record


@dataclass
class DefaultHealthSystemAdapter:
    """In-memory stub adapter for ``health_insurance_wellbeing`` / ``healthcare_network``.

    Strictly fictional game-state tracking; no real medical data or clinical advice.
    """

    clinic_visits: list[dict[str, Any]] = field(default_factory=list)
    wellbeing_flags: list[dict[str, Any]] = field(default_factory=list)
    active_plan_name: str = "Paradise Standard Sports Coverage (Fictional)"

    def check_coverage_status(self, athlete_id: str) -> dict[str, Any]:
        return {
            "athlete_id": athlete_id,
            "covered": True,
            "plan": self.active_plan_name,
            "adapter": "health_insurance_wellbeing",
        }

    def log_generic_clinic_visit(
        self, athlete_id: str, reason: str, visit_date: str
    ) -> dict[str, Any]:
        record = {
            "visit_id": new_id("hlth_vst"),
            "athlete_id": athlete_id,
            "reason": reason,
            "visit_date": visit_date,
            "note": "Generic in-game checkup log (non-clinical).",
            "adapter": "healthcare_network",
        }
        self.clinic_visits.append(record)
        return record

    def record_wellbeing_flag(
        self, athlete_id: str, flag: str, severity: str
    ) -> dict[str, Any]:
        record = {
            "flag_id": new_id("hlth_flg"),
            "athlete_id": athlete_id,
            "flag": flag,
            "severity": severity,
            "recorded_on": today_iso(),
            "adapter": "health_insurance_wellbeing",
        }
        self.wellbeing_flags.append(record)
        return record


@dataclass
class AdapterRegistry:
    """Container holding all optional external package adapters."""

    infrastructure: SportsInfrastructurePort = field(
        default_factory=DefaultSportsInfrastructureAdapter
    )
    leagues_pro: SportsLeaguesProPort = field(
        default_factory=DefaultSportsLeaguesProAdapter
    )
    health_system: HealthSystemPort = field(
        default_factory=DefaultHealthSystemAdapter
    )
