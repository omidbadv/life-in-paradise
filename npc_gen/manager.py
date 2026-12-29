"""Population manager, world simulation loop, and JSON persistence (schema_version = 1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ai import NPCDecisionEngine, WeatherState
from .dialogue import DialogueEngine, DialogueResponse
from .generator import LOCATIONS_CATALOG, NPCGenerator
from .profiles import NPCProfile, SCHEMA_VERSION, validate_schema_version


class PopulationManager:
    """Manages a population of autonomous NPCs, ticks, interactions, and JSON save/load."""

    def __init__(
        self,
        seed: Optional[int] = None,
        current_hour: float = 8.0,
        weather_state: Optional[WeatherState] = None,
    ) -> None:
        self.seed = seed
        self.current_hour = float(current_hour) % 24.0
        self.weather_state = weather_state or WeatherState()
        self.generator = NPCGenerator(seed=seed)
        self.decision_engine = NPCDecisionEngine()
        self.dialogue_engine = DialogueEngine()
        self.npcs: Dict[str, NPCProfile] = {}

    def add_npc(self, npc: NPCProfile) -> None:
        self.npcs[npc.npc_id] = npc

    def get_npc(self, npc_id: str) -> Optional[NPCProfile]:
        return self.npcs.get(npc_id)

    def remove_npc(self, npc_id: str) -> bool:
        return self.npcs.pop(npc_id, None) is not None

    def spawn_city_population(
        self,
        province_id: str,
        city_id: str,
        count: int = 5,
        district_id: Optional[str] = None,
    ) -> List[NPCProfile]:
        created: List[NPCProfile] = []
        for _ in range(max(0, count)):
            npc = self.generator.generate_npc(
                province_id=province_id,
                city_id=city_id,
                district_id=district_id,
            )
            self.add_npc(npc)
            created.append(npc)
        return created

    def spawn_province_population(
        self,
        province_id: str,
        per_city: int = 4,
    ) -> List[NPCProfile]:
        if province_id not in LOCATIONS_CATALOG:
            raise ValueError(f"Unknown province_id: {province_id!r}")
        cities = LOCATIONS_CATALOG[province_id]["cities"]  # type: ignore[index]
        created: List[NPCProfile] = []
        for city_id in cities.keys():  # type: ignore[union-attr]
            created.extend(self.spawn_city_population(province_id, city_id, count=per_city))
        return created

    def find_by_location(
        self,
        province_id: Optional[str] = None,
        city_id: Optional[str] = None,
        district_id: Optional[str] = None,
    ) -> List[NPCProfile]:
        results: List[NPCProfile] = []
        for npc in self.npcs.values():
            loc = npc.current_location
            if province_id and loc.province_id != province_id:
                continue
            if city_id and loc.city_id != city_id:
                continue
            if district_id and loc.district_id != district_id:
                continue
            results.append(npc)
        return results

    def find_by_job(self, job_id: str) -> List[NPCProfile]:
        return [npc for npc in self.npcs.values() if npc.job_id == job_id]

    def find_available(self, city_id: Optional[str] = None) -> List[NPCProfile]:
        npcs = self.find_by_location(city_id=city_id) if city_id else list(self.npcs.values())
        return [npc for npc in npcs if npc.is_available]

    def find_by_activity(self, activity: str) -> List[NPCProfile]:
        return [npc for npc in self.npcs.values() if npc.current_activity == activity]

    def tick(
        self,
        hours: float = 1.0,
        weather_state: Optional[WeatherState] = None,
        lang: str = "fa",
    ) -> List[Dict[str, Any]]:
        if weather_state is not None:
            self.weather_state = weather_state
        self.current_hour = (self.current_hour + hours) % 24.0
        events: List[Dict[str, Any]] = []
        for npc in self.npcs.values():
            event = self.decision_engine.tick(
                npc=npc,
                hours=hours,
                current_hour=self.current_hour,
                weather_state=self.weather_state,
                lang=lang,
            )
            events.append(event)
        return events

    def interact(
        self,
        player_id: str,
        npc_id: str,
        intent: str = "greeting",
        tone: str = "friendly",
        lang: str = "fa",
        weather_state: Optional[WeatherState] = None,
    ) -> DialogueResponse:
        npc = self.get_npc(npc_id)
        if npc is None:
            raise KeyError(f"NPC not found: {npc_id!r}")
        return self.dialogue_engine.respond(
            npc=npc,
            player_id=player_id,
            intent=intent,
            tone=tone,
            lang=lang,
            current_hour=self.current_hour,
            weather_state=weather_state or self.weather_state,
        )

    def summary(self, lang: str = "fa") -> Dict[str, Any]:
        total = len(self.npcs)
        available = sum(1 for npc in self.npcs.values() if npc.is_available)
        if lang == "en":
            text = (
                f"Population: {total} NPCs ({available} available). "
                f"Time: {int(self.current_hour):02d}:00. "
                f"Weather: {self.weather_state.label('en')}."
            )
        else:
            text = (
                f"جمعیت: {total} شهروند ({available} در دسترس). "
                f"ساعت: {int(self.current_hour):02d}:00. "
                f"آب‌وهوا: {self.weather_state.label('fa')}."
            )
        return {
            "text": text,
            "aria_live": "assertive" if self.weather_state.is_severe else "polite",
            "total_npcs": total,
            "available_npcs": available,
            "current_hour": round(self.current_hour, 2),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seed": self.seed,
            "current_hour": round(self.current_hour, 2),
            "weather_state": self.weather_state.to_dict(),
            "npcs": [npc.to_dict() for npc in self.npcs.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PopulationManager":
        validate_schema_version(data, SCHEMA_VERSION)
        manager = cls(
            seed=data.get("seed"),
            current_hour=float(data.get("current_hour", 8.0)),
            weather_state=WeatherState.from_dict(data.get("weather_state", {})),
        )
        for npc_data in data.get("npcs", []):
            npc = NPCProfile.from_dict(npc_data)
            manager.add_npc(npc)
        return manager

    def save_json(self, path: str | Path) -> Path:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return out_path

    @classmethod
    def load_json(cls, path: str | Path) -> "PopulationManager":
        in_path = Path(path)
        data = json.loads(in_path.read_text(encoding="utf-8"))
        return cls.from_dict(data)
