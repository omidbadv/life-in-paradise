"""Section H: Keyboard-first, NVDA-friendly, bilingual (fa/en) text-first CLI."""

from __future__ import annotations

from typing import Callable, List, Optional

from .accessibility import AccessibleMessage, MessageCatalog, get_direction
from .models import dec_str, to_decimal
from .permits import PermitType
from .regulations import BuildingPlan
from .sample_district import build_central_harbor_district
from .state import UrbanDistrictState


class UrbanPlanningCLI:
    """Text-first screen-reader-friendly CLI (no forced custom TTS engine)."""

    def __init__(
        self,
        state: Optional[UrbanDistrictState] = None,
        lang: str = "en",
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.state = state or build_central_harbor_district()
        self.lang = lang if lang in ("en", "fa") else "en"
        self.catalog = MessageCatalog()
        self._input = input_fn
        self._output = output_fn
        self._permit_seq = len(self.state.permit_office.applications) + 1

    def _emit(self, msg: AccessibleMessage) -> str:
        line = msg.format_cli(self.lang)
        self._output(line)
        return line

    def _emit_plain(self, text_en: str, text_fa: str, aria_live: str = "polite") -> str:
        msg = AccessibleMessage(
            text_en=text_en,
            text_fa=text_fa,
            aria_live=aria_live,
            role="alert" if aria_live == "assertive" else "status",
        )
        return self._emit(msg)

    def show_parcel_details(self, parcel_id: str) -> str:
        parcel = self.state.parcels.get(parcel_id)
        if not parcel:
            return self._emit(self.catalog.build("parcel_not_found", aria_live="assertive"))
        zone_label_en = self.state.zoning.get_zone_label(parcel.zone_type, "en") if parcel.zone_type else "unassigned"
        zone_label_fa = self.state.zoning.get_zone_label(parcel.zone_type, "fa") if parcel.zone_type else "تعیین‌نشده"
        text_en = (
            f"Parcel {parcel.parcel_id} | Zone: {zone_label_en} | "
            f"Area: {dec_str(parcel.area_sqm)} sqm | Status: {parcel.ownership_status.value} | "
            f"Base value: {dec_str(parcel.base_value)} | Owner: {parcel.owner_id} | "
            f"Roads: {', '.join(parcel.road_connections) or 'none'}"
        )
        text_fa = (
            f"پلاک {parcel.parcel_id} | کاربری: {zone_label_fa} | "
            f"مساحت: {dec_str(parcel.area_sqm)} مترمربع | وضعیت: {parcel.ownership_status.value} | "
            f"ارزش پایه: {dec_str(parcel.base_value)} | مالک: {parcel.owner_id} | "
            f"دسترسی معابر: {', '.join(parcel.road_connections) or 'ندارد'}"
        )
        return self._emit_plain(text_en, text_fa, aria_live="polite")

    def search_land_for_sale(self) -> List[str]:
        listings = self.state.list_purchasable_parcels()
        if not listings:
            return [self._emit(self.catalog.build("no_land_for_sale", aria_live="polite"))]
        out: List[str] = [self._emit(self.catalog.build("for_sale_header", aria_live="polite"))]
        for p in listings:
            price = dec_str(p.asking_price if p.asking_price is not None else p.base_value)
            out.append(
                self._emit_plain(
                    f"- {p.parcel_id} ({p.zone_type}): {dec_str(p.area_sqm)} sqm, price {price}",
                    f"- {p.parcel_id} ({p.zone_type}): {dec_str(p.area_sqm)} مترمربع، قیمت {price}",
                    aria_live="polite",
                )
            )
        return out

    def check_sample_plan(self, parcel_id: str, height_m: str = "18.00", floors: int = 5) -> str:
        parcel = self.state.parcels.get(parcel_id)
        if not parcel:
            return self._emit(self.catalog.build("parcel_not_found", aria_live="assertive"))
        area = parcel.area_sqm
        plan = BuildingPlan(
            plan_id=f"CHECK-{parcel_id}",
            parcel_id=parcel_id,
            height_m=to_decimal(height_m),
            floors=floors,
            footprint_sqm=to_decimal(area * to_decimal("0.45")),
            total_floor_area_sqm=to_decimal(area * to_decimal("2.00")),
            setbacks_m={
                "front": to_decimal("4.00"),
                "back": to_decimal("4.00"),
                "left": to_decimal("3.00"),
                "right": to_decimal("3.00"),
            },
            open_space_ratio=to_decimal("0.30"),
            parking_spaces=60,
            units=8,
        )
        report = self.state.regulations.check_compliance(parcel, plan)
        aria = "polite" if report.compliant else "assertive"
        return self._emit_plain(report.format_text("en"), report.format_text("fa"), aria_live=aria)

    def submit_building_permit(
        self,
        parcel_id: str,
        applicant_id: str = "PLAYER-001",
        height_m: str = "18.00",
        floors: int = 5,
    ) -> str:
        parcel = self.state.parcels.get(parcel_id)
        if not parcel:
            return self._emit(self.catalog.build("parcel_not_found", aria_live="assertive"))
        permit_id = f"PRM-CLI-{self._permit_seq:03d}"
        self._permit_seq += 1
        area = parcel.area_sqm
        plan = BuildingPlan(
            plan_id=f"PLAN-{permit_id}",
            parcel_id=parcel_id,
            height_m=to_decimal(height_m),
            floors=floors,
            footprint_sqm=to_decimal(area * to_decimal("0.45")),
            total_floor_area_sqm=to_decimal(area * to_decimal("2.00")),
            setbacks_m={
                "front": to_decimal("4.00"),
                "back": to_decimal("4.00"),
                "left": to_decimal("3.00"),
                "right": to_decimal("3.00"),
            },
            open_space_ratio=to_decimal("0.30"),
            parking_spaces=60,
            units=8,
        )
        docs = self.state.permit_office.required_documents(PermitType.BUILDING)
        self.state.permit_office.submit(
            permit_id=permit_id,
            permit_type=PermitType.BUILDING,
            parcel=parcel,
            applicant_id=applicant_id,
            submitted_documents=docs,
            building_plan=plan,
        )
        app = self.state.permit_office.review(permit_id, parcel)
        aria = "polite" if app.status.value == "approved" else "assertive"
        return self._emit_plain(
            f"Permit {permit_id} status: {app.status.value}, fee: {dec_str(app.fee_amount)}, turnaround: {app.turnaround_days} days.",
            f"پروانه {permit_id} وضعیت: {app.status.value}، عوارض: {dec_str(app.fee_amount)}، مدت بررسی: {app.turnaround_days} روز.",
            aria_live=aria,
        )

    def run(self) -> None:
        self._emit(self.catalog.build("app_title", aria_live="polite"))
        while True:
            self._emit(self.catalog.build("menu_prompt", aria_live="polite"))
            choice = self._input(self.catalog.get("enter_choice", self.lang)).strip()
            if choice == "0":
                self._emit(self.catalog.build("goodbye", aria_live="polite"))
                break
            if choice == "1":
                pid = self._input(self.catalog.get("enter_parcel_id", self.lang)).strip()
                self.show_parcel_details(pid)
            elif choice == "2":
                self.search_land_for_sale()
            elif choice == "3":
                pid = self._input(self.catalog.get("enter_parcel_id", self.lang)).strip()
                self.check_sample_plan(pid)
            elif choice == "4":
                pid = self._input(self.catalog.get("enter_parcel_id", self.lang)).strip()
                self.submit_building_permit(pid)
            elif choice == "5":
                self.lang = "fa" if self.lang == "en" else "en"
                self._emit_plain(
                    f"Language switched to English (dir={get_direction('en')}).",
                    f"زبان به فارسی تغییر یافت (dir={get_direction('fa')}).",
                    aria_live="polite",
                )
            else:
                self._emit(self.catalog.build("invalid_choice", aria_live="assertive"))


if __name__ == "__main__":
    UrbanPlanningCLI().run()
