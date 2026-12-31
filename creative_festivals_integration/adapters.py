"""Clean typed adapter bridges linking Creative Civilization Packages 01–05.

Packages bridged:
- Package 01: `cultural_infrastructure`
- Package 02: `music_industry`
- Package 03: `film_theatre_media`
- Package 04: `game_dev_digital_entertainment`
- Package 05: `visual_arts_fashion_creative`

Each adapter exposes a stable typed contract that can either wrap a live
Package 01–05 runtime instance when present in the repository OR operate with
built-in representative seed data so Package 06 runs cleanly standalone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable

from .models import money


@dataclass(slots=True)
class CulturalCenterRecord:
    center_id: str
    name: str
    city: str
    center_type: str
    capacity: int
    daily_rent: Decimal
    has_audio_guide: bool = True

    def __post_init__(self) -> None:
        self.daily_rent = money(self.daily_rent)

    def to_dict(self) -> dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name,
            "city": self.city,
            "center_type": self.center_type,
            "capacity": self.capacity,
            "daily_rent": str(self.daily_rent),
            "has_audio_guide": self.has_audio_guide,
        }


@dataclass(slots=True)
class CreativeWorkRecord:
    work_id: str
    title: str
    domain: str
    creator_id: str
    company_id: str | None
    revenue: Decimal
    release_date: str

    def __post_init__(self) -> None:
        self.revenue = money(self.revenue)

    def to_dict(self) -> dict[str, Any]:
        return {
            "work_id": self.work_id,
            "title": self.title,
            "domain": self.domain,
            "creator_id": self.creator_id,
            "company_id": self.company_id,
            "revenue": str(self.revenue),
            "release_date": self.release_date,
        }


@dataclass(slots=True)
class CreativeCompanyRecord:
    company_id: str
    name: str
    sector: str
    city: str
    employees: int
    annual_revenue: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        self.annual_revenue = money(self.annual_revenue)

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "sector": self.sector,
            "city": self.city,
            "employees": self.employees,
            "annual_revenue": str(self.annual_revenue),
            "active": self.active,
        }


@runtime_checkable
class PackageAdapterProtocol(Protocol):
    package_name: str

    def get_summary(self) -> dict[str, Any]: ...


@dataclass(slots=True)
class CulturalInfrastructureAdapter:
    """Adapter for Package 01: `cultural_infrastructure`."""

    package_name: str = "cultural_infrastructure"
    external_ref: Any | None = None
    centers: list[CulturalCenterRecord] = field(default_factory=list)
    education_programs: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.centers:
            self.centers = [
                CulturalCenterRecord("ctr_azadi_hall", "Azadi Symphony Hall", "Tehran", "concert_hall", 1800, Decimal("12000.00")),
                CulturalCenterRecord("ctr_pars_museum", "Pars Contemporary Museum", "Shiraz", "museum", 650, Decimal("6500.00")),
                CulturalCenterRecord("ctr_isfahan_theatre", "Zayandeh Performing Arts House", "Isfahan", "theatre", 900, Decimal("8200.00")),
                CulturalCenterRecord("ctr_tabriz_gallery", "Sahand Cultural Gallery", "Tabriz", "gallery", 400, Decimal("4200.00")),
                CulturalCenterRecord("ctr_paradise_expo", "Paradise Expo Pavilion", "Tehran", "expo_hall", 4500, Decimal("22000.00")),
            ]
        if not self.education_programs:
            self.education_programs = [
                "Conservatory Composition Diploma",
                "Film Directing & Cinematography Workshop",
                "Digital Game Narrative Lab",
                "Fine Arts Curatorial Fellowship",
            ]

    def total_capacity(self) -> int:
        return sum(c.capacity for c in self.centers)

    def get_center(self, center_id: str) -> CulturalCenterRecord | None:
        for center in self.centers:
            if center.center_id == center_id:
                return center
        return None

    def get_summary(self) -> dict[str, Any]:
        return {
            "package": self.package_name,
            "cultural_centers": len(self.centers),
            "venues": len(self.centers),
            "total_capacity": self.total_capacity(),
            "education_programs": len(self.education_programs),
            "connected_external": self.external_ref is not None,
        }


@dataclass(slots=True)
class MusicIndustryAdapter:
    """Adapter for Package 02: `music_industry`."""

    package_name: str = "music_industry"
    external_ref: Any | None = None
    studios: list[CreativeCompanyRecord] = field(default_factory=list)
    works: list[CreativeWorkRecord] = field(default_factory=list)
    radio_channels: list[str] = field(default_factory=list)
    podcasts: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.studios:
            self.studios = [
                CreativeCompanyRecord("mus_studio_01", "Dastgah Sound Labs", "Tehran", "music_studio", 18, Decimal("185000.00")),
                CreativeCompanyRecord("mus_studio_02", "Caspian Echo Records", "Rasht", "record_label", 14, Decimal("142000.00")),
                CreativeCompanyRecord("mus_studio_03", "Silk Road Acoustics", "Shiraz", "music_studio", 11, Decimal("98000.00")),
            ]
        if not self.works:
            self.works = [
                CreativeWorkRecord("wrk_mus_01", "Echoes of Zagros", "music", "art_01", "mus_studio_01", Decimal("48000.00"), "2026-03-15"),
                CreativeWorkRecord("wrk_mus_02", "Nocturne in Isfahan", "music", "art_02", "mus_studio_02", Decimal("36500.00"), "2026-06-20"),
                CreativeWorkRecord("wrk_mus_03", "Dawn over Damavand", "music", "art_01", "mus_studio_03", Decimal("29400.00"), "2026-09-10"),
            ]
        if not self.radio_channels:
            self.radio_channels = ["Radio Farhang Live", "Paradise FM Acoustics"]
        if not self.podcasts:
            self.podcasts = ["Behind the Score", "Soundscapes of Cities"]

    def total_revenue(self) -> Decimal:
        return money(sum((w.revenue for w in self.works), Decimal("0.00")) + sum((s.annual_revenue for s in self.studios), Decimal("0.00")))

    def get_summary(self) -> dict[str, Any]:
        return {
            "package": self.package_name,
            "studios": len(self.studios),
            "works": len(self.works),
            "radio_channels": len(self.radio_channels),
            "podcasts": len(self.podcasts),
            "art_jobs": sum(s.employees for s in self.studios),
            "revenue": str(self.total_revenue()),
            "connected_external": self.external_ref is not None,
        }


@dataclass(slots=True)
class FilmTheatreMediaAdapter:
    """Adapter for Package 03: `film_theatre_media`."""

    package_name: str = "film_theatre_media"
    external_ref: Any | None = None
    companies: list[CreativeCompanyRecord] = field(default_factory=list)
    works: list[CreativeWorkRecord] = field(default_factory=list)
    cinemas: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.companies:
            self.companies = [
                CreativeCompanyRecord("flm_co_01", "Kharazmi Pictures", "Tehran", "film_production", 34, Decimal("410000.00")),
                CreativeCompanyRecord("thr_co_01", "Chaharsu Stage Collective", "Isfahan", "theatre_company", 22, Decimal("165000.00")),
            ]
        if not self.works:
            self.works = [
                CreativeWorkRecord("wrk_flm_01", "Lanterns of Shiraz", "film", "art_03", "flm_co_01", Decimal("195000.00"), "2026-05-12"),
                CreativeWorkRecord("wrk_thr_01", "The Copper Weaver", "theatre", "art_04", "thr_co_01", Decimal("62000.00"), "2026-08-03"),
            ]
        if not self.cinemas:
            self.cinemas = ["Grand Paradise Cinema", "Arvand Arthouse Screen"]

    def total_revenue(self) -> Decimal:
        return money(sum((w.revenue for w in self.works), Decimal("0.00")) + sum((c.annual_revenue for c in self.companies), Decimal("0.00")))

    def get_summary(self) -> dict[str, Any]:
        return {
            "package": self.package_name,
            "production_companies": len(self.companies),
            "studios": 1,
            "cinemas": len(self.cinemas),
            "works": len(self.works),
            "art_jobs": sum(c.employees for c in self.companies),
            "revenue": str(self.total_revenue()),
            "connected_external": self.external_ref is not None,
        }


@dataclass(slots=True)
class GameDevDigitalEntertainmentAdapter:
    """Adapter for Package 04: `game_dev_digital_entertainment`."""

    package_name: str = "game_dev_digital_entertainment"
    external_ref: Any | None = None
    firms: list[CreativeCompanyRecord] = field(default_factory=list)
    works: list[CreativeWorkRecord] = field(default_factory=list)
    tech_partners: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.firms:
            self.firms = [
                CreativeCompanyRecord("gam_firm_01", "Simurgh Interactive", "Tehran", "game_studio", 28, Decimal("320000.00")),
                CreativeCompanyRecord("gam_firm_02", "Alborz XR Media", "Tabriz", "digital_entertainment", 16, Decimal("190000.00")),
            ]
        if not self.works:
            self.works = [
                CreativeWorkRecord("wrk_gam_01", "Chronicles of Persepolis", "game", "art_05", "gam_firm_01", Decimal("275000.00"), "2026-10-01"),
                CreativeWorkRecord("wrk_gam_02", "Windcatchers VR", "xr_experience", "art_05", "gam_firm_02", Decimal("88000.00"), "2026-11-12"),
            ]
        if not self.tech_partners:
            self.tech_partners = ["Paradise Cloud Compute", "Ziggurat Graphics SDK"]

    def total_revenue(self) -> Decimal:
        return money(sum((w.revenue for w in self.works), Decimal("0.00")) + sum((f.annual_revenue for f in self.firms), Decimal("0.00")))

    def get_summary(self) -> dict[str, Any]:
        return {
            "package": self.package_name,
            "digital_entertainment_firms": len(self.firms),
            "studios": len(self.firms),
            "works": len(self.works),
            "tech_partners": len(self.tech_partners),
            "art_jobs": sum(f.employees for f in self.firms),
            "revenue": str(self.total_revenue()),
            "connected_external": self.external_ref is not None,
        }


@dataclass(slots=True)
class VisualArtsFashionCreativeAdapter:
    """Adapter for Package 05: `visual_arts_fashion_creative`."""

    package_name: str = "visual_arts_fashion_creative"
    external_ref: Any | None = None
    companies: list[CreativeCompanyRecord] = field(default_factory=list)
    works: list[CreativeWorkRecord] = field(default_factory=list)
    gallery_properties: list[str] = field(default_factory=list)
    apparel_brands: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.companies:
            self.companies = [
                CreativeCompanyRecord("art_co_01", "Lapis Gallery House", "Shiraz", "art_gallery", 12, Decimal("135000.00")),
                CreativeCompanyRecord("fsh_co_01", "Termeh Atelier", "Isfahan", "fashion_house", 19, Decimal("210000.00")),
            ]
        if not self.works:
            self.works = [
                CreativeWorkRecord("wrk_art_01", "Azure Dome Triptych", "visual_art", "art_06", "art_co_01", Decimal("54000.00"), "2026-04-08"),
                CreativeWorkRecord("wrk_fsh_01", "Autumn Silk Capsule", "fashion", "art_06", "fsh_co_01", Decimal("112000.00"), "2026-09-25"),
            ]
        if not self.gallery_properties:
            self.gallery_properties = ["Valiasr Loft Gallery", "Naqsh-e Jahan Design Space"]
        if not self.apparel_brands:
            self.apparel_brands = ["Termeh Atelier", "Zagros Linen Works"]

    def total_revenue(self) -> Decimal:
        return money(sum((w.revenue for w in self.works), Decimal("0.00")) + sum((c.annual_revenue for c in self.companies), Decimal("0.00")))

    def get_summary(self) -> dict[str, Any]:
        return {
            "package": self.package_name,
            "art_companies": len(self.companies),
            "works": len(self.works),
            "gallery_properties": len(self.gallery_properties),
            "apparel_brands": len(self.apparel_brands),
            "art_jobs": sum(c.employees for c in self.companies),
            "revenue": str(self.total_revenue()),
            "connected_external": self.external_ref is not None,
        }


@dataclass(slots=True)
class CreativeEcosystemAdapters:
    """Unified typed container aggregating adapters for Packages 01–05."""

    cultural_infrastructure: CulturalInfrastructureAdapter = field(default_factory=CulturalInfrastructureAdapter)
    music_industry: MusicIndustryAdapter = field(default_factory=MusicIndustryAdapter)
    film_theatre_media: FilmTheatreMediaAdapter = field(default_factory=FilmTheatreMediaAdapter)
    game_dev_digital_entertainment: GameDevDigitalEntertainmentAdapter = field(default_factory=GameDevDigitalEntertainmentAdapter)
    visual_arts_fashion_creative: VisualArtsFashionCreativeAdapter = field(default_factory=VisualArtsFashionCreativeAdapter)

    def all_works(self) -> list[CreativeWorkRecord]:
        return [
            *self.music_industry.works,
            *self.film_theatre_media.works,
            *self.game_dev_digital_entertainment.works,
            *self.visual_arts_fashion_creative.works,
        ]

    def all_companies(self) -> list[CreativeCompanyRecord]:
        return [
            *self.music_industry.studios,
            *self.film_theatre_media.companies,
            *self.game_dev_digital_entertainment.firms,
            *self.visual_arts_fashion_creative.companies,
        ]

    def total_base_revenue(self) -> Decimal:
        return money(
            self.music_industry.total_revenue()
            + self.film_theatre_media.total_revenue()
            + self.game_dev_digital_entertainment.total_revenue()
            + self.visual_arts_fashion_creative.total_revenue()
        )

    def total_art_jobs(self) -> int:
        return sum(c.employees for c in self.all_companies())

    def to_dict(self) -> dict[str, Any]:
        return {
            "cultural_infrastructure": self.cultural_infrastructure.get_summary(),
            "music_industry": self.music_industry.get_summary(),
            "film_theatre_media": self.film_theatre_media.get_summary(),
            "game_dev_digital_entertainment": self.game_dev_digital_entertainment.get_summary(),
            "visual_arts_fashion_creative": self.visual_arts_fashion_creative.get_summary(),
            "total_companies": len(self.all_companies()),
            "total_works": len(self.all_works()),
            "total_art_jobs": self.total_art_jobs(),
            "total_base_revenue": str(self.total_base_revenue()),
        }
