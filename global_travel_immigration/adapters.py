"""Adapters for global_world_countries/ and global_diplomacy/.

Designed to accept live objects or dicts from those sibling packages while
providing a self-contained fictional world atlas and bilateral diplomacy
fallback when run standalone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .models import to_decimal


@dataclass
class FictionalCity:
    city_id: str
    country_id: str
    name_en: str
    name_fa: str
    timezone_offset_hours: float
    timezone_name: str
    languages: List[str]
    currency: str
    avg_monthly_rent: Decimal
    avg_hotel_night: Decimal
    tourism_rating: float = 0.7
    job_openings: int = 120
    university_slots: int = 80
    population: int = 500_000
    housing_supply: int = 220_000
    housing_demand: int = 200_000
    labor_supply: int = 250_000
    economic_index: float = 0.75
    coordinates: tuple[float, float] = (0.0, 0.0)

    def __post_init__(self) -> None:
        self.avg_monthly_rent = to_decimal(self.avg_monthly_rent)
        self.avg_hotel_night = to_decimal(self.avg_hotel_night)

    def localized_name(self, locale: str = "en") -> str:
        return self.name_fa if locale.startswith("fa") else self.name_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_id": self.city_id,
            "country_id": self.country_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "timezone_offset_hours": self.timezone_offset_hours,
            "timezone_name": self.timezone_name,
            "languages": list(self.languages),
            "currency": self.currency,
            "avg_monthly_rent": str(self.avg_monthly_rent),
            "avg_hotel_night": str(self.avg_hotel_night),
            "tourism_rating": self.tourism_rating,
            "job_openings": self.job_openings,
            "university_slots": self.university_slots,
            "population": self.population,
            "housing_supply": self.housing_supply,
            "housing_demand": self.housing_demand,
            "labor_supply": self.labor_supply,
            "economic_index": self.economic_index,
            "coordinates": list(self.coordinates),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FictionalCity":
        coords = data.get("coordinates", [0.0, 0.0])
        return cls(
            city_id=str(data["city_id"]),
            country_id=str(data["country_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data.get("name_fa", data["name_en"])),
            timezone_offset_hours=float(data.get("timezone_offset_hours", 0.0)),
            timezone_name=str(data.get("timezone_name", "UTC")),
            languages=list(data.get("languages", ["en"])),
            currency=str(data.get("currency", "CRD")),
            avg_monthly_rent=to_decimal(data.get("avg_monthly_rent", "800.00")),
            avg_hotel_night=to_decimal(data.get("avg_hotel_night", "90.00")),
            tourism_rating=float(data.get("tourism_rating", 0.7)),
            job_openings=int(data.get("job_openings", 120)),
            university_slots=int(data.get("university_slots", 80)),
            population=int(data.get("population", 500_000)),
            housing_supply=int(data.get("housing_supply", 220_000)),
            housing_demand=int(data.get("housing_demand", 200_000)),
            labor_supply=int(data.get("labor_supply", 250_000)),
            economic_index=float(data.get("economic_index", 0.75)),
            coordinates=(float(coords[0]), float(coords[1])),
        )


@dataclass
class FictionalCountry:
    country_id: str
    name_en: str
    name_fa: str
    primary_language: str
    languages: List[str]
    currency: str
    exchange_rate_to_crd: Decimal
    timezone_offset_hours: float
    timezone_name: str
    economic_index: float = 0.75
    cities: Dict[str, FictionalCity] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.exchange_rate_to_crd = to_decimal(self.exchange_rate_to_crd, "0.0001")

    def localized_name(self, locale: str = "en") -> str:
        return self.name_fa if locale.startswith("fa") else self.name_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "country_id": self.country_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "primary_language": self.primary_language,
            "languages": list(self.languages),
            "currency": self.currency,
            "exchange_rate_to_crd": str(self.exchange_rate_to_crd),
            "timezone_offset_hours": self.timezone_offset_hours,
            "timezone_name": self.timezone_name,
            "economic_index": self.economic_index,
            "cities": {k: v.to_dict() for k, v in self.cities.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FictionalCountry":
        cities = {
            k: FictionalCity.from_dict(v)
            for k, v in data.get("cities", {}).items()
        }
        return cls(
            country_id=str(data["country_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data.get("name_fa", data["name_en"])),
            primary_language=str(data.get("primary_language", "en")),
            languages=list(data.get("languages", ["en"])),
            currency=str(data.get("currency", "CRD")),
            exchange_rate_to_crd=to_decimal(data.get("exchange_rate_to_crd", "1.0000"), "0.0001"),
            timezone_offset_hours=float(data.get("timezone_offset_hours", 0.0)),
            timezone_name=str(data.get("timezone_name", "UTC")),
            economic_index=float(data.get("economic_index", 0.75)),
            cities=cities,
        )


@dataclass
class BilateralAgreement:
    origin_country_id: str
    destination_country_id: str
    travel_ease_modifier: float = 0.0  # -0.50 (strict) to +0.50 (friendly)
    fee_discount_rate: Decimal = field(default_factory=lambda: Decimal("0.00"))
    student_exchange: bool = False
    labor_exchange: bool = False
    transit_exempt: bool = False

    def __post_init__(self) -> None:
        self.fee_discount_rate = to_decimal(self.fee_discount_rate, "0.01")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "origin_country_id": self.origin_country_id,
            "destination_country_id": self.destination_country_id,
            "travel_ease_modifier": self.travel_ease_modifier,
            "fee_discount_rate": str(self.fee_discount_rate),
            "student_exchange": self.student_exchange,
            "labor_exchange": self.labor_exchange,
            "transit_exempt": self.transit_exempt,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BilateralAgreement":
        return cls(
            origin_country_id=str(data["origin_country_id"]),
            destination_country_id=str(data["destination_country_id"]),
            travel_ease_modifier=float(data.get("travel_ease_modifier", 0.0)),
            fee_discount_rate=to_decimal(data.get("fee_discount_rate", "0.00")),
            student_exchange=bool(data.get("student_exchange", False)),
            labor_exchange=bool(data.get("labor_exchange", False)),
            transit_exempt=bool(data.get("transit_exempt", False)),
        )


class WorldCountriesAdapter:
    """Adapter compatible with ``global_world_countries/`` registries."""

    def __init__(self, countries: Optional[Dict[str, FictionalCountry]] = None) -> None:
        self.countries: Dict[str, FictionalCountry] = (
            countries if countries is not None else self._build_default_world()
        )

    @staticmethod
    def _build_default_world() -> Dict[str, FictionalCountry]:
        aurelia = FictionalCountry(
            country_id="AUR",
            name_en="Aurelia Republic",
            name_fa="جمهوری اورلیا",
            primary_language="en",
            languages=["en", "fa"],
            currency="AUR",
            exchange_rate_to_crd=Decimal("1.0000"),
            timezone_offset_hours=0.0,
            timezone_name="AST (UTC+0)",
            economic_index=0.68,
            cities={
                "aur_sol": FictionalCity(
                    city_id="aur_sol",
                    country_id="AUR",
                    name_en="Solhaven",
                    name_fa="سول‌هیون",
                    timezone_offset_hours=0.0,
                    timezone_name="AST (UTC+0)",
                    languages=["en", "fa"],
                    currency="AUR",
                    avg_monthly_rent=Decimal("750.00"),
                    avg_hotel_night=Decimal("85.00"),
                    tourism_rating=0.72,
                    job_openings=95,
                    university_slots=70,
                    population=420_000,
                    housing_supply=185_000,
                    housing_demand=170_000,
                    labor_supply=210_000,
                    economic_index=0.68,
                    coordinates=(35.0, 10.0),
                ),
            },
        )
        veridia = FictionalCountry(
            country_id="VER",
            name_en="Veridia Federation",
            name_fa="فدراسیون وریدیا",
            primary_language="en",
            languages=["en", "fa"],
            currency="VRD",
            exchange_rate_to_crd=Decimal("1.2000"),
            timezone_offset_hours=2.0,
            timezone_name="VST (UTC+2)",
            economic_index=0.88,
            cities={
                "ver_nov": FictionalCity(
                    city_id="ver_nov",
                    country_id="VER",
                    name_en="Novapolis",
                    name_fa="نوواپولیس",
                    timezone_offset_hours=2.0,
                    timezone_name="VST (UTC+2)",
                    languages=["en", "fa"],
                    currency="VRD",
                    avg_monthly_rent=Decimal("1250.00"),
                    avg_hotel_night=Decimal("140.00"),
                    tourism_rating=0.90,
                    job_openings=260,
                    university_slots=160,
                    population=980_000,
                    housing_supply=410_000,
                    housing_demand=390_000,
                    labor_supply=480_000,
                    economic_index=0.88,
                    coordinates=(46.5, 24.0),
                ),
            },
        )
        parsina = FictionalCountry(
            country_id="PRS",
            name_en="Parsina Commonwealth",
            name_fa="مشترک‌المنافع پارسینا",
            primary_language="fa",
            languages=["fa", "en"],
            currency="PRN",
            exchange_rate_to_crd=Decimal("0.9000"),
            timezone_offset_hours=3.5,
            timezone_name="PST (UTC+3:30)",
            economic_index=0.74,
            cities={
                "prs_mehr": FictionalCity(
                    city_id="prs_mehr",
                    country_id="PRS",
                    name_en="Mehrshahr",
                    name_fa="مهرشهر",
                    timezone_offset_hours=3.5,
                    timezone_name="PST (UTC+3:30)",
                    languages=["fa", "en"],
                    currency="PRN",
                    avg_monthly_rent=Decimal("680.00"),
                    avg_hotel_night=Decimal("78.00"),
                    tourism_rating=0.86,
                    job_openings=140,
                    university_slots=130,
                    population=640_000,
                    housing_supply=280_000,
                    housing_demand=255_000,
                    labor_supply=310_000,
                    economic_index=0.74,
                    coordinates=(32.5, 51.4),
                ),
            },
        )
        nordis = FictionalCountry(
            country_id="NRD",
            name_en="Nordis Maritime Union",
            name_fa="اتحادیه دریایی نوردیس",
            primary_language="en",
            languages=["en"],
            currency="NRK",
            exchange_rate_to_crd=Decimal("1.1000"),
            timezone_offset_hours=-3.0,
            timezone_name="NST (UTC-3)",
            economic_index=0.82,
            cities={
                "nrd_fjord": FictionalCity(
                    city_id="nrd_fjord",
                    country_id="NRD",
                    name_en="Fjordport",
                    name_fa="فیوردپورت",
                    timezone_offset_hours=-3.0,
                    timezone_name="NST (UTC-3)",
                    languages=["en"],
                    currency="NRK",
                    avg_monthly_rent=Decimal("1080.00"),
                    avg_hotel_night=Decimal("120.00"),
                    tourism_rating=0.82,
                    job_openings=190,
                    university_slots=110,
                    population=530_000,
                    housing_supply=230_000,
                    housing_demand=215_000,
                    labor_supply=270_000,
                    economic_index=0.82,
                    coordinates=(54.0, -18.0),
                ),
            },
        )
        return {c.country_id: c for c in (aurelia, veridia, parsina, nordis)}

    @classmethod
    def from_external_registry(cls, external_countries: Mapping[str, Any]) -> "WorldCountriesAdapter":
        """Adapt a ``global_world_countries/`` dictionary or object mapping."""
        adapted: Dict[str, FictionalCountry] = {}
        for cid, raw in external_countries.items():
            if isinstance(raw, FictionalCountry):
                adapted[cid] = raw
            elif isinstance(raw, Mapping):
                adapted[cid] = FictionalCountry.from_dict(raw)
        return cls(adapted if adapted else None)

    def get_country(self, country_id: str) -> FictionalCountry:
        if country_id not in self.countries:
            raise KeyError(f"Unknown fictional country_id: {country_id}")
        return self.countries[country_id]

    def get_city(self, city_id: str) -> FictionalCity:
        for country in self.countries.values():
            if city_id in country.cities:
                return country.cities[city_id]
        raise KeyError(f"Unknown fictional city_id: {city_id}")

    def search_destinations(self, query: str, locale: str = "en") -> List[Dict[str, Any]]:
        q = query.strip().lower()
        results: List[Dict[str, Any]] = []
        for country in self.countries.values():
            for city in country.cities.values():
                haystack = " ".join([
                    country.country_id,
                    country.name_en,
                    country.name_fa,
                    city.city_id,
                    city.name_en,
                    city.name_fa,
                ]).lower()
                if not q or q in haystack:
                    results.append({
                        "country_id": country.country_id,
                        "country_name": country.localized_name(locale),
                        "city_id": city.city_id,
                        "city_name": city.localized_name(locale),
                        "currency": city.currency,
                        "timezone_name": city.timezone_name,
                        "languages": list(city.languages),
                        "avg_hotel_night": str(city.avg_hotel_night),
                        "avg_monthly_rent": str(city.avg_monthly_rent),
                        "tourism_rating": city.tourism_rating,
                    })
        return results

    def local_time_for_city(self, city_id: str, utc_dt: Optional[datetime] = None) -> Dict[str, Any]:
        city = self.get_city(city_id)
        base = utc_dt or datetime.now(timezone.utc)
        if base.tzinfo is None:
            base = base.replace(tzinfo=timezone.utc)
        offset = timedelta(hours=city.timezone_offset_hours)
        local_dt = base.astimezone(timezone(offset))
        return {
            "city_id": city.city_id,
            "timezone_name": city.timezone_name,
            "offset_hours": city.timezone_offset_hours,
            "local_iso": local_dt.replace(microsecond=0).isoformat(),
            "local_display": local_dt.strftime("%Y-%m-%d %H:%M"),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"countries": {k: v.to_dict() for k, v in self.countries.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorldCountriesAdapter":
        countries = {
            k: FictionalCountry.from_dict(v)
            for k, v in data.get("countries", {}).items()
        }
        return cls(countries)


class DiplomacyAdapter:
    """Adapter compatible with ``global_diplomacy/`` bilateral agreements."""

    def __init__(self, agreements: Optional[Dict[str, BilateralAgreement]] = None) -> None:
        self.agreements: Dict[str, BilateralAgreement] = (
            agreements if agreements is not None else self._build_default_agreements()
        )

    @staticmethod
    def _key(origin_id: str, destination_id: str) -> str:
        return f"{origin_id}->{destination_id}"

    @classmethod
    def _build_default_agreements(cls) -> Dict[str, BilateralAgreement]:
        items = [
            BilateralAgreement("AUR", "VER", 0.25, Decimal("0.20"), True, True, True),
            BilateralAgreement("VER", "AUR", 0.25, Decimal("0.20"), True, True, True),
            BilateralAgreement("AUR", "PRS", 0.30, Decimal("0.25"), True, True, True),
            BilateralAgreement("PRS", "AUR", 0.30, Decimal("0.25"), True, True, True),
            BilateralAgreement("PRS", "VER", 0.15, Decimal("0.10"), True, False, False),
            BilateralAgreement("VER", "PRS", 0.15, Decimal("0.10"), True, False, False),
            BilateralAgreement("AUR", "NRD", 0.10, Decimal("0.10"), False, True, False),
            BilateralAgreement("NRD", "VER", 0.20, Decimal("0.15"), True, True, True),
            BilateralAgreement("VER", "NRD", 0.20, Decimal("0.15"), True, True, True),
        ]
        return {cls._key(a.origin_country_id, a.destination_country_id): a for a in items}

    def get_agreement(self, origin_id: str, destination_id: str) -> BilateralAgreement:
        key = self._key(origin_id, destination_id)
        if key in self.agreements:
            return self.agreements[key]
        return BilateralAgreement(origin_id, destination_id, 0.0, Decimal("0.00"), False, False, False)

    def set_agreement(self, agreement: BilateralAgreement) -> None:
        self.agreements[self._key(agreement.origin_country_id, agreement.destination_country_id)] = agreement

    def travel_ease_modifier(self, origin_id: str, destination_id: str) -> float:
        return self.get_agreement(origin_id, destination_id).travel_ease_modifier

    def has_student_exchange(self, origin_id: str, destination_id: str) -> bool:
        return self.get_agreement(origin_id, destination_id).student_exchange

    def has_labor_exchange(self, origin_id: str, destination_id: str) -> bool:
        return self.get_agreement(origin_id, destination_id).labor_exchange

    def to_dict(self) -> Dict[str, Any]:
        return {"agreements": {k: v.to_dict() for k, v in self.agreements.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomacyAdapter":
        agreements = {
            k: BilateralAgreement.from_dict(v)
            for k, v in data.get("agreements", {}).items()
        }
        return cls(agreements)
