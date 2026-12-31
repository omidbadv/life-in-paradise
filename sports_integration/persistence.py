"""Section I: Unified Persistence, v0->v1 Schema Migration, Delta JSON, and Corruption Recovery."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, Tuple

from .models import SCHEMA_VERSION, money


class UnifiedPersistenceManager:
    """Handles unified ecosystem snapshots, schema migrations, deltas, and backup recovery."""

    def __init__(self, schema_version: int = SCHEMA_VERSION) -> None:
        self.schema_version = schema_version

    def build_snapshot(
        self,
        character: Dict[str, Any],
        education: Dict[str, Any] | None = None,
        health: Dict[str, Any] | None = None,
        research: Dict[str, Any] | None = None,
        sports: Dict[str, Any] | None = None,
        metadata: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "character": copy.deepcopy(character),
            "education": copy.deepcopy(education or {}),
            "health": copy.deepcopy(health or {}),
            "research": copy.deepcopy(research or {}),
            "sports": copy.deepcopy(sports or {}),
            "metadata": copy.deepcopy(metadata or {"is_blind": False}),
        }

    def migrate_snapshot(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        version = int(raw.get("schema_version", 0))
        if version == self.schema_version:
            return copy.deepcopy(raw)
        if version == 0:
            # Legacy v0 -> v1 migration
            char = dict(raw.get("player", raw.get("character", {})))
            char.setdefault("is_blind", False)
            char.setdefault("cash", str(money(char.get("money", "0.00"))))
            char.setdefault("degrees", list(raw.get("degrees", [])))
            char.setdefault("skills", dict(raw.get("skills", {})))
            char.setdefault("health_records", list(raw.get("health_records", [])))
            char.setdefault("research_projects", list(raw.get("research_projects", [])))
            char.setdefault("patents", list(raw.get("patents", [])))
            char.setdefault("companies", list(raw.get("companies", [])))
            char.setdefault("sports_activities", list(raw.get("sports_activities", [])))
            return {
                "schema_version": 1,
                "character": char,
                "education": {"migrated_from_v0": True, "degrees": list(char["degrees"])},
                "health": {"health_records": list(char["health_records"]), "insurance_contracts": list(raw.get("insurance_contracts", []))},
                "research": {"projects": list(char["research_projects"]), "patents": list(char["patents"]), "companies": list(char["companies"])},
                "sports": {"activities": list(char["sports_activities"])},
                "metadata": {"migrated_from": 0, "backward_compatible": True},
            }
        raise ValueError(f"Unsupported schema_version: {version}")

    def is_backward_compatible(self, raw: Dict[str, Any]) -> bool:
        return int(raw.get("schema_version", 0)) in (0, 1)

    def compute_delta(self, base: Dict[str, Any], updated: Dict[str, Any]) -> Dict[str, Any]:
        delta: Dict[str, Any] = {}
        for key, new_val in updated.items():
            if key not in base:
                delta[key] = new_val
            elif base[key] != new_val:
                if isinstance(base[key], dict) and isinstance(new_val, dict):
                    sub = self.compute_delta(base[key], new_val)
                    if sub:
                        delta[key] = sub
                else:
                    delta[key] = new_val
        return delta

    def apply_delta(self, base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
        result = copy.deepcopy(base)
        for key, val in delta.items():
            if isinstance(val, dict) and isinstance(result.get(key), dict):
                result[key] = self.apply_delta(result[key], val)
            else:
                result[key] = copy.deepcopy(val)
        return result

    def save_to_file(self, snapshot: Dict[str, Any], path: str | Path) -> int:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(snapshot, ensure_ascii=False, indent=2)
        if target.exists():
            backup = target.with_suffix(target.suffix + ".bak")
            backup.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
        target.write_text(payload, encoding="utf-8")
        return len(payload.encode("utf-8"))

    def load_with_recovery(self, path: str | Path) -> Tuple[Dict[str, Any], bool]:
        """Load snapshot, migrating v0->v1 if needed, and falling back to .bak on corrupted JSON."""
        target = Path(path)
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            return self.migrate_snapshot(raw), False
        except (json.JSONDecodeError, ValueError, OSError):
            backup = target.with_suffix(target.suffix + ".bak")
            if backup.exists():
                raw = json.loads(backup.read_text(encoding="utf-8"))
                return self.migrate_snapshot(raw), True
            return self.build_snapshot({"character_id": "recovered", "name": "Recovered", "is_blind": False}), True
