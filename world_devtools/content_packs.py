"""Content Pack Manager & Data-Driven Template Validator (Sections 44–45).

Provides:
- Data-driven templates for all 16 world entity categories.
- World validator detecting missing required fields, duplicate IDs, and broken links.
- Versioned expansion content pack manager with enable/disable, dependency checks,
  ID collision blocking, and compatibility checking.
- Delta JSON save/load helpers preserving ``Decimal`` precision and ``schema_version = 1``.
"""

from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

SCHEMA_VERSION: int = 1
ENGINE_VERSION: str = "1.0.0"

ENTITY_TYPES: Tuple[str, ...] = (
    "provinces",
    "cities",
    "districts",
    "neighborhoods",
    "streets",
    "buildings",
    "businesses",
    "npcs",
    "families",
    "companies",
    "jobs",
    "contracts",
    "missions",
    "events",
    "transport",
    "infra",
)

# Template schemas: required fields, optional defaults, and foreign-key link mappings.
# Link mapping format: field_name -> target_entity_type (list of refs supported if str or list).
ENTITY_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "provinces": {
        "required": ("id", "name"),
        "defaults": {"name_fa": "", "population": 0, "gdp": "0.00"},
        "links": {},
        "decimal_fields": ("gdp",),
    },
    "cities": {
        "required": ("id", "name", "province_id"),
        "defaults": {"name_fa": "", "population": 0, "housing_capacity": 0, "tourism_index": "1.00"},
        "links": {"province_id": "provinces"},
        "decimal_fields": ("tourism_index",),
    },
    "districts": {
        "required": ("id", "name", "city_id"),
        "defaults": {"name_fa": "", "zoning": "mixed", "land_value": "100.00"},
        "links": {"city_id": "cities"},
        "decimal_fields": ("land_value",),
    },
    "neighborhoods": {
        "required": ("id", "name", "district_id"),
        "defaults": {"name_fa": "", "safety_score": "0.80"},
        "links": {"district_id": "districts"},
        "decimal_fields": ("safety_score",),
    },
    "streets": {
        "required": ("id", "name", "neighborhood_id"),
        "defaults": {"name_fa": "", "length_m": 250, "lanes": 2},
        "links": {"neighborhood_id": "neighborhoods"},
        "decimal_fields": (),
    },
    "buildings": {
        "required": ("id", "name", "street_id", "building_type"),
        "defaults": {"name_fa": "", "capacity": 10, "value": "50000.00"},
        "links": {"street_id": "streets"},
        "decimal_fields": ("value",),
    },
    "businesses": {
        "required": ("id", "name", "building_id", "company_id"),
        "defaults": {"name_fa": "", "revenue": "0.00", "production": "0.00", "consumption": "0.00"},
        "links": {"building_id": "buildings", "company_id": "companies"},
        "decimal_fields": ("revenue", "production", "consumption"),
    },
    "npcs": {
        "required": ("id", "name", "city_id"),
        "defaults": {"name_fa": "", "family_id": None, "job_id": None, "balance": "0.00"},
        "links": {"city_id": "cities", "family_id": "families", "job_id": "jobs"},
        "decimal_fields": ("balance",),
    },
    "families": {
        "required": ("id", "name", "city_id"),
        "defaults": {"name_fa": "", "member_ids": [], "household_income": "0.00"},
        "links": {"city_id": "cities", "member_ids": "npcs"},
        "decimal_fields": ("household_income",),
    },
    "companies": {
        "required": ("id", "name", "city_id"),
        "defaults": {"name_fa": "", "sector": "services", "capital": "10000.00", "production": "0.00"},
        "links": {"city_id": "cities"},
        "decimal_fields": ("capital", "production"),
    },
    "jobs": {
        "required": ("id", "title", "company_id", "salary"),
        "defaults": {"title_fa": "", "openings": 1},
        "links": {"company_id": "companies"},
        "decimal_fields": ("salary",),
    },
    "contracts": {
        "required": ("id", "title", "company_id", "value"),
        "defaults": {"title_fa": "", "status": "active", "counterparty_id": None},
        "links": {"company_id": "companies", "counterparty_id": "companies"},
        "decimal_fields": ("value",),
    },
    "missions": {
        "required": ("id", "title", "city_id"),
        "defaults": {"title_fa": "", "status": "active", "reward": "0.00"},
        "links": {"city_id": "cities"},
        "decimal_fields": ("reward",),
    },
    "events": {
        "required": ("id", "title", "city_id"),
        "defaults": {"title_fa": "", "status": "queued", "economic_impact": "0.00"},
        "links": {"city_id": "cities"},
        "decimal_fields": ("economic_impact",),
    },
    "transport": {
        "required": ("id", "name", "city_id", "mode"),
        "defaults": {"name_fa": "", "capacity": 100, "operating_cost": "0.00", "active": True},
        "links": {"city_id": "cities"},
        "decimal_fields": ("operating_cost",),
    },
    "infra": {
        "required": ("id", "name", "city_id", "category"),
        "defaults": {"name_fa": "", "status": "operational", "health": "1.00", "maintenance_cost": "0.00"},
        "links": {"city_id": "cities"},
        "decimal_fields": ("health", "maintenance_cost"),
    },
}

