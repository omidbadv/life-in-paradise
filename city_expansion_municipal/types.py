"""Core types, Decimal utilities, bilingual i18n, accessibility, delta JSON, and adapter hooks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Protocol, Tuple
import copy

SCHEMA_VERSION: int = 1
SUPPORTED_LOCALES: Tuple[str, ...] = ("en", "fa")
MONEY_QUANT = Decimal("0.01")
PCT_QUANT = Decimal("0.01")


def D(value: Any) -> Decimal:
    """Convert int/str/float/Decimal to Decimal cleanly without binary float drift."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def money(value: Any) -> Decimal:
    """Quantize a monetary value to 2 decimal places using ROUND_HALF_UP."""
    return D(value).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def quantize_pct(value: Any) -> Decimal:
    """Quantize a percentage or index value to 2 decimal places."""
    return D(value).quantize(PCT_QUANT, rounding=ROUND_HALF_UP)


def decimal_to_str(value: Decimal) -> str:
    """Serialize Decimal deterministically as string."""
    return format(value, "f")


def locale_dir(locale: str) -> str:
    """Return HTML text direction ('rtl' for Persian 'fa', 'ltr' otherwise)."""
    return "rtl" if locale == "fa" else "ltr"


@dataclass
class LocalizedText:
    """Bilingual text container supporting English ('en') and Persian ('fa')."""

    en: str
    fa: str

    def get(self, locale: str = "en") -> str:
        return self.fa if locale == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(en=str(data["en"]), fa=str(data["fa"]))


@dataclass
class AccessibilityAnnouncement:
    """Screen-reader friendly announcement metadata for NVDA/system TTS (no forced TTS)."""

    message: LocalizedText
    politeness: str = "polite"  # "polite" | "assertive"
    category: str = "info"

    def render(self, locale: str = "en") -> str:
        direction = locale_dir(locale)
        level = "assertive" if self.politeness == "assertive" else "polite"
        return f'[dir="{direction}" aria-live="{level}"] {self.message.get(locale)}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message.to_dict(),
            "politeness": self.politeness,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilityAnnouncement":
        return cls(
            message=LocalizedText.from_dict(data["message"]),
            politeness=str(data.get("politeness", "polite")),
            category=str(data.get("category", "info")),
        )


