"""Section B: Fictional Travel Regulations & Permit System (strictly in-world)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal

PERMIT_TYPES = ("tourist", "business", "study", "work", "transit", "exchange")


@dataclass
class PermitRegulation:
    country_id: str
    permit_type: str
    required_documents: List[str]
    base_fee: Decimal
    processing_days: int
    max_duration_days: int
    min_funds: Decimal

    def __post_init__(self) -> None:
        self.base_fee = to_decimal(self.base_fee)
        self.min_funds = to_decimal(self.min_funds)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "country_id": self.country_id,
            "permit_type": self.permit_type,
            "required_documents": list(self.required_documents),
            "base_fee": dec_str(self.base_fee),
            "processing_days": self.processing_days,
            "max_duration_days": self.max_duration_days,
            "min_funds": dec_str(self.min_funds),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PermitRegulation":
        return cls(
            country_id=str(data["country_id"]),
            permit_type=str(data["permit_type"]),
            required_documents=list(data.get("required_documents", [])),
            base_fee=to_decimal(data["base_fee"]),
            processing_days=int(data["processing_days"]),
            max_duration_days=int(data["max_duration_days"]),
            min_funds=to_decimal(data["min_funds"]),
        )


@dataclass
class PermitApplication:
    app_id: str
    citizen_id: str
    origin_country_id: str
    destination_country_id: str
    permit_type: str
    submitted_documents: List[str]
    missing_documents: List[str]
    fee_paid: Decimal
    currency: str
    submitted_day: int
    processing_days: int
    status: str  # submitted, more_docs_requested, approved, rejected, expired, extended
    valid_until_day: Optional[int] = None
    notes: List[str] = field(default_factory=list)
    extensions_count: int = 0

    def __post_init__(self) -> None:
        self.fee_paid = to_decimal(self.fee_paid)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "app_id": self.app_id,
            "citizen_id": self.citizen_id,
            "origin_country_id": self.origin_country_id,
            "destination_country_id": self.destination_country_id,
            "permit_type": self.permit_type,
            "submitted_documents": list(self.submitted_documents),
            "missing_documents": list(self.missing_documents),
            "fee_paid": dec_str(self.fee_paid),
            "currency": self.currency,
            "submitted_day": self.submitted_day,
            "processing_days": self.processing_days,
            "status": self.status,
            "valid_until_day": self.valid_until_day,
            "notes": list(self.notes),
            "extensions_count": self.extensions_count,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PermitApplication":
        return cls(
            app_id=str(data["app_id"]),
            citizen_id=str(data["citizen_id"]),
            origin_country_id=str(data["origin_country_id"]),
            destination_country_id=str(data["destination_country_id"]),
            permit_type=str(data["permit_type"]),
            submitted_documents=list(data.get("submitted_documents", [])),
            missing_documents=list(data.get("missing_documents", [])),
            fee_paid=to_decimal(data["fee_paid"]),
            currency=str(data["currency"]),
            submitted_day=int(data["submitted_day"]),
            processing_days=int(data["processing_days"]),
            status=str(data["status"]),
            valid_until_day=data.get("valid_until_day"),
            notes=list(data.get("notes", [])),
            extensions_count=int(data.get("extensions_count", 0)),
        )


class PermitSystem:
    """Strictly fictional in-world entry permit workflow engine."""

    def __init__(
        self,
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> None:
        self.world = world
        self.diplomacy = diplomacy
        self.regulations: Dict[str, PermitRegulation] = self._build_default_regulations()
        self.applications: Dict[str, PermitApplication] = {}
        self.archive: List[Dict[str, Any]] = []
        self._seq = 1

    def _next_id(self) -> str:
        val = f"PRM-{self._seq:04d}"
        self._seq += 1
        return val

    @staticmethod
    def _reg_key(country_id: str, permit_type: str) -> str:
        return f"{country_id}:{permit_type}"

    def _build_default_regulations(self) -> Dict[str, PermitRegulation]:
        docs_by_type = {
            "tourist": ["fictional_pass", "itinerary_sheet", "stay_booking"],
            "business": ["fictional_pass", "summit_invite", "sponsor_letter"],
            "study": ["fictional_pass", "academy_admission", "funds_statement"],
            "work": ["fictional_pass", "guild_offer_letter", "skill_dossier"],
            "transit": ["fictional_pass", "onward_ticket"],
            "exchange": ["fictional_pass", "exchange_charter", "home_endorsement"],
        }
        fee_by_type = {
            "tourist": Decimal("45.00"),
            "business": Decimal("85.00"),
            "study": Decimal("70.00"),
            "work": Decimal("120.00"),
            "transit": Decimal("20.00"),
            "exchange": Decimal("35.00"),
        }
        days_by_type = {"tourist": 3, "business": 5, "study": 7, "work": 10, "transit": 1, "exchange": 4}
        dur_by_type = {"tourist": 90, "business": 60, "study": 365, "work": 365, "transit": 5, "exchange": 180}
        min_funds_by_type = {
            "tourist": Decimal("300.00"),
            "business": Decimal("600.00"),
            "study": Decimal("1200.00"),
            "work": Decimal("900.00"),
            "transit": Decimal("100.00"),
            "exchange": Decimal("500.00"),
        }
        regs: Dict[str, PermitRegulation] = {}
        for cid, country in self.world.countries.items():
            econ_mult = Decimal(str(round(0.85 + country.economic_index * 0.35, 2)))
            for ptype in PERMIT_TYPES:
                regs[self._reg_key(cid, ptype)] = PermitRegulation(
                    country_id=cid,
                    permit_type=ptype,
                    required_documents=list(docs_by_type[ptype]),
                    base_fee=to_decimal(fee_by_type[ptype] * econ_mult),
                    processing_days=days_by_type[ptype],
                    max_duration_days=dur_by_type[ptype],
                    min_funds=to_decimal(min_funds_by_type[ptype] * econ_mult),
                )
        return regs

    def get_regulation(self, country_id: str, permit_type: str) -> PermitRegulation:
        key = self._reg_key(country_id, permit_type)
        if key not in self.regulations:
            raise KeyError(f"No fictional regulation for {key}")
        return self.regulations[key]

    def check_document_validity(self, citizen: CitizenProfile, current_day: int) -> Dict[str, Any]:
        remaining = citizen.fictional_passport_expiry_day - current_day
        is_valid = citizen.fictional_passport_valid and remaining >= 30
        return {
            "fictional_passport_id": citizen.fictional_passport_id,
            "is_valid": is_valid,
            "remaining_days": remaining,
            "reason": "valid" if is_valid else "expired_or_invalid_fictional_document",
        }

    def check_eligibility(
        self,
        citizen: CitizenProfile,
        destination_country_id: str,
        permit_type: str,
        provided_documents: List[str],
        current_day: int = 1,
    ) -> Dict[str, Any]:
        reg = self.get_regulation(destination_country_id, permit_type)
        agreement = self.diplomacy.get_agreement(citizen.origin_country_id, destination_country_id)
        doc_check = self.check_document_validity(citizen, current_day)
        missing = [d for d in reg.required_documents if d not in provided_documents]
        fee_mult = Decimal("1.00") - agreement.fee_discount_rate
        fee = to_decimal(reg.base_fee * max(Decimal("0.00"), fee_mult))
        funds_ok = citizen.funds >= (reg.min_funds + fee)
        exchange_bonus = (
            (permit_type == "exchange" and agreement.student_exchange)
            or (permit_type == "work" and agreement.labor_exchange)
        )
        eligible = doc_check["is_valid"] and not missing and funds_ok
        return {
            "eligible": eligible,
            "missing_documents": missing,
            "document_valid": doc_check["is_valid"],
            "funds_ok": funds_ok,
            "required_funds": dec_str(reg.min_funds),
            "computed_fee": dec_str(fee),
            "processing_days": max(1, reg.processing_days - (2 if exchange_bonus else 0)),
            "travel_ease_modifier": agreement.travel_ease_modifier,
            "exchange_bonus": exchange_bonus,
        }

    def submit_application(
        self,
        citizen: CitizenProfile,
        destination_country_id: str,
        permit_type: str,
        provided_documents: List[str],
        current_day: int = 1,
    ) -> PermitApplication:
        if permit_type not in PERMIT_TYPES:
            raise ValueError(f"Unsupported permit_type: {permit_type}")
        elig = self.check_eligibility(
            citizen, destination_country_id, permit_type, provided_documents, current_day
        )
        fee = to_decimal(elig["computed_fee"])
        if citizen.funds < fee:
            raise ValueError(f"Insufficient funds for application fee ({fee} > {citizen.funds})")
        citizen.funds = to_decimal(citizen.funds - fee)

        status = "submitted"
        notes: List[str] = []
        if not elig["document_valid"]:
            status = "rejected"
            notes.append("Fictional travel document failed validity check.")
        elif elig["missing_documents"]:
            status = "more_docs_requested"
            notes.append(f"Please submit missing fictional docs: {', '.join(elig['missing_documents'])}.")
        elif not elig["funds_ok"]:
            status = "rejected"
            notes.append(f"Insufficient funds compared to threshold {elig['required_funds']}.")

        app = PermitApplication(
            app_id=self._next_id(),
            citizen_id=citizen.citizen_id,
            origin_country_id=citizen.origin_country_id,
            destination_country_id=destination_country_id,
            permit_type=permit_type,
            submitted_documents=list(provided_documents),
            missing_documents=list(elig["missing_documents"]),
            fee_paid=fee,
            currency=citizen.currency,
            submitted_day=current_day,
            processing_days=int(elig["processing_days"]),
            status=status,
            notes=notes,
        )
        self.applications[app.app_id] = app
        if status == "rejected":
            self.archive.append(app.to_dict())
        return app

    def resubmit_documents(
        self,
        app_id: str,
        additional_documents: List[str],
    ) -> PermitApplication:
        app = self.applications[app_id]
        if app.status != "more_docs_requested":
            raise ValueError(f"Application {app_id} is not awaiting documents (status={app.status}).")
        for doc in additional_documents:
            if doc not in app.submitted_documents:
                app.submitted_documents.append(doc)
        app.missing_documents = [d for d in app.missing_documents if d not in app.submitted_documents]
        if not app.missing_documents:
            app.status = "submitted"
            app.notes.append("All requested fictional documents received; returned to review.")
        else:
            app.notes.append(f"Still missing: {', '.join(app.missing_documents)}.")
        return app

    def review_application(
        self,
        app_id: str,
        current_day: int,
        force_decision: Optional[str] = None,
    ) -> PermitApplication:
        app = self.applications[app_id]
        reg = self.get_regulation(app.destination_country_id, app.permit_type)
        if force_decision in ("approved", "rejected", "more_docs_requested"):
            app.status = force_decision
            if force_decision == "approved":
                app.valid_until_day = current_day + reg.max_duration_days
                app.notes.append(f"Approved until day {app.valid_until_day}.")
                self.archive.append(app.to_dict())
            elif force_decision == "rejected":
                app.notes.append("Application rejected after fictional review.")
                self.archive.append(app.to_dict())
            return app

        if app.missing_documents:
            app.status = "more_docs_requested"
            app.notes.append("Review paused pending missing fictional documents.")
            return app
        app.status = "approved"
        app.valid_until_day = current_day + reg.max_duration_days
        app.notes.append(f"Approved after fictional review until day {app.valid_until_day}.")
        self.archive.append(app.to_dict())
        return app

    def extend_permit(
        self,
        app_id: str,
        citizen: CitizenProfile,
        extra_days: int = 90,
        extension_fee: Decimal = Decimal("30.00"),
    ) -> PermitApplication:
        app = self.applications[app_id]
        if app.status not in ("approved", "extended"):
            raise ValueError(f"Only approved permits can be extended (status={app.status}).")
        fee = to_decimal(extension_fee)
        if citizen.funds < fee:
            raise ValueError(f"Insufficient funds for extension ({fee} > {citizen.funds})")
        citizen.funds = to_decimal(citizen.funds - fee)
        app.fee_paid = to_decimal(app.fee_paid + fee)
        app.valid_until_day = (app.valid_until_day or app.submitted_day) + extra_days
        app.extensions_count += 1
        app.status = "extended"
        app.notes.append(f"Extended by {extra_days} days; new expiry day {app.valid_until_day}.")
        self.archive.append(app.to_dict())
        return app

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "regulations": {k: v.to_dict() for k, v in self.regulations.items()},
            "applications": {k: v.to_dict() for k, v in self.applications.items()},
            "archive": list(self.archive),
        }

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> "PermitSystem":
        sys = cls(world, diplomacy)
        sys._seq = int(data.get("seq", 1))
        if "regulations" in data:
            sys.regulations = {k: PermitRegulation.from_dict(v) for k, v in data["regulations"].items()}
        sys.applications = {k: PermitApplication.from_dict(v) for k, v in data.get("applications", {}).items()}
        sys.archive = list(data.get("archive", []))
        return sys
