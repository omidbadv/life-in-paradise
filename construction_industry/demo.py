"""Section I: Complete end-to-end simulation demo and bilingual NVDA-friendly report exporter."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from .adapters import InMemoryUrbanPlanningAdapter, ParcelRef, ZoningPermitRef
from .core import dec_to_str, money, pick_text, render_accessible_html_report, save_delta, save_snapshot
from .equipment import EquipmentType
from .materials import MaterialType
from .project_types import ProjectTypeCode
from .projects import ConstructionProject, ConstructionWorld
from .stages import STAGE_SEQUENCE, StageCode


def run_end_to_end_demo(export_dir: str | Path | None = None) -> dict[str, Any]:
    """Run a full construction project from parcel selection to occupancy certificate & deed."""
    adapter = InMemoryUrbanPlanningAdapter()
    parcel = ParcelRef(
        parcel_id="PARCEL-204",
        district="District 4 - Paradise Boulevard",
        zoning_type="mixed_use",
        area_sqm=Decimal("2000.00"),
        max_floors=10,
        max_coverage_ratio=Decimal("0.65"),
        owner_id="OWN-01",
        land_value=Decimal("1800000.00"),
    )
    adapter.register_parcel(parcel)

    world = ConstructionWorld(adapter=adapter)
    project = world.create_project(
        project_id="PRJ-204",
        title="Paradise Horizon Mixed-Use Complex",
        owner_name="Omid Developments",
        parcel_id=parcel.parcel_id,
        project_type=ProjectTypeCode.RESIDENTIAL_COMPLEX,
        target_area_sqm=Decimal("4800.00"),
        floor_count=6,
        architectural_design_ref="ARCH-HORIZON-V2",
    )

    # Save initial snapshot for delta demonstration
    initial_state = world.to_dict()

    # Link approved permit from urban_planning_zoning adapter
    permit = ZoningPermitRef(
        permit_id="PRM-204-A",
        parcel_id=parcel.parcel_id,
        zoning_type=parcel.zoning_type,
        approved_use=ProjectTypeCode.RESIDENTIAL_COMPLEX.value,
        approved_floors=6,
        approved_area_sqm=Decimal("4800.00"),
        status="approved",
        issued_on="2027-01-02",
    )
    adapter.register_permit(permit)
    project.link_permit(permit)

    # Sign contract & allocate funding
    contractor_id = "COMP-01"
    project.sign_contract(contractor_id, project.estimated_budget, architect_id="COMP-02")
    project.kickoff("2027-01-10")

    # Assign all default workers to this project
    for worker_id in list(world.roster.workers.keys()):
        world.roster.assign_to_project(worker_id, project.project_id)

    # Purchase one crane and rent other machines on demand
    owned_crane, crane_cost = world.equipment_mgr.purchase_equipment(EquipmentType.CRANE)
    world.companies[contractor_id].equipment_ids.append(owned_crane.asset_id)
    world.companies[contractor_id].adjust_capital(-crane_cost)

    # Inject a realistic material shortage before Structural Frame (steel)
    # and a price surge before Facade (glass)
    for spec in STAGE_SEQUENCE:
        if spec.code == StageCode.STRUCTURAL_FRAME:
            world.market.set_stock(MaterialType.STEEL, 30)  # triggers shortage against required ~50
            world.market.apply_price_change(MaterialType.STEEL, Decimal("12.50"), reason="Regional mill outage")
            project.risks.record_price_change("Steel", Decimal("12.50"), Decimal("4800.00"), stage_code=spec.code.value)

        if spec.code == StageCode.SLABS_ROOFS:
            # Pause & resume workflow plus design change order
            project.risks.pause_project("Waiting for structural steel restock", stage_code=spec.code.value)
            world.market.restock(MaterialType.STEEL, 500)
            project.risks.resume_project("Steel shipment arrived; double shift enabled", downtime_days=4, stage_code=spec.code.value)
            project.risks.record_change_order(
                "Reinforced rooftop solar pergola", Decimal("18500.00"), schedule_delta_days=2, stage_code=spec.code.value
            )

        if spec.code == StageCode.FACADE:
            world.market.apply_price_change(MaterialType.GLASS, Decimal("8.00"), reason="Import tariff update")
            dispute = project.risks.record_dispute(
                "Facade curtain-wall specification disagreement", delay_days=3, legal_cost=Decimal("2200.00"), stage_code=spec.code.value
            )
            project.risks.resolve_dispute(dispute.event_id, "Settled via architectural addendum")

        if spec.code == StageCode.INSPECTION:
            project.risks.record_quality_check(
                spec.code.value, "Parisa Ghasemi", Decimal("4.45"), notes="Structural, MEP, and HSE checks passed"
            )

        project.execute_stage(spec.code, world.market, world.roster, world.equipment_mgr)

    # Apply contractual delay penalty before finalizing
    penalty = project.risks.apply_contractual_penalty(reason="Net schedule delay penalty")
    handover = project.finalize_handover_and_deed(adapter, world.companies[contractor_id], handover_date="2028-04-02")

    final_state = world.to_dict()
    summary = {
        "project_id": project.project_id,
        "title": project.title,
        "parcel_id": project.parcel_id,
        "permit_id": project.permit_id,
        "stages_completed": sum(1 for s in project.stages.values() if s.status == "completed"),
        "estimated_budget": dec_to_str(project.estimated_budget),
        "actual_cost": dec_to_str(project.risks.actual_cost),
        "cost_overrun": dec_to_str(project.risks.cost_overrun),
        "total_delay_days": project.risks.total_delay_days,
        "penalty_charged": dec_to_str(penalty),
        "occupancy_certificate_id": handover["occupancy_certificate_id"],
        "building_deed_id": handover["building_deed_id"],
        "contractor_rating_after": dec_to_str(world.companies[contractor_id].rating),
        "invoices_count": len(world.market.invoices),
        "risk_events_count": len(project.risks.events),
    }

    exported_files: list[str] = []
    if export_dir is not None:
        out = Path(export_dir)
        out.mkdir(parents=True, exist_ok=True)
        snap_path = save_snapshot(final_state, out / "world_snapshot.json")
        delta_path = save_delta(initial_state, final_state, out / "world_delta.json")
        exported_files.extend([str(snap_path), str(delta_path)])

        for lang in ("en", "fa"):
            html = build_bilingual_html_report(project, summary, lang=lang)
            html_path = out / f"project_report_{lang}.html"
            html_path.write_text(html, encoding="utf-8")
            exported_files.append(str(html_path))

            txt = build_bilingual_text_report(project, summary, lang=lang)
            txt_path = out / f"project_report_{lang}.txt"
            txt_path.write_text(txt, encoding="utf-8")
            exported_files.append(str(txt_path))

    return {
        "world": world,
        "project": project,
        "summary": summary,
        "initial_state": initial_state,
        "final_state": final_state,
        "exported_files": exported_files,
    }


def build_bilingual_html_report(project: ConstructionProject, summary: dict[str, Any], lang: str = "en") -> str:
    title = pick_text(
        lang,
        f"Construction Report — {project.title}",
        f"گزارش پروژه ساختمانی — {project.title}",
    )
    status_msg = pick_text(
        lang,
        f"All {summary['stages_completed']}/17 stages completed. Occupancy certificate issued: {summary['occupancy_certificate_id']}.",
        f"تمام {summary['stages_completed']}/۱۷ مرحله تکمیل شد. گواهی پایان کار صادر شد: {summary['occupancy_certificate_id']}.",
    )
    alert_msg = pick_text(
        lang,
        f"Total delay recorded: {summary['total_delay_days']} days. Penalties: {summary['penalty_charged']}.",
        f"مجموع تأخیر ثبت‌شده: {summary['total_delay_days']} روز. جرایم: {summary['penalty_charged']}.",
    )
    sections = [
        (
            pick_text(lang, "Project Overview", "مشخصات کلی پروژه"),
            [
                pick_text(lang, f"Project ID: {summary['project_id']}", f"شناسه پروژه: {summary['project_id']}"),
                pick_text(lang, f"Parcel / Permit: {summary['parcel_id']} / {summary['permit_id']}", f"پلاک / پروانه: {summary['parcel_id']} / {summary['permit_id']}"),
                pick_text(lang, f"Building Deed: {summary['building_deed_id']}", f"سند ساختمان: {summary['building_deed_id']}"),
                pick_text(lang, f"Contractor Rating After Completion: {summary['contractor_rating_after']}", f"امتیاز پیمانکار پس از تکمیل: {summary['contractor_rating_after']}"),
            ],
        ),
        (
            pick_text(lang, "Financial & Risk Summary", "خلاصه مالی و ریسک‌ها"),
            [
                pick_text(lang, f"Estimated Budget: {summary['estimated_budget']}", f"بودجه برآوردی: {summary['estimated_budget']}"),
                pick_text(lang, f"Actual Cost: {summary['actual_cost']}", f"هزینه واقعی: {summary['actual_cost']}"),
                pick_text(lang, f"Cost Overrun: {summary['cost_overrun']}", f"اضافه‌هزینه: {summary['cost_overrun']}"),
                pick_text(lang, f"Invoices Generated: {summary['invoices_count']}", f"تعداد فاکتورها: {summary['invoices_count']}"),
                pick_text(lang, f"Risk Events Logged: {summary['risk_events_count']}", f"تعداد رویدادهای ریسک: {summary['risk_events_count']}"),
            ],
        ),
    ]
    return render_accessible_html_report(
        title=title,
        sections=sections,
        lang=lang,
        status_message=status_msg,
        alert_message=alert_msg,
    )


def build_bilingual_text_report(project: ConstructionProject, summary: dict[str, Any], lang: str = "en") -> str:
    lines = [
        pick_text(lang, f"=== {project.title} ===", f"=== {project.title} ==="),
        pick_text(lang, f"Project ID: {summary['project_id']}", f"شناسه پروژه: {summary['project_id']}"),
        pick_text(lang, f"Parcel: {summary['parcel_id']} | Permit: {summary['permit_id']}", f"پلاک: {summary['parcel_id']} | پروانه: {summary['permit_id']}"),
        pick_text(lang, f"Stages Completed: {summary['stages_completed']}/17", f"مراحل تکمیل‌شده: {summary['stages_completed']}/17"),
        pick_text(lang, f"Estimated Budget: {summary['estimated_budget']}", f"بودجه برآوردی: {summary['estimated_budget']}"),
        pick_text(lang, f"Actual Cost: {summary['actual_cost']}", f"هزینه واقعی: {summary['actual_cost']}"),
        pick_text(lang, f"Delay Days: {summary['total_delay_days']} | Penalties: {summary['penalty_charged']}", f"تأخیر: {summary['total_delay_days']} روز | جرایم: {summary['penalty_charged']}"),
        pick_text(lang, f"Occupancy Certificate: {summary['occupancy_certificate_id']}", f"گواهی پایان کار: {summary['occupancy_certificate_id']}"),
        pick_text(lang, f"Building Deed: {summary['building_deed_id']}", f"سند ساختمان: {summary['building_deed_id']}"),
        pick_text(lang, f"Contractor Rating: {summary['contractor_rating_after']}", f"امتیاز پیمانکار: {summary['contractor_rating_after']}"),
    ]
    return "\n".join(lines)
