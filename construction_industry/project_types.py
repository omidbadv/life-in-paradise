"""Section H: 16 Construction Project Type Templates."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from .core import money, pick_text


class ProjectTypeCode(str, Enum):
    RESIDENTIAL_COMPLEX = "residential_complex"
    RESIDENTIAL_TOWER = "residential_tower"
    DETACHED_VILLA = "detached_villa"
    SHOPPING_MALL = "shopping_mall"
    OFFICE_BUILDING = "office_building"
    HOTEL = "hotel"
    SCHOOL = "school"
    UNIVERSITY = "university"
    HOSPITAL = "hospital"
    FACTORY = "factory"
    WAREHOUSE = "warehouse"
    PARKING_GARAGE = "parking_garage"
    TRANSIT_STATION = "transit_station"
    CULTURAL_BUILDING = "cultural_building"
    SPORTS_CENTER = "sports_center"
    ROAD_CONSTRUCTION = "road_construction"


@dataclass(frozen=True)
class ProjectTemplate:
    code: ProjectTypeCode
    name_en: str
    name_fa: str
    zoning_types: tuple[str, ...]
    default_area_sqm: Decimal
    default_floors: int
    base_cost_per_sqm: Decimal
    duration_multiplier: Decimal
    material_multiplier: Decimal

    def label(self, lang: str = "en") -> str:
        return pick_text(lang, self.name_en, self.name_fa)


PROJECT_TEMPLATES: dict[ProjectTypeCode, ProjectTemplate] = {
    ProjectTypeCode.RESIDENTIAL_COMPLEX: ProjectTemplate(
        ProjectTypeCode.RESIDENTIAL_COMPLEX, "Residential Complex", "مجتمع مسکونی",
        ("residential", "mixed_use"), Decimal("4800.00"), 6, Decimal("620.00"), Decimal("1.15"), Decimal("1.10"),
    ),
    ProjectTypeCode.RESIDENTIAL_TOWER: ProjectTemplate(
        ProjectTypeCode.RESIDENTIAL_TOWER, "Residential Tower", "برج مسکونی",
        ("residential", "mixed_use"), Decimal("12000.00"), 20, Decimal("850.00"), Decimal("1.60"), Decimal("1.45"),
    ),
    ProjectTypeCode.DETACHED_VILLA: ProjectTemplate(
        ProjectTypeCode.DETACHED_VILLA, "Detached Villa", "ویلا",
        ("residential",), Decimal("450.00"), 2, Decimal("780.00"), Decimal("0.75"), Decimal("0.70"),
    ),
    ProjectTypeCode.SHOPPING_MALL: ProjectTemplate(
        ProjectTypeCode.SHOPPING_MALL, "Shopping Mall", "مرکز خرید",
        ("commercial", "mixed_use"), Decimal("15000.00"), 4, Decimal("920.00"), Decimal("1.50"), Decimal("1.40"),
    ),
    ProjectTypeCode.OFFICE_BUILDING: ProjectTemplate(
        ProjectTypeCode.OFFICE_BUILDING, "Office Building", "ساختمان اداری",
        ("commercial", "mixed_use"), Decimal("6500.00"), 8, Decimal("760.00"), Decimal("1.20"), Decimal("1.15"),
    ),
    ProjectTypeCode.HOTEL: ProjectTemplate(
        ProjectTypeCode.HOTEL, "Hotel", "هتل",
        ("commercial", "mixed_use"), Decimal("9800.00"), 12, Decimal("980.00"), Decimal("1.45"), Decimal("1.35"),
    ),
    ProjectTypeCode.SCHOOL: ProjectTemplate(
        ProjectTypeCode.SCHOOL, "School", "مدرسه",
        ("institutional",), Decimal("3200.00"), 3, Decimal("640.00"), Decimal("1.00"), Decimal("0.95"),
    ),
    ProjectTypeCode.UNIVERSITY: ProjectTemplate(
        ProjectTypeCode.UNIVERSITY, "University", "دانشگاه",
        ("institutional",), Decimal("14000.00"), 5, Decimal("880.00"), Decimal("1.55"), Decimal("1.35"),
    ),
    ProjectTypeCode.HOSPITAL: ProjectTemplate(
        ProjectTypeCode.HOSPITAL, "Hospital", "بیمارستان",
        ("institutional",), Decimal("11500.00"), 7, Decimal("1250.00"), Decimal("1.70"), Decimal("1.50"),
    ),
    ProjectTypeCode.FACTORY: ProjectTemplate(
        ProjectTypeCode.FACTORY, "Factory", "کارخانه",
        ("industrial",), Decimal("7200.00"), 2, Decimal("540.00"), Decimal("1.10"), Decimal("1.20"),
    ),
    ProjectTypeCode.WAREHOUSE: ProjectTemplate(
        ProjectTypeCode.WAREHOUSE, "Warehouse", "انبار",
        ("industrial",), Decimal("5000.00"), 1, Decimal("380.00"), Decimal("0.80"), Decimal("0.90"),
    ),
    ProjectTypeCode.PARKING_GARAGE: ProjectTemplate(
        ProjectTypeCode.PARKING_GARAGE, "Parking Garage", "پارکینگ طبقاتی",
        ("residential", "commercial", "mixed_use", "industrial", "infrastructure"), Decimal("4200.00"), 5, Decimal("440.00"), Decimal("0.95"), Decimal("1.00"),
    ),
    ProjectTypeCode.TRANSIT_STATION: ProjectTemplate(
        ProjectTypeCode.TRANSIT_STATION, "Transit Station", "ایستگاه حمل‌ونقل",
        ("infrastructure",), Decimal("5800.00"), 2, Decimal("1100.00"), Decimal("1.40"), Decimal("1.25"),
    ),
    ProjectTypeCode.CULTURAL_BUILDING: ProjectTemplate(
        ProjectTypeCode.CULTURAL_BUILDING, "Cultural Building", "ساختمان فرهنگی",
        ("institutional", "mixed_use"), Decimal("4100.00"), 3, Decimal("910.00"), Decimal("1.25"), Decimal("1.15"),
    ),
    ProjectTypeCode.SPORTS_CENTER: ProjectTemplate(
        ProjectTypeCode.SPORTS_CENTER, "Sports Center", "مجموعه ورزشی",
        ("institutional",), Decimal("6200.00"), 2, Decimal("720.00"), Decimal("1.15"), Decimal("1.10"),
    ),
    ProjectTypeCode.ROAD_CONSTRUCTION: ProjectTemplate(
        ProjectTypeCode.ROAD_CONSTRUCTION, "Road Construction Project", "پروژه راه‌سازی",
        ("infrastructure",), Decimal("25000.00"), 1, Decimal("190.00"), Decimal("1.30"), Decimal("1.20"),
    ),
}


def get_template(code: ProjectTypeCode | str) -> ProjectTemplate:
    enum_code = code if isinstance(code, ProjectTypeCode) else ProjectTypeCode(code)
    return PROJECT_TEMPLATES[enum_code]


def estimate_base_budget(code: ProjectTypeCode | str, area_sqm: Decimal, floors: int | None = None) -> Decimal:
    tpl = get_template(code)
    floor_count = floors if floors is not None else tpl.default_floors
    floor_factor = Decimal("1.00") + (Decimal(max(0, floor_count - 1)) * Decimal("0.015"))
    return money(money(area_sqm) * tpl.base_cost_per_sqm * floor_factor)
