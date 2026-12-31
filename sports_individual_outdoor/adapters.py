"""Adapter hooks connecting sports_individual_outdoor to sibling modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Protocol

from .core import BilingualText, money, fmt_money


class InfrastructureAdapter(Protocol):
    """Hook interface for sports_infrastructure/ venue metadata & availability."""

    def get_venue_region(self, venue_id: str) -> str: ...
    def is_venue_operational(self, venue_id: str) -> bool: ...
    def register_usage(self, venue_id: str, guests: int) -> None: ...


class AthleteDevAdapter(Protocol):
    """Hook interface for sports_athlete_dev/ skill progression & stamina."""

    def award_skill_xp(self, character_id: str, skill_name: str, xp: int) -> Dict[str, Any]: ...
    def record_match_result(self, character_id: str, discipline_id: str, won: bool) -> None: ...


class WeatherTimeAdapter(Protocol):
    """Hook interface for geography/weather & game clock."""

    def get_weather(self, region_id: str) -> str: ...
    def get_current_season(self) -> str: ...
    def get_current_hour(self) -> int: ...


class TourismAdapter(Protocol):
    """Hook interface for cultural tourism bundles & visitor demand."""

    def get_bundle_discount(self, bundle_id: str) -> Decimal: ...
    def register_tourist_activity(
        self,
        bundle_id: str,
        activity_id: str,
        region_id: str,
        visitors: int,
        revenue: Decimal,
    ) -> Dict[str, Any]: ...


@dataclass
class DefaultInfrastructureAdapter:
    """In-memory default adapter for sports_infrastructure/."""

    venue_regions: Dict[str, str] = field(default_factory=dict)
    venue_open: Dict[str, bool] = field(default_factory=dict)
    usage_log: List[Dict[str, Any]] = field(default_factory=list)

    def get_venue_region(self, venue_id: str) -> str:
        return self.venue_regions.get(venue_id, "paradise_central")

    def is_venue_operational(self, venue_id: str) -> bool:
        return self.venue_open.get(venue_id, True)

    def register_usage(self, venue_id: str, guests: int) -> None:
        self.usage_log.append({"venue_id": venue_id, "guests": guests})

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venue_regions": dict(self.venue_regions),
            "venue_open": dict(self.venue_open),
            "usage_log": list(self.usage_log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DefaultInfrastructureAdapter":
        return cls(
            venue_regions=dict(data.get("venue_regions", {})),
            venue_open=dict(data.get("venue_open", {})),
            usage_log=list(data.get("usage_log", [])),
        )


@dataclass
class DefaultAthleteDevAdapter:
    """In-memory default adapter for sports_athlete_dev/."""

    xp_events: List[Dict[str, Any]] = field(default_factory=list)
    match_records: List[Dict[str, Any]] = field(default_factory=list)

    def award_skill_xp(self, character_id: str, skill_name: str, xp: int) -> Dict[str, Any]:
        event = {"character_id": character_id, "skill": skill_name, "xp": xp}
        self.xp_events.append(event)
        return event

    def record_match_result(self, character_id: str, discipline_id: str, won: bool) -> None:
        self.match_records.append(
            {"character_id": character_id, "discipline_id": discipline_id, "won": won}
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "xp_events": list(self.xp_events),
            "match_records": list(self.match_records),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DefaultAthleteDevAdapter":
        return cls(
            xp_events=list(data.get("xp_events", [])),
            match_records=list(data.get("match_records", [])),
        )


@dataclass
class DefaultWeatherTimeAdapter:
    """In-memory default adapter for geography/weather and time."""

    region_weather: Dict[str, str] = field(
        default_factory=lambda: {
            "paradise_central": "clear",
            "emerald_coast": "clear",
            "silver_peaks": "clear",
            "golden_valley": "clear",
            "sunset_circuit": "clear",
        }
    )
    current_season: str = "spring"
    current_hour: int = 10

    def get_weather(self, region_id: str) -> str:
        return self.region_weather.get(region_id, "clear")

    def set_weather(self, region_id: str, condition: str) -> None:
        self.region_weather[region_id] = condition

    def get_current_season(self) -> str:
        return self.current_season

    def get_current_hour(self) -> int:
        return self.current_hour

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region_weather": dict(self.region_weather),
            "current_season": self.current_season,
            "current_hour": self.current_hour,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DefaultWeatherTimeAdapter":
        return cls(
            region_weather=dict(data.get("region_weather", {})),
            current_season=str(data.get("current_season", "spring")),
            current_hour=int(data.get("current_hour", 10)),
        )


@dataclass
class TourismBundle:
    """Cultural tourism bundle connecting outdoor sports to regional packages."""

    bundle_id: str
    title: BilingualText
    region_id: str
    included_categories: List[str]
    base_price: Decimal
    discount_rate: Decimal  # e.g. 0.15 for 15%

    def __post_init__(self) -> None:
        self.base_price = money(self.base_price)
        self.discount_rate = Decimal(str(self.discount_rate))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bundle_id": self.bundle_id,
            "title": self.title.to_dict(),
            "region_id": self.region_id,
            "included_categories": list(self.included_categories),
            "base_price": fmt_money(self.base_price),
            "discount_rate": str(self.discount_rate),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TourismBundle":
        return cls(
            bundle_id=str(data["bundle_id"]),
            title=BilingualText.from_dict(data["title"]),
            region_id=str(data["region_id"]),
            included_categories=[str(c) for c in data["included_categories"]],
            base_price=money(data["base_price"]),
            discount_rate=Decimal(str(data["discount_rate"])),
        )


@dataclass
class DefaultTourismAdapter:
    """In-memory default adapter for cultural tourism bundles."""

    bundles: Dict[str, TourismBundle] = field(default_factory=dict)
    bookings: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.bundles:
            self.bundles = {
                "eco_coast_day": TourismBundle(
                    bundle_id="eco_coast_day",
                    title=BilingualText(
                        en="Emerald Coast Water & Eco Pass",
                        fa="بسته گردشگری دریایی و اکوتوریسم ساحل زمرد",
                    ),
                    region_id="emerald_coast",
                    included_categories=["water", "mountain"],
                    base_price=money("120.00"),
                    discount_rate=Decimal("0.15"),
                ),
                "valley_heritage_ride": TourismBundle(
                    bundle_id="valley_heritage_ride",
                    title=BilingualText(
                        en="Golden Valley Equestrian & Heritage Trail",
                        fa="تور سوارکاری و میراث فرهنگی دره طلایی",
                    ),
                    region_id="golden_valley",
                    included_categories=["equestrian", "mountain"],
                    base_price=money("140.00"),
                    discount_rate=Decimal("0.10"),
                ),
                "peaks_adventure_pass": TourismBundle(
                    bundle_id="peaks_adventure_pass",
                    title=BilingualText(
                        en="Silver Peaks Mountain Adventure Bundle",
                        fa="بسته ماجراجویی کوهستان قله‌های نقره‌ای",
                    ),
                    region_id="silver_peaks",
                    included_categories=["mountain", "recreation"],
                    base_price=money("160.00"),
                    discount_rate=Decimal("0.12"),
                ),
            }

    def get_bundle_discount(self, bundle_id: str) -> Decimal:
        bundle = self.bundles.get(bundle_id)
        return bundle.discount_rate if bundle else Decimal("0.00")

    def register_tourist_activity(
        self,
        bundle_id: str,
        activity_id: str,
        region_id: str,
        visitors: int,
        revenue: Decimal,
    ) -> Dict[str, Any]:
        rec = {
            "bundle_id": bundle_id,
            "activity_id": activity_id,
            "region_id": region_id,
            "visitors": visitors,
            "revenue": fmt_money(money(revenue)),
        }
        self.bookings.append(rec)
        return rec

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bundles": {k: v.to_dict() for k, v in self.bundles.items()},
            "bookings": list(self.bookings),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DefaultTourismAdapter":
        return cls(
            bundles={
                k: TourismBundle.from_dict(v)
                for k, v in data.get("bundles", {}).items()
            },
            bookings=list(data.get("bookings", [])),
        )
