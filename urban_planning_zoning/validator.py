"""Section G: Map and logical validation tools with structured error report export."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .geography import GeographyRegistry
from .models import load_json
from .parcels import Parcel

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    severity: str  # "critical" | "high" | "medium"
    entity_type: str
    entity_id: str
    message_en: str
    message_fa: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "message_en": self.message_en,
            "message_fa": self.message_fa,
        }


@dataclass
class MapValidationReport:
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    counts_by_code: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "issue_count": len(self.issues),
            "counts_by_code": dict(self.counts_by_code),
            "issues": [i.to_dict() for i in self.issues],
        }


class MapValidator:
    """Validates parcel IDs, zoning assignment, buildings, geo links, and zoning conflicts."""

    def __init__(self, rules_path: Optional[Path] = None) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        raw = load_json(self.rules_path)
        self.conflict_matrix: List[Dict[str, str]] = raw.get("zone_conflicts", [])

    def _find_conflict(self, zone_a: str, zone_b: str) -> Optional[Dict[str, str]]:
        for rule in self.conflict_matrix:
            a, b = rule["zone_a"], rule["zone_b"]
            if (zone_a == a and zone_b == b) or (zone_a == b and zone_b == a):
                return rule
        return None

    def validate(
        self,
        parcels: List[Parcel],
        buildings: Dict[str, str],  # building_id -> parcel_id
        geography: GeographyRegistry,
    ) -> MapValidationReport:
        issues: List[ValidationIssue] = []
        seen_ids: Set[str] = set()
        parcel_by_id: Dict[str, Parcel] = {}

        # 1. Missing & 2. Duplicate parcel IDs
        for idx, parcel in enumerate(parcels):
            pid = (parcel.parcel_id or "").strip()
            if not pid:
                issues.append(
                    ValidationIssue(
                        code="MISSING_PARCEL_ID",
                        severity="critical",
                        entity_type="parcel",
                        entity_id=f"index:{idx}",
                        message_en="Parcel is missing a parcel_id.",
                        message_fa="پلاک فاقد شناسه است.",
                    )
                )
                continue
            if pid in seen_ids:
                issues.append(
                    ValidationIssue(
                        code="DUPLICATE_PARCEL_ID",
                        severity="critical",
                        entity_type="parcel",
                        entity_id=pid,
                        message_en=f"Duplicate parcel_id detected: {pid}.",
                        message_fa=f"شناسه پلاک تکراری شناسایی شد: {pid}.",
                    )
                )
            else:
                seen_ids.add(pid)
                parcel_by_id[pid] = parcel

            # 3. Parcels without zoning
            if not parcel.zone_type:
                issues.append(
                    ValidationIssue(
                        code="PARCEL_WITHOUT_ZONING",
                        severity="high",
                        entity_type="parcel",
                        entity_id=pid,
                        message_en=f"Parcel {pid} has no assigned zone_type.",
                        message_fa=f"پلاک {pid} فاقد کاربری مصوب است.",
                    )
                )

            # 5. Broken geographic links
            ok, geo_errors = geography.validate_ref(parcel.geo)
            if not ok:
                issues.append(
                    ValidationIssue(
                        code="BROKEN_GEO_LINK",
                        severity="high",
                        entity_type="parcel",
                        entity_id=pid,
                        message_en=f"Broken geographic links: {', '.join(geo_errors)}.",
                        message_fa=f"پیوند جغرافیایی نامعتبر: {', '.join(geo_errors)}.",
                    )
                )

        # 4. Buildings without parcels
        for bld_id, ref_pid in buildings.items():
            if not ref_pid or ref_pid not in parcel_by_id:
                issues.append(
                    ValidationIssue(
                        code="BUILDING_WITHOUT_PARCEL",
                        severity="critical",
                        entity_type="building",
                        entity_id=bld_id,
                        message_en=f"Building {bld_id} references missing parcel '{ref_pid}'.",
                        message_fa=f"ساختمان {bld_id} به پلاک ناموجود '{ref_pid}' ارجاع می‌دهد.",
                    )
                )

        # 6. Zoning conflicts between adjacent parcels
        checked_pairs: Set[Tuple[str, str]] = set()
        for parcel in parcel_by_id.values():
            if not parcel.zone_type:
                continue
            for adj_id in parcel.adjacent_parcel_ids:
                other = parcel_by_id.get(adj_id)
                if not other or not other.zone_type:
                    continue
                pair = tuple(sorted((parcel.parcel_id, adj_id)))
                if pair in checked_pairs:
                    continue
                checked_pairs.add(pair)
                conflict = self._find_conflict(parcel.zone_type, other.zone_type)
                if conflict:
                    issues.append(
                        ValidationIssue(
                            code="ZONING_CONFLICT",
                            severity=conflict.get("severity", "high"),
                            entity_type="parcel_pair",
                            entity_id=f"{pair[0]}<->{pair[1]}",
                            message_en=conflict["reason_en"],
                            message_fa=conflict["reason_fa"],
                        )
                    )

        counts: Dict[str, int] = {}
        for issue in issues:
            counts[issue.code] = counts.get(issue.code, 0) + 1

        return MapValidationReport(
            is_valid=(len(issues) == 0),
            issues=issues,
            counts_by_code=counts,
        )
