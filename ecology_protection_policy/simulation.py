"""Unified simulation engine integrating Sections A–H with schema_version=1
delta JSON save/load and adapter hooks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import EcologyAdapterHub
from .common import (
    SCHEMA_VERSION,
    CharacterProfile,
    PolicyEvent,
    apply_delta,
    compute_delta,
    deserialize_full_state,
    dumps_delta_package,
    loads_delta_package,
    serialize_full_state,
)
from .green_policy import GreenPolicySystem, build_default_green_policies
from .i18n import get_aria_live, t
from .institutions import InstitutionRegistry, build_default_institutions
from .jobs import JobCatalog, build_default_jobs
from .laws_enforcement import LawsEnforcementSystem, build_default_laws
from .monitoring import MonitoringSystem, build_default_monitoring
from .natural_resources import NaturalResourceRegistry, build_default_resources
from .protected_areas import ProtectedAreaRegistry, build_default_protected_areas
from .restoration import RestorationRegistry, build_default_restoration_projects


@dataclass
class EcologyProtectionPolicyState:
    tick_count: int = 0
    schema_version: int = SCHEMA_VERSION
    institutions: InstitutionRegistry = field(default_factory=build_default_institutions)
    protected_areas: ProtectedAreaRegistry = field(default_factory=build_default_protected_areas)
    resources: NaturalResourceRegistry = field(default_factory=build_default_resources)
    laws: LawsEnforcementSystem = field(default_factory=build_default_laws)
    monitoring: MonitoringSystem = field(default_factory=build_default_monitoring)
    restoration: RestorationRegistry = field(default_factory=build_default_restoration_projects)
    green_policies: GreenPolicySystem = field(default_factory=build_default_green_policies)
    jobs: JobCatalog = field(default_factory=build_default_jobs)
    characters: Dict[str, CharacterProfile] = field(default_factory=dict)
    events: List[PolicyEvent] = field(default_factory=list)
    adapters: EcologyAdapterHub = field(default_factory=EcologyAdapterHub, repr=False, compare=False)

    def register_character(self, profile: CharacterProfile) -> None:
        """Register a character (sighted by default: is_blind=False)."""
        self.characters[profile.character_id] = profile

    def _emit_event(
        self,
        event_type: str,
        severity: str,
        message_en: str,
        message_fa: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PolicyEvent:
        evt = PolicyEvent(
            tick=self.tick_count,
            event_type=event_type,
            severity=severity,
            message_en=message_en,
            message_fa=message_fa,
            aria_live=get_aria_live(severity),
            metadata=metadata or {},
        )
        self.events.append(evt)
        return evt

    def tick(self) -> Dict[str, Any]:
        """Advance all interconnected environmental subsystems by one tick."""
        self.tick_count += 1

        # 1. Resources regenerate and reset per-tick quotas
        resource_stocks = self.resources.tick_all()

        # 2. Restoration projects execute and feed ecological gains to monitoring & protected areas
        area_boosts: Dict[str, Decimal] = {}
        restoration_summaries: List[Dict[str, str]] = []
        for proj in self.restoration.projects.values():
            gains = proj.tick()
            if any(v > Decimal("0.00") for v in gains.values()):
                self.monitoring.apply_restoration_improvement(
                    proj.zone_id,
                    air_gain=gains["air"],
                    water_gain=gains["water"],
                    soil_gain=gains["soil"],
                )
                if proj.linked_area_id:
                    area_boosts[proj.linked_area_id] = (
                        area_boosts.get(proj.linked_area_id, Decimal("0.00"))
                        + gains["habitat"]
                    )
                    self.adapters.natural_biomes.notify_habitat_restored(
                        proj.linked_area_id, proj.project_type.value, gains["habitat"]
                    )
                restoration_summaries.append(
                    {
                        "project_id": proj.project_id,
                        "progress_pct": str(proj.progress_pct),
                        "habitat_gain": str(gains["habitat"]),
                    }
                )
                self._emit_event(
                    "restoration_progress",
                    "info",
                    t("restoration_progress", "en", name=proj.name_en, pct=proj.progress_pct),
                    t("restoration_progress", "fa", name=proj.name_fa, pct=proj.progress_pct),
                    {"project_id": proj.project_id},
                )

        # 3. Protected areas update habitat health and species populations
        area_updates = []
        for aid, area in self.protected_areas.areas.items():
            boost = area_boosts.get(aid, Decimal("0.00"))
            update = area.tick(restoration_boost=boost)
            area_updates.append(update)
            for sp_id, delta_pop in update["species_changes"].items():
                if delta_pop != 0:
                    sp = area.species[sp_id]
                    self.adapters.natural_biomes.notify_species_change(
                        sp_id, sp.population, area.region
                    )

        # 4. Monitoring computes gradual index drift including green policy bonus
        bonus = self.green_policies.active_pollution_bonus()
        reports = self.monitoring.tick(self.tick_count, policy_bonus=bonus)
        spikes = []
        for rep in reports:
            self.adapters.climate_water.report_water_quality(
                rep.zone_id, rep.water_quality_index
            )
            if rep.spike_detected:
                spikes.append(rep.zone_id)
                self._emit_event(
                    "pollution_spike",
                    "spike",
                    t(
                        "pollution_spike",
                        "en",
                        zone=rep.zone_id,
                        metric="AQI/WQI/SQI",
                        value=f"A={rep.air_quality_index},W={rep.water_quality_index},S={rep.soil_quality_index}",
                    ),
                    t(
                        "pollution_spike",
                        "fa",
                        zone=rep.zone_id,
                        metric="AQI/WQI/SQI",
                        value=f"A={rep.air_quality_index},W={rep.water_quality_index},S={rep.soil_quality_index}",
                    ),
                    {"zone_id": rep.zone_id},
                )

        return {
            "tick": self.tick_count,
            "resource_stocks": resource_stocks,
            "restoration_updates": restoration_summaries,
            "protected_area_updates": area_updates,
            "pollution_spikes": spikes,
        }

    def run_factory_compliance_cycle(
        self,
        factory_id: str,
        law_id: str = "law_emissions",
        collect_and_remediate: bool = True,
    ) -> Dict[str, Any]:
        """Inspect a fictional polluting factory, levy Decimal fine, and optionally remediate."""
        src = self.monitoring.get_source(factory_id)
        if src is None:
            raise KeyError(f"Unknown pollution source: {factory_id}")
        total_em = src.total_emission_units()
        violation = self.laws.inspect(
            tick=self.tick_count,
            entity_id=factory_id,
            law_id=law_id,
            zone_id=src.zone_id,
            measured_value=total_em,
        )
        result: Dict[str, Any] = {
            "factory_id": factory_id,
            "measured_emission_units": str(total_em),
            "violation_issued": violation is not None,
        }
        if violation is not None:
            self._emit_event(
                "violation",
                "violation",
                t(
                    "violation_alert", "en",
                    entity=src.name_en, metric=law_id,
                    value=total_em, limit=violation.limit_value,
                    fine=violation.fine_amount,
                ),
                t(
                    "violation_alert", "fa",
                    entity=src.name_fa, metric=law_id,
                    value=total_em, limit=violation.limit_value,
                    fine=violation.fine_amount,
                ),
                {"violation_id": violation.violation_id, "fine": str(violation.fine_amount)},
            )
            result["violation_id"] = violation.violation_id
            result["fine_amount"] = str(violation.fine_amount)
            if collect_and_remediate:
                collected = self.laws.collect_fine(violation.violation_id)
                epa = self.institutions.get("epa_national")
                if epa is not None:
                    epa.add_revenue(collected)
                self.laws.start_remediation(
                    violation.violation_id, "Installing industrial scrubber & wastewater filter."
                )
                src.install_remediation_scrubber()
                self.laws.complete_remediation(
                    violation.violation_id, "Scrubber verified; emissions cut by 75%."
                )
                self._emit_event(
                    "remediation_complete",
                    "info",
                    t("remediation_done", "en", entity=src.name_en),
                    t("remediation_done", "fa", entity=src.name_fa),
                    {"violation_id": violation.violation_id},
                )
                result["fine_collected"] = str(collected)
                result["post_remediation_emissions"] = str(src.total_emission_units())
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "tick_count": self.tick_count,
            "institutions": self.institutions.to_dict(),
            "protected_areas": self.protected_areas.to_dict(),
            "resources": self.resources.to_dict(),
            "laws": self.laws.to_dict(),
            "monitoring": self.monitoring.to_dict(),
            "restoration": self.restoration.to_dict(),
            "green_policies": self.green_policies.to_dict(),
            "jobs": self.jobs.to_dict(),
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "events": [e.to_dict() for e in self.events],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EcologyProtectionPolicyState":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})."
            )
        return cls(
            tick_count=int(data.get("tick_count", 0)),
            schema_version=SCHEMA_VERSION,
            institutions=InstitutionRegistry.from_dict(data.get("institutions", {})),
            protected_areas=ProtectedAreaRegistry.from_dict(data.get("protected_areas", {})),
            resources=NaturalResourceRegistry.from_dict(data.get("resources", {})),
            laws=LawsEnforcementSystem.from_dict(data.get("laws", {})),
            monitoring=MonitoringSystem.from_dict(data.get("monitoring", {})),
            restoration=RestorationRegistry.from_dict(data.get("restoration", {})),
            green_policies=GreenPolicySystem.from_dict(data.get("green_policies", {})),
            jobs=JobCatalog.from_dict(data.get("jobs", {})),
            characters={
                k: CharacterProfile.from_dict(v)
                for k, v in data.get("characters", {}).items()
            },
            events=[PolicyEvent.from_dict(e) for e in data.get("events", [])],
        )

    def to_json(self) -> str:
        return serialize_full_state(self.to_dict())

    @classmethod
    def from_json(cls, raw_json: str) -> "EcologyProtectionPolicyState":
        return cls.from_dict(deserialize_full_state(raw_json))

    def save_delta_json(self, base_state: "EcologyProtectionPolicyState") -> str:
        return dumps_delta_package(base_state.to_dict(), self.to_dict(), SCHEMA_VERSION)

    @classmethod
    def load_delta_json(
        cls, base_state: "EcologyProtectionPolicyState", raw_delta_json: str
    ) -> "EcologyProtectionPolicyState":
        merged = loads_delta_package(base_state.to_dict(), raw_delta_json)
        return cls.from_dict(merged)
