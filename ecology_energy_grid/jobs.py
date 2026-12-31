"""Section G: Energy Industry Jobs — 11 Roles with Skills, Duties, Decimal Salary & Promotion Paths."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class EnergyJobRole:
    role_id: str
    title_en: str
    title_fa: str
    skills: Tuple[str, ...]
    duties: Tuple[str, ...]
    monthly_salary: Decimal
    promotion_to: Optional[str]


ENERGY_JOB_ROLES: Dict[str, EnergyJobRole] = {
    "electrical_engineer": EnergyJobRole(
        role_id="electrical_engineer",
        title_en="Electrical Engineer",
        title_fa="مهندس برق",
        skills=("circuit_design", "power_systems", "safety_compliance"),
        duties=("Design substation layouts", "Validate transformer loads", "Lead electrical diagnostics"),
        monthly_salary=Decimal("6800.00"),
        promotion_to="grid_specialist",
    ),
    "plant_technician": EnergyJobRole(
        role_id="plant_technician",
        title_en="Plant Technician",
        title_fa="تکنسین نیروگاه",
        skills=("equipment_operation", "instrumentation", "field_safety"),
        duties=("Monitor turbine telemetry", "Execute startup checklists", "Log operating anomalies"),
        monthly_salary=Decimal("4200.00"),
        promotion_to="maintenance_specialist",
    ),
    "solar_specialist": EnergyJobRole(
        role_id="solar_specialist",
        title_en="Solar Specialist",
        title_fa="متخصص انرژی خورشیدی",
        skills=("pv_arrays", "inverter_tuning", "irradiance_forecasting"),
        duties=("Optimize PV tilt and cleaning", "Diagnose inverter faults", "Track solar yield"),
        monthly_salary=Decimal("5600.00"),
        promotion_to="clean_energy_specialist",
    ),
    "wind_specialist": EnergyJobRole(
        role_id="wind_specialist",
        title_en="Wind Specialist",
        title_fa="متخصص انرژی بادی",
        skills=("turbine_aerodynamics", "nacelle_diagnostics", "wind_modeling"),
        duties=("Inspect rotor blades", "Calibrate pitch controllers", "Forecast wind output"),
        monthly_salary=Decimal("5800.00"),
        promotion_to="clean_energy_specialist",
    ),
    "plant_manager": EnergyJobRole(
        role_id="plant_manager",
        title_en="Plant Manager",
        title_fa="مدیر نیروگاه",
        skills=("operations_leadership", "budget_control", "regulatory_safety"),
        duties=("Oversee plant dispatch", "Approve maintenance schedules", "Manage plant P&L"),
        monthly_salary=Decimal("9200.00"),
        promotion_to="utility_director",
    ),
    "grid_specialist": EnergyJobRole(
        role_id="grid_specialist",
        title_en="Grid Specialist",
        title_fa="متخصص شبکه برق",
        skills=("scada_dispatch", "load_balancing", "fault_isolation"),
        duties=("Balance spinning reserve", "Coordinate rolling blackout recovery", "Plan line upgrades"),
        monthly_salary=Decimal("7400.00"),
        promotion_to="energy_project_manager",
    ),
    "maintenance_specialist": EnergyJobRole(
        role_id="maintenance_specialist",
        title_en="Maintenance Specialist",
        title_fa="متخصص نگهداری و تعمیرات",
        skills=("predictive_maintenance", "mechanical_repair", "spare_parts_planning"),
        duties=("Schedule preventive overhauls", "Repair faulted switchgear", "Extend asset lifespan"),
        monthly_salary=Decimal("5400.00"),
        promotion_to="plant_manager",
    ),
    "utility_director": EnergyJobRole(
        role_id="utility_director",
        title_en="Utility Director",
        title_fa="مدیر ارشد شرکت برق",
        skills=("executive_strategy", "tariff_policy", "capital_allocation"),
        duties=("Direct utility strategy", "Negotiate long-term PPAs", "Lead citywide grid expansion"),
        monthly_salary=Decimal("12500.00"),
        promotion_to=None,
    ),
    "demand_analyst": EnergyJobRole(
        role_id="demand_analyst",
        title_en="Demand Analyst",
        title_fa="تحلیل‌گر مصرف و بار",
        skills=("load_forecasting", "statistical_modeling", "dsm_design"),
        duties=("Model daily and seasonal load curves", "Design demand-side shedding programs", "Report peak trends"),
        monthly_salary=Decimal("6100.00"),
        promotion_to="energy_project_manager",
    ),
    "clean_energy_specialist": EnergyJobRole(
        role_id="clean_energy_specialist",
        title_en="Clean Energy Specialist",
        title_fa="متخصص انرژی پاک",
        skills=("emissions_accounting", "storage_integration", "incentive_programs"),
        duties=("Track renewable mix targets", "Pair storage with solar/wind", "Apply for clean incentives"),
        monthly_salary=Decimal("7100.00"),
        promotion_to="energy_project_manager",
    ),
    "energy_project_manager": EnergyJobRole(
        role_id="energy_project_manager",
        title_en="Energy Project Manager",
        title_fa="مدیر پروژه انرژی",
        skills=("capex_scheduling", "procurement", "cross_team_delivery"),
        duties=("Deliver new power plants on budget", "Coordinate city interconnections", "Manage contractor milestones"),
        monthly_salary=Decimal("8800.00"),
        promotion_to="utility_director",
    ),
}


def list_energy_roles() -> List[EnergyJobRole]:
    return list(ENERGY_JOB_ROLES.values())


def get_energy_role(role_id: str) -> EnergyJobRole:
    if role_id not in ENERGY_JOB_ROLES:
        raise KeyError(f"Unknown energy role: {role_id}")
    return ENERGY_JOB_ROLES[role_id]


def get_promotion_role(role_id: str) -> Optional[EnergyJobRole]:
    role = get_energy_role(role_id)
    if role.promotion_to is None:
        return None
    return ENERGY_JOB_ROLES[role.promotion_to]
