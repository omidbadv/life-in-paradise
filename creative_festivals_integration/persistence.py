"""Section I — Persistence & Backward Compatibility: schema_version=1, v0->v1 migration & delta JSON."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from .models import d_to_str, money

SCHEMA_VERSION = 1


def migrate_v0_to_v1(payload: dict[str, Any]) -> dict[str, Any]:
    """Migrate a legacy schema v0 snapshot to schema_version=1 safely.

    Legacy v0 characteristics handled:
    - Missing `schema_version` key (defaults to 0).
    - Missing top-level sections (`works`, `contracts`, `artist_fame`,
      `content_companies`, `festival_schedules`, `sold_tickets`,
      `event_revenue`, `audience_records`, `art_history`).
    - Numeric floats/ints for monetary fields converted to canonical 2-dp strings.
    - Legacy `blind` / missing `is_blind` normalized to `False` (sighted by default).
    """
    if int(payload.get("schema_version", 0)) >= SCHEMA_VERSION:
        return deepcopy(payload)

    migrated: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "works": list(payload.get("works", [])),
        "contracts": list(payload.get("contracts", [])),
        "artist_fame": {},
        "content_companies": list(payload.get("content_companies", [])),
        "festival_schedules": list(payload.get("festival_schedules", [])),
        "sold_tickets": list(payload.get("sold_tickets", [])),
        "event_revenue": {},
        "audience_records": [],
        "art_history": list(payload.get("art_history", [])),
    }

    # Normalize artist_fame to canonical Decimal strings
    raw_fame = payload.get("artist_fame", {})
    if isinstance(raw_fame, dict):
        migrated["artist_fame"] = {str(k): d_to_str(money(v)) for k, v in raw_fame.items()}

    # Normalize event_revenue to canonical Decimal strings
    raw_rev = payload.get("event_revenue", {})
    if isinstance(raw_rev, dict):
        migrated["event_revenue"] = {str(k): d_to_str(money(v)) for k, v in raw_rev.items()}

    # Normalize contracts fees
    for contract in migrated["contracts"]:
        if isinstance(contract, dict) and "fee" in contract:
            contract["fee"] = d_to_str(money(contract["fee"]))

    # Normalize audience records with is_blind=False default
    for rec in payload.get("audience_records", []):
        if isinstance(rec, dict):
            entry = deepcopy(rec)
            entry.setdefault("is_blind", False)
            if "wallet_budget" in entry:
                entry["wallet_budget"] = d_to_str(money(entry["wallet_budget"]))
            migrated["audience_records"].append(entry)

    # Preserve extra unknown keys for forward compatibility
    for key, val in payload.items():
        if key not in migrated and key != "schema_version":
            migrated[key] = deepcopy(val)

    return migrated


def compute_delta(old_state: dict[str, Any], new_state: dict[str, Any]) -> dict[str, Any]:
    """Compute a JSON-serializable delta dict between two state snapshots."""
    delta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "set": {},
        "removed": [],
    }
    for key, new_val in new_state.items():
        if key not in old_state or old_state[key] != new_val:
            delta["set"][key] = deepcopy(new_val)
    for key in old_state:
        if key not in new_state:
            delta["removed"].append(key)
    return delta


def apply_delta(base_state: dict[str, Any], delta: dict[str, Any]) -> dict[str, Any]:
    """Apply a delta JSON dict onto a base state snapshot without mutating inputs."""
    result = deepcopy(base_state)
    for key in delta.get("removed", []):
        result.pop(key, None)
    for key, val in delta.get("set", {}).items():
        result[key] = deepcopy(val)
    result["schema_version"] = SCHEMA_VERSION
    return result


class PersistenceStore:
    """Handles full snapshot save/load, v0->v1 migration, and delta JSON round-trips."""

    def save_snapshot(self, path: str | Path, state: dict[str, Any]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = deepcopy(state)
        payload["schema_version"] = SCHEMA_VERSION
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def load_snapshot(self, path: str | Path) -> dict[str, Any]:
        source = Path(path)
        raw = json.loads(source.read_text(encoding="utf-8"))
        if int(raw.get("schema_version", 0)) < SCHEMA_VERSION:
            return migrate_v0_to_v1(raw)
        return raw

    def save_delta(self, path: str | Path, old_state: dict[str, Any], new_state: dict[str, Any]) -> dict[str, Any]:
        delta = compute_delta(old_state, new_state)
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(delta, ensure_ascii=False, indent=2), encoding="utf-8")
        return delta

    def load_and_apply_delta(self, base_state: dict[str, Any], delta_path: str | Path) -> dict[str, Any]:
        source = Path(delta_path)
        delta = json.loads(source.read_text(encoding="utf-8"))
        return apply_delta(base_state, delta)
