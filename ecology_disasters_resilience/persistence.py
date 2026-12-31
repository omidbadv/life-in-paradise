"""Section I: Persistence, schema_version=1, v0->v1 migration, and delta JSON."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict

from .models import SCHEMA_VERSION
from .simulation import EcologyResilienceSimulation

_TOMBSTONE = "__DELETED__"


def migrate_v0_to_v1(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Upgrade a legacy v0 snapshot dict cleanly into schema_version=1."""
    upgraded = copy.deepcopy(payload)
    if upgraded.get("schema_version", 0) >= 1:
        return upgraded

    state = upgraded.get("state")
    if state is None:
        # Legacy flat v0 format
        state = {k: v for k, v in upgraded.items() if k != "schema_version"}

    state.setdefault("tick", 0)
    state.setdefault("seed", 42)
    state.setdefault("packages", {})
    state.setdefault("districts", [])
    state.setdefault("disasters", {"seq": 0, "active_events": [], "event_archive": []})
    state.setdefault("crisis", {"alert_seq": 0, "alerts": [], "allocations": {}, "status_reports": [], "restoration_plans": {}, "assessments": []})
    state.setdefault("resilience", {"city_name": "Paradise Metro", "emergency_service_capacity": 80.0, "total_preparedness_investment": "0.00", "strengthening_plans": [], "preventive_projects": []})
    state.setdefault("economy", {"disaster_reserve_fund": "18000000.00", "total_damage_recorded": "0.00", "total_grants_disbursed": "0.00", "total_contracts_signed": "0.00", "total_insurance_payouts": "0.00", "sustainability_investments": "0.00", "impacts": []})
    state.setdefault("reconstruction", {"seq": 0, "projects": [], "archive": []})
    state.setdefault("npc_ai", {"reaction_guard": [], "organizational_learning_score": 50.0, "community_cooperation_events": 0, "reaction_log": []})
    state.setdefault("bridge", {"jobs_created": 0, "media_bulletins": []})
    state.setdefault("city_history", [])

    # Ensure backward-compat default is_blind=False on any legacy NPC entries
    for npc in state["npc_ai"].get("npcs", []):
        npc.setdefault("is_blind", False)

    return {
        "schema_version": SCHEMA_VERSION,
        "format": "full",
        "migrated_from": 0,
        "state": state,
    }


def serialize_full_snapshot(sim: EcologyResilienceSimulation) -> Dict[str, Any]:
    """Export a versioned full JSON-serializable snapshot dict."""
    return {
        "schema_version": SCHEMA_VERSION,
        "format": "full",
        "state": sim.export_state(),
    }


def compute_json_delta(base: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a compact recursive delta dict from base -> current."""
    diff: Dict[str, Any] = {}
    all_keys = set(base.keys()) | set(current.keys())
    for k in all_keys:
        if k not in current:
            diff[k] = _TOMBSTONE
        elif k not in base:
            diff[k] = copy.deepcopy(current[k])
        elif isinstance(base[k], dict) and isinstance(current[k], dict):
            sub = compute_json_delta(base[k], current[k])
            if sub:
                diff[k] = sub
        elif base[k] != current[k]:
            diff[k] = copy.deepcopy(current[k])
    return diff


def apply_json_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta dict produced by compute_json_delta onto a copy of base."""
    merged = copy.deepcopy(base)
    for k, v in delta.items():
        if v == _TOMBSTONE:
            merged.pop(k, None)
        elif isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = apply_json_delta(merged[k], v)
        else:
            merged[k] = copy.deepcopy(v)
    return merged


def save_snapshot_json(sim: EcologyResilienceSimulation, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = serialize_full_snapshot(sim)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_snapshot_json(path: str | Path, sim: EcologyResilienceSimulation | None = None) -> EcologyResilienceSimulation:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("schema_version", 0) < SCHEMA_VERSION:
        raw = migrate_v0_to_v1(raw)
    target = sim or EcologyResilienceSimulation()
    target.import_state(raw["state"])
    return target


def save_delta_json(
    base_snapshot: Dict[str, Any],
    sim: EcologyResilienceSimulation,
    path: str | Path,
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    current = serialize_full_snapshot(sim)
    delta = compute_json_delta(base_snapshot["state"], current["state"])
    payload = {
        "schema_version": SCHEMA_VERSION,
        "format": "delta",
        "delta": delta,
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_delta_json(
    base_snapshot: Dict[str, Any],
    delta_path: str | Path,
    sim: EcologyResilienceSimulation | None = None,
) -> EcologyResilienceSimulation:
    if base_snapshot.get("schema_version", 0) < SCHEMA_VERSION:
        base_snapshot = migrate_v0_to_v1(base_snapshot)
    raw = json.loads(Path(delta_path).read_text(encoding="utf-8"))
    if raw.get("schema_version", 0) < SCHEMA_VERSION:
        raw = migrate_v0_to_v1(raw)
    reconstructed = apply_json_delta(base_snapshot["state"], raw["delta"])
    target = sim or EcologyResilienceSimulation()
    target.import_state(reconstructed)
    return target
