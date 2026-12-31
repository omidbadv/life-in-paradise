"""Clean adapter hooks for cross-package integration in Life in Paradise.

Connects ecology_climate_water/ with:
- ecology_natural_biomes/
- Energy / power grid
- Transit / mobility
- Tourism
- Sports events
- NPC outdoor attendance
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


HookCallback = Callable[[Dict[str, Any]], None]


@dataclass
class EcologyAdapterHub:
    """In-memory adapter hook registry with optional external callbacks.

    Consumers can attach callbacks for real downstream systems while preserving
    pure-stdlib, zero-coupling operation in standalone runs and unit tests.
    """

    biome_hooks: List[HookCallback] = field(default_factory=list)
    energy_hooks: List[HookCallback] = field(default_factory=list)
    transit_hooks: List[HookCallback] = field(default_factory=list)
    tourism_hooks: List[HookCallback] = field(default_factory=list)
    sports_hooks: List[HookCallback] = field(default_factory=list)
    npc_attendance_hooks: List[HookCallback] = field(default_factory=list)
    dispatch_log: List[Dict[str, Any]] = field(default_factory=list)

    def register(self, domain: str, callback: HookCallback) -> None:
        bucket = self._bucket(domain)
        bucket.append(callback)

    def emit(self, domain: str, payload: Dict[str, Any]) -> None:
        record = {"domain": domain, "payload": dict(payload)}
        self.dispatch_log.append(record)
        for callback in self._bucket(domain):
            callback(payload)

    def _bucket(self, domain: str) -> List[HookCallback]:
        mapping = {
            "ecology_natural_biomes": self.biome_hooks,
            "energy": self.energy_hooks,
            "transit": self.transit_hooks,
            "tourism": self.tourism_hooks,
            "sports": self.sports_hooks,
            "npc_attendance": self.npc_attendance_hooks,
        }
        if domain not in mapping:
            raise ValueError(f"Unknown adapter domain: {domain!r}")
        return mapping[domain]

    def clear_log(self) -> None:
        self.dispatch_log.clear()

    def latest_for(self, domain: str) -> Optional[Dict[str, Any]]:
        for entry in reversed(self.dispatch_log):
            if entry["domain"] == domain:
                return entry["payload"]
        return None