_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse_semver(version: str) -> Tuple[int, int, int]:
    """Parse a strict ``MAJOR.MINOR.PATCH`` semantic version string."""
    match = _VERSION_RE.match(version.strip())
    if not match:
        raise ValueError(f"Invalid semver version: {version!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def to_decimal(value: Any, default: str = "0.00") -> Decimal:
    """Safely convert numeric/string input to ``Decimal`` without float drift."""
    if isinstance(value, Decimal):
        return value
    if value is None or value == "":
        return Decimal(default)
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal(default)


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, set):
        return sorted(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def normalize_world_data(raw_world: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure schema_version and all 16 entity collections exist in a world dict."""
    world = copy.deepcopy(raw_world) if raw_world else {}
    world.setdefault("schema_version", SCHEMA_VERSION)
    entities = world.setdefault("entities", {})
    for etype in ENTITY_TYPES:
        if etype in world and etype not in entities and isinstance(world[etype], list):
            entities[etype] = world.pop(etype)
        entities.setdefault(etype, [])
    world.setdefault("event_queue", [])
    world.setdefault("meta", {})
    return world


class EntityTemplateRegistry:
    """Creates validated, defaulted records from the 16 data-driven entity templates."""

    def __init__(self, templates: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
        self._templates = copy.deepcopy(templates or ENTITY_TEMPLATES)

    @property
    def entity_types(self) -> Tuple[str, ...]:
        return tuple(self._templates.keys())

    def get_template(self, entity_type: str) -> Dict[str, Any]:
        if entity_type not in self._templates:
            raise KeyError(f"Unknown entity type: {entity_type}")
        return copy.deepcopy(self._templates[entity_type])

    def build_entity(self, entity_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Instantiate an entity dict from template defaults + caller overrides."""
        tpl = self.get_template(entity_type)
        record = copy.deepcopy(tpl["defaults"])
        record.update(copy.deepcopy(data))
        for field_name in tpl.get("decimal_fields", ()):
            if field_name in record:
                record[field_name] = str(to_decimal(record[field_name]))
        missing = [f for f in tpl["required"] if f not in record or record[f] in (None, "")]
        if missing:
            raise ValueError(f"{entity_type} missing required fields: {', '.join(missing)}")
        return record


@dataclass
class ValidationIssue:
    """Single validation problem found inside a world or content pack."""

    severity: str  # "error" | "warning"
    code: str  # "missing_field" | "duplicate_id" | "broken_link" | "schema_version"
    entity_type: str
    entity_id: str
    field: str
    message_en: str
    message_fa: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "severity": self.severity,
            "code": self.code,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "field": self.field,
            "message_en": self.message_en,
            "message_fa": self.message_fa,
        }


@dataclass
class ValidationReport:
    """Aggregated validation results."""

    schema_version: int = SCHEMA_VERSION
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "is_valid": self.is_valid,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "issues": [i.to_dict() for i in self.issues],
        }


