"""Section C — Recycling Plants (7 Types) & Recycled Materials Warehouse.

Covers paper, plastic, glass, metal, e-waste, organic processing, and compost
facilities, with daily capacity, staffing, equipment, Decimal operating cost,
recycling yield efficiency, maintenance schedule, and warehouse storage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .core import D, SCHEMA_VERSION, kg, money, serialize_with_schema, tr, validate_schema

PLANT_TYPES: List[str] = [
    "paper",
    "plastic",
    "glass",
    "metal",
    "ewaste",
    "organic_processing",
    "compost",
]


@dataclass
class RecyclingPlant:
    plant_id: str
    plant_type: str
    name_en: str
    name_fa: str
    daily_capacity_kg: Decimal
    staff_count: int
    equipment_list: List[str]
    operating_cost_per_day: Decimal
    yield_efficiency: Decimal  # 0.00 - 1.00
    maintenance_interval_days: int
    days_since_maintenance: int = 0
    total_processed_kg: Decimal = Decimal("0.000")
    total_output_kg: Decimal = Decimal("0.000")
    total_operating_cost: Decimal = Decimal("0.00")
    total_residue_kg: Decimal = Decimal("0.000")

    def effective_yield(self) -> Decimal:
        """Yield drops by 2% per overdue maintenance day, floored at 50% of nominal."""
        overdue = max(0, self.days_since_maintenance - self.maintenance_interval_days)
        penalty = Decimal("0.02") * D(overdue)
        effective = self.yield_efficiency - penalty
        floor_yield = (self.yield_efficiency * Decimal("0.50")).quantize(Decimal("0.0001"))
        return max(floor_yield, effective.quantize(Decimal("0.0001")))

    def needs_maintenance(self) -> bool:
        return self.days_since_maintenance >= self.maintenance_interval_days

    def perform_maintenance(self, maintenance_cost: Decimal) -> Decimal:
        self.days_since_maintenance = 0
        cost = money(maintenance_cost)
        self.total_operating_cost = money(self.total_operating_cost + cost)
        return cost

    def process_batch(self, intake_kg: Decimal) -> Dict[str, Decimal]:
        """Process a batch of material up to daily capacity; returns yield metrics."""
        accepted = kg(min(D(intake_kg), self.daily_capacity_kg))
        rejected = kg(max(Decimal("0.000"), D(intake_kg) - accepted))
        eff = self.effective_yield()
        output = kg(accepted * eff)
        residue = kg(accepted - output)
        day_cost = money(self.operating_cost_per_day)

        self.total_processed_kg = kg(self.total_processed_kg + accepted)
        self.total_output_kg = kg(self.total_output_kg + output)
        self.total_residue_kg = kg(self.total_residue_kg + residue)
        self.total_operating_cost = money(self.total_operating_cost + day_cost)
        self.days_since_maintenance += 1

        return {
            "accepted_kg": accepted,
            "rejected_kg": rejected,
            "output_kg": output,
            "residue_kg": residue,
            "operating_cost": day_cost,
            "effective_yield": eff,
        }

    def localized_name(self, lang: str = "en") -> str:
        return tr(lang, self.name_en, self.name_fa)

    def to_dict(self) -> Dict[str, object]:
        return {
            "plant_id": self.plant_id,
            "plant_type": self.plant_type,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "daily_capacity_kg": str(self.daily_capacity_kg),
            "staff_count": self.staff_count,
            "equipment_list": list(self.equipment_list),
            "operating_cost_per_day": str(self.operating_cost_per_day),
            "yield_efficiency": str(self.yield_efficiency),
            "maintenance_interval_days": self.maintenance_interval_days,
            "days_since_maintenance": self.days_since_maintenance,
            "total_processed_kg": str(self.total_processed_kg),
            "total_output_kg": str(self.total_output_kg),
            "total_operating_cost": str(self.total_operating_cost),
            "total_residue_kg": str(self.total_residue_kg),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RecyclingPlant":
        return cls(
            plant_id=str(data["plant_id"]),
            plant_type=str(data["plant_type"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            daily_capacity_kg=D(data["daily_capacity_kg"]),
            staff_count=int(data["staff_count"]),
            equipment_list=list(data["equipment_list"]),
            operating_cost_per_day=D(data["operating_cost_per_day"]),
            yield_efficiency=D(data["yield_efficiency"]),
            maintenance_interval_days=int(data["maintenance_interval_days"]),
            days_since_maintenance=int(data.get("days_since_maintenance", 0)),
            total_processed_kg=D(data.get("total_processed_kg", "0.000")),
            total_output_kg=D(data.get("total_output_kg", "0.000")),
            total_operating_cost=D(data.get("total_operating_cost", "0.00")),
            total_residue_kg=D(data.get("total_residue_kg", "0.000")),
        )


@dataclass
class RecycledMaterialsWarehouse:
    """Central warehouse storing processed recycled feedstock before industrial resale."""

    capacity_kg: Decimal = Decimal("50000.000")
    inventory_kg: Dict[str, Decimal] = field(default_factory=dict)

    def total_stored_kg(self) -> Decimal:
        return kg(sum(self.inventory_kg.values(), Decimal("0.000")))

    def store(self, material_type: str, mass_kg: Decimal) -> Decimal:
        room = max(Decimal("0.000"), self.capacity_kg - self.total_stored_kg())
        accepted = kg(min(D(mass_kg), room))
        if accepted > 0:
            self.inventory_kg[material_type] = kg(
                self.inventory_kg.get(material_type, Decimal("0.000")) + accepted
            )
        return accepted

    def withdraw(self, material_type: str, mass_kg: Decimal) -> Decimal:
        available = self.inventory_kg.get(material_type, Decimal("0.000"))
        taken = kg(min(D(mass_kg), available))
        self.inventory_kg[material_type] = kg(available - taken)
        return taken

    def to_dict(self) -> Dict[str, object]:
        return {
            "capacity_kg": str(self.capacity_kg),
            "inventory_kg": {k: str(v) for k, v in self.inventory_kg.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RecycledMaterialsWarehouse":
        return cls(
            capacity_kg=D(data["capacity_kg"]),
            inventory_kg={k: D(v) for k, v in data.get("inventory_kg", {}).items()},  # type: ignore[attr-defined]
        )


def build_default_plants() -> List[RecyclingPlant]:
    """Return the 7 fictional in-world recycling facilities."""
    return [
        RecyclingPlant(
            plant_id="plant_paper_01",
            plant_type="paper",
            name_en="Northwind Pulp & Fiber Mill",
            name_fa="کارخانه خمیر و الیاف نورث‌ویند",
            daily_capacity_kg=Decimal("4000.000"),
            staff_count=22,
            equipment_list=["hydropulper", "deinking_cell", "roller_press"],
            operating_cost_per_day=Decimal("640.00"),
            yield_efficiency=Decimal("0.8400"),
            maintenance_interval_days=14,
        ),
        RecyclingPlant(
            plant_id="plant_plastic_01",
            plant_type="plastic",
            name_en="Bayline Polymer Recovery Plant",
            name_fa="واحد بازیافت پلیمر بی‌لاین",
            daily_capacity_kg=Decimal("2500.000"),
            staff_count=18,
            equipment_list=["optical_sorter", "shredder", "extruder_pelletizer"],
            operating_cost_per_day=Decimal("780.00"),
            yield_efficiency=Decimal("0.7800"),
            maintenance_interval_days=10,
        ),
        RecyclingPlant(
            plant_id="plant_glass_01",
            plant_type="glass",
            name_en="Clearview Cullet Foundry",
            name_fa="ذوب‌خانه شیشه کلیرویو",
            daily_capacity_kg=Decimal("3200.000"),
            staff_count=16,
            equipment_list=["color_separator", "jaw_crusher", "remelt_furnace"],
            operating_cost_per_day=Decimal("590.00"),
            yield_efficiency=Decimal("0.9100"),
            maintenance_interval_days=20,
        ),
        RecyclingPlant(
            plant_id="plant_metal_01",
            plant_type="metal",
            name_en="Ironbridge Alloy Reclaimer",
            name_fa="بازیافت آلیاژ آیرون‌بریج",
            daily_capacity_kg=Decimal("3800.000"),
            staff_count=26,
            equipment_list=["magnetic_separator", "eddy_current_unit", "induction_smelter"],
            operating_cost_per_day=Decimal("920.00"),
            yield_efficiency=Decimal("0.9300"),
            maintenance_interval_days=15,
        ),
        RecyclingPlant(
            plant_id="plant_ewaste_01",
            plant_type="ewaste",
            name_en="CircuitLoop E-Waste Lab",
            name_fa="آزمایشگاه پسماند الکترونیکی سرکیت‌لوپ",
            daily_capacity_kg=Decimal("900.000"),
            staff_count=19,
            equipment_list=["dismantling_bench", "pcb_separator", "rare_metal_extractor"],
            operating_cost_per_day=Decimal("850.00"),
            yield_efficiency=Decimal("0.7200"),
            maintenance_interval_days=7,
        ),
        RecyclingPlant(
            plant_id="plant_organic_01",
            plant_type="organic_processing",
            name_en="GreenPulse Bio-Digester",
            name_fa="هاضم زیستی گرین‌پالس",
            daily_capacity_kg=Decimal("5000.000"),
            staff_count=14,
            equipment_list=["shredder_mixer", "anaerobic_tank", "biogas_scrubber"],
            operating_cost_per_day=Decimal("510.00"),
            yield_efficiency=Decimal("0.8000"),
            maintenance_interval_days=12,
        ),
        RecyclingPlant(
            plant_id="plant_compost_01",
            plant_type="compost",
            name_en="MeadowSoil Compost Facility",
            name_fa="مرکز کمپوست مدوسویل",
            daily_capacity_kg=Decimal("4500.000"),
            staff_count=10,
            equipment_list=["windrow_turner", "moisture_sensor_grid", "trommel_screen"],
            operating_cost_per_day=Decimal("320.00"),
            yield_efficiency=Decimal("0.8600"),
            maintenance_interval_days=18,
        ),
    ]


class RecyclingNetwork:
    """Registry managing all 7 plant types and the central recycled warehouse."""

    def __init__(
        self,
        plants: List[RecyclingPlant] | None = None,
        warehouse: RecycledMaterialsWarehouse | None = None,
    ) -> None:
        items = plants if plants is not None else build_default_plants()
        self.plants: Dict[str, RecyclingPlant] = {p.plant_id: p for p in items}
        self.warehouse = warehouse if warehouse is not None else RecycledMaterialsWarehouse()

    def get_by_type(self, plant_type: str) -> RecyclingPlant:
        for plant in self.plants.values():
            if plant.plant_type == plant_type:
                return plant
        raise KeyError(f"No plant of type: {plant_type}")

    def total_daily_capacity_kg(self) -> Decimal:
        return kg(sum((p.daily_capacity_kg for p in self.plants.values()), Decimal("0.000")))

    def total_operating_cost(self) -> Decimal:
        return money(sum((p.total_operating_cost for p in self.plants.values()), Decimal("0.00")))

    def process_into_warehouse(self, plant_type: str, intake_kg: Decimal) -> Dict[str, Decimal]:
        plant = self.get_by_type(plant_type)
        result = plant.process_batch(intake_kg)
        stored = self.warehouse.store(plant_type, result["output_kg"])
        result["stored_kg"] = stored
        return result

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "plants": [p.to_dict() for p in self.plants.values()],
                "warehouse": self.warehouse.to_dict(),
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RecyclingNetwork":
        validate_schema(data, SCHEMA_VERSION)
        plants = [RecyclingPlant.from_dict(p) for p in data["plants"]]  # type: ignore[index]
        warehouse = RecycledMaterialsWarehouse.from_dict(data["warehouse"])  # type: ignore[arg-type]
        return cls(plants=plants, warehouse=warehouse)
