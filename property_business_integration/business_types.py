"""Section B: Property Business Types — All 14 Supported Types."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


@dataclass(frozen=True)
class PropertyBusinessTypeSpec:
    type_id: str
    name_en: str
    name_fa: str
    min_capital: Decimal
    avg_margin_pct: Decimal
    default_staff_count: int
    license_required: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type_id": self.type_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "min_capital": self.min_capital,
            "avg_margin_pct": self.avg_margin_pct,
            "default_staff_count": self.default_staff_count,
            "license_required": self.license_required,
        }


PROPERTY_BUSINESS_TYPES: Dict[str, PropertyBusinessTypeSpec] = {
    "brokerage": PropertyBusinessTypeSpec(
        "brokerage", "Real Estate Brokerage", "مشاور املاک",
        Decimal("25000.00"), Decimal("18.00"), 3,
    ),
    "building_management": PropertyBusinessTypeSpec(
        "building_management", "Building Management", "مدیریت ساختمان",
        Decimal("30000.00"), Decimal("14.00"), 4,
    ),
    "property_investment": PropertyBusinessTypeSpec(
        "property_investment", "Property Investment Firm", "سرمایه‌گذاری ملکی",
        Decimal("250000.00"), Decimal("16.50"), 2,
    ),
    "housing_rental": PropertyBusinessTypeSpec(
        "housing_rental", "Housing Rental Agency", "اجاره مسکن",
        Decimal("40000.00"), Decimal("15.00"), 3,
    ),
    "residential_complex_developer": PropertyBusinessTypeSpec(
        "residential_complex_developer", "Residential Complex Developer", "توسعه‌دهنده مجتمع مسکونی",
        Decimal("500000.00"), Decimal("22.00"), 12,
    ),
    "shopping_mall_management": PropertyBusinessTypeSpec(
        "shopping_mall_management", "Shopping Mall Management", "مدیریت مرکز خرید",
        Decimal("300000.00"), Decimal("19.00"), 15,
    ),
    "office_building_management": PropertyBusinessTypeSpec(
        "office_building_management", "Office Building Management", "مدیریت ساختمان اداری",
        Decimal("180000.00"), Decimal("16.00"), 8,
    ),
    "building_maintenance": PropertyBusinessTypeSpec(
        "building_maintenance", "Building Maintenance", "نگهداری و تعمیرات ساختمان",
        Decimal("35000.00"), Decimal("20.00"), 6,
    ),
    "renovation": PropertyBusinessTypeSpec(
        "renovation", "Renovation & Remodeling", "بازسازی و نوسازی",
        Decimal("60000.00"), Decimal("21.00"), 7,
    ),
    "interior_design": PropertyBusinessTypeSpec(
        "interior_design", "Interior Design Studio", "طراحی داخلی",
        Decimal("45000.00"), Decimal("24.00"), 5,
    ),
    "architecture": PropertyBusinessTypeSpec(
        "architecture", "Architecture Firm", "دفتر معماری",
        Decimal("70000.00"), Decimal("23.00"), 6,
    ),
    "mep_facilities_services": PropertyBusinessTypeSpec(
        "mep_facilities_services", "MEP & Facilities Services", "خدمات تأسیسات مکانیکی و برقی",
        Decimal("90000.00"), Decimal("19.50"), 9,
    ),
    "materials_manufacturing": PropertyBusinessTypeSpec(
        "materials_manufacturing", "Building Materials Manufacturing", "تولید مصالح ساختمانی",
        Decimal("400000.00"), Decimal("17.50"), 20,
    ),
    "building_fitout_equipment": PropertyBusinessTypeSpec(
        "building_fitout_equipment", "Building Fit-Out & Equipment", "تجهیزات و تکمیل ساختمان",
        Decimal("120000.00"), Decimal("18.50"), 10,
    ),
}


@dataclass
class PropertyBusinessInstance:
    business_id: str
    type_id: str
    name: str
    owner_id: str
    capital: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        if self.type_id not in PROPERTY_BUSINESS_TYPES:
            raise ValueError(f"Unknown property business type: {self.type_id}")
        spec = PROPERTY_BUSINESS_TYPES[self.type_id]
        self.capital = quantize_money(self.capital)
        if self.capital < spec.min_capital:
            raise ValueError(
                f"Capital {self.capital} below minimum {spec.min_capital} for {self.type_id}"
            )

    def estimate_annual_profit(self, revenue: Decimal) -> Decimal:
        spec = PROPERTY_BUSINESS_TYPES[self.type_id]
        return quantize_money(to_decimal(revenue) * spec.avg_margin_pct / Decimal("100"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "business_id": self.business_id,
            "type_id": self.type_id,
            "name": self.name,
            "owner_id": self.owner_id,
            "capital": self.capital,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PropertyBusinessInstance":
        return cls(
            business_id=data["business_id"],
            type_id=data["type_id"],
            name=data["name"],
            owner_id=data["owner_id"],
            capital=quantize_money(data["capital"]),
            active=bool(data.get("active", True)),
        )


def list_business_types() -> List[PropertyBusinessTypeSpec]:
    return list(PROPERTY_BUSINESS_TYPES.values())


def get_business_type(type_id: str) -> PropertyBusinessTypeSpec:
    if type_id not in PROPERTY_BUSINESS_TYPES:
        raise KeyError(f"Unknown business type: {type_id}")
    return PROPERTY_BUSINESS_TYPES[type_id]
