"""AI Centers & Compute Hubs subsystem (`ai_hubs.py` — پایگاه‌های هوش مصنوعی).

Models supercomputing/data-center hubs (with power & cooling hooks for
`infrastructure_system/`), research labs, open/national models, AI services
(`forecasting`, `healthcare`, `traffic`, `translation`, `accessibility`),
compute load, energy usage, and safety audits.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import AccessibilityHub
from .registry import NationRegistry


AI_SERVICES: Tuple[str, ...] = (
    "forecasting",
    "healthcare",
    "traffic",
    "translation",
    "accessibility",
)


@dataclass(slots=True)
class AIService:
    service_id: str
    domain: str  # forecasting | healthcare | traffic | translation | accessibility
    active: bool = True
    daily_requests_k: float = 12.0


@dataclass(slots=True)
class AIHub:
    hub_id: str
    region_id: str
    hub_type: str  # supercomputer | research_lab | edge_node
    name_fa: str
    name_en: str
    compute_capacity_pflops: float
    compute_load_pct: float  # 0.0 .. 100.0
    power_demand_mw: float
    cooling_demand_mw: float
    energy_used_mwh: float
    national_models_count: int
    safety_audit_score: float  # 0.0 .. 100.0
    safety_status: str  # passed | warning | failed
    throttled: bool = False
    services: List[str] = field(default_factory=list)


class AIHubsSubsystem:
    """Nationwide AI compute hubs & research centers across all 1,000 regions."""

    def __init__(
        self,
        registry: NationRegistry,
        a11y: AccessibilityHub,
        seed: int = 42,
    ) -> None:
        self._registry = registry
        self._a11y = a11y
        self._seed = seed
        self._hubs: Dict[str, AIHub] = {}
        self._region_hub_map: Dict[str, str] = {}
        self._dirty_hubs: set[str] = set()
        self._build_baseline()

    def _build_baseline(self) -> None:
        rng = random.Random(self._seed + 303)
        for spec in self._registry.regions:
            rid = spec.region_id
            if spec.index % 25 == 0:
                hub_type = "supercomputer"
                pflops = round(rng.uniform(450.0, 2200.0), 1)
                power_mw = round(pflops * 0.045, 2)
                models = rng.randint(4, 14)
                services = list(AI_SERVICES)
                name_fa = f"ابررایانه هوش مصنوعی {spec.name_fa}"
                name_en = f"AI Supercomputer Hub - {spec.name_en}"
            elif spec.index % 5 == 0:
                hub_type = "research_lab"
                pflops = round(rng.uniform(60.0, 280.0), 1)
                power_mw = round(pflops * 0.05, 2)
                models = rng.randint(2, 6)
                services = rng.sample(list(AI_SERVICES), k=3)
                name_fa = f"آزمایشگاه ملی هوش مصنوعی {spec.name_fa}"
                name_en = f"National AI Research Lab - {spec.name_en}"
            else:
                hub_type = "edge_node"
                pflops = round(rng.uniform(8.0, 45.0), 1)
                power_mw = round(pflops * 0.055, 2)
                models = rng.randint(1, 3)
                services = ["translation", "accessibility"]
                name_fa = f"مرکز پردازش هوش مصنوعی {spec.name_fa}"
                name_en = f"AI Compute Node - {spec.name_en}"

            load = round(rng.uniform(35.0, 78.0), 1)
            cooling_mw = round(power_mw * rng.uniform(0.28, 0.42), 2)
            safety_score = round(rng.uniform(80.0, 98.0), 1)
            hid = f"ai_{rid}"
            self._hubs[hid] = AIHub(
                hub_id=hid,
                region_id=rid,
                hub_type=hub_type,
                name_fa=name_fa,
                name_en=name_en,
                compute_capacity_pflops=pflops,
                compute_load_pct=load,
                power_demand_mw=power_mw,
                cooling_demand_mw=cooling_mw,
                energy_used_mwh=round((power_mw + cooling_mw) * 24.0, 2),
                national_models_count=models,
                safety_audit_score=safety_score,
                safety_status="passed" if safety_score >= 75.0 else "warning",
                services=services,
            )
            self._region_hub_map[rid] = hid

    def get_region_hub(self, region_id: str) -> Optional[AIHub]:
        hid = self._region_hub_map.get(region_id)
        return self._hubs.get(hid) if hid else None

    def get_hub(self, hub_id: str) -> Optional[AIHub]:
        return self._hubs.get(hub_id)

    def run_safety_audit(
        self,
        region_id: str,
        *,
        score: Optional[float] = None,
        tick: int = 0,
    ) -> AIHub:
        """Execute a safety audit on a region's AI hub."""
        hub = self.get_region_hub(region_id)
        if hub is None:
            raise KeyError(f"No AI hub in region: {region_id!r}")
        if score is not None:
            hub.safety_audit_score = round(max(0.0, min(100.0, float(score))), 1)
        if hub.safety_audit_score >= 80.0:
            hub.safety_status = "passed"
            aria_live = "polite"
            sound_key = "ai.audit.passed"
        elif hub.safety_audit_score >= 60.0:
            hub.safety_status = "warning"
            aria_live = "polite"
            sound_key = "ai.audit.warning"
        else:
            hub.safety_status = "failed"
            hub.throttled = True
            hub.compute_load_pct = round(min(hub.compute_load_pct, 25.0), 1)
            aria_live = "assertive"
            sound_key = "ai.audit.failed"
        self._dirty_hubs.add(hub.hub_id)
        self._a11y.emit(
            message_fa=(
                f"ممیزی ایمنی {hub.name_fa} با امتیاز {hub.safety_audit_score:.1f} "
                f"و وضعیت {hub.safety_status} ثبت شد."
            ),
            message_en=(
                f"Safety audit for {hub.name_en} recorded: score "
                f"{hub.safety_audit_score:.1f}, status {hub.safety_status}."
            ),
            aria_live=aria_live,
            sound_key=sound_key,
            category="ai_hubs",
            region_id=region_id,
            tick=tick,
        )
        return hub

    def tick(
        self,
        *,
        power_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        tick: int = 0,
    ) -> Dict[str, int]:
        """Update compute load, energy consumption, and throttle on power shortages."""
        throttled_count = 0
        for hub in self._hubs.values():
            p_info = power_by_region.get(hub.region_id) if power_by_region else None
            if p_info:
                outage = bool(p_info.get("outage", False))
                available_mw = p_info.get("available_mw")
                required_mw = hub.power_demand_mw + hub.cooling_demand_mw
                if outage or (available_mw is not None and float(available_mw) < required_mw):
                    if not hub.throttled:
                        hub.throttled = True
                        hub.compute_load_pct = round(min(hub.compute_load_pct, 20.0), 1)
                        self._dirty_hubs.add(hub.hub_id)
                        self._a11y.emit(
                            message_fa=(
                                f"محدودسازی توان در {hub.name_fa} به دلیل کمبود برق "
                                f"و سرمایش فعال شد."
                            ),
                            message_en=(
                                f"Power throttling activated at {hub.name_en} due to "
                                f"power or cooling shortage."
                            ),
                            aria_live="assertive",
                            sound_key="ai.power.throttle",
                            category="ai_hubs",
                            region_id=hub.region_id,
                            tick=tick,
                        )
                    throttled_count += 1
                    continue

            if hub.throttled and hub.safety_status != "failed":
                hub.throttled = False
                hub.compute_load_pct = round(max(40.0, hub.compute_load_pct), 1)
                self._dirty_hubs.add(hub.hub_id)

            load_factor = max(0.15, hub.compute_load_pct / 100.0)
            tick_energy = (hub.power_demand_mw * load_factor + hub.cooling_demand_mw) * 1.0
            hub.energy_used_mwh = round(hub.energy_used_mwh + tick_energy, 2)
        return {"throttled_hubs": throttled_count}

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        hub = self.get_region_hub(region_id)
        return asdict(hub) if hub else {}

    def get_summary(self) -> Dict[str, object]:
        by_type: Dict[str, int] = {}
        total_pflops = 0.0
        total_power_mw = 0.0
        total_cooling_mw = 0.0
        total_energy_mwh = 0.0
        total_models = 0
        load_sum = 0.0
        throttled = 0
        for h in self._hubs.values():
            by_type[h.hub_type] = by_type.get(h.hub_type, 0) + 1
            total_pflops += h.compute_capacity_pflops
            total_power_mw += h.power_demand_mw
            total_cooling_mw += h.cooling_demand_mw
            total_energy_mwh += h.energy_used_mwh
            total_models += h.national_models_count
            load_sum += h.compute_load_pct
            if h.throttled:
                throttled += 1
        n = len(self._hubs)
        return {
            "total_hubs": n,
            "hubs_by_type": by_type,
            "total_compute_pflops": round(total_pflops, 1),
            "avg_compute_load_pct": round(load_sum / n, 1) if n else 0.0,
            "total_power_demand_mw": round(total_power_mw, 2),
            "total_cooling_demand_mw": round(total_cooling_mw, 2),
            "total_energy_used_mwh": round(total_energy_mwh, 2),
            "total_national_models": total_models,
            "throttled_hubs": throttled,
        }

    def export_delta(self) -> Dict[str, object]:
        return {
            "hubs": {
                hid: {
                    "compute_load_pct": self._hubs[hid].compute_load_pct,
                    "energy_used_mwh": self._hubs[hid].energy_used_mwh,
                    "safety_audit_score": self._hubs[hid].safety_audit_score,
                    "safety_status": self._hubs[hid].safety_status,
                    "throttled": self._hubs[hid].throttled,
                }
                for hid in sorted(self._dirty_hubs)
                if hid in self._hubs
            }
        }

    def apply_delta(self, delta: Dict[str, object]) -> None:
        for hid, patch in dict(delta.get("hubs", {})).items():
            hub = self._hubs.get(hid)
            if hub is None:
                continue
            for key in (
                "compute_load_pct",
                "energy_used_mwh",
                "safety_audit_score",
                "safety_status",
                "throttled",
            ):
                if key in patch:
                    setattr(hub, key, patch[key])
            self._dirty_hubs.add(hid)