@dataclass
class CharacterProfile:
    """Player or citizen profile. Characters are sighted by default (is_blind=False)."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_locale: str = "en"

    @property
    def text_direction(self) -> str:
        return locale_dir(self.preferred_locale)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_locale": self.preferred_locale,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_locale=str(data.get("preferred_locale", "en")),
        )


@dataclass
class ResourcePool:
    """Bounded pool of municipal budget (Decimal), construction materials, and workforce."""

    budget: Decimal = Decimal("0.00")
    materials: Dict[str, int] = field(default_factory=dict)
    workforce: int = 0

    def __post_init__(self) -> None:
        self.budget = money(self.budget)

    def can_afford(
        self,
        required_budget: Decimal,
        required_materials: Optional[Dict[str, int]] = None,
        required_workforce: int = 0,
    ) -> Tuple[bool, List[str]]:
        missing: List[str] = []
        req_b = money(required_budget)
        if self.budget < req_b:
            missing.append(f"budget:{decimal_to_str(req_b - self.budget)}")
        for mat, qty in (required_materials or {}).items():
            have = self.materials.get(mat, 0)
            if have < qty:
                missing.append(f"material:{mat}:{qty - have}")
        if self.workforce < required_workforce:
            missing.append(f"workforce:{required_workforce - self.workforce}")
        return (len(missing) == 0, missing)

    def consume(
        self,
        required_budget: Decimal,
        required_materials: Optional[Dict[str, int]] = None,
        required_workforce: int = 0,
    ) -> None:
        ok, missing = self.can_afford(required_budget, required_materials, required_workforce)
        if not ok:
            raise ValueError(f"Insufficient resources: {', '.join(missing)}")
        self.budget = money(self.budget - money(required_budget))
        for mat, qty in (required_materials or {}).items():
            self.materials[mat] = self.materials.get(mat, 0) - qty
        self.workforce -= required_workforce

    def release_workforce(self, workers: int) -> None:
        self.workforce += max(0, workers)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "budget": decimal_to_str(self.budget),
            "materials": dict(self.materials),
            "workforce": self.workforce,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResourcePool":
        return cls(
            budget=money(data.get("budget", "0.00")),
            materials={str(k): int(v) for k, v in data.get("materials", {}).items()},
            workforce=int(data.get("workforce", 0)),
        )


# ---------------------------------------------------------------------------
# Delta JSON Diff / Apply helpers
# ---------------------------------------------------------------------------

_DELETED = "__DELETED__"


def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive delta dict transforming `old` into `new`."""
    delta: Dict[str, Any] = {}
    all_keys = set(old.keys()) | set(new.keys())
    for key in all_keys:
        if key not in new:
            delta[key] = _DELETED
        elif key not in old:
            delta[key] = copy.deepcopy(new[key])
        else:
            old_val, new_val = old[key], new[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = copy.deepcopy(new_val)
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Return a new dict obtained by applying a delta produced by `compute_delta`."""
    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _DELETED:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


# ---------------------------------------------------------------------------
# Clean Adapter Hooks for Companion Packages
# ---------------------------------------------------------------------------


class UrbanPlanningAdapter(Protocol):
    """Adapter hook for `urban_planning_zoning/` (parcels, neighborhoods)."""

    def get_parcel(self, parcel_id: str) -> Optional[Dict[str, Any]]: ...
    def update_parcel_zone(self, parcel_id: str, zone_type: str) -> None: ...
    def list_neighborhood_parcels(self, neighborhood_id: str) -> List[Dict[str, Any]]: ...


class ConstructionIndustryAdapter(Protocol):
    """Adapter hook for `construction_industry/` (contractors, stages, workforce)."""

    def get_contractor(self, contractor_id: str) -> Optional[Dict[str, Any]]: ...
    def reserve_workforce(self, contractor_id: str, count: int) -> bool: ...
    def release_workforce(self, contractor_id: str, count: int) -> None: ...
    def record_stage_progress(self, project_id: str, stage: str, progress_pct: Decimal) -> None: ...


class RealEstateMarketAdapter(Protocol):
    """Adapter hook for `real_estate_market/` (land/property values, rents)."""

    def get_land_value(self, neighborhood_id: str) -> Decimal: ...
    def apply_land_value_change(self, neighborhood_id: str, delta: Decimal) -> Decimal: ...
    def apply_rent_change(self, neighborhood_id: str, delta: Decimal) -> Decimal: ...


class NullUrbanPlanningAdapter:
    """Default in-memory adapter for standalone operation and tests."""

    def __init__(self, parcels: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
        self.parcels: Dict[str, Dict[str, Any]] = parcels or {}

    def get_parcel(self, parcel_id: str) -> Optional[Dict[str, Any]]:
        return self.parcels.get(parcel_id)

    def update_parcel_zone(self, parcel_id: str, zone_type: str) -> None:
        if parcel_id in self.parcels:
            self.parcels[parcel_id]["zone_type"] = zone_type
        else:
            self.parcels[parcel_id] = {"parcel_id": parcel_id, "zone_type": zone_type}

    def list_neighborhood_parcels(self, neighborhood_id: str) -> List[Dict[str, Any]]:
        return [p for p in self.parcels.values() if p.get("neighborhood_id") == neighborhood_id]


class NullConstructionIndustryAdapter:
    """Default in-memory adapter for standalone operation and tests."""

    def __init__(self, contractors: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
        self.contractors: Dict[str, Dict[str, Any]] = contractors or {}
        self.stage_log: List[Dict[str, Any]] = []

    def get_contractor(self, contractor_id: str) -> Optional[Dict[str, Any]]:
        return self.contractors.get(contractor_id)

    def reserve_workforce(self, contractor_id: str, count: int) -> bool:
        c = self.contractors.get(contractor_id)
        if not c:
            return True
        avail = int(c.get("available_workforce", 0))
        if avail < count:
            return False
        c["available_workforce"] = avail - count
        return True

    def release_workforce(self, contractor_id: str, count: int) -> None:
        c = self.contractors.get(contractor_id)
        if c:
            c["available_workforce"] = int(c.get("available_workforce", 0)) + count

    def record_stage_progress(self, project_id: str, stage: str, progress_pct: Decimal) -> None:
        self.stage_log.append(
            {"project_id": project_id, "stage": stage, "progress_pct": decimal_to_str(quantize_pct(progress_pct))}
        )


class NullRealEstateMarketAdapter:
    """Default in-memory adapter for standalone operation and tests."""

    def __init__(
        self,
        land_values: Optional[Dict[str, Decimal]] = None,
        rents: Optional[Dict[str, Decimal]] = None,
    ) -> None:
        self.land_values: Dict[str, Decimal] = {k: money(v) for k, v in (land_values or {}).items()}
        self.rents: Dict[str, Decimal] = {k: money(v) for k, v in (rents or {}).items()}

    def get_land_value(self, neighborhood_id: str) -> Decimal:
        return self.land_values.get(neighborhood_id, Decimal("0.00"))

    def apply_land_value_change(self, neighborhood_id: str, delta: Decimal) -> Decimal:
        new_val = money(max(Decimal("0.00"), self.land_values.get(neighborhood_id, Decimal("0.00")) + money(delta)))
        self.land_values[neighborhood_id] = new_val
        return new_val

    def apply_rent_change(self, neighborhood_id: str, delta: Decimal) -> Decimal:
        new_val = money(max(Decimal("0.00"), self.rents.get(neighborhood_id, Decimal("0.00")) + money(delta)))
        self.rents[neighborhood_id] = new_val
        return new_val


def parse_iso_date(val: Any) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    return date.fromisoformat(str(val))
