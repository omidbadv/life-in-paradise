"""Section B: Land-use zoning (20 types), rezoning workflow, overlays, and computed impacts."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import dec_str, load_json, to_decimal
from .parcels import Parcel

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


class ZoneType(str, Enum):
    RESIDENTIAL_LOW = "residential_low"
    RESIDENTIAL_MEDIUM = "residential_medium"
    RESIDENTIAL_HIGH = "residential_high"
    COMMERCIAL = "commercial"
    OFFICE = "office"
    MIXED_USE = "mixed_use"
    INDUSTRIAL = "industrial"
    WORKSHOP = "workshop"
    EDUCATIONAL = "educational"
    HEALTHCARE = "healthcare"
    CULTURAL = "cultural"
    SPORTS = "sports"
    TOURISM = "tourism"
    GREEN_SPACE = "green_space"
    PUBLIC_PARK = "public_park"
    TRANSIT = "transit"
    WAREHOUSING = "warehousing"
    AGRICULTURAL = "agricultural"
    PROTECTED = "protected"
    SPECIAL_USE = "special_use"


@dataclass(frozen=True)
class ZoneImpact:
    zone_type: str
    overlay_id: Optional[str]
    economic_value: Decimal
    population_density_per_ha: Decimal
    traffic_impact_score: Decimal
    service_demand_score: Decimal
    noise_level: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_type": self.zone_type,
            "overlay_id": self.overlay_id,
            "economic_value": dec_str(self.economic_value),
            "population_density_per_ha": dec_str(self.population_density_per_ha),
            "traffic_impact_score": dec_str(self.traffic_impact_score),
            "service_demand_score": dec_str(self.service_demand_score),
            "noise_level": self.noise_level,
        }


class ZoningSystem:
    """Data-driven zoning registry supporting all 20 zone types, overlays, and rezoning."""

    def __init__(self, rules_path: Optional[Path] = None) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        self._data: Dict[str, Any] = load_json(self.rules_path)
        self.zones: Dict[str, Dict[str, Any]] = self._data["zones"]
        self.overlays: Dict[str, Dict[str, Any]] = self._data.get("mixed_use_overlays", {})

    def list_zone_types(self) -> List[str]:
        return list(self.zones.keys())

    def get_zone_spec(self, zone_type: str) -> Dict[str, Any]:
        if zone_type not in self.zones:
            raise KeyError(f"Unknown zone type: {zone_type}")
        return self.zones[zone_type]

    def get_zone_label(self, zone_type: str, lang: str = "en") -> str:
        spec = self.get_zone_spec(zone_type)
        return spec["label_fa"] if lang == "fa" else spec["label_en"]

    def get_restrictions(self, zone_type: str) -> List[str]:
        return list(self.get_zone_spec(zone_type).get("restrictions", []))

    def apply_overlay(self, parcel: Parcel, overlay_id: str) -> None:
        if overlay_id not in self.overlays:
            raise KeyError(f"Unknown overlay: {overlay_id}")
        overlay = self.overlays[overlay_id]
        allowed = overlay.get("allowed_base_zones", [])
        if parcel.zone_type not in allowed:
            raise ValueError(
                f"Overlay '{overlay_id}' is not permitted on base zone '{parcel.zone_type}'."
            )
        parcel.overlay_id = overlay_id

    def compute_impact(
        self,
        parcel: Parcel,
        zone_type: Optional[str] = None,
        overlay_id: Optional[str] = None,
    ) -> ZoneImpact:
        zt = zone_type or parcel.zone_type
        if not zt:
            raise ValueError(f"Parcel {parcel.parcel_id} has no assigned zone_type.")
        spec = self.get_zone_spec(zt)
        ov = overlay_id if overlay_id is not None else parcel.overlay_id
        value_mult = to_decimal(spec["economic_value_multiplier"])
        if ov and ov in self.overlays:
            value_mult += to_decimal(self.overlays[ov].get("economic_value_bonus", "0.00"))
        econ_val = to_decimal(parcel.base_value * value_mult)
        return ZoneImpact(
            zone_type=zt,
            overlay_id=ov,
            economic_value=econ_val,
            population_density_per_ha=to_decimal(spec["population_density_per_ha"]),
            traffic_impact_score=to_decimal(spec["traffic_impact_score"]),
            service_demand_score=to_decimal(spec["service_demand_score"]),
            noise_level=int(spec.get("noise_level", 1)),
        )

    def rezone_parcel(
        self,
        parcel: Parcel,
        new_zone_type: str,
        reason: str = "",
        approved_by: str = "city_council",
        allow_protected_override: bool = False,
    ) -> Dict[str, Any]:
        """Rezone a parcel and return before/after impact delta."""
        if new_zone_type not in self.zones:
            raise KeyError(f"Unknown target zone: {new_zone_type}")
        if parcel.zone_type == ZoneType.PROTECTED.value and not allow_protected_override:
            raise ValueError(f"Protected parcel {parcel.parcel_id} cannot be rezoned without override.")

        old_zone = parcel.zone_type
        before_impact = self.compute_impact(parcel) if old_zone else None

        new_spec = self.get_zone_spec(new_zone_type)
        parcel.zone_type = new_zone_type
        parcel.buildable = bool(new_spec.get("buildable", True))
        # Refresh zone-derived restrictions while preserving custom restrictions
        old_zone_restrictions = set(self.get_restrictions(old_zone)) if old_zone in self.zones else set()
        preserved = [r for r in parcel.restrictions if r not in old_zone_restrictions]
        parcel.restrictions = list(dict.fromkeys(preserved + self.get_restrictions(new_zone_type)))

        # Drop overlay if incompatible with new base zone
        if parcel.overlay_id:
            allowed = self.overlays.get(parcel.overlay_id, {}).get("allowed_base_zones", [])
            if new_zone_type not in allowed:
                parcel.overlay_id = None

        after_impact = self.compute_impact(parcel)
        return {
            "parcel_id": parcel.parcel_id,
            "old_zone": old_zone,
            "new_zone": new_zone_type,
            "reason": reason,
            "approved_by": approved_by,
            "before_impact": before_impact.to_dict() if before_impact else None,
            "after_impact": after_impact.to_dict(),
            "economic_value_delta": (
                dec_str(after_impact.economic_value - before_impact.economic_value)
                if before_impact
                else dec_str(after_impact.economic_value)
            ),
        }
