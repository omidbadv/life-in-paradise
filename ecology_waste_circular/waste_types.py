"""Section A — Waste Types (14 Categories).

Defines all 14 fictional in-world waste categories with generation rates,
storage traits, Decimal collection cost per kg, processing methods,
recyclability, and bilingual Persian (fa) / English (en) labels.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List

from .core import D, SCHEMA_VERSION, kg, money, serialize_with_schema, tr, validate_schema


@dataclass(frozen=True)
class WasteCategory:
    """Metadata and simulation parameters for a waste category."""

    code: str
    name_en: str
    name_fa: str
    generation_rate_kg_per_day_per_unit: Decimal
    unit_basis: str  # household, business, factory, project, farm, citizen, city
    storage_trait: str
    collection_cost_per_kg: Decimal
    processing_method: str
    recyclable: bool
    hazardous: bool = False
    target_plant_type: str = ""
    density_kg_per_m3: Decimal = Decimal("250.00")

    def localized_name(self, lang: str = "en") -> str:
        return tr(lang, self.name_en, self.name_fa)

    def estimate_collection_cost(self, mass_kg: Decimal) -> Decimal:
        """Compute exact Decimal collection cost for the given weight in kg."""
        return money(D(mass_kg) * self.collection_cost_per_kg)

    def estimate_volume_m3(self, mass_kg: Decimal) -> Decimal:
        """Compute approximate volume in cubic meters from mass and density."""
        if self.density_kg_per_m3 <= 0:
            return Decimal("0.000")
        return kg(D(mass_kg) / self.density_kg_per_m3)

    def to_dict(self) -> Dict[str, object]:
        return {
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "generation_rate_kg_per_day_per_unit": str(self.generation_rate_kg_per_day_per_unit),
            "unit_basis": self.unit_basis,
            "storage_trait": self.storage_trait,
            "collection_cost_per_kg": str(self.collection_cost_per_kg),
            "processing_method": self.processing_method,
            "recyclable": self.recyclable,
            "hazardous": self.hazardous,
            "target_plant_type": self.target_plant_type,
            "density_kg_per_m3": str(self.density_kg_per_m3),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "WasteCategory":
        return cls(
            code=str(data["code"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            generation_rate_kg_per_day_per_unit=D(data["generation_rate_kg_per_day_per_unit"]),
            unit_basis=str(data["unit_basis"]),
            storage_trait=str(data["storage_trait"]),
            collection_cost_per_kg=D(data["collection_cost_per_kg"]),
            processing_method=str(data["processing_method"]),
            recyclable=bool(data["recyclable"]),
            hazardous=bool(data.get("hazardous", False)),
            target_plant_type=str(data.get("target_plant_type", "")),
            density_kg_per_m3=D(data.get("density_kg_per_m3", "250.00")),
        )


DEFAULT_WASTE_CATEGORIES: List[WasteCategory] = [
    WasteCategory(
        code="household",
        name_en="Household Waste",
        name_fa="پسماند خانگی",
        generation_rate_kg_per_day_per_unit=Decimal("2.400"),
        unit_basis="household",
        storage_trait="sealed_curb_bin_daily_odor_control",
        collection_cost_per_kg=Decimal("0.18"),
        processing_method="source_sorting_then_mrf_or_landfill",
        recyclable=True,
        target_plant_type="organic_processing",
        density_kg_per_m3=Decimal("280.00"),
    ),
    WasteCategory(
        code="commercial",
        name_en="Commercial Waste",
        name_fa="پسماند تجاری",
        generation_rate_kg_per_day_per_unit=Decimal("18.500"),
        unit_basis="business",
        storage_trait="locked_rear_dumpster_dry_mixed",
        collection_cost_per_kg=Decimal("0.22"),
        processing_method="commercial_sorting_and_baling",
        recyclable=True,
        target_plant_type="paper",
        density_kg_per_m3=Decimal("220.00"),
    ),
    WasteCategory(
        code="industrial",
        name_en="Industrial Waste",
        name_fa="پسماند صنعتی",
        generation_rate_kg_per_day_per_unit=Decimal("64.000"),
        unit_basis="factory",
        storage_trait="containment_skip_labeled_batch",
        collection_cost_per_kg=Decimal("0.42"),
        processing_method="industrial_recovery_and_stabilization",
        recyclable=True,
        hazardous=True,
        target_plant_type="metal",
        density_kg_per_m3=Decimal("520.00"),
    ),
    WasteCategory(
        code="construction",
        name_en="Construction Waste",
        name_fa="پسماند ساختمانی",
        generation_rate_kg_per_day_per_unit=Decimal("120.000"),
        unit_basis="project",
        storage_trait="heavy_rolloff_open_yard_bin",
        collection_cost_per_kg=Decimal("0.30"),
        processing_method="crushing_aggregate_recovery",
        recyclable=True,
        target_plant_type="glass",
        density_kg_per_m3=Decimal("1100.00"),
    ),
    WasteCategory(
        code="agricultural",
        name_en="Agricultural Waste",
        name_fa="پسماند کشاورزی",
        generation_rate_kg_per_day_per_unit=Decimal("45.000"),
        unit_basis="farm",
        storage_trait="ventilated_field_pile_moisture_monitored",
        collection_cost_per_kg=Decimal("0.14"),
        processing_method="composting_and_biomass_conversion",
        recyclable=True,
        target_plant_type="compost",
        density_kg_per_m3=Decimal("420.00"),
    ),
    WasteCategory(
        code="electronic",
        name_en="Electronic Waste (E-Waste)",
        name_fa="پسماند الکترونیکی",
        generation_rate_kg_per_day_per_unit=Decimal("0.120"),
        unit_basis="household",
        storage_trait="dry_esd_safe_dropoff_cage",
        collection_cost_per_kg=Decimal("0.85"),
        processing_method="dismantling_part_harvesting_metal_recovery",
        recyclable=True,
        hazardous=True,
        target_plant_type="ewaste",
        density_kg_per_m3=Decimal("390.00"),
    ),
    WasteCategory(
        code="paper_cardboard",
        name_en="Paper & Cardboard",
        name_fa="کاغذ و مقوا",
        generation_rate_kg_per_day_per_unit=Decimal("1.100"),
        unit_basis="household",
        storage_trait="dry_covered_blue_bin_flat_packed",
        collection_cost_per_kg=Decimal("0.15"),
        processing_method="pulping_deinking_pressing",
        recyclable=True,
        target_plant_type="paper",
        density_kg_per_m3=Decimal("150.00"),
    ),
    WasteCategory(
        code="plastic",
        name_en="Plastic",
        name_fa="پلاستیک",
        generation_rate_kg_per_day_per_unit=Decimal("0.650"),
        unit_basis="household",
        storage_trait="rinsed_compacted_polymer_bin",
        collection_cost_per_kg=Decimal("0.26"),
        processing_method="optical_sorting_shredding_pelletizing",
        recyclable=True,
        target_plant_type="plastic",
        density_kg_per_m3=Decimal("95.00"),
    ),
    WasteCategory(
        code="glass",
        name_en="Glass",
        name_fa="شیشه",
        generation_rate_kg_per_day_per_unit=Decimal("0.420"),
        unit_basis="household",
        storage_trait="color_separated_padded_crate",
        collection_cost_per_kg=Decimal("0.24"),
        processing_method="crushing_cullet_remelting",
        recyclable=True,
        target_plant_type="glass",
        density_kg_per_m3=Decimal("680.00"),
    ),
    WasteCategory(
        code="metals",
        name_en="Metals",
        name_fa="فلزات",
        generation_rate_kg_per_day_per_unit=Decimal("0.380"),
        unit_basis="household",
        storage_trait="magnetic_sorted_dry_metal_drum",
        collection_cost_per_kg=Decimal("0.28"),
        processing_method="magnetic_separation_shredding_smelting",
        recyclable=True,
        target_plant_type="metal",
        density_kg_per_m3=Decimal("920.00"),
    ),
    WasteCategory(
        code="organic",
        name_en="Organic Waste",
        name_fa="پسماند آلی",
        generation_rate_kg_per_day_per_unit=Decimal("1.550"),
        unit_basis="household",
        storage_trait="aerated_bio_bin_liner_chilled_summer",
        collection_cost_per_kg=Decimal("0.16"),
        processing_method="anaerobic_digestion_and_composting",
        recyclable=True,
        target_plant_type="organic_processing",
        density_kg_per_m3=Decimal("560.00"),
    ),
    WasteCategory(
        code="textiles",
        name_en="Textiles",
        name_fa="منسوجات",
        generation_rate_kg_per_day_per_unit=Decimal("0.250"),
        unit_basis="household",
        storage_trait="weatherproof_donation_bag_bin",
        collection_cost_per_kg=Decimal("0.21"),
        processing_method="grading_reuse_fiber_shredding",
        recyclable=True,
        target_plant_type="organic_processing",
        density_kg_per_m3=Decimal("180.00"),
    ),
    WasteCategory(
        code="recyclable",
        name_en="Mixed Recyclable",
        name_fa="قابل بازیافت ترکیبی",
        generation_rate_kg_per_day_per_unit=Decimal("0.900"),
        unit_basis="household",
        storage_trait="single_stream_clean_dry_bin",
        collection_cost_per_kg=Decimal("0.19"),
        processing_method="material_recovery_facility_sorting",
        recyclable=True,
        target_plant_type="plastic",
        density_kg_per_m3=Decimal("160.00"),
    ),
    WasteCategory(
        code="non_recyclable",
        name_en="Non-Recyclable Residual",
        name_fa="پسماند غیرقابل بازیافت",
        generation_rate_kg_per_day_per_unit=Decimal("0.750"),
        unit_basis="household",
        storage_trait="sealed_residual_bin_landfill_bound",
        collection_cost_per_kg=Decimal("0.32"),
        processing_method="sanitary_landfill_containment",
        recyclable=False,
        target_plant_type="",
        density_kg_per_m3=Decimal("340.00"),
    ),
]


class WasteCatalog:
    """Registry managing all 14 waste categories with serialization."""

    def __init__(self, categories: List[WasteCategory] | None = None) -> None:
        items = categories if categories is not None else list(DEFAULT_WASTE_CATEGORIES)
        self._categories: Dict[str, WasteCategory] = {c.code: c for c in items}

    def get(self, code: str) -> WasteCategory:
        if code not in self._categories:
            raise KeyError(f"Unknown waste category: {code}")
        return self._categories[code]

    def all(self) -> List[WasteCategory]:
        return list(self._categories.values())

    def codes(self) -> List[str]:
        return list(self._categories.keys())

    def recyclable_categories(self) -> List[WasteCategory]:
        return [c for c in self._categories.values() if c.recyclable]

    def non_recyclable_categories(self) -> List[WasteCategory]:
        return [c for c in self._categories.values() if not c.recyclable]

    def estimate_daily_generation(self, unit_counts: Dict[str, int]) -> Dict[str, Decimal]:
        """Estimate daily waste mass (kg) per category from unit counts.

        unit_counts maps unit_basis (e.g. 'household', 'business', 'factory') to count.
        """
        totals: Dict[str, Decimal] = {}
        for category in self._categories.values():
            count = unit_counts.get(category.unit_basis, 0)
            totals[category.code] = kg(category.generation_rate_kg_per_day_per_unit * D(count))
        return totals

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {"categories": [c.to_dict() for c in self._categories.values()]},
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "WasteCatalog":
        validate_schema(data, SCHEMA_VERSION)
        cats = [WasteCategory.from_dict(item) for item in data["categories"]]  # type: ignore[index]
        return cls(categories=cats)
