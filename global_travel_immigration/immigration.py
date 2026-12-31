"""Section C: Immigration & Residency System (strictly fictional in-world)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal

RESIDENCY_TYPES = (
    "work_migration",
    "study_migration",
    "family_residency",
    "investment_residency",
    "temporary_residency",
    "long_term_residency",
)


@dataclass
class ResidencyDossier:
    dossier_id: str
    citizen_id: str
    origin_country_id: str
    country_id: str
    city_id: str
    residency_type: str
    entry_day: int
    valid_until_day: int
    status: str  # active, renewed, returned_home, onward_migrated, closed
    registered_address: Optional[str] = None
    monthly_rent: Decimal = field(default_factory=lambda: Decimal("0.00"))
    investment_amount: Decimal = field(default_factory=lambda: Decimal("0.00"))
    admin_services_used: List[str] = field(default_factory=list)
    history: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.monthly_rent = to_decimal(self.monthly_rent)
        self.investment_amount = to_decimal(self.investment_amount)

    def stay_duration(self, current_day: int) -> int:
        return max(0, current_day - self.entry_day)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dossier_id": self.dossier_id,
            "citizen_id": self.citizen_id,
            "origin_country_id": self.origin_country_id,
            "country_id": self.country_id,
            "city_id": self.city_id,
            "residency_type": self.residency_type,
            "entry_day": self.entry_day,
            "valid_until_day": self.valid_until_day,
            "status": self.status,
            "registered_address": self.registered_address,
            "monthly_rent": dec_str(self.monthly_rent),
            "investment_amount": dec_str(self.investment_amount),
            "admin_services_used": list(self.admin_services_used),
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ResidencyDossier":
        return cls(
            dossier_id=str(data["dossier_id"]),
            citizen_id=str(data["citizen_id"]),
            origin_country_id=str(data["origin_country_id"]),
            country_id=str(data["country_id"]),
            city_id=str(data["city_id"]),
            residency_type=str(data["residency_type"]),
            entry_day=int(data["entry_day"]),
            valid_until_day=int(data["valid_until_day"]),
            status=str(data["status"]),
            registered_address=data.get("registered_address"),
            monthly_rent=to_decimal(data.get("monthly_rent", "0.00")),
            investment_amount=to_decimal(data.get("investment_amount", "0.00")),
            admin_services_used=list(data.get("admin_services_used", [])),
            history=list(data.get("history", [])),
        )


class ImmigrationSystem:
    """Manages fictional residency dossiers, renewals, switches, and onward moves."""

    MIN_INVESTMENT = Decimal("25000.00")

    def __init__(self, world: WorldCountriesAdapter) -> None:
        self.world = world
        self.dossiers: Dict[str, ResidencyDossier] = {}
        self.archive: List[Dict[str, Any]] = []
        self._seq = 1

    def _next_id(self) -> str:
        val = f"RES-{self._seq:04d}"
        self._seq += 1
        return val

    def grant_residency(
        self,
        citizen: CitizenProfile,
        country_id: str,
        city_id: str,
        residency_type: str,
        entry_day: int,
        duration_days: int = 365,
        investment_amount: Decimal = Decimal("0.00"),
    ) -> ResidencyDossier:
        if residency_type not in RESIDENCY_TYPES:
            raise ValueError(f"Unsupported residency_type: {residency_type}")
        inv = to_decimal(investment_amount)
        if residency_type == "investment_residency":
            if inv < self.MIN_INVESTMENT:
                raise ValueError(f"In-game investment residency requires >= {self.MIN_INVESTMENT}")
            if citizen.funds < inv:
                raise ValueError(f"Insufficient funds for investment ({inv} > {citizen.funds})")
            citizen.funds = to_decimal(citizen.funds - inv)

        dossier = ResidencyDossier(
            dossier_id=self._next_id(),
            citizen_id=citizen.citizen_id,
            origin_country_id=citizen.origin_country_id,
            country_id=country_id,
            city_id=city_id,
            residency_type=residency_type,
            entry_day=entry_day,
            valid_until_day=entry_day + duration_days,
            status="active",
            investment_amount=inv,
            history=[f"Day {entry_day}: Granted {residency_type} in {city_id}, {country_id}."],
        )
        self.dossiers[dossier.dossier_id] = dossier
        citizen.current_country_id = country_id
        citizen.current_city_id = city_id
        return dossier

    def renew_residency(
        self,
        dossier_id: str,
        citizen: CitizenProfile,
        extra_days: int = 365,
        fee: Decimal = Decimal("60.00"),
        day: int = 1,
    ) -> ResidencyDossier:
        dossier = self.dossiers[dossier_id]
        fee_dec = to_decimal(fee)
        if citizen.funds < fee_dec:
            raise ValueError(f"Insufficient funds for renewal fee ({fee_dec})")
        citizen.funds = to_decimal(citizen.funds - fee_dec)
        dossier.valid_until_day += extra_days
        dossier.status = "renewed"
        dossier.history.append(f"Day {day}: Renewed by {extra_days} days until day {dossier.valid_until_day}.")
        return dossier

    def switch_residency_type(
        self,
        dossier_id: str,
        new_type: str,
        day: int,
        fee: Decimal = Decimal("40.00"),
        citizen: Optional[CitizenProfile] = None,
    ) -> ResidencyDossier:
        if new_type not in RESIDENCY_TYPES:
            raise ValueError(f"Unsupported residency_type: {new_type}")
        dossier = self.dossiers[dossier_id]
        if citizen is not None:
            fee_dec = to_decimal(fee)
            if citizen.funds < fee_dec:
                raise ValueError(f"Insufficient funds for switch fee ({fee_dec})")
            citizen.funds = to_decimal(citizen.funds - fee_dec)
        old_type = dossier.residency_type
        dossier.residency_type = new_type
        dossier.history.append(f"Day {day}: Switched type from {old_type} to {new_type}.")
        return dossier

    def register_address(
        self,
        dossier_id: str,
        address: str,
        monthly_rent: Optional[Decimal] = None,
        day: int = 1,
    ) -> ResidencyDossier:
        dossier = self.dossiers[dossier_id]
        city = self.world.get_city(dossier.city_id)
        rent = to_decimal(monthly_rent if monthly_rent is not None else city.avg_monthly_rent)
        dossier.registered_address = address
        dossier.monthly_rent = rent
        dossier.admin_services_used.append("address_registration")
        dossier.history.append(f"Day {day}: Registered address '{address}' (rent {rent} {city.currency}/mo).")
        return dossier

    def use_admin_service(self, dossier_id: str, service_name: str, day: int = 1) -> ResidencyDossier:
        dossier = self.dossiers[dossier_id]
        if service_name not in dossier.admin_services_used:
            dossier.admin_services_used.append(service_name)
        dossier.history.append(f"Day {day}: Completed immigrant admin service '{service_name}'.")
        return dossier

    def return_to_origin(self, dossier_id: str, citizen: CitizenProfile, day: int) -> ResidencyDossier:
        dossier = self.dossiers[dossier_id]
        origin_country = self.world.get_country(citizen.origin_country_id)
        origin_city_id = next(iter(origin_country.cities.keys()))
        dossier.status = "returned_home"
        dossier.history.append(f"Day {day}: Returned to origin country {citizen.origin_country_id}.")
        self.archive.append(dossier.to_dict())
        citizen.current_country_id = citizen.origin_country_id
        citizen.current_city_id = origin_city_id
        return dossier

    def onward_migrate(
        self,
        old_dossier_id: str,
        citizen: CitizenProfile,
        third_country_id: str,
        third_city_id: str,
        new_residency_type: str,
        day: int,
        duration_days: int = 365,
    ) -> ResidencyDossier:
        old = self.dossiers[old_dossier_id]
        old.status = "onward_migrated"
        old.history.append(f"Day {day}: Onward migration to {third_city_id}, {third_country_id}.")
        self.archive.append(old.to_dict())
        return self.grant_residency(
            citizen=citizen,
            country_id=third_country_id,
            city_id=third_city_id,
            residency_type=new_residency_type,
            entry_day=day,
            duration_days=duration_days,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "dossiers": {k: v.to_dict() for k, v in self.dossiers.items()},
            "archive": list(self.archive),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], world: WorldCountriesAdapter) -> "ImmigrationSystem":
        sys = cls(world)
        sys._seq = int(data.get("seq", 1))
        sys.dossiers = {k: ResidencyDossier.from_dict(v) for k, v in data.get("dossiers", {}).items()}
        sys.archive = list(data.get("archive", []))
        return sys