def validate_world_data(
    raw_world: Dict[str, Any],
    templates: Optional[Dict[str, Dict[str, Any]]] = None,
) -> ValidationReport:
    """Validate schema version, required fields, duplicate IDs, and broken links."""
    tpls = templates or ENTITY_TEMPLATES
    report = ValidationReport(schema_version=SCHEMA_VERSION)
    world = normalize_world_data(raw_world)

    if world.get("schema_version") != SCHEMA_VERSION:
        sv = str(world.get("schema_version"))
        report.issues.append(
            ValidationIssue(
                severity="error",
                code="schema_version",
                entity_type="world",
                entity_id="root",
                field="schema_version",
                message_en=f"Unsupported schema_version {sv}; expected {SCHEMA_VERSION}.",
                message_fa=f"نسخه طرحواره {sv} پشتیبانی نمی‌شود؛ مقدار مورد انتظار {SCHEMA_VERSION} است.",
            )
        )

    entities: Dict[str, List[Dict[str, Any]]] = world.get("entities", {})
    ids_by_type: Dict[str, Set[str]] = {etype: set() for etype in tpls}

    # Pass 1: required fields & duplicate IDs
    for etype, tpl in tpls.items():
        records = entities.get(etype, [])
        if not isinstance(records, list):
            report.issues.append(
                ValidationIssue(
                    severity="error",
                    code="missing_field",
                    entity_type=etype,
                    entity_id="collection",
                    field=etype,
                    message_en=f"Collection '{etype}' must be a list.",
                    message_fa=f"مجموعه «{etype}» باید یک فهرست باشد.",
                )
            )
            continue

        seen_in_type: Set[str] = set()
        for idx, rec in enumerate(records):
            if not isinstance(rec, dict):
                report.issues.append(
                    ValidationIssue(
                        severity="error",
                        code="missing_field",
                        entity_type=etype,
                        entity_id=f"index:{idx}",
                        field="record",
                        message_en=f"Record at index {idx} in '{etype}' must be a dict.",
                        message_fa=f"رکورد شماره {idx} در «{etype}» باید دیکشنری باشد.",
                    )
                )
                continue

            eid = str(rec.get("id", "")).strip() or f"index:{idx}"
            for req in tpl["required"]:
                val = rec.get(req)
                if val is None or (isinstance(val, str) and not val.strip()):
                    report.issues.append(
                        ValidationIssue(
                            severity="error",
                            code="missing_field",
                            entity_type=etype,
                            entity_id=eid,
                            field=req,
                            message_en=f"Missing required field '{req}' in {etype}:{eid}.",
                            message_fa=f"فیلد الزامی «{req}» در {etype}:{eid} موجود نیست.",
                        )
                    )

            if "id" in rec and str(rec["id"]).strip():
                real_id = str(rec["id"]).strip()
                if real_id in seen_in_type:
                    report.issues.append(
                        ValidationIssue(
                            severity="error",
                            code="duplicate_id",
                            entity_type=etype,
                            entity_id=real_id,
                            field="id",
                            message_en=f"Duplicate ID '{real_id}' in '{etype}'.",
                            message_fa=f"شناسه تکراری «{real_id}» در «{etype}» یافت شد.",
                        )
                    )
                else:
                    seen_in_type.add(real_id)
                    ids_by_type[etype].add(real_id)

    # Pass 2: broken links
    for etype, tpl in tpls.items():
        links: Dict[str, str] = tpl.get("links", {})
        if not links:
            continue
        for rec in entities.get(etype, []):
            if not isinstance(rec, dict):
                continue
            eid = str(rec.get("id", "")).strip() or "unknown"
            for field_name, target_type in links.items():
                ref = rec.get(field_name)
                if ref is None or ref == "":
                    continue
                target_ids = ids_by_type.get(target_type, set())
                if isinstance(ref, list):
                    for item in ref:
                        if item not in target_ids:
                            report.issues.append(
                                ValidationIssue(
                                    severity="error",
                                    code="broken_link",
                                    entity_type=etype,
                                    entity_id=eid,
                                    field=field_name,
                                    message_en=(
                                        f"Broken link {etype}:{eid}.{field_name} -> "
                                        f"{target_type}:{item} not found."
                                    ),
                                    message_fa=(
                                        f"پیوند شکسته {etype}:{eid}.{field_name} -> "
                                        f"{target_type}:{item} یافت نشد."
                                    ),
                                )
                            )
                else:
                    if ref not in target_ids:
                        report.issues.append(
                            ValidationIssue(
                                severity="error",
                                code="broken_link",
                                entity_type=etype,
                                entity_id=eid,
                                field=field_name,
                                message_en=(
                                    f"Broken link {etype}:{eid}.{field_name} -> "
                                    f"{target_type}:{ref} not found."
                                ),
                                message_fa=(
                                    f"پیوند شکسته {etype}:{eid}.{field_name} -> "
                                    f"{target_type}:{ref} یافت نشد."
                                ),
                            )
                        )

    return report


