"""Section F — Cultural Tourism: routes, tours, Decimal packages, lodging bundles & transit links."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .models import LocalizedText, d_to_str, money


@dataclass(slots=True)
class TourismRoute:
    """Curated cultural tourism route connecting cities, venues, and events."""

    route_id: str
    name: LocalizedText
    route_type: str  # museum_tour | music_tour | art_tour | festival_travel | cross_country
    stops: list[str]
    transit_links: list[str]
    guide_service: str
    cross_country: bool = False
    base_fare: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.base_fare = money(self.base_fare)

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "name": self.name.to_dict(),
            "route_type": self.route_type,
            "stops": list(self.stops),
            "transit_links": list(self.transit_links),
            "guide_service": self.guide_service,
            "cross_country": self.cross_country,
            "base_fare": d_to_str(self.base_fare),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TourismRoute":
        return cls(
            route_id=data["route_id"],
            name=LocalizedText.from_dict(data["name"]),
            route_type=data["route_type"],
            stops=list(data.get("stops", [])),
            transit_links=list(data.get("transit_links", [])),
            guide_service=data.get("guide_service", ""),
            cross_country=bool(data.get("cross_country", False)),
            base_fare=money(data.get("base_fare", "0.00")),
        )


@dataclass(slots=True)
class TourismPackage:
    """Decimal-priced tourism package bundling ticket, lodging, guide, and transit."""

    package_id: str
    title: LocalizedText
    festival_id: str
    route_id: str
    ticket_price: Decimal
    lodging_price: Decimal
    guide_fee: Decimal
    transit_fee: Decimal
    bundle_discount: Decimal = Decimal("0.00")
    bookings_sold: int = 0
    highlights: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.ticket_price = money(self.ticket_price)
        self.lodging_price = money(self.lodging_price)
        self.guide_fee = money(self.guide_fee)
        self.transit_fee = money(self.transit_fee)
        self.bundle_discount = money(self.bundle_discount)

    @property
    def total_price(self) -> Decimal:
        raw = self.ticket_price + self.lodging_price + self.guide_fee + self.transit_fee - self.bundle_discount
        return max(Decimal("0.00"), money(raw))

    @property
    def total_revenue(self) -> Decimal:
        return money(self.total_price * Decimal(self.bookings_sold))

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "title": self.title.to_dict(),
            "festival_id": self.festival_id,
            "route_id": self.route_id,
            "ticket_price": d_to_str(self.ticket_price),
            "lodging_price": d_to_str(self.lodging_price),
            "guide_fee": d_to_str(self.guide_fee),
            "transit_fee": d_to_str(self.transit_fee),
            "bundle_discount": d_to_str(self.bundle_discount),
            "total_price": d_to_str(self.total_price),
            "bookings_sold": self.bookings_sold,
            "highlights": list(self.highlights),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TourismPackage":
        return cls(
            package_id=data["package_id"],
            title=LocalizedText.from_dict(data["title"]),
            festival_id=data["festival_id"],
            route_id=data["route_id"],
            ticket_price=money(data.get("ticket_price", "0.00")),
            lodging_price=money(data.get("lodging_price", "0.00")),
            guide_fee=money(data.get("guide_fee", "0.00")),
            transit_fee=money(data.get("transit_fee", "0.00")),
            bundle_discount=money(data.get("bundle_discount", "0.00")),
            bookings_sold=int(data.get("bookings_sold", 0)),
            highlights=list(data.get("highlights", [])),
        )


class CulturalTourismEngine:
    """Manages cultural tourism routes, guided tours, bundles, and cross-country links."""

    def __init__(self) -> None:
        self.routes: dict[str, TourismRoute] = {}
        self.packages: dict[str, TourismPackage] = {}
        self.cross_country_links: list[dict[str, str]] = []

    def add_route(self, route: TourismRoute) -> TourismRoute:
        self.routes[route.route_id] = route
        return route

    def add_package(self, pkg: TourismPackage) -> TourismPackage:
        self.packages[pkg.package_id] = pkg
        return pkg

    def book_package(self, package_id: str, quantity: int = 1) -> Decimal:
        if package_id not in self.packages:
            raise KeyError(f"Unknown tourism package: {package_id}")
        if quantity <= 0:
            raise ValueError("Booking quantity must be positive.")
        pkg = self.packages[package_id]
        pkg.bookings_sold += quantity
        return money(pkg.total_price * Decimal(quantity))

    def connect_cross_country_event(self, origin_country: str, event_id: str, rail_or_air_corridor: str) -> None:
        self.cross_country_links.append(
            {
                "origin_country": origin_country,
                "event_id": event_id,
                "corridor": rail_or_air_corridor,
            }
        )

    def total_tourism_revenue(self) -> Decimal:
        return money(sum((p.total_revenue for p in self.packages.values()), Decimal("0.00")))

    def total_bookings(self) -> int:
        return sum(p.bookings_sold for p in self.packages.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "routes": {k: v.to_dict() for k, v in self.routes.items()},
            "packages": {k: v.to_dict() for k, v in self.packages.items()},
            "cross_country_links": list(self.cross_country_links),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CulturalTourismEngine":
        eng = cls()
        for rid, rdata in data.get("routes", {}).items():
            eng.routes[rid] = TourismRoute.from_dict(rdata)
        for pid, pdata in data.get("packages", {}).items():
            eng.packages[pid] = TourismPackage.from_dict(pdata)
        eng.cross_country_links = list(data.get("cross_country_links", []))
        return eng
