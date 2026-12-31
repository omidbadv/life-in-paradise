"""Section B: Project Lifecycle, Deed Registration, and Unified ConstructionWorld State."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .adapters import InMemoryUrbanPlanningAdapter, ParcelRef, ZoningPermitRef
from .companies import Company, build_default_companies
from .core import SCHEMA_VERSION, dec_to_str, money, str_to_dec
from .equipment import EquipmentManager
from .materials import MaterialMarket, build_default_market
from .project_types import ProjectTypeCode, estimate_base_budget, get_template
from .risks import ProjectRiskLedger
from .stages import STAGE_BY_CODE, STAGE_SEQUENCE, StageCode, StageProgress
from .workforce import WorkforceRoster, build_default_roster


@dataclass
class ConstructionProject:
    """Full lifecycle entity from land parcel selection to occupancy certificate & deed."""

    project_id: str
    title: str
    owner_name: str
    parcel_id: str
    project_type: ProjectTypeCode
    target_area_sqm: Decimal
    floor_count: int
    architectural_design_ref: str
    estimated_budget: Decimal
    permit_id: str | None = None
    contractor_company_id: str | None = None
    architect_company_id: str | None = None
    contract_signed: bool = False
    allocated_funding: Decimal = Decimal("0.00")
    status: str = "planned"  # planned, permitted, contracted, active, paused, inspected, handed_over, completed
    kickoff_date: str = ""
    handover_date: str = ""
    occupancy_certificate_id: str | None = None
    building_deed_id: str | None = None
    milestone_logs: list[str] = field(default_factory=list)
    stages: dict[str, StageProgress] = field(default_factory=dict)
    risks: ProjectRiskLedger | None = None
    owner_is_blind: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.project_type, str):
            self.project_type = ProjectTypeCode(self.project_type)
        self.target_area_sqm = money(self.target_area_sqm)
        self.estimated_budget = money(self.estimated_budget)
        self.allocated_funding = money(self.allocated_funding)
        tpl = get_template(self.project_type)
        if not self.stages:
            for spec in STAGE_SEQUENCE:
                planned_days = max(1, int(round(Decimal(spec.base_duration_days) * tpl.duration_multiplier)))
                planned_cost = money(spec.base_cost * tpl.material_multiplier)
                self.stages[spec.code.value] = StageProgress(
                    code=spec.code,
                    planned_duration_days=planned_days,
                    planned_cost=planned_cost,
                )
        if self.risks is None:
            baseline_days = sum(s.planned_duration_days for s in self.stages.values())
            self.risks = ProjectRiskLedger(
                initial_budget=self.estimated_budget,
                baseline_duration_days=baseline_days,
            )

    def link_permit(self, permit: ZoningPermitRef) -> None:
        if not permit.is_valid:
            raise ValueError(f"Permit {permit.permit_id} is not approved")
        if permit.parcel_id != self.parcel_id:
            raise ValueError("Permit parcel_id does not match project parcel_id")
        self.permit_id = permit.permit_id
        self.status = "permitted"
        self.milestone_logs.append(f"Linked approved permit {permit.permit_id} for parcel {self.parcel_id}")

    def sign_contract(self, contractor_id: str, allocated_funding: Decimal, architect_id: str | None = None) -> None:
        if not self.permit_id:
            raise ValueError("Cannot sign contract before linking an approved building permit")
        self.contractor_company_id = contractor_id
        self.architect_company_id = architect_id
        self.allocated_funding = money(allocated_funding)
        self.contract_signed = True
        self.status = "contracted"
        self.milestone_logs.append(
            f"Contract signed with {contractor_id}; allocated funding {dec_to_str(self.allocated_funding)}"
        )

    def kickoff(self, kickoff_date: str = "2027-01-05") -> None:
        if not self.contract_signed:
            raise ValueError("Contract must be signed before project kickoff")
        self.kickoff_date = kickoff_date
        self.status = "active"
        self.milestone_logs.append(f"Project kicked off on {kickoff_date}")

    def _prerequisites_met(self, stage_code: StageCode) -> bool:
        spec = STAGE_BY_CODE[stage_code]
        for pre in spec.prerequisites:
            if self.stages[pre.value].status != "completed":
                return False
        return True

    def execute_stage(
        self,
        stage_code: StageCode,
        market: MaterialMarket,
        roster: WorkforceRoster,
        equipment_mgr: EquipmentManager,
        supplier_node_id: str | None = None,
        extra_note: str = "",
    ) -> StageProgress:
        """Execute a single construction stage consuming materials, labor, and equipment."""
        if self.risks.is_paused:
            raise RuntimeError(f"Project is paused: {self.risks.pause_reason}")
        if not self._prerequisites_met(stage_code):
            raise RuntimeError(f"Prerequisites not met for stage {stage_code.value}")

        spec = STAGE_BY_CODE[stage_code]
        prog = self.stages[stage_code.value]
        tpl = get_template(self.project_type)
        prog.status = "in_progress"

        # 1. Materials consumption
        scaled_materials = {
            mat: max(1, int(round(Decimal(qty) * tpl.material_multiplier)))
            for mat, qty in spec.consumed_materials.items()
        }
        mat_result = market.consume_for_project(self.project_id, scaled_materials, supplier_node_id)
        prog.material_cost = mat_result["total_cost"]
        stage_delay = 0
        for mat, short_qty in mat_result["shortages"].items():
            delay = max(2, short_qty // 10 + 1)
            stage_delay += delay
            self.risks.record_material_shortage(
                market.label(mat, "en"),
                short_qty,
                delay_days=delay,
                extra_cost=money(Decimal(short_qty) * Decimal("15.00")),
                stage_code=stage_code.value,
            )
            prog.notes.append(f"Material shortage: {mat.value} (-{short_qty}), delay +{delay}d")

        # 2. Workforce & labor shortage
        missing_roles, labor_delay = roster.evaluate_shortage(spec.required_roles, self.project_id)
        if missing_roles:
            stage_delay += labor_delay
            summary = ", ".join(f"{r.value}:{cnt}" for r, cnt in missing_roles.items())
            self.risks.record_labor_shortage(summary, labor_delay, stage_code=stage_code.value)
            prog.notes.append(f"Labor shortage: {summary}, delay +{labor_delay}d")
        prog.labor_cost = roster.compute_payroll(prog.planned_duration_days, spec.required_roles, self.project_id)

        # 3. Equipment rental / fuel / depreciation
        eq_cost = Decimal("0.00")
        for eq_type in spec.required_equipment:
            asset = equipment_mgr.find_or_rent(eq_type)
            usage = equipment_mgr.log_usage(
                asset.asset_id,
                self.project_id,
                stage_code.value,
                days=max(1, prog.planned_duration_days // 2),
                note=f"Stage {spec.order}: {spec.name_en}",
            )
            eq_cost += usage["total_cost"]
        prog.equipment_cost = money(eq_cost)

        # 4. Totals & completion
        prog.delay_days += stage_delay
        prog.actual_duration_days = prog.planned_duration_days + prog.delay_days
        prog.actual_cost = money(prog.material_cost + prog.labor_cost + prog.equipment_cost)
        self.risks.actual_cost = money(self.risks.actual_cost + prog.actual_cost)

        if extra_note:
            prog.notes.append(extra_note)
        prog.status = "completed"
        msg = (
            f"Completed stage {spec.order}/17 ({spec.name_en}): "
            f"cost={dec_to_str(prog.actual_cost)}, days={prog.actual_duration_days}"
        )
        self.milestone_logs.append(msg)
        self.risks.add_progress_report(msg)
        return prog

    def finalize_handover_and_deed(
        self,
        adapter: InMemoryUrbanPlanningAdapter,
        company: Company | None,
        handover_date: str = "2028-02-15",
    ) -> dict[str, str]:
        """Issue occupancy certificate (پایان کار), register building deed, and update contractor rating."""
        if self.stages[StageCode.INSPECTION.value].status != "completed":
            raise RuntimeError("Final inspection must be completed before handover")
        if self.stages[StageCode.OCCUPANCY_CERTIFICATE.value].status != "completed":
            raise RuntimeError("Occupancy certificate stage must be completed before deed registration")

        self.handover_date = handover_date
        self.occupancy_certificate_id = f"OC-{self.project_id}"
        self.building_deed_id = f"DEED-{self.project_id}"
        self.status = "completed"
        reg = adapter.register_occupancy_and_deed(
            self.parcel_id,
            self.permit_id or "",
            self.building_deed_id,
            self.occupancy_certificate_id,
        )
        if company is not None:
            on_time = self.risks.total_delay_days == 0
            q_score = self.risks.average_quality_score()
            company.record_project_completion(
                self.project_id,
                self.title,
                on_time=on_time,
                quality_score=q_score,
                contract_value=self.allocated_funding,
                had_dispute=self.risks.had_dispute,
            )
        self.milestone_logs.append(
            f"Issued occupancy certificate {self.occupancy_certificate_id} and registered deed {self.building_deed_id}"
        )
        return {
            "occupancy_certificate_id": self.occupancy_certificate_id,
            "building_deed_id": self.building_deed_id,
            "registry_status": reg["status"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title": self.title,
            "owner_name": self.owner_name,
            "parcel_id": self.parcel_id,
            "project_type": self.project_type.value,
            "target_area_sqm": dec_to_str(self.target_area_sqm),
            "floor_count": self.floor_count,
            "architectural_design_ref": self.architectural_design_ref,
            "estimated_budget": dec_to_str(self.estimated_budget),
            "permit_id": self.permit_id,
            "contractor_company_id": self.contractor_company_id,
            "architect_company_id": self.architect_company_id,
            "contract_signed": self.contract_signed,
            "allocated_funding": dec_to_str(self.allocated_funding),
            "status": self.status,
            "kickoff_date": self.kickoff_date,
            "handover_date": self.handover_date,
            "occupancy_certificate_id": self.occupancy_certificate_id,
            "building_deed_id": self.building_deed_id,
            "milestone_logs": list(self.milestone_logs),
            "stages": {k: v.to_dict() for k, v in self.stages.items()},
            "risks": self.risks.to_dict(),
            "owner_is_blind": self.owner_is_blind,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConstructionProject":
        proj = cls(
            project_id=data["project_id"],
            title=data["title"],
            owner_name=data["owner_name"],
            parcel_id=data["parcel_id"],
            project_type=ProjectTypeCode(data["project_type"]),
            target_area_sqm=str_to_dec(data["target_area_sqm"]),
            floor_count=int(data["floor_count"]),
            architectural_design_ref=data["architectural_design_ref"],
            estimated_budget=str_to_dec(data["estimated_budget"]),
            permit_id=data.get("permit_id"),
            contractor_company_id=data.get("contractor_company_id"),
            architect_company_id=data.get("architect_company_id"),
            contract_signed=bool(data.get("contract_signed", False)),
            allocated_funding=str_to_dec(data.get("allocated_funding", "0.00")),
            status=data.get("status", "planned"),
            kickoff_date=data.get("kickoff_date", ""),
            handover_date=data.get("handover_date", ""),
            occupancy_certificate_id=data.get("occupancy_certificate_id"),
            building_deed_id=data.get("building_deed_id"),
            milestone_logs=list(data.get("milestone_logs", [])),
            stages={k: StageProgress.from_dict(v) for k, v in data.get("stages", {}).items()},
            risks=ProjectRiskLedger.from_dict(data["risks"]) if data.get("risks") else None,
            owner_is_blind=bool(data.get("owner_is_blind", False)),
        )
        return proj


class ConstructionWorld:
    """Top-level serializable container for Package 02 state."""

    def __init__(
        self,
        adapter: InMemoryUrbanPlanningAdapter | None = None,
        companies: dict[str, Company] | None = None,
        market: MaterialMarket | None = None,
        equipment_mgr: EquipmentManager | None = None,
        roster: WorkforceRoster | None = None,
        projects: dict[str, ConstructionProject] | None = None,
    ) -> None:
        self.adapter = adapter or InMemoryUrbanPlanningAdapter()
        self.companies = companies if companies is not None else build_default_companies()
        self.market = market or build_default_market()
        self.equipment_mgr = equipment_mgr or EquipmentManager()
        self.roster = roster or build_default_roster()
        self.projects = projects or {}

    def create_project(
        self,
        project_id: str,
        title: str,
        owner_name: str,
        parcel_id: str,
        project_type: ProjectTypeCode,
        target_area_sqm: Decimal | None = None,
        floor_count: int | None = None,
        architectural_design_ref: str = "ARCH-PLAN-001",
    ) -> ConstructionProject:
        tpl = get_template(project_type)
        area = money(target_area_sqm) if target_area_sqm is not None else tpl.default_area_sqm
        floors = int(floor_count) if floor_count is not None else tpl.default_floors
        ok, reason = self.adapter.verify_zoning_compatibility(parcel_id, tpl.code.value, floors, area)
        if not ok:
            raise ValueError(f"Zoning check failed: {reason}")
        est = estimate_base_budget(tpl.code, area, floors)
        project = ConstructionProject(
            project_id=project_id,
            title=title,
            owner_name=owner_name,
            parcel_id=parcel_id,
            project_type=tpl.code,
            target_area_sqm=area,
            floor_count=floors,
            architectural_design_ref=architectural_design_ref,
            estimated_budget=est,
        )
        self.projects[project_id] = project
        return project

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "adapter": self.adapter.to_dict(),
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "market": self.market.to_dict(),
            "equipment_mgr": self.equipment_mgr.to_dict(),
            "roster": self.roster.to_dict(),
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConstructionWorld":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        return cls(
            adapter=InMemoryUrbanPlanningAdapter.from_dict(data.get("adapter", {})),
            companies={k: Company.from_dict(v) for k, v in data.get("companies", {}).items()},
            market=MaterialMarket.from_dict(data.get("market", {})),
            equipment_mgr=EquipmentManager.from_dict(data.get("equipment_mgr", {})),
            roster=WorkforceRoster.from_dict(data.get("roster", {})),
            projects={k: ConstructionProject.from_dict(v) for k, v in data.get("projects", {}).items()},
        )