@dataclass
class ContentPack:
    """Versioned expansion content pack manifest and payload."""

    pack_id: str
    name: str
    version: str
    schema_version: int = SCHEMA_VERSION
    min_engine_version: str = "1.0.0"
    max_engine_version: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    enabled: bool = False
    description: str = ""
    description_fa: str = ""
    entities: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)

    def collect_ids(self) -> Dict[str, Set[str]]:
        result: Dict[str, Set[str]] = {}
        for etype, records in self.entities.items():
            ids: Set[str] = set()
            for rec in records:
                if isinstance(rec, dict) and rec.get("id"):
                    ids.add(str(rec["id"]))
            if ids:
                result[etype] = ids
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "name": self.name,
            "version": self.version,
            "schema_version": self.schema_version,
            "min_engine_version": self.min_engine_version,
            "max_engine_version": self.max_engine_version,
            "dependencies": list(self.dependencies),
            "enabled": self.enabled,
            "description": self.description,
            "description_fa": self.description_fa,
            "entities": copy.deepcopy(self.entities),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContentPack":
        return cls(
            pack_id=str(data["pack_id"]),
            name=str(data.get("name", data["pack_id"])),
            version=str(data.get("version", "1.0.0")),
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            min_engine_version=str(data.get("min_engine_version", "1.0.0")),
            max_engine_version=data.get("max_engine_version"),
            dependencies=list(data.get("dependencies", [])),
            enabled=bool(data.get("enabled", False)),
            description=str(data.get("description", "")),
            description_fa=str(data.get("description_fa", "")),
            entities=copy.deepcopy(data.get("entities", {})),
        )


