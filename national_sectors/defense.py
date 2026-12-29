"""Armed Forces subsystem (`defense.py` — ارتش: نیروهای زمینی، هوایی و دریایی).

Covers three distinct branches:
- `army` (نیروی زمینی)
- `air_force` (نیروی هوایی)
- `navy` (نیروی دریایی — stationed realistically on coastal/maritime regions,
  with regional naval command coverage mapped to inland provinces & states)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import AccessibilityHub
from .registry import NationRegistry, RegionSpec


class DefenseBranch(str, Enum):
    ARMY = "army"
    AIR_FORCE = "air_force"
    NAVY = "navy"


BRANCH_LABELS_FA: Dict[str, str] = {
    "army": "نیروی زمینی",
    "air_force": "نیروی هوایی",
    "navy": "نیروی دریایی",
}

BRANCH_LABELS_EN: Dict[str, str] = {
    "army": "Army",
    "air_force": "Air Force",
    "navy": "Navy",
}

CAREER_RANKS: List[Tuple[str, str, str]] = [
    ("recruit", "سرباز وظیفه", "Recruit"),
    ("sergeant", "گروهبان", "Sergeant"),
    ("lieutenant", "ستوان", "Lieutenant"),
    ("captain", "سروان", "Captain"),
    ("major", "سرگرد", "Major"),
    ("colonel", "سرهنگ", "Colonel"),
    ("general", "تیمسار", "General"),
]

FACILITY_TYPES: Tuple[str, ...] = (
    "base",
    "command_center",
    "radar_air_defense",
    "naval_port",
)

FACILITY_LABELS_FA: Dict[str, str] = {
    "base": "پایگاه",
    "command_center": "ستاد فرماندهی",
    "radar_air_defense": "سایت رادار و پدافند هوایی",
    "naval_port": "پایگاه دریایی",
}


@dataclass(slots=True)
class DefenseBase:
    base_id: str
    region_id: str
    branch: str  # army | air_force | navy
    facility_type: str  # base | command_center | radar_air_defense | naval_port
    name_fa: str
    name_en: str
    readiness: float  # 0.0 .. 100.0
    personnel: int
    equipment_units: int
    training_level: float  # 0.0 .. 100.0
    active_mission: Optional[str] = None
    is_coastal_station: bool = False


@dataclass(slots=True)
class ReliefDeployment:
    deployment_id: str
    region_id: str
    base_id: str
    branch: str
    emergency_type: str  # storm | flood | earthquake | grid_outage | wildfire
    personnel_assigned: int
    status: str  # active | completed
    started_tick: int
    remaining_ticks: int


class DefenseSubsystem:
    """Nationwide defense & disaster-relief subsystem across all 1,000 regions."""

    def __init__(
        self,
        registry: NationRegistry,
        a11y: AccessibilityHub,
        seed: int = 42,
    ) -> None:
        self._registry = registry
        self._a11y = a11y
        self._seed = seed
        self._bases: Dict[str, DefenseBase] = {}
        self._region_bases: Dict[str, List[str]] = {}
        self._naval_command_map: Dict[str, str] = {}  # region_id -> coastal navy base_id
        self._deployments: Dict[str, ReliefDeployment] = {}
        self._region_deployments: Dict[str, List[str]] = {}
        self._dirty_bases: set[str] = set()
        self._deployment_seq: int = 0
        self._build_baseline()

    def _build_baseline(self) -> None:
        rng = random.Random(self._seed + 101)
        coastal_navy_base_by_region: Dict[str, str] = {}

        # First pass: create army, air_force, and coastal navy bases
        for spec in self._registry.regions:
            rid = spec.region_id
            ids: List[str] = []

            # Army base in every region (1,000 army bases / command centers)
            army_type = "command_center" if spec.index % 25 == 0 else "base"
            army_id = f"def_army_{rid}"
            self._bases[army_id] = DefenseBase(
                base_id=army_id,
                region_id=rid,
                branch=DefenseBranch.ARMY.value,
                facility_type=army_type,
                name_fa=f"{FACILITY_LABELS_FA[army_type]} نیروی زمینی {spec.name_fa}",
                name_en=f"Army {army_type.replace('_', ' ').title()} - {spec.name_en}",
                readiness=round(rng.uniform(76.0, 96.0), 1),
                personnel=rng.randint(850, 4200),
                equipment_units=rng.randint(45, 220),
                training_level=round(rng.uniform(72.0, 95.0), 1),
            )
            ids.append(army_id)

            # Air Force base / radar air-defense site across all regions
            af_type = "radar_air_defense" if spec.index % 2 == 0 else "base"
            af_id = f"def_air_{rid}"
            self._bases[af_id] = DefenseBase(
                base_id=af_id,
                region_id=rid,
                branch=DefenseBranch.AIR_FORCE.value,
                facility_type=af_type,
                name_fa=f"{FACILITY_LABELS_FA[af_type]} نیروی هوایی {spec.name_fa}",
                name_en=f"Air Force {af_type.replace('_', ' ').title()} - {spec.name_en}",
                readiness=round(rng.uniform(78.0, 97.0), 1),
                personnel=rng.randint(240, 1800),
                equipment_units=rng.randint(12, 78),
                training_level=round(rng.uniform(75.0, 96.0), 1),
            )
            ids.append(af_id)

            # Navy stationed ONLY on coastal/maritime provinces & states
            if spec.is_coastal:
                navy_id = f"def_navy_{rid}"
                self._bases[navy_id] = DefenseBase(
                    base_id=navy_id,
                    region_id=rid,
                    branch=DefenseBranch.NAVY.value,
                    facility_type="naval_port",
                    name_fa=f"پایگاه دریایی {spec.name_fa}",
                    name_en=f"Naval Port - {spec.name_en}",
                    readiness=round(rng.uniform(77.0, 96.0), 1),
                    personnel=rng.randint(450, 2600),
                    equipment_units=rng.randint(8, 42),
                    training_level=round(rng.uniform(74.0, 95.0), 1),
                    is_coastal_station=True,
                )
                ids.append(navy_id)
                coastal_navy_base_by_region[rid] = navy_id

            self._region_bases[rid] = ids
            self._region_deployments[rid] = []

        # Second pass: map inland regions to their regional coastal naval command
        fallback_navy = next(iter(coastal_navy_base_by_region.values()), "")
        for spec in self._registry.regions:
            rid = spec.region_id
            if rid in coastal_navy_base_by_region:
                self._naval_command_map[rid] = coastal_navy_base_by_region[rid]
            else:
                nearest = self._registry.nearest_coastal_region(rid)
                self._naval_command_map[rid] = coastal_navy_base_by_region.get(
                    nearest.region_id, fallback_navy
                )

    def get_region_bases(self, region_id: str) -> List[DefenseBase]:
        return [self._bases[bid] for bid in self._region_bases.get(region_id, ())]

    def get_naval_command_base(self, region_id: str) -> Optional[DefenseBase]:
        bid = self._naval_command_map.get(region_id)
        return self._bases.get(bid) if bid else None

    def get_base(self, base_id: str) -> Optional[DefenseBase]:
        return self._bases.get(base_id)

    def get_career_ranks(self) -> List[Dict[str, str]]:
        return [{"code": c, "name_fa": fa, "name_en": en} for c, fa, en in CAREER_RANKS]

    def set_readiness(self, base_id: str, readiness: float, tick: int = 0) -> DefenseBase:
        base = self._bases[base_id]
        base.readiness = round(max(0.0, min(100.0, readiness)), 1)
        self._dirty_bases.add(base_id)
        return base

    def conduct_training(self, base_id: str, boost: float = 2.5, tick: int = 0) -> DefenseBase:
        base = self._bases[base_id]
        base.training_level = round(min(100.0, base.training_level + boost), 1)
        base.readiness = round(min(100.0, base.readiness + boost * 0.6), 1)
        self._dirty_bases.add(base_id)
        self._a11y.emit(
            message_fa=f"تمرین آموزشی در {base.name_fa} انجام شد. آمادگی: {base.readiness:.1f} درصد.",
            message_en=f"Training completed at {base.name_en}. Readiness: {base.readiness:.1f}%.",
            aria_live="polite",
            sound_key="defense.training.complete",
            category="defense",
            region_id=base.region_id,
            tick=tick,
        )
        return base

    def deploy_disaster_relief(
        self,
        region_id: str,
        emergency_type: str,
        *,
        preferred_branch: Optional[str] = None,
        personnel_count: int = 180,
        duration_ticks: int = 3,
        tick: int = 0,
    ) -> ReliefDeployment:
        """Deploy armed forces for weather/infrastructure emergency relief."""
        spec = self._registry.require(region_id)
        bases = self.get_region_bases(region_id)
        chosen: Optional[DefenseBase] = None
        if preferred_branch:
            for b in bases:
                if b.branch == preferred_branch:
                    chosen = b
                    break
            if chosen is None and preferred_branch == DefenseBranch.NAVY.value:
                chosen = self.get_naval_command_base(region_id)
        if chosen is None:
            chosen = bases[0]

        self._deployment_seq += 1
        dep_id = f"relief_{self._deployment_seq:05d}"
        assigned = min(personnel_count, max(50, chosen.personnel // 2))
        dep = ReliefDeployment(
            deployment_id=dep_id,
            region_id=region_id,
            base_id=chosen.base_id,
            branch=chosen.branch,
            emergency_type=emergency_type,
            personnel_assigned=assigned,
            status="active",
            started_tick=tick,
            remaining_ticks=max(1, duration_ticks),
        )
        self._deployments[dep_id] = dep
        self._region_deployments.setdefault(region_id, []).append(dep_id)
        chosen.active_mission = f"disaster_relief:{emergency_type}"
        chosen.readiness = round(max(45.0, chosen.readiness - 1.5), 1)
        self._dirty_bases.add(chosen.base_id)

        branch_fa = BRANCH_LABELS_FA[chosen.branch]
        branch_en = BRANCH_LABELS_EN[chosen.branch]
        self._a11y.emit(
            message_fa=(
                f"اعزام امداد اضطراری {branch_fa} در {spec.name_fa} برای "
                f"{emergency_type} با {assigned} نیرو آغاز شد."
            ),
            message_en=(
                f"{branch_en} disaster-relief deployment started in {spec.name_en} "
                f"for {emergency_type} with {assigned} personnel."
            ),
            aria_live="assertive",
            sound_key="defense.relief.deploy",
            category="defense",
            region_id=region_id,
            tick=tick,
        )
        return dep

    def get_active_deployments(self, region_id: Optional[str] = None) -> List[ReliefDeployment]:
        if region_id is not None:
            ids = self._region_deployments.get(region_id, ())
            return [self._deployments[i] for i in ids if self._deployments[i].status == "active"]
        return [d for d in self._deployments.values() if d.status == "active"]

    def tick(
        self,
        *,
        weather_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        power_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        tick: int = 0,
    ) -> int:
        """Advance active relief deployments & auto-respond to severe emergencies."""
        new_deployments = 0

        # Progress existing deployments
        for dep in self._deployments.values():
            if dep.status != "active":
                continue
            dep.remaining_ticks -= 1
            if dep.remaining_ticks <= 0:
                dep.status = "completed"
                base = self._bases.get(dep.base_id)
                if base and base.active_mission == f"disaster_relief:{dep.emergency_type}":
                    base.active_mission = None
                    base.readiness = round(min(100.0, base.readiness + 1.0), 1)
                    self._dirty_bases.add(base.base_id)

        # Auto-trigger relief for severe weather if no active deployment in region
        if weather_by_region:
            for rid, w in weather_by_region.items():
                if rid not in self._region_bases:
                    continue
                if bool(w.get("severe", False)) and not self.get_active_deployments(rid):
                    condition = str(w.get("condition", "storm"))
                    self.deploy_disaster_relief(
                        rid, condition, duration_ticks=2, tick=tick
                    )
                    new_deployments += 1

        # Auto-trigger relief for critical power outages
        if power_by_region:
            for rid, p in power_by_region.items():
                if rid not in self._region_bases:
                    continue
                if bool(p.get("outage", False)) and not self.get_active_deployments(rid):
                    self.deploy_disaster_relief(
                        rid, "grid_outage", duration_ticks=2, tick=tick
                    )
                    new_deployments += 1

        return new_deployments

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        bases = self.get_region_bases(region_id)
        naval_cmd = self.get_naval_command_base(region_id)
        deployments = self.get_active_deployments(region_id)
        return {
            "bases_count": len(bases),
            "branches": sorted({b.branch for b in bases}),
            "has_coastal_navy": any(b.branch == DefenseBranch.NAVY.value for b in bases),
            "regional_naval_command_id": naval_cmd.base_id if naval_cmd else None,
            "regional_naval_command_region": naval_cmd.region_id if naval_cmd else None,
            "total_personnel": sum(b.personnel for b in bases),
            "avg_readiness": round(
                sum(b.readiness for b in bases) / len(bases), 1
            ) if bases else 0.0,
            "active_relief_deployments": len(deployments),
            "bases": [asdict(b) for b in bases],
        }

    def get_summary(self) -> Dict[str, object]:
        by_branch: Dict[str, int] = {"army": 0, "air_force": 0, "navy": 0}
        total_personnel = 0
        readiness_sum = 0.0
        for b in self._bases.values():
            by_branch[b.branch] = by_branch.get(b.branch, 0) + 1
            total_personnel += b.personnel
            readiness_sum += b.readiness
        total_bases = len(self._bases)
        return {
            "total_bases": total_bases,
            "bases_by_branch": by_branch,
            "total_personnel": total_personnel,
            "avg_readiness": round(readiness_sum / total_bases, 1) if total_bases else 0.0,
            "active_deployments": sum(1 for d in self._deployments.values() if d.status == "active"),
            "total_deployments": len(self._deployments),
        }

    def export_delta(self) -> Dict[str, object]:
        bases_delta = {
            bid: {
                "readiness": self._bases[bid].readiness,
                "training_level": self._bases[bid].training_level,
                "active_mission": self._bases[bid].active_mission,
            }
            for bid in sorted(self._dirty_bases)
            if bid in self._bases
        }
        return {
            "bases": bases_delta,
            "deployments": [asdict(d) for d in self._deployments.values()],
            "deployment_seq": self._deployment_seq,
        }

    def apply_delta(self, delta: Dict[str, object]) -> None:
        for bid, patch in dict(delta.get("bases", {})).items():
            base = self._bases.get(bid)
            if base is None:
                continue
            if "readiness" in patch:
                base.readiness = float(patch["readiness"])
            if "training_level" in patch:
                base.training_level = float(patch["training_level"])
            if "active_mission" in patch:
                base.active_mission = patch["active_mission"]
            self._dirty_bases.add(bid)

        self._deployments.clear()
        for rid in self._region_deployments:
            self._region_deployments[rid].clear()
        for raw in delta.get("deployments", []):
            dep = ReliefDeployment(**raw)
            self._deployments[dep.deployment_id] = dep
            self._region_deployments.setdefault(dep.region_id, []).append(dep.deployment_id)
        self._deployment_seq = int(delta.get("deployment_seq", len(self._deployments)))
