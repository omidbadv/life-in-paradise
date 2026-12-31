"""Unified orchestrator connecting Sections A-H with schema_version=1 delta JSON save/load."""

from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .accessibility import AccessibilityBroadcaster, ConfidentialityGuard
from .emergency_ops import EmergencyOpsCenter
from .health_economy import HealthEconomy
from .health_events import HealthEventManager
from .insurance import InsuranceClaim, InsuranceSystem
from .models import (
    AccessContext,
    SCHEMA_VERSION,
    ZERO,
    apply_delta_envelope,
    build_delta_envelope,
    decimal_to_str,
    to_decimal,
    validate_schema_version,
    wrap_schema,
)
from .personal_health import HealthDossier
from .public_health import PublicHealthSystem
from .wellbeing import WellbeingService


class HealthWellbeingWorld:
    """Interconnected simulation state for Personal Health, Insurance & Public Wellbeing."""

    def __init__(self, default_lang: str = "en") -> None:
        self.day: int = 1
        self.revision: int = 1
        self.dossiers: Dict[str, HealthDossier] = {}
        self.events = HealthEventManager()
        self.wellbeing = WellbeingService()
        self.insurance = InsuranceSystem()
        self.economy = HealthEconomy()
        self.public_health = PublicHealthSystem()
        self.emergency = EmergencyOpsCenter()
        self.guard = ConfidentialityGuard()
        self.broadcaster = AccessibilityBroadcaster(default_lang=default_lang)

    def register_character(
        self,
        character_id: str,
        *,
        age: int = 30,
        district_id: str = "central",
        is_blind: bool = False,
        preferred_lang: str = "en",
        monthly_health_budget: Decimal = Decimal("400.00"),
        opening_bank_balance: Decimal = Decimal("1500.00"),
        authorized_guardians: Optional[List[str]] = None,
    ) -> HealthDossier:
        dossier = HealthDossier(
            character_id=character_id,
            district_id=district_id,
            age=age,
            is_blind=is_blind,
            preferred_lang=preferred_lang,
            authorized_guardians=list(authorized_guardians or ()),
        )
        self.dossiers[character_id] = dossier
        self.wellbeing.get_or_create_profile(character_id)
        self.economy.register_household(
            household_id=character_id,
            monthly_budget=monthly_health_budget,
            opening_bank_balance=opening_bank_balance,
        )
        self.broadcaster.emit(
            event_type="character_registered",
            en=f"Health profile initialized for {character_id} in {district_id}.",
            fa=f"پرونده سلامت برای {character_id} در منطقه {district_id} ایجاد شد.",
            politeness="polite",
            day=self.day,
        )
        return dossier

    def run_care_and_claim_cycle(
        self,
        character_id: str,
        template_code: str,
        facility_id: str = "clinic-central",
        reimburse_after_approval: bool = True,
    ) -> Dict[str, Any]:
        """Execute a complete end-to-end cycle across Sections A, B, D, E, and H."""
        dossier = self.dossiers[character_id]
        est_price = self.economy.price_for(
            self.events.catalog[template_code].service_type,
            district_id=dossier.district_id,
            apply_subsidy=True,
        )
        avail = self.economy.ledger.balance_of(character_id)

        # 1. Trigger fictional health event
        event = self.events.trigger_event(
            dossier=dossier,
            template_code=template_code,
            day=self.day,
            available_budget=avail,
            estimated_visit_cost=est_price,
        )
        self.broadcaster.emit(
            event_type="health_event_started",
            en=f"Fictional event '{event.title.en}' started. General health is now {dossier.general_health_index:.1f}.",
            fa=f"رویداد تخیلی «{event.title.fa}» شروع شد. شاخص سلامت عمومی اکنون {dossier.general_health_index:.1f} است.",
            politeness="assertive",
            day=self.day,
        )

        # 2. Book & complete appointment
        appt = self.events.book_appointment(
            character_id=character_id,
            facility_id=facility_id,
            service_type=event.service_type,
            scheduled_day=self.day,
            related_event_id=event.event_id,
        )
        visit = self.events.complete_appointment(appt.appointment_id, dossier=dossier, day=self.day)
        self.broadcaster.emit(
            event_type="visit_completed",
            en=f"Visit completed at {facility_id} for {event.service_type}. Billed amount: {est_price:.2f}.",
            fa=f"مراجعه در مرکز {facility_id} برای {event.service_type} انجام شد. مبلغ فاکتور: {est_price:.2f}.",
            politeness="polite",
            day=self.day,
        )

        # 3. Submit and adjudicate insurance claim
        claim = self.insurance.submit_claim(
            policyholder_id=character_id,
            service_type=event.service_type,
            billed_amount=est_price,
            day=self.day,
            visit_id=visit.visit_id,
        )
        claim = self.insurance.adjudicate_claim(claim.claim_id)
        self.broadcaster.emit(
            event_type="claim_adjudicated",
            en=(
                f"Claim {claim.claim_id} is {claim.status}. "
                f"Insurer share: {claim.insurer_share:.2f}, Patient share: {claim.patient_share:.2f}."
            ),
            fa=(
                f"پرونده خسارت {claim.claim_id} در وضعیت {claim.status} است. "
                f"سهم بیمه: {claim.insurer_share:.2f}، سهم بیمار: {claim.patient_share:.2f}."
            ),
            politeness="polite",
            day=self.day,
        )

        # 4. Settle in Decimal banking/household ledger
        if reimburse_after_approval and claim.insurer_share > ZERO:
            # Character pays billed upfront, then receives reimbursement deposit
            self.economy.settle_service_payment(
                household_id=character_id,
                service_type=event.service_type,
                amount=est_price,
                day=self.day,
                insurer_share=ZERO,
            )
            self.insurance.mark_reimbursed(claim.claim_id, day=self.day)
            self.economy.deposit_reimbursement(
                household_id=character_id,
                amount=claim.insurer_share,
                claim_id=claim.claim_id,
                day=self.day,
            )
            self.broadcaster.emit(
                event_type="reimbursement_deposited",
                en=f"Reimbursement of {claim.insurer_share:.2f} deposited to ledger for {character_id}.",
                fa=f"بازپرداخت به مبلغ {claim.insurer_share:.2f} به حساب {character_id} واریز شد.",
                politeness="polite",
                day=self.day,
            )
        else:
            self.economy.settle_service_payment(
                household_id=character_id,
                service_type=event.service_type,
                amount=est_price,
                day=self.day,
                insurer_share=claim.insurer_share,
            )

        return {
            "event": event,
            "appointment": appt,
            "visit": visit,
            "claim": claim,
            "billed_amount": decimal_to_str(est_price),
            "expenditure_report": self.economy.citizen_expenditure_report(character_id),
        }

    def read_dossier_secure(self, character_id: str, context: AccessContext) -> Dict[str, Any]:
        dossier = self.dossiers[character_id]
        return dossier.read_authorized(context=context, guard=self.guard, day=self.day)

    def read_wellbeing_secure(self, character_id: str, context: AccessContext) -> Dict[str, Any]:
        dossier = self.dossiers[character_id]
        return self.wellbeing.read_confidential_record(
            character_id=character_id,
            context=context,
            guard=self.guard,
            day=self.day,
            authorized_guardians=dossier.authorized_guardians,
        )

    def to_dict(self) -> Dict[str, Any]:
        return wrap_schema(
            {
                "day": self.day,
                "revision": self.revision,
                "dossiers": {k: v.to_dict() for k, v in self.dossiers.items()},
                "events": self.events.to_dict(),
                "wellbeing": self.wellbeing.to_dict(),
                "insurance": self.insurance.to_dict(),
                "economy": self.economy.to_dict(),
                "public_health": self.public_health.to_dict(),
                "emergency": self.emergency.to_dict(),
                "guard": self.guard.to_dict(),
                "broadcaster": self.broadcaster.to_dict(),
            },
            schema_version=SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthWellbeingWorld":
        validate_schema_version(data, expected=SCHEMA_VERSION)
        broadcaster = AccessibilityBroadcaster.from_dict(data.get("broadcaster", {}))
        world = cls(default_lang=broadcaster.default_lang)
        world.day = int(data.get("day", 1))
        world.revision = int(data.get("revision", 1))
        world.dossiers = {k: HealthDossier.from_dict(v) for k, v in data.get("dossiers", {}).items()}
        world.events = HealthEventManager.from_dict(data.get("events", {}))
        world.wellbeing = WellbeingService.from_dict(data.get("wellbeing", {}))
        world.insurance = InsuranceSystem.from_dict(data.get("insurance", {}))
        world.economy = HealthEconomy.from_dict(data.get("economy", {}))
        world.public_health = PublicHealthSystem.from_dict(data.get("public_health", {}))
        world.emergency = EmergencyOpsCenter.from_dict(data.get("emergency", {}))
        world.guard = ConfidentialityGuard.from_dict(data.get("guard", {}))
        world.broadcaster = broadcaster
        return world

    def export_delta(self, previous_snapshot: Mapping[str, Any]) -> Dict[str, Any]:
        """Compute a versioned delta JSON envelope from a prior full snapshot."""
        base_rev = int(previous_snapshot.get("revision", 1))
        self.revision = base_rev + 1
        return build_delta_envelope(
            previous_state=previous_snapshot,
            current_state=self.to_dict(),
            base_revision=base_rev,
            new_revision=self.revision,
        )

    @classmethod
    def from_delta(
        cls,
        base_snapshot: Mapping[str, Any],
        delta_envelope: Mapping[str, Any],
    ) -> "HealthWellbeingWorld":
        """Reconstruct a world state by applying a versioned delta JSON envelope."""
        merged = apply_delta_envelope(base_snapshot, delta_envelope)
        return cls.from_dict(merged)
