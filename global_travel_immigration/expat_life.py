"""Section E: Life in Destination Country (Expat Settlement & Integration)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal


@dataclass
class ExpatLifeProfile:
    citizen_id: str
    city_id: str
    country_id: str
    orientation_completed: bool = False
    bank_account_opened: bool = False
    transit_pass_active: bool = False
    housing_address: Optional[str] = None
    monthly_rent: Decimal = field(default_factory=lambda: Decimal("0.00"))
    education_enrolled: Optional[str] = None
    current_job: Optional[str] = None
    language_level: int = 1
    social_groups: List[str] = field(default_factory=list)
    cultural_associations: List[str] = field(default_factory=list)
    community_events_attended: List[str] = field(default_factory=list)
    relationships: List[str] = field(default_factory=list)
    integration_events: List[str] = field(default_factory=list)
    services_used: List[str] = field(default_factory=list)
    cultural_adaptation_score: float = 15.0  # 0.0 to 100.0

    def __post_init__(self) -> None:
        self.monthly_rent = to_decimal(self.monthly_rent)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "citizen_id": self.citizen_id,
            "city_id": self.city_id,
            "country_id": self.country_id,
            "orientation_completed": self.orientation_completed,
            "bank_account_opened": self.bank_account_opened,
            "transit_pass_active": self.transit_pass_active,
            "housing_address": self.housing_address,
            "monthly_rent": dec_str(self.monthly_rent),
            "education_enrolled": self.education_enrolled,
            "current_job": self.current_job,
            "language_level": self.language_level,
            "social_groups": list(self.social_groups),
            "cultural_associations": list(self.cultural_associations),
            "community_events_attended": list(self.community_events_attended),
            "relationships": list(self.relationships),
            "integration_events": list(self.integration_events),
            "services_used": list(self.services_used),
            "cultural_adaptation_score": round(self.cultural_adaptation_score, 2),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ExpatLifeProfile":
        return cls(
            citizen_id=str(data["citizen_id"]),
            city_id=str(data["city_id"]),
            country_id=str(data["country_id"]),
            orientation_completed=bool(data.get("orientation_completed", False)),
            bank_account_opened=bool(data.get("bank_account_opened", False)),
            transit_pass_active=bool(data.get("transit_pass_active", False)),
            housing_address=data.get("housing_address"),
            monthly_rent=to_decimal(data.get("monthly_rent", "0.00")),
            education_enrolled=data.get("education_enrolled"),
            current_job=data.get("current_job"),
            language_level=int(data.get("language_level", 1)),
            social_groups=list(data.get("social_groups", [])),
            cultural_associations=list(data.get("cultural_associations", [])),
            community_events_attended=list(data.get("community_events_attended", [])),
            relationships=list(data.get("relationships", [])),
            integration_events=list(data.get("integration_events", [])),
            services_used=list(data.get("services_used", [])),
            cultural_adaptation_score=float(data.get("cultural_adaptation_score", 15.0)),
        )


class ExpatLifeSystem:
    """Foreign citizen services, settlement, housing, banking, transit, and integration."""

    def __init__(self, world: WorldCountriesAdapter) -> None:
        self.world = world
        self.profiles: Dict[str, ExpatLifeProfile] = {}

    def _bump(self, profile: ExpatLifeProfile, delta: float) -> None:
        profile.cultural_adaptation_score = min(100.0, max(0.0, profile.cultural_adaptation_score + delta))

    def onboard_citizen(self, citizen: CitizenProfile, city_id: str) -> ExpatLifeProfile:
        city = self.world.get_city(city_id)
        profile = ExpatLifeProfile(
            citizen_id=citizen.citizen_id,
            city_id=city_id,
            country_id=city.country_id,
            services_used=["foreign_citizen_service_center"],
        )
        self.profiles[citizen.citizen_id] = profile
        return profile

    def get_profile(self, citizen_id: str) -> ExpatLifeProfile:
        if citizen_id not in self.profiles:
            raise KeyError(f"No expat life profile for citizen_id={citizen_id}")
        return self.profiles[citizen_id]

    def complete_orientation(self, citizen_id: str) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.orientation_completed = True
        if "settlement_orientation" not in p.services_used:
            p.services_used.append("settlement_orientation")
        self._bump(p, 10.0)
        p.integration_events.append("Completed newcomer settlement orientation.")
        return p

    def search_housing(self, city_id: str, max_rent: Optional[Decimal] = None) -> List[Dict[str, Any]]:
        city = self.world.get_city(city_id)
        options = [
            {"title": "Central Courtyard Studio", "address": f"14 Harbor Ave, {city.name_en}", "monthly_rent": dec_str(city.avg_monthly_rent * Decimal("0.85"))},
            {"title": "Parkside One-Bedroom", "address": f"88 Meadow Blvd, {city.name_en}", "monthly_rent": dec_str(city.avg_monthly_rent)},
            {"title": "Riverside Family Flat", "address": f"205 Canal Walk, {city.name_en}", "monthly_rent": dec_str(city.avg_monthly_rent * Decimal("1.35"))},
        ]
        if max_rent is not None:
            cap = to_decimal(max_rent)
            options = [o for o in options if Decimal(o["monthly_rent"]) <= cap]
        return options

    def lease_housing(self, citizen_id: str, address: str, monthly_rent: Decimal) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.housing_address = address
        p.monthly_rent = to_decimal(monthly_rent)
        self._bump(p, 8.0)
        return p

    def open_bank_account(self, citizen_id: str, bank_name: str = "Civic Global Bank") -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.bank_account_opened = True
        if f"banking:{bank_name}" not in p.services_used:
            p.services_used.append(f"banking:{bank_name}")
        self._bump(p, 5.0)
        return p

    def activate_transit_pass(
        self,
        citizen: CitizenProfile,
        monthly_cost: Decimal = Decimal("45.00"),
    ) -> ExpatLifeProfile:
        p = self.get_profile(citizen.citizen_id)
        cost = to_decimal(monthly_cost)
        if citizen.funds < cost:
            raise ValueError(f"Insufficient funds for transit pass ({cost})")
        citizen.funds = to_decimal(citizen.funds - cost)
        p.transit_pass_active = True
        self._bump(p, 4.0)
        return p

    def attend_language_training(
        self,
        citizen: CitizenProfile,
        target_language: str,
        tuition: Decimal = Decimal("120.00"),
    ) -> ExpatLifeProfile:
        p = self.get_profile(citizen.citizen_id)
        fee = to_decimal(tuition)
        if citizen.funds < fee:
            raise ValueError(f"Insufficient funds for language course ({fee})")
        citizen.funds = to_decimal(citizen.funds - fee)
        p.language_level = min(5, p.language_level + 1)
        if target_language not in citizen.languages:
            citizen.languages.append(target_language)
        self._bump(p, 12.0)
        p.integration_events.append(f"Advanced language '{target_language}' to level {p.language_level}.")
        return p

    def join_social_group(self, citizen_id: str, group_name: str) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        if group_name not in p.social_groups:
            p.social_groups.append(group_name)
            self._bump(p, 6.0)
        return p

    def join_cultural_association(self, citizen_id: str, association_name: str) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        if association_name not in p.cultural_associations:
            p.cultural_associations.append(association_name)
            self._bump(p, 7.0)
        return p

    def attend_community_event(
        self,
        citizen_id: str,
        event_name: str,
        new_contact: Optional[str] = None,
    ) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.community_events_attended.append(event_name)
        if new_contact and new_contact not in p.relationships:
            p.relationships.append(new_contact)
        self._bump(p, 6.0)
        p.integration_events.append(f"Attended community event '{event_name}'.")
        return p

    def enroll_local_education(self, citizen_id: str, program_name: str) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.education_enrolled = program_name
        self._bump(p, 5.0)
        return p

    def record_local_job(self, citizen_id: str, role_title: str) -> ExpatLifeProfile:
        p = self.get_profile(citizen_id)
        p.current_job = role_title
        self._bump(p, 10.0)
        p.integration_events.append(f"Secured local employment as {role_title}.")
        return p

    def to_dict(self) -> Dict[str, Any]:
        return {"profiles": {k: v.to_dict() for k, v in self.profiles.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], world: WorldCountriesAdapter) -> "ExpatLifeSystem":
        sys = cls(world)
        sys.profiles = {k: ExpatLifeProfile.from_dict(v) for k, v in data.get("profiles", {}).items()}
        return sys
