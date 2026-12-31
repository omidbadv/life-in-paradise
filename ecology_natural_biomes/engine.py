"""Integrated EcologyWorldEngine combining Sections A-F with schema_version=1 delta JSON."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .adapters import (
    CityMapAdapter,
    GeographyHierarchyIndex,
    TourismAdapter,
    WeatherTimeAdapter,
)
from .biomes import BiomeProfile
from .cycles import CycleStepReport, step_biome_cycles
from .ecotourism import AudioReadySpeciesGuide, EcotourismSite, WildlifeTour
from .flora import FloraStand, PlantSpecies
from .geography import NaturalGeographyGraph
from .models import SCHEMA_VERSION, apply_delta, compute_delta
from .wildlife import (
    AnimalSpecies,
    DailyActivityPhase,
    SpeciesObservationRegistry,
    WildlifePopulation,
)


@dataclass
class EcologyWorldEngine:
    """Unified simulation container for natural geography, biomes, flora, wildlife, and ecotourism."""

    tick: int = 0
    hierarchy: GeographyHierarchyIndex = field(default_factory=GeographyHierarchyIndex)
    geography: NaturalGeographyGraph = field(default_factory=NaturalGeographyGraph)
    biomes: Dict[str, BiomeProfile] = field(default_factory=dict)
    plant_catalog: Dict[str, PlantSpecies] = field(default_factory=dict)
    flora_stands: List[FloraStand] = field(default_factory=list)
    animal_catalog: Dict[str, AnimalSpecies] = field(default_factory=dict)
    wildlife_populations: List[WildlifePopulation] = field(default_factory=list)
    observations: SpeciesObservationRegistry = field(default_factory=SpeciesObservationRegistry)
    ecotourism_sites: Dict[str, EcotourismSite] = field(default_factory=dict)
    wildlife_tours: Dict[str, WildlifeTour] = field(default_factory=dict)
    species_guides: Dict[str, AudioReadySpeciesGuide] = field(default_factory=dict)
    city_adapter: CityMapAdapter = field(default_factory=CityMapAdapter)
    weather_adapter: WeatherTimeAdapter = field(default_factory=WeatherTimeAdapter)
    tourism_adapter: TourismAdapter = field(default_factory=TourismAdapter)

    def add_biome(self, biome: BiomeProfile) -> None:
        self.biomes[biome.biome_id] = biome

    def register_plant(self, species: PlantSpecies) -> None:
        self.plant_catalog[species.species_id] = species

    def add_flora_stand(self, stand: FloraStand) -> None:
        self.flora_stands.append(stand)
        biome = self.biomes.get(stand.biome_id)
        if biome and stand.species_id not in biome.plant_species_ids:
            biome.plant_species_ids.append(stand.species_id)

    def register_animal(self, species: AnimalSpecies) -> None:
        self.animal_catalog[species.species_id] = species

    def add_wildlife_population(self, pop: WildlifePopulation) -> None:
        self.wildlife_populations.append(pop)
        biome = self.biomes.get(pop.biome_id)
        if biome and pop.species_id not in biome.animal_species_ids:
            biome.animal_species_ids.append(pop.species_id)

    def step(
        self,
        ticks: int = 1,
        phase: DailyActivityPhase = DailyActivityPhase.DAY,
    ) -> List[CycleStepReport]:
        """Advance the entire ecological simulation by one or more ticks."""
        last_reports: List[CycleStepReport] = []
        for _ in range(max(1, ticks)):
            self.tick += 1
            weather = self.weather_adapter.sample(self.tick)
            pending_migrations: List[tuple[str, str, int]] = []
            step_reports: List[CycleStepReport] = []

            for biome_id in sorted(self.biomes.keys()):
                biome = self.biomes[biome_id]
                report, migrations = step_biome_cycles(
                    biome=biome,
                    flora_stands=self.flora_stands,
                    plant_catalog=self.plant_catalog,
                    populations=self.wildlife_populations,
                    animal_catalog=self.animal_catalog,
                    weather=weather,
                    phase=phase,
                )
                step_reports.append(report)
                pending_migrations.extend(migrations)

            # Deliver migrating cohorts to destination biomes
            for species_id, target_biome_id, moved_count in pending_migrations:
                if target_biome_id not in self.biomes:
                    continue
                target_pop = next(
                    (
                        p
                        for p in self.wildlife_populations
                        if p.biome_id == target_biome_id and p.species_id == species_id
                    ),
                    None,
                )
                if target_pop is None:
                    self.add_wildlife_population(
                        WildlifePopulation(
                            biome_id=target_biome_id,
                            species_id=species_id,
                            count=moved_count,
                            carrying_capacity=max(50, moved_count * 3),
                            behavior_state="migrating",
                        )
                    )
                else:
                    target_pop.count = min(
                        int(target_pop.carrying_capacity * 1.2),
                        target_pop.count + moved_count,
                    )
            last_reports = step_reports
        return last_reports

    def get_species_guide(self, query: str = "") -> List[AudioReadySpeciesGuide]:
        q = query.strip().lower()
        if not q:
            return list(self.species_guides.values())
        hits: List[AudioReadySpeciesGuide] = []
        for guide in self.species_guides.values():
            haystack = " ".join(
                [
                    guide.guide_id,
                    guide.species_id,
                    guide.title.en,
                    guide.title.fa,
                    guide.transcript.en,
                    guide.transcript.fa,
                ]
            ).lower()
            if q in haystack:
                hits.append(guide)
        return hits

    def total_wildlife_in_biome(self, biome_id: str) -> int:
        return sum(p.count for p in self.wildlife_populations if p.biome_id == biome_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "tick": self.tick,
            "weather_mode": self.weather_adapter.override_mode,
            "hierarchy": self.hierarchy.summary(),
            "geography": self.geography.to_dict(),
            "biomes": {bid: b.to_dict() for bid, b in sorted(self.biomes.items())},
            "plant_catalog": {
                pid: p.to_dict() for pid, p in sorted(self.plant_catalog.items())
            },
            "flora_stands": [s.to_dict() for s in self.flora_stands],
            "animal_catalog": {
                aid: a.to_dict() for aid, a in sorted(self.animal_catalog.items())
            },
            "wildlife_populations": [p.to_dict() for p in self.wildlife_populations],
            "observations": self.observations.to_dict(),
            "ecotourism_sites": {
                sid: s.to_dict() for sid, s in sorted(self.ecotourism_sites.items())
            },
            "wildlife_tours": {
                tid: t.to_dict() for tid, t in sorted(self.wildlife_tours.items())
            },
            "species_guides": {
                gid: g.to_dict() for gid, g in sorted(self.species_guides.items())
            },
            "city_adapter": self.city_adapter.to_dict(),
            "tourism_adapter": self.tourism_adapter.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EcologyWorldEngine":
        if int(data.get("schema_version", 0)) != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {data.get('schema_version')}")
        engine = cls(tick=int(data.get("tick", 0)))
        engine.weather_adapter.set_mode(str(data.get("weather_mode", "normal")))
        engine.geography = NaturalGeographyGraph.from_dict(data.get("geography", {}))
        engine.biomes = {
            bid: BiomeProfile.from_dict(bdata)
            for bid, bdata in data.get("biomes", {}).items()
        }
        engine.plant_catalog = {
            pid: PlantSpecies.from_dict(pdata)
            for pid, pdata in data.get("plant_catalog", {}).items()
        }
        engine.flora_stands = [
            FloraStand.from_dict(s) for s in data.get("flora_stands", [])
        ]
        engine.animal_catalog = {
            aid: AnimalSpecies.from_dict(adata)
            for aid, adata in data.get("animal_catalog", {}).items()
        }
        engine.wildlife_populations = [
            WildlifePopulation.from_dict(p)
            for p in data.get("wildlife_populations", [])
        ]
        engine.observations = SpeciesObservationRegistry.from_dict(
            data.get("observations", {})
        )
        engine.ecotourism_sites = {
            sid: EcotourismSite.from_dict(sdata)
            for sid, sdata in data.get("ecotourism_sites", {}).items()
        }
        engine.wildlife_tours = {
            tid: WildlifeTour.from_dict(tdata)
            for tid, tdata in data.get("wildlife_tours", {}).items()
        }
        engine.species_guides = {
            gid: AudioReadySpeciesGuide.from_dict(gdata)
            for gid, gdata in data.get("species_guides", {}).items()
        }
        engine.city_adapter = CityMapAdapter.from_dict(data.get("city_adapter", {}))
        engine.tourism_adapter = TourismAdapter.from_dict(
            data.get("tourism_adapter", {})
        )
        return engine

    def export_delta(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def from_delta(
        cls, base_snapshot: Dict[str, Any], delta_payload: Dict[str, Any]
    ) -> "EcologyWorldEngine":
        merged = apply_delta(base_snapshot, delta_payload)
        return cls.from_dict(merged)