class ContentPackManager:
    """Manages versioned expansion content packs with strict safety checks."""

    def __init__(self, engine_version: str = ENGINE_VERSION) -> None:
        self.engine_version = engine_version
        self._packs: Dict[str, ContentPack] = {}

    def register_pack(self, pack: ContentPack) -> None:
        """Register a pack (disabled by default until enabled)."""
        parse_semver(pack.version)
        self._packs[pack.pack_id] = copy.deepcopy(pack)

    def get_pack(self, pack_id: str) -> ContentPack:
        if pack_id not in self._packs:
            raise KeyError(f"Content pack not found: {pack_id}")
        return copy.deepcopy(self._packs[pack_id])

    def list_packs(self) -> List[ContentPack]:
        return [copy.deepcopy(p) for p in self._packs.values()]

    def check_compatibility(self, pack_id: str) -> Tuple[bool, str]:
        """Check schema_version and engine semver range compatibility."""
        pack = self._packs[pack_id]
        if pack.schema_version != SCHEMA_VERSION:
            return False, (
                f"Incompatible schema_version {pack.schema_version} "
                f"(expected {SCHEMA_VERSION})"
            )
        engine = parse_semver(self.engine_version)
        min_v = parse_semver(pack.min_engine_version)
        if engine < min_v:
            return False, (
                f"Requires engine >= {pack.min_engine_version}, "
                f"current is {self.engine_version}"
            )
        if pack.max_engine_version:
            max_v = parse_semver(pack.max_engine_version)
            if engine > max_v:
                return False, (
                    f"Requires engine <= {pack.max_engine_version}, "
                    f"current is {self.engine_version}"
                )
        return True, "compatible"

    def check_dependencies(self, pack_id: str) -> List[str]:
        """Return list of missing or disabled dependencies."""
        pack = self._packs[pack_id]
        missing: List[str] = []
        for dep in pack.dependencies:
            if dep not in self._packs:
                missing.append(f"{dep} (missing)")
            elif not self._packs[dep].enabled:
                missing.append(f"{dep} (disabled)")
        return missing

    def detect_id_collisions(
        self,
        pack_id: str,
        base_world: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        """Detect entity ID collisions against enabled packs and optional base world."""
        target = self._packs[pack_id]
        target_ids = target.collect_ids()
        collisions: List[str] = []

        # Compare against currently enabled packs (excluding self)
        for other_id, other in self._packs.items():
            if other_id == pack_id or not other.enabled:
                continue
            other_ids = other.collect_ids()
            for etype, ids in target_ids.items():
                overlap = sorted(ids.intersection(other_ids.get(etype, set())))
                for oid in overlap:
                    collisions.append(f"{etype}:{oid} collides with pack '{other_id}'")

        # Compare against base world if provided
        if base_world:
            norm = normalize_world_data(base_world)
            entities = norm.get("entities", {})
            for etype, ids in target_ids.items():
                world_ids = {
                    str(r.get("id"))
                    for r in entities.get(etype, [])
                    if isinstance(r, dict) and r.get("id")
                }
                for oid in sorted(ids.intersection(world_ids)):
                    collisions.append(f"{etype}:{oid} collides with base world")

        return collisions

    def enable_pack(
        self,
        pack_id: str,
        base_world: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, List[str]]:
        """Enable a pack if compatible, dependencies satisfied, and no ID collisions."""
        if pack_id not in self._packs:
            return False, [f"Pack not found: {pack_id}"]

        errors: List[str] = []
        ok, compat_msg = self.check_compatibility(pack_id)
        if not ok:
            errors.append(f"Compatibility error: {compat_msg}")

        missing_deps = self.check_dependencies(pack_id)
        if missing_deps:
            errors.append(f"Unmet dependencies: {', '.join(missing_deps)}")

        collisions = self.detect_id_collisions(pack_id, base_world=base_world)
        if collisions:
            errors.extend(collisions)

        if errors:
            return False, errors

        self._packs[pack_id].enabled = True
        return True, []

    def disable_pack(self, pack_id: str) -> Tuple[bool, List[str]]:
        """Disable a pack if no other enabled pack depends on it."""
        if pack_id not in self._packs:
            return False, [f"Pack not found: {pack_id}"]

        dependents = [
            p.pack_id
            for p in self._packs.values()
            if p.enabled and p.pack_id != pack_id and pack_id in p.dependencies
        ]
        if dependents:
            return False, [f"Required by enabled pack(s): {', '.join(sorted(dependents))}"]

        self._packs[pack_id].enabled = False
        return True, []

    def merge_enabled_into_world(self, base_world: Dict[str, Any]) -> Dict[str, Any]:
        """Return a new world dict with all enabled packs merged (base_world untouched)."""
        merged = normalize_world_data(base_world)
        for pack in self._packs.values():
            if not pack.enabled:
                continue
            for etype, records in pack.entities.items():
                if etype not in ENTITY_TYPES:
                    continue
                target = merged["entities"].setdefault(etype, [])
                target.extend(copy.deepcopy(records))
        return merged


def compute_delta_state(
    baseline: Dict[str, Any],
    current: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute a minimal delta JSON dict between baseline and current world states."""
    base_norm = normalize_world_data(baseline)
    curr_norm = normalize_world_data(current)

    delta_entities: Dict[str, Dict[str, Any]] = {}
    for etype in ENTITY_TYPES:
        base_map = {str(r["id"]): r for r in base_norm["entities"].get(etype, []) if isinstance(r, dict) and "id" in r}
        curr_map = {str(r["id"]): r for r in curr_norm["entities"].get(etype, []) if isinstance(r, dict) and "id" in r}

        added = [curr_map[k] for k in sorted(curr_map) if k not in base_map]
        removed = sorted(k for k in base_map if k not in curr_map)
        updated: List[Dict[str, Any]] = []
        for k in sorted(curr_map):
            if k in base_map and curr_map[k] != base_map[k]:
                updated.append(curr_map[k])

        if added or removed or updated:
            delta_entities[etype] = {
                "added": copy.deepcopy(added),
                "updated": copy.deepcopy(updated),
                "removed": removed,
            }

    return {
        "schema_version": SCHEMA_VERSION,
        "format": "delta_world_v1",
        "entities": delta_entities,
        "event_queue": copy.deepcopy(curr_norm.get("event_queue", [])),
    }


def apply_delta_state(
    baseline: Dict[str, Any],
    delta: Dict[str, Any],
) -> Dict[str, Any]:
    """Apply a delta JSON payload onto a deep copy of baseline without mutating baseline."""
    if delta.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported delta schema_version {delta.get('schema_version')}; expected {SCHEMA_VERSION}"
        )
    result = normalize_world_data(baseline)
    for etype, patch in delta.get("entities", {}).items():
        if etype not in ENTITY_TYPES:
            continue
        existing = result["entities"].setdefault(etype, [])
        by_id = {str(r["id"]): r for r in existing if isinstance(r, dict) and "id" in r}

        for rid in patch.get("removed", []):
            by_id.pop(str(rid), None)
        for rec in patch.get("updated", []):
            by_id[str(rec["id"])] = copy.deepcopy(rec)
        for rec in patch.get("added", []):
            by_id[str(rec["id"])] = copy.deepcopy(rec)

        result["entities"][etype] = [by_id[k] for k in sorted(by_id)]

    if "event_queue" in delta:
        result["event_queue"] = copy.deepcopy(delta["event_queue"])
    return result


def save_delta_json(delta: Dict[str, Any], path: str | Path) -> Path:
    """Write delta payload to disk using Decimal-safe JSON serialization."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(delta, indent=2, ensure_ascii=False, default=_json_default), encoding="utf-8")
    return out


def load_delta_json(path: str | Path) -> Dict[str, Any]:
    """Load and verify a delta JSON payload from disk."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version {raw.get('schema_version')}; expected {SCHEMA_VERSION}"
        )
    return raw


def create_sample_world() -> Dict[str, Any]:
    """Create a small, fully valid sample world for demos, CLI, and tests."""
    reg = EntityTemplateRegistry()
    world: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "meta": {"world_name": "Paradise Valley", "world_name_fa": "دره بهشت", "year": 2026},
        "entities": {etype: [] for etype in ENTITY_TYPES},
        "event_queue": [
            {"id": "eq_1", "type": "festival_prep", "city_id": "city_1", "priority": 2},
            {"id": "eq_2", "type": "tax_audit", "city_id": "city_1", "priority": 1},
        ],
    }
    e = world["entities"]
    e["provinces"].append(reg.build_entity("provinces", {"id": "prov_1", "name": "Azure Coast", "name_fa": "ساحل لاجوردی", "population": 1200, "gdp": "4500000.00"}))
    e["cities"].append(reg.build_entity("cities", {"id": "city_1", "name": "New Haven", "name_fa": "نیوهیون", "province_id": "prov_1", "population": 800, "housing_capacity": 1000, "tourism_index": "1.25"}))
    e["cities"].append(reg.build_entity("cities", {"id": "city_2", "name": "Cedar Port", "name_fa": "بندر سدر", "province_id": "prov_1", "population": 400, "housing_capacity": 500, "tourism_index": "1.10"}))
    e["districts"].append(reg.build_entity("districts", {"id": "dist_1", "name": "Central", "name_fa": "مرکزی", "city_id": "city_1", "zoning": "commercial", "land_value": "420.50"}))
    e["neighborhoods"].append(reg.build_entity("neighborhoods", {"id": "nbhd_1", "name": "Old Quarter", "name_fa": "محله قدیم", "district_id": "dist_1", "safety_score": "0.92"}))
    e["streets"].append(reg.build_entity("streets", {"id": "str_1", "name": "Grand Ave", "name_fa": "خیابان بزرگ", "neighborhood_id": "nbhd_1", "length_m": 600, "lanes": 4}))
    e["buildings"].append(reg.build_entity("buildings", {"id": "bld_1", "name": "Market Hall", "name_fa": "بازار مرکزی", "street_id": "str_1", "building_type": "commercial", "capacity": 120, "value": "350000.00"}))
    e["companies"].append(reg.build_entity("companies", {"id": "cmp_1", "name": "Paradise Foods", "name_fa": "صنایع غذایی بهشت", "city_id": "city_1", "sector": "food", "capital": "250000.00", "production": "180000.00"}))
    e["companies"].append(reg.build_entity("companies", {"id": "cmp_2", "name": "Cedar Logistics", "name_fa": "لجستیک سدر", "city_id": "city_2", "sector": "logistics", "capital": "150000.00", "production": "95000.00"}))
    e["businesses"].append(reg.build_entity("businesses", {"id": "biz_1", "name": "Fresh Bakery", "name_fa": "نانوایی تازه", "building_id": "bld_1", "company_id": "cmp_1", "revenue": "95000.00", "production": "70000.00", "consumption": "32000.00"}))
    e["jobs"].append(reg.build_entity("jobs", {"id": "job_1", "title": "Baker", "title_fa": "نانوا", "company_id": "cmp_1", "salary": "42000.00", "openings": 2}))
    e["jobs"].append(reg.build_entity("jobs", {"id": "job_2", "title": "Dispatcher", "title_fa": "هماهنگ‌کننده حمل‌ونقل", "company_id": "cmp_2", "salary": "48000.00", "openings": 1}))
    e["npcs"].append(reg.build_entity("npcs", {"id": "npc_1", "name": "Sara", "name_fa": "سارا", "city_id": "city_1", "family_id": "fam_1", "job_id": "job_1", "balance": "12500.00"}))
    e["npcs"].append(reg.build_entity("npcs", {"id": "npc_2", "name": "Reza", "name_fa": "رضا", "city_id": "city_1", "family_id": "fam_1", "job_id": "job_2", "balance": "18400.00"}))
    e["npcs"].append(reg.build_entity("npcs", {"id": "npc_3", "name": "Mina", "name_fa": "مینا", "city_id": "city_2", "family_id": "fam_2", "job_id": None, "balance": "3200.00"}))
    e["families"].append(reg.build_entity("families", {"id": "fam_1", "name": "Karimi", "name_fa": "کریمی", "city_id": "city_1", "member_ids": ["npc_1", "npc_2"], "household_income": "90000.00"}))
    e["families"].append(reg.build_entity("families", {"id": "fam_2", "name": "Noori", "name_fa": "نوری", "city_id": "city_2", "member_ids": ["npc_3"], "household_income": "0.00"}))
    e["contracts"].append(reg.build_entity("contracts", {"id": "ctr_1", "title": "Grain Supply", "title_fa": "تامین گندم", "company_id": "cmp_1", "counterparty_id": "cmp_2", "value": "55000.00", "status": "active"}))
    e["missions"].append(reg.build_entity("missions", {"id": "mis_1", "title": "Expand Bakery", "title_fa": "توسعه نانوایی", "city_id": "city_1", "status": "active", "reward": "8000.00"}))
    e["events"].append(reg.build_entity("events", {"id": "evt_1", "title": "Harbor Market", "title_fa": "بازارچه بندر", "city_id": "city_2", "status": "active", "economic_impact": "22000.00"}))
    e["transport"].append(reg.build_entity("transport", {"id": "trn_1", "name": "Metro Line 1", "name_fa": "خط ۱ مترو", "city_id": "city_1", "mode": "metro", "capacity": 400, "operating_cost": "14000.00", "active": True}))
    e["infra"].append(reg.build_entity("infra", {"id": "inf_1", "name": "Solar Grid A", "name_fa": "شبکه خورشیدی الف", "city_id": "city_1", "category": "power", "status": "operational", "health": "0.96", "maintenance_cost": "6500.00"}))
    return world
