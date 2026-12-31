"""Section C: Data-driven urban regulations, compliance checker, and violation reporting."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import dec_str, load_json, to_decimal
from .parcels import Parcel

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


@dataclass
class BuildingPlan:
    """Proposed or existing building plan checked against zoning regulations."""

    plan_id: str
    parcel_id: str
    height_m: Decimal
    floors: int
    footprint_sqm: Decimal
    total_floor_area_sqm: Decimal
    setbacks_m: Dict[str, Decimal]
    open_space_ratio: Decimal
    parking_spaces: int
    units: int = 1
    mixed_use_requested: bool = False
    is_special_structure: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "parcel_id": self.parcel_id,
            "height_m": dec_str(self.height_m),
            "floors": self.floors,
            "footprint_sqm": dec_str(self.footprint_sqm),
            "total_floor_area_sqm": dec_str(self.total_floor_area_sqm),
            "setbacks_m": {k: dec_str(v) for k, v in self.setbacks_m.items()},
            "open_space_ratio": dec_str(self.open_space_ratio),
            "parking_spaces": self.parking_spaces,
            "units": self.units,
            "mixed_use_requested": self.mixed_use_requested,
            "is_special_structure": self.is_special_structure,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BuildingPlan":
        return cls(
            plan_id=data["plan_id"],
            parcel_id=data["parcel_id"],
            height_m=to_decimal(data["height_m"]),
            floors=int(data["floors"]),
            footprint_sqm=to_decimal(data["footprint_sqm"]),
            total_floor_area_sqm=to_decimal(data["total_floor_area_sqm"]),
            setbacks_m={k: to_decimal(v) for k, v in data["setbacks_m"].items()},
            open_space_ratio=to_decimal(data["open_space_ratio"]),
            parking_spaces=int(data["parking_spaces"]),
            units=int(data.get("units", 1)),
            mixed_use_requested=bool(data.get("mixed_use_requested", False)),
            is_special_structure=bool(data.get("is_special_structure", False)),
        )


@dataclass(frozen=True)
class Violation:
    code: str
    severity: str  # "critical" | "high" | "medium"
    message_en: str
    message_fa: str
    actual: str
    limit: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "actual": self.actual,
            "limit": self.limit,
        }


@dataclass
class ComplianceReport:
    plan_id: str
    parcel_id: str
    zone_type: str
    district_id: str
    overlay_id: Optional[str]
    compliant: bool
    violations: List[Violation] = field(default_factory=list)
    effective_rules: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "parcel_id": self.parcel_id,
            "zone_type": self.zone_type,
            "district_id": self.district_id,
            "overlay_id": self.overlay_id,
            "compliant": self.compliant,
            "violation_count": len(self.violations),
            "violations": [v.to_dict() for v in self.violations],
            "effective_rules": copy.deepcopy(self.effective_rules),
        }

    def format_text(self, lang: str = "en") -> str:
        if self.compliant:
            return (
                f"نقشه {self.plan_id} روی پلاک {self.parcel_id} مطابق ضوابط است."
                if lang == "fa"
                else f"Plan {self.plan_id} on parcel {self.parcel_id} is compliant."
            )
        header = (
            f"گزارش تخلفات نقشه {self.plan_id} ({len(self.violations)} مورد):"
            if lang == "fa"
            else f"Violation report for plan {self.plan_id} ({len(self.violations)} issues):"
        )
        lines = [header]
        for v in self.violations:
            msg = v.message_fa if lang == "fa" else v.message_en
            lines.append(f"- [{v.severity.upper()}] {v.code}: {msg} (actual={v.actual}, limit={v.limit})")
        return "\n".join(lines)


class RegulationsEngine:
    """Loads all zoning and building rules from JSON with zero hardcoded magic numbers."""

    def __init__(self, rules_path: Optional[Path] = None) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        self.raw_data: Dict[str, Any] = load_json(self.rules_path)
        self.defaults: Dict[str, Any] = self.raw_data["defaults"]
        self.zones: Dict[str, Dict[str, Any]] = self.raw_data["zones"]
        self.overlays: Dict[str, Dict[str, Any]] = self.raw_data.get("mixed_use_overlays", {})
        self.district_overrides: Dict[str, Dict[str, Any]] = self.raw_data.get("district_overrides", {})

    def get_effective_rules(
        self,
        zone_type: str,
        district_id: Optional[str] = None,
        overlay_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if zone_type not in self.zones:
            raise KeyError(f"Unknown zone type: {zone_type}")

        rules = copy.deepcopy(self.defaults)
        zone_spec = copy.deepcopy(self.zones[zone_type])
        for k, v in zone_spec.items():
            if k == "setbacks_m" and isinstance(v, dict):
                rules["setbacks_m"].update(v)
            else:
                rules[k] = v

        # Apply district-specific overrides
        if district_id and district_id in self.district_overrides:
            dist_zone_ov = self.district_overrides[district_id].get("zones", {}).get(zone_type, {})
            for k, v in dist_zone_ov.items():
                if k == "setbacks_m" and isinstance(v, dict):
                    rules["setbacks_m"].update(v)
                else:
                    rules[k] = v

        # Apply mixed-use / heritage / transit overlay modifiers
        if overlay_id and overlay_id in self.overlays:
            ov = self.overlays[overlay_id]
            if "far_bonus" in ov:
                rules["floor_area_ratio"] = dec_str(
                    to_decimal(rules["floor_area_ratio"]) + to_decimal(ov["far_bonus"])
                )
            if "max_floors_bonus" in ov:
                rules["max_floors"] = int(rules["max_floors"]) + int(ov["max_floors_bonus"])
            if "max_height_cap_m" in ov:
                cap = to_decimal(ov["max_height_cap_m"])
                if to_decimal(rules["max_height_m"]) > cap:
                    rules["max_height_m"] = dec_str(cap)
            if "max_floors_cap" in ov:
                fcap = int(ov["max_floors_cap"])
                if int(rules["max_floors"]) > fcap:
                    rules["max_floors"] = fcap
            if "parking_discount_ratio" in ov:
                discount = Decimal("1.00") - to_decimal(ov["parking_discount_ratio"])
                rules["parking_per_100_sqm"] = dec_str(to_decimal(rules["parking_per_100_sqm"]) * discount)
                rules["parking_per_unit"] = dec_str(to_decimal(rules["parking_per_unit"]) * discount)

        return rules

    def required_parking(self, plan: BuildingPlan, rules: Dict[str, Any]) -> int:
        per_100 = to_decimal(rules["parking_per_100_sqm"])
        per_unit = to_decimal(rules["parking_per_unit"])
        by_area = (plan.total_floor_area_sqm / Decimal("100")) * per_100
        by_units = Decimal(str(plan.units)) * per_unit
        needed = by_area + by_units
        # Ceiling to whole parking space
        int_part = int(needed)
        return int_part + 1 if needed > Decimal(str(int_part)) else int_part

    def check_compliance(self, parcel: Parcel, plan: BuildingPlan) -> ComplianceReport:
        if not parcel.zone_type:
            return ComplianceReport(
                plan_id=plan.plan_id,
                parcel_id=parcel.parcel_id,
                zone_type="",
                district_id=parcel.geo.district_id,
                overlay_id=parcel.overlay_id,
                compliant=False,
                violations=[
                    Violation(
                        code="MISSING_ZONING",
                        severity="critical",
                        message_en="Parcel has no assigned zoning classification.",
                        message_fa="برای این پلاک کاربری تعیین نشده است.",
                        actual="none",
                        limit="valid_zone",
                    )
                ],
            )

        rules = self.get_effective_rules(
            zone_type=parcel.zone_type,
            district_id=parcel.geo.district_id,
            overlay_id=parcel.overlay_id,
        )
        violations: List[Violation] = []

        if not rules.get("buildable", True) or not parcel.buildable:
            violations.append(
                Violation(
                    code="NON_BUILDABLE_PARCEL",
                    severity="critical",
                    message_en="Construction is prohibited on this parcel/zone.",
                    message_fa="ساخت‌وساز در این پلاک یا کاربری ممنوع است.",
                    actual="build_requested",
                    limit="non_buildable",
                )
            )

        max_height = to_decimal(rules["max_height_m"])
        if plan.height_m > max_height:
            violations.append(
                Violation(
                    code="MAX_HEIGHT_EXCEEDED",
                    severity="high",
                    message_en="Building height exceeds maximum allowed height.",
                    message_fa="ارتفاع ساختمان بیش از حداکثر مجاز است.",
                    actual=dec_str(plan.height_m),
                    limit=dec_str(max_height),
                )
            )

        max_floors = int(rules["max_floors"])
        if plan.floors > max_floors:
            violations.append(
                Violation(
                    code="MAX_FLOORS_EXCEEDED",
                    severity="high",
                    message_en="Floor count exceeds maximum allowed floors.",
                    message_fa="تعداد طبقات بیش از حداکثر مجاز است.",
                    actual=str(plan.floors),
                    limit=str(max_floors),
                )
            )

        area = parcel.area_sqm
        if area > Decimal("0.00"):
            gcr = to_decimal(plan.footprint_sqm / area)
            max_gcr = to_decimal(rules["ground_coverage_ratio"])
            if gcr > max_gcr:
                violations.append(
                    Violation(
                        code="GROUND_COVERAGE_EXCEEDED",
                        severity="high",
                        message_en="Ground coverage ratio (سطح اشغال) exceeds limit.",
                        message_fa="سطح اشغال بیش از حد مجاز است.",
                        actual=dec_str(gcr),
                        limit=dec_str(max_gcr),
                    )
                )

            far = to_decimal(plan.total_floor_area_sqm / area)
            max_far = to_decimal(rules["floor_area_ratio"])
            if far > max_far:
                violations.append(
                    Violation(
                        code="FAR_EXCEEDED",
                        severity="high",
                        message_en="Floor-area ratio / density (تراکم ساختمانی) exceeds limit.",
                        message_fa="تراکم ساختمانی بیش از حد مجاز است.",
                        actual=dec_str(far),
                        limit=dec_str(max_far),
                    )
                )

        req_setbacks = rules["setbacks_m"]
        for side in ("front", "back", "left", "right"):
            min_sb = to_decimal(req_setbacks[side])
            actual_sb = to_decimal(plan.setbacks_m.get(side, Decimal("0.00")))
            if actual_sb < min_sb:
                violations.append(
                    Violation(
                        code=f"SETBACK_{side.upper()}_VIOLATION",
                        severity="medium",
                        message_en=f"{side.capitalize()} setback is smaller than required minimum.",
                        message_fa=f"عقب‌نشینی ضلع {side} کمتر از حداقل مجاز است.",
                        actual=dec_str(actual_sb),
                        limit=dec_str(min_sb),
                    )
                )

        min_open = to_decimal(rules["mandatory_open_space_ratio"])
        if plan.open_space_ratio < min_open:
            violations.append(
                Violation(
                    code="OPEN_SPACE_DEFICIT",
                    severity="medium",
                    message_en="Mandatory open space ratio is below minimum.",
                    message_fa="نسبت فضای باز اجباری کمتر از حداقل مجاز است.",
                    actual=dec_str(plan.open_space_ratio),
                    limit=dec_str(min_open),
                )
            )

        min_parking = self.required_parking(plan, rules)
        if plan.parking_spaces < min_parking:
            violations.append(
                Violation(
                    code="PARKING_DEFICIT",
                    severity="medium",
                    message_en="Parking spaces are below required minimum.",
                    message_fa="تعداد پارکینگ کمتر از حداقل الزامی است.",
                    actual=str(plan.parking_spaces),
                    limit=str(min_parking),
                )
            )

        if plan.mixed_use_requested and not rules.get("mixed_use_allowed", False):
            violations.append(
                Violation(
                    code="MIXED_USE_NOT_ALLOWED",
                    severity="high",
                    message_en="Mixed-use development is not allowed in this zone.",
                    message_fa="کاربری مختلط در این پهنه مجاز نیست.",
                    actual="mixed_use_requested",
                    limit="false",
                )
            )

        special_limit = rules.get("special_land_build_limit")
        if special_limit and not plan.is_special_structure:
            violations.append(
                Violation(
                    code="SPECIAL_LAND_RESTRICTION",
                    severity="high",
                    message_en=f"Special-land build limit applies: {special_limit}.",
                    message_fa=f"محدودیت ساخت ویژه اعمال می‌شود: {special_limit}.",
                    actual="standard_structure",
                    limit=str(special_limit),
                )
            )

        return ComplianceReport(
            plan_id=plan.plan_id,
            parcel_id=parcel.parcel_id,
            zone_type=parcel.zone_type,
            district_id=parcel.geo.district_id,
            overlay_id=parcel.overlay_id,
            compliant=(len(violations) == 0),
            violations=violations,
            effective_rules=rules,
        )
