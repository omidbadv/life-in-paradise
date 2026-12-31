"""Section D: Wildlife — 6 classes, daily schedule, seasonal migration, reproduction, and observation registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .models import CharacterProfile, LocalizedText, Season


class WildlifeClass(str, Enum):
    MAMMAL = "mammal"
    BIRD = "bird"
    REPTILE = "reptile"
    AMPHIBIAN = "amphibian"
    FISH = "fish"
    INSECT = "insect"


class TrophicRole(str, Enum):
    HERBIVORE = "herbivore"
    PREDATOR = "predator"
    OMNIVORE = "omnivore"
    POLLINATOR = "pollinator"
    DETRITIVORE = "detritivore"


class DailyActivityPhase(str, Enum):
    DAWN = "dawn"
    DAY = "day"
    DUSK = "dusk"
    NIGHT = "night"


@dataclass
class AnimalSpecies:
    """Strictly fictional in-world animal species specification."""

    species_id: str
    name: LocalizedText
    wildlife_class: WildlifeClass
    trophic_role: TrophicRole
    preferred_biome_ids: List[str]
    water_need: float  # 0.0 to 1.0
    food_need: float  # 0.0 to 1.0
    active_phases: List[DailyActivityPhase]
    reproduction_rate: float  # intrinsic growth parameter
    mortality_rate: float  # baseline natural mortality
    is_migratory: bool = False
    migration_map: Dict[Season, str] = field(default_factory=dict)
    is_rare: bool = False
    is_protected: bool = False
    prey_species_ids: List[str] = field(default_factory=list)
    behavior_note: LocalizedText = field(
        default_factory=lambda: LocalizedText(en="", fa="")
    )
    audio_guide_cue: LocalizedText = field(
        default_factory=lambda: LocalizedText(en="", fa="")
    )

    def migration_target(self, season: Season) -> Optional[str]:
        if not self.is_migratory:
            return None
        return self.migration_map.get(season)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "species_id": self.species_id,
            "name": self.name.to_dict(),
            "wildlife_class": self.wildlife_class.value,
            "trophic_role": self.trophic_role.value,
            "preferred_biome_ids": list(self.preferred_biome_ids),
            "water_need": round(self.water_need, 4),
            "food_need": round(self.food_need, 4),
            "active_phases": [p.value for p in self.active_phases],
            "reproduction_rate": round(self.reproduction_rate, 4),
            "mortality_rate": round(self.mortality_rate, 4),
            "is_migratory": self.is_migratory,
            "migration_map": {s.value: b for s, b in self.migration_map.items()},
            "is_rare": self.is_rare,
            "is_protected": self.is_protected,
            "prey_species_ids": list(self.prey_species_ids),
            "behavior_note": self.behavior_note.to_dict(),
            "audio_guide_cue": self.audio_guide_cue.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnimalSpecies":
        mig = {Season(k): str(v) for k, v in data.get("migration_map", {}).items()}
        return cls(
            species_id=str(data["species_id"]),
            name=LocalizedText.from_dict(data["name"]),
            wildlife_class=WildlifeClass(data["wildlife_class"]),
            trophic_role=TrophicRole(data["trophic_role"]),
            preferred_biome_ids=list(data.get("preferred_biome_ids", [])),
            water_need=float(data.get("water_need", 0.5)),
            food_need=float(data.get("food_need", 0.5)),
            active_phases=[
                DailyActivityPhase(p) for p in data.get("active_phases", ["day"])
            ],
            reproduction_rate=float(data.get("reproduction_rate", 0.08)),
            mortality_rate=float(data.get("mortality_rate", 0.03)),
            is_migratory=bool(data.get("is_migratory", False)),
            migration_map=mig,
            is_rare=bool(data.get("is_rare", False)),
            is_protected=bool(data.get("is_protected", False)),
            prey_species_ids=list(data.get("prey_species_ids", [])),
            behavior_note=LocalizedText.from_dict(data.get("behavior_note", {})),
            audio_guide_cue=LocalizedText.from_dict(data.get("audio_guide_cue", {})),
        )


@dataclass
class WildlifePopulation:
    """Active population cohort of an animal species inside a biome."""

    biome_id: str
    species_id: str
    count: int
    carrying_capacity: int
    behavior_state: str = "foraging"  # "foraging", "resting", "migrating", "breeding", "stressed"
    last_birth_count: int = 0
    last_migration_count: int = 0

    def decide_behavior(
        self,
        species: AnimalSpecies,
        phase: DailyActivityPhase,
        water_availability: float,
        is_migrating: bool,
    ) -> str:
        if is_migrating:
            self.behavior_state = "migrating"
        elif water_availability < species.water_need * 0.65:
            self.behavior_state = "stressed"
        elif phase not in species.active_phases:
            self.behavior_state = "resting"
        elif self.last_birth_count > 0:
            self.behavior_state = "breeding"
        else:
            self.behavior_state = "foraging"
        return self.behavior_state

    def to_dict(self) -> Dict[str, Any]:
        return {
            "biome_id": self.biome_id,
            "species_id": self.species_id,
            "count": self.count,
            "carrying_capacity": self.carrying_capacity,
            "behavior_state": self.behavior_state,
            "last_birth_count": self.last_birth_count,
            "last_migration_count": self.last_migration_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WildlifePopulation":
        return cls(
            biome_id=str(data["biome_id"]),
            species_id=str(data["species_id"]),
            count=int(data["count"]),
            carrying_capacity=int(data.get("carrying_capacity", 200)),
            behavior_state=str(data.get("behavior_state", "foraging")),
            last_birth_count=int(data.get("last_birth_count", 0)),
            last_migration_count=int(data.get("last_migration_count", 0)),
        )


@dataclass
class ObservationRecord:
    """Logged wildlife sighting for citizen-science and audio-ready guides."""

    record_id: str
    character_id: str
    species_id: str
    biome_id: str
    tick: int
    count_seen: int
    note: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "character_id": self.character_id,
            "species_id": self.species_id,
            "biome_id": self.biome_id,
            "tick": self.tick,
            "count_seen": self.count_seen,
            "note": self.note.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ObservationRecord":
        return cls(
            record_id=str(data["record_id"]),
            character_id=str(data["character_id"]),
            species_id=str(data["species_id"]),
            biome_id=str(data["biome_id"]),
            tick=int(data["tick"]),
            count_seen=int(data["count_seen"]),
            note=LocalizedText.from_dict(data.get("note", {})),
        )


class SpeciesObservationRegistry:
    """Tracks discovered/logged species and individual wildlife observation events."""

    def __init__(self) -> None:
        self.records: List[ObservationRecord] = []

    def log_observation(
        self,
        character: CharacterProfile,
        species: AnimalSpecies,
        biome_id: str,
        tick: int,
        count_seen: int = 1,
        note: Optional[LocalizedText] = None,
    ) -> ObservationRecord:
        record = ObservationRecord(
            record_id=f"obs-{len(self.records) + 1:05d}",
            character_id=character.character_id,
            species_id=species.species_id,
            biome_id=biome_id,
            tick=tick,
            count_seen=max(1, count_seen),
            note=note
            or LocalizedText(
                en=f"Observed {species.name.en} in {biome_id}.",
                fa=f"مشاهده {species.name.fa} در زیست‌بوم {biome_id}.",
            ),
        )
        self.records.append(record)
        if species.species_id not in character.logged_species_ids:
            character.logged_species_ids.append(species.species_id)
        return record

    def records_for_species(self, species_id: str) -> List[ObservationRecord]:
        return [r for r in self.records if r.species_id == species_id]

    def to_dict(self) -> Dict[str, Any]:
        return {"records": [r.to_dict() for r in self.records]}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SpeciesObservationRegistry":
        reg = cls()
        reg.records = [ObservationRecord.from_dict(x) for x in data.get("records", [])]
        return reg
