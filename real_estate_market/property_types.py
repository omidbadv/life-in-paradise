"""Section B: Complete catalog of all 17 real estate property types."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class PropertyType(str, Enum):
    """Exactly 17 supported property types covering residential, commercial, industrial, and public uses."""

    RAW_LAND = "raw_land"
    DETACHED_VILLA = "detached_villa"
    APARTMENT = "apartment"
    RESIDENTIAL_TOWER = "residential_tower"
    RESIDENTIAL_COMPLEX = "residential_complex"
    COMMERCIAL_UNIT = "commercial_unit"
    SHOP_RETAIL = "shop_retail"
    OFFICE_UNIT = "office_unit"
    CORPORATE_BUILDING = "corporate_building"
    FACTORY = "factory"
    WAREHOUSE = "warehouse"
    HOTEL = "hotel"
    AGRICULTURAL_LAND = "agricultural_land"
    TOURISM_PROPERTY = "tourism_property"
    MIXED_USE_BUILDING = "mixed_use_building"
    PUBLIC_GOVERNMENT = "public_government"
    INVESTMENT_PROPERTY = "investment_property"


@dataclass(frozen=True)
class PropertyTypeSpec:
    """Domain metadata for a single PropertyType."""

    property_type: PropertyType
    label_en: str
    label_fa: str
    category: str
    base_price_per_sqm: Decimal
    monthly_yield_rate: Decimal
    annual_maintenance_rate: Decimal
    annual_depreciation_rate: Decimal
    default_tax_rate: Decimal
    depreciates: bool = True
    is_leasable: bool = True


PROPERTY_TYPE_SPECS: dict[PropertyType, PropertyTypeSpec] = {
    PropertyType.RAW_LAND: PropertyTypeSpec(
        property_type=PropertyType.RAW_LAND,
        label_en="Raw Land",
        label_fa="زمین خام",
        category="land",
        base_price_per_sqm=Decimal("450.00"),
        monthly_yield_rate=Decimal("0.0010"),
        annual_maintenance_rate=Decimal("0.0020"),
        annual_depreciation_rate=Decimal("0.0000"),
        default_tax_rate=Decimal("0.0250"),
        depreciates=False,
        is_leasable=True,
    ),
    PropertyType.DETACHED_VILLA: PropertyTypeSpec(
        property_type=PropertyType.DETACHED_VILLA,
        label_en="Detached Villa",
        label_fa="ویلای مستقل",
        category="residential",
        base_price_per_sqm=Decimal("2400.00"),
        monthly_yield_rate=Decimal("0.0045"),
        annual_maintenance_rate=Decimal("0.0150"),
        annual_depreciation_rate=Decimal("0.0120"),
        default_tax_rate=Decimal("0.0200"),
    ),
    PropertyType.APARTMENT: PropertyTypeSpec(
        property_type=PropertyType.APARTMENT,
        label_en="Apartment",
        label_fa="آپارتمان",
        category="residential",
        base_price_per_sqm=Decimal("2100.00"),
        monthly_yield_rate=Decimal("0.0052"),
        annual_maintenance_rate=Decimal("0.0100"),
        annual_depreciation_rate=Decimal("0.0110"),
        default_tax_rate=Decimal("0.0200"),
    ),
    PropertyType.RESIDENTIAL_TOWER: PropertyTypeSpec(
        property_type=PropertyType.RESIDENTIAL_TOWER,
        label_en="Residential Tower",
        label_fa="برج مسکونی",
        category="residential",
        base_price_per_sqm=Decimal("2850.00"),
        monthly_yield_rate=Decimal("0.0055"),
        annual_maintenance_rate=Decimal("0.0180"),
        annual_depreciation_rate=Decimal("0.0100"),
        default_tax_rate=Decimal("0.0250"),
    ),
    PropertyType.RESIDENTIAL_COMPLEX: PropertyTypeSpec(
        property_type=PropertyType.RESIDENTIAL_COMPLEX,
        label_en="Residential Complex",
        label_fa="مجتمع مسکونی",
        category="residential",
        base_price_per_sqm=Decimal("2300.00"),
        monthly_yield_rate=Decimal("0.0058"),
        annual_maintenance_rate=Decimal("0.0160"),
        annual_depreciation_rate=Decimal("0.0105"),
        default_tax_rate=Decimal("0.0250"),
    ),
    PropertyType.COMMERCIAL_UNIT: PropertyTypeSpec(
        property_type=PropertyType.COMMERCIAL_UNIT,
        label_en="Commercial Unit",
        label_fa="واحد تجاری",
        category="commercial",
        base_price_per_sqm=Decimal("3200.00"),
        monthly_yield_rate=Decimal("0.0070"),
        annual_maintenance_rate=Decimal("0.0140"),
        annual_depreciation_rate=Decimal("0.0100"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.SHOP_RETAIL: PropertyTypeSpec(
        property_type=PropertyType.SHOP_RETAIL,
        label_en="Shop / Retail",
        label_fa="مغازه / خرده‌فروشی",
        category="commercial",
        base_price_per_sqm=Decimal("3900.00"),
        monthly_yield_rate=Decimal("0.0075"),
        annual_maintenance_rate=Decimal("0.0130"),
        annual_depreciation_rate=Decimal("0.0100"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.OFFICE_UNIT: PropertyTypeSpec(
        property_type=PropertyType.OFFICE_UNIT,
        label_en="Office Unit",
        label_fa="واحد اداری",
        category="commercial",
        base_price_per_sqm=Decimal("2950.00"),
        monthly_yield_rate=Decimal("0.0068"),
        annual_maintenance_rate=Decimal("0.0125"),
        annual_depreciation_rate=Decimal("0.0100"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.CORPORATE_BUILDING: PropertyTypeSpec(
        property_type=PropertyType.CORPORATE_BUILDING,
        label_en="Corporate Building",
        label_fa="ساختمان شرکتی",
        category="commercial",
        base_price_per_sqm=Decimal("3400.00"),
        monthly_yield_rate=Decimal("0.0072"),
        annual_maintenance_rate=Decimal("0.0170"),
        annual_depreciation_rate=Decimal("0.0110"),
        default_tax_rate=Decimal("0.0350"),
    ),
    PropertyType.FACTORY: PropertyTypeSpec(
        property_type=PropertyType.FACTORY,
        label_en="Factory",
        label_fa="کارخانه",
        category="industrial",
        base_price_per_sqm=Decimal("1600.00"),
        monthly_yield_rate=Decimal("0.0080"),
        annual_maintenance_rate=Decimal("0.0220"),
        annual_depreciation_rate=Decimal("0.0200"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.WAREHOUSE: PropertyTypeSpec(
        property_type=PropertyType.WAREHOUSE,
        label_en="Warehouse",
        label_fa="انبار",
        category="industrial",
        base_price_per_sqm=Decimal("1350.00"),
        monthly_yield_rate=Decimal("0.0075"),
        annual_maintenance_rate=Decimal("0.0120"),
        annual_depreciation_rate=Decimal("0.0150"),
        default_tax_rate=Decimal("0.0250"),
    ),
    PropertyType.HOTEL: PropertyTypeSpec(
        property_type=PropertyType.HOTEL,
        label_en="Hotel",
        label_fa="هتل",
        category="hospitality",
        base_price_per_sqm=Decimal("3600.00"),
        monthly_yield_rate=Decimal("0.0085"),
        annual_maintenance_rate=Decimal("0.0240"),
        annual_depreciation_rate=Decimal("0.0150"),
        default_tax_rate=Decimal("0.0350"),
    ),
    PropertyType.AGRICULTURAL_LAND: PropertyTypeSpec(
        property_type=PropertyType.AGRICULTURAL_LAND,
        label_en="Agricultural Land",
        label_fa="زمین کشاورزی",
        category="land",
        base_price_per_sqm=Decimal("180.00"),
        monthly_yield_rate=Decimal("0.0025"),
        annual_maintenance_rate=Decimal("0.0050"),
        annual_depreciation_rate=Decimal("0.0000"),
        default_tax_rate=Decimal("0.0150"),
        depreciates=False,
    ),
    PropertyType.TOURISM_PROPERTY: PropertyTypeSpec(
        property_type=PropertyType.TOURISM_PROPERTY,
        label_en="Tourism Property",
        label_fa="ملک گردشگری",
        category="hospitality",
        base_price_per_sqm=Decimal("2750.00"),
        monthly_yield_rate=Decimal("0.0078"),
        annual_maintenance_rate=Decimal("0.0190"),
        annual_depreciation_rate=Decimal("0.0130"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.MIXED_USE_BUILDING: PropertyTypeSpec(
        property_type=PropertyType.MIXED_USE_BUILDING,
        label_en="Mixed-Use Building",
        label_fa="ساختمان چندمنظوره",
        category="mixed",
        base_price_per_sqm=Decimal("3050.00"),
        monthly_yield_rate=Decimal("0.0066"),
        annual_maintenance_rate=Decimal("0.0155"),
        annual_depreciation_rate=Decimal("0.0110"),
        default_tax_rate=Decimal("0.0300"),
    ),
    PropertyType.PUBLIC_GOVERNMENT: PropertyTypeSpec(
        property_type=PropertyType.PUBLIC_GOVERNMENT,
        label_en="Public / Government Property",
        label_fa="ملک عمومی / دولتی",
        category="public",
        base_price_per_sqm=Decimal("2200.00"),
        monthly_yield_rate=Decimal("0.0020"),
        annual_maintenance_rate=Decimal("0.0140"),
        annual_depreciation_rate=Decimal("0.0100"),
        default_tax_rate=Decimal("0.0000"),
        is_leasable=True,
    ),
    PropertyType.INVESTMENT_PROPERTY: PropertyTypeSpec(
        property_type=PropertyType.INVESTMENT_PROPERTY,
        label_en="Investment Property",
        label_fa="ملک سرمایه‌گذاری",
        category="investment",
        base_price_per_sqm=Decimal("2650.00"),
        monthly_yield_rate=Decimal("0.0072"),
        annual_maintenance_rate=Decimal("0.0135"),
        annual_depreciation_rate=Decimal("0.0105"),
        default_tax_rate=Decimal("0.0275"),
    ),
}


def get_property_type_spec(property_type: PropertyType | str) -> PropertyTypeSpec:
    """Resolve a PropertyType or string value to its PropertyTypeSpec."""
    if isinstance(property_type, str):
        property_type = PropertyType(property_type)
    return PROPERTY_TYPE_SPECS[property_type]


def list_all_property_types() -> list[PropertyTypeSpec]:
    """Return all 17 property type specs in definition order."""
    return list(PROPERTY_TYPE_SPECS.values())
