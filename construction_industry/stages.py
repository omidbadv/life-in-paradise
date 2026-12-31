"""Section C: 17 Sequential Construction Stages with prerequisites, labor, materials, and costs."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from .core import dec_to_str, money, pick_text, str_to_dec
from .equipment import EquipmentType
from .materials import MaterialType
from .workforce import WorkerRole


class StageCode(str, Enum):
    SITE_PREPARATION = "site_preparation"
    EXCAVATION = "excavation"
    FOUNDATION = "foundation"
    STRUCTURAL_FRAME = "structural_frame"
    SLABS_ROOFS = "slabs_roofs"
    WALLS = "walls"
    MEP_FACILITIES = "mep_facilities"
    ELECTRICAL_SYSTEM = "electrical_system"
    WATER_PLUMBING = "water_plumbing"
    EQUIPMENT_INSTALLATION = "equipment_installation"
    FACADE = "facade"
    FLOORING = "flooring"
    FINISHING_INTERIOR = "finishing_interior"
    FURNISHING_FIT_OUT = "furnishing_fit_out"
    FINAL_CLEANING = "final_cleaning"
    INSPECTION = "inspection"
    OCCUPANCY_CERTIFICATE = "occupancy_certificate"


@dataclass(frozen=True)
class StageSpec:
    order: int
    code: StageCode
    name_en: str
    name_fa: str
    base_duration_days: int
    base_cost: Decimal
    prerequisites: tuple[StageCode, ...]
    required_roles: dict[WorkerRole, int]
    consumed_materials: dict[MaterialType, int]
    required_equipment: tuple[EquipmentType, ...]

    def label(self, lang: str = "en") -> str:
        return pick_text(lang, self.name_en, self.name_fa)


STAGE_SEQUENCE: tuple[StageSpec, ...] = (
    StageSpec(
        1, StageCode.SITE_PREPARATION, "Site Preparation", "تجهیز کارگاه",
        10, Decimal("18000.00"), (),
        {WorkerRole.PROJECT_MANAGER: 1, WorkerRole.SITE_SUPERVISOR: 1, WorkerRole.SAFETY_SPECIALIST: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.SAFETY_EQUIPMENT: 10, MaterialType.WOOD: 5},
        (EquipmentType.SITE_EQUIPMENT, EquipmentType.SURVEYING_GEAR),
    ),
    StageSpec(
        2, StageCode.EXCAVATION, "Excavation", "گودبرداری",
        18, Decimal("32000.00"), (StageCode.SITE_PREPARATION,),
        {WorkerRole.CIVIL_ENGINEER: 1, WorkerRole.SITE_SUPERVISOR: 1, WorkerRole.SAFETY_SPECIALIST: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.SAFETY_EQUIPMENT: 5},
        (EquipmentType.EXCAVATOR, EquipmentType.DUMP_TRUCK, EquipmentType.SURVEYING_GEAR),
    ),
    StageSpec(
        3, StageCode.FOUNDATION, "Foundation", "فونداسیون",
        22, Decimal("54000.00"), (StageCode.EXCAVATION,),
        {WorkerRole.CIVIL_ENGINEER: 1, WorkerRole.MATERIALS_OFFICER: 1, WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 3},
        {MaterialType.CEMENT: 40, MaterialType.STEEL: 18, MaterialType.CONCRETE: 120},
        (EquipmentType.CONCRETE_MIXER, EquipmentType.DUMP_TRUCK),
    ),
    StageSpec(
        4, StageCode.STRUCTURAL_FRAME, "Structural Frame", "اسکلت سازه",
        35, Decimal("98000.00"), (StageCode.FOUNDATION,),
        {WorkerRole.CIVIL_ENGINEER: 1, WorkerRole.SITE_SUPERVISOR: 1, WorkerRole.SAFETY_SPECIALIST: 1, WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 3},
        {MaterialType.STEEL: 45, MaterialType.CONCRETE: 180, MaterialType.CEMENT: 30},
        (EquipmentType.CRANE, EquipmentType.CONCRETE_MIXER),
    ),
    StageSpec(
        5, StageCode.SLABS_ROOFS, "Slabs & Roofs", "سقف‌ها",
        24, Decimal("62000.00"), (StageCode.STRUCTURAL_FRAME,),
        {WorkerRole.CIVIL_ENGINEER: 1, WorkerRole.SITE_SUPERVISOR: 1, WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.CONCRETE: 110, MaterialType.STEEL: 16, MaterialType.INSULATION: 35},
        (EquipmentType.CRANE, EquipmentType.CONCRETE_MIXER),
    ),
    StageSpec(
        6, StageCode.WALLS, "Walls & Partitions", "دیوارچینی",
        20, Decimal("41000.00"), (StageCode.SLABS_ROOFS,),
        {WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 3, WorkerRole.MATERIALS_OFFICER: 1},
        {MaterialType.BRICK: 180, MaterialType.CEMENT: 28, MaterialType.INSULATION: 20},
        (EquipmentType.SITE_EQUIPMENT, EquipmentType.DUMP_TRUCK),
    ),
    StageSpec(
        7, StageCode.MEP_FACILITIES, "MEP / Facilities Rough-in", "تأسیسات مکانیکی و پایه",
        18, Decimal("48000.00"), (StageCode.WALLS,),
        {WorkerRole.MEP_ENGINEER: 1, WorkerRole.TECHNICIAN: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.HVAC: 12, MaterialType.INSULATION: 18},
        (EquipmentType.ENGINEERING_TOOLS, EquipmentType.MAINTENANCE_GEAR),
    ),
    StageSpec(
        8, StageCode.ELECTRICAL_SYSTEM, "Electrical System", "سیستم برق",
        16, Decimal("39000.00"), (StageCode.MEP_FACILITIES,),
        {WorkerRole.MEP_ENGINEER: 1, WorkerRole.TECHNICIAN: 1, WorkerRole.SAFETY_SPECIALIST: 1},
        {MaterialType.ELECTRICAL_EQUIPMENT: 35, MaterialType.SAFETY_EQUIPMENT: 4},
        (EquipmentType.ENGINEERING_TOOLS,),
    ),
    StageSpec(
        9, StageCode.WATER_PLUMBING, "Water & Plumbing", "آبرسانی و لوله‌کشی",
        15, Decimal("35000.00"), (StageCode.MEP_FACILITIES,),
        {WorkerRole.MEP_ENGINEER: 1, WorkerRole.TECHNICIAN: 1, WorkerRole.CONSTRUCTION_WORKER: 1},
        {MaterialType.PLUMBING_EQUIPMENT: 32, MaterialType.INSULATION: 10},
        (EquipmentType.ENGINEERING_TOOLS,),
    ),
    StageSpec(
        10, StageCode.EQUIPMENT_INSTALLATION, "Equipment Installation", "نصب تجهیزات",
        14, Decimal("44000.00"), (StageCode.ELECTRICAL_SYSTEM, StageCode.WATER_PLUMBING),
        {WorkerRole.MEP_ENGINEER: 1, WorkerRole.TECHNICIAN: 1, WorkerRole.SITE_SUPERVISOR: 1},
        {MaterialType.HVAC: 6, MaterialType.ELECTRICAL_EQUIPMENT: 12, MaterialType.PLUMBING_EQUIPMENT: 8},
        (EquipmentType.CRANE, EquipmentType.MAINTENANCE_GEAR),
    ),
    StageSpec(
        11, StageCode.FACADE, "Facade", "نمای ساختمان",
        20, Decimal("56000.00"), (StageCode.WALLS, StageCode.EQUIPMENT_INSTALLATION),
        {WorkerRole.ARCHITECT: 1, WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.FACADE_MATERIALS: 220, MaterialType.STONE: 110, MaterialType.GLASS: 95},
        (EquipmentType.CRANE, EquipmentType.SITE_EQUIPMENT),
    ),
    StageSpec(
        12, StageCode.FLOORING, "Flooring", "کف‌سازی",
        14, Decimal("31000.00"), (StageCode.FACADE,),
        {WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.STONE: 120, MaterialType.CEMENT: 14, MaterialType.WOOD: 12},
        (EquipmentType.SITE_EQUIPMENT,),
    ),
    StageSpec(
        13, StageCode.FINISHING_INTERIOR, "Finishing & Interior", "نازک‌کاری و دکوراسیون داخلی",
        22, Decimal("47000.00"), (StageCode.FLOORING,),
        {WorkerRole.ARCHITECT: 1, WorkerRole.MASTER_CRAFTSMAN: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.PAINT: 45, MaterialType.DOORS_WINDOWS: 28, MaterialType.WOOD: 18},
        (EquipmentType.ENGINEERING_TOOLS,),
    ),
    StageSpec(
        14, StageCode.FURNISHING_FIT_OUT, "Furnishing & Fit-Out", "تجهیز و مبله‌کردن",
        12, Decimal("29000.00"), (StageCode.FINISHING_INTERIOR,),
        {WorkerRole.ARCHITECT: 1, WorkerRole.PROJECT_MANAGER: 1, WorkerRole.CONSTRUCTION_WORKER: 2},
        {MaterialType.WOOD: 22, MaterialType.GLASS: 18, MaterialType.ELECTRICAL_EQUIPMENT: 8},
        (EquipmentType.SITE_EQUIPMENT,),
    ),
    StageSpec(
        15, StageCode.FINAL_CLEANING, "Final Cleaning", "نظافت نهایی",
        5, Decimal("9000.00"), (StageCode.FURNISHING_FIT_OUT,),
        {WorkerRole.SITE_SUPERVISOR: 1, WorkerRole.CONSTRUCTION_WORKER: 3},
        {MaterialType.SAFETY_EQUIPMENT: 3},
        (EquipmentType.MAINTENANCE_GEAR,),
    ),
    StageSpec(
        16, StageCode.INSPECTION, "Quality Inspection", "بازرسی نهایی",
        6, Decimal("12000.00"), (StageCode.FINAL_CLEANING,),
        {WorkerRole.INSPECTION_SPECIALIST: 1, WorkerRole.SAFETY_SPECIALIST: 1, WorkerRole.PROJECT_ACCOUNTANT: 1},
        {},
        (EquipmentType.SURVEYING_GEAR, EquipmentType.ENGINEERING_TOOLS),
    ),
    StageSpec(
        17, StageCode.OCCUPANCY_CERTIFICATE, "Occupancy Certificate (پایان کار)", "گواهی پایان کار",
        4, Decimal("8500.00"), (StageCode.INSPECTION,),
        {WorkerRole.PROJECT_MANAGER: 1, WorkerRole.INSPECTION_SPECIALIST: 1, WorkerRole.PROJECT_ACCOUNTANT: 1},
        {},
        (),
    ),
)

STAGE_BY_CODE: dict[StageCode, StageSpec] = {s.code: s for s in STAGE_SEQUENCE}


@dataclass
class StageProgress:
    """Mutable runtime progress record for a single stage of a project."""

    code: StageCode
    status: str = "pending"  # pending, in_progress, paused, completed
    planned_duration_days: int = 0
    actual_duration_days: int = 0
    delay_days: int = 0
    planned_cost: Decimal = Decimal("0.00")
    actual_cost: Decimal = Decimal("0.00")
    material_cost: Decimal = Decimal("0.00")
    labor_cost: Decimal = Decimal("0.00")
    equipment_cost: Decimal = Decimal("0.00")
    notes: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.code, str):
            self.code = StageCode(self.code)
        self.planned_cost = money(self.planned_cost)
        self.actual_cost = money(self.actual_cost)
        self.material_cost = money(self.material_cost)
        self.labor_cost = money(self.labor_cost)
        self.equipment_cost = money(self.equipment_cost)

    def to_dict(self) -> dict:
        return {
            "code": self.code.value,
            "status": self.status,
            "planned_duration_days": self.planned_duration_days,
            "actual_duration_days": self.actual_duration_days,
            "delay_days": self.delay_days,
            "planned_cost": dec_to_str(self.planned_cost),
            "actual_cost": dec_to_str(self.actual_cost),
            "material_cost": dec_to_str(self.material_cost),
            "labor_cost": dec_to_str(self.labor_cost),
            "equipment_cost": dec_to_str(self.equipment_cost),
            "notes": list(self.notes),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StageProgress":
        return cls(
            code=StageCode(data["code"]),
            status=data.get("status", "pending"),
            planned_duration_days=int(data.get("planned_duration_days", 0)),
            actual_duration_days=int(data.get("actual_duration_days", 0)),
            delay_days=int(data.get("delay_days", 0)),
            planned_cost=str_to_dec(data.get("planned_cost", "0.00")),
            actual_cost=str_to_dec(data.get("actual_cost", "0.00")),
            material_cost=str_to_dec(data.get("material_cost", "0.00")),
            labor_cost=str_to_dec(data.get("labor_cost", "0.00")),
            equipment_cost=str_to_dec(data.get("equipment_cost", "0.00")),
            notes=list(data.get("notes", [])),
        )
