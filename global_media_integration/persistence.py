"""Section I: Persistence, Security & Validation.

Features:
- schema_version = 1
- v0 -> v1 automatic migration
- .bak backup creation before overwriting saves
- Corrupted/partial save recovery from .bak
- Delta JSON save/load support
- Strict ID validation and ownership/financial contradiction guards
"""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import shutil
from typing import Any

from .adapters import (
    CountrySnapshot,
    DiplomaticRelationRecord,
    GlobalPackageAdapters,
    MultinationalCompanyRecord,
    TradeShipmentRecord,
    TravelMigrationRecord,
)
from .cultural_events import CulturalEventsManager
from .events import InternationalEventRegistry
from .global_npcs import GlobalNPCLifecycleManager
from .media import InternationalMediaNetwork
from .models import (
    AuthoritativeEventLog,
    PersistenceError,
    SecurityViolationError,
    ValidationError,
    money,
    validate_id,
)

SCHEMA_VERSION = 1


def _validate_state_integrity(payload: dict[str, Any]) -> None:
    """Validate IDs and financial/ownership invariants before saving or after loading."""
    country_codes: set[str] = set()
    for raw_c in payload.get("countries", []):
        code = validate_id(str(raw_c["code"]), field_name="country_code")
        country_codes.add(code.upper())
        gdp = money(raw_c["gdp_usd"], field_name="gdp_usd")
        if gdp < Decimal("0"):
            raise SecurityViolationError(f"Negative GDP contradiction for country {code}: {gdp}")

    npc_ids: set[str] = set()
    for raw_n in payload.get("npcs", {}).get("npcs", []):
        nid = validate_id(str(raw_n["npc_id"]), field_name="npc_id")
        npc_ids.add(nid)

    for raw_m in payload.get("companies", []):
        cid = validate_id(str(raw_m["company_id"]), field_name="company_id")
        cash = money(raw_m["cash_balance"], field_name="cash_balance")
        rev = money(raw_m.get("revenue_total", "0.00"), field_name="revenue_total")
        if cash < Decimal("0") or rev < Decimal("0"):
            raise SecurityViolationError(f"Financial contradiction (negative balance/revenue) for company {cid}")
        owner = str(raw_m.get("owner_npc_id", "system"))
        if owner != "system" and npc_ids and owner not in npc_ids:
            raise SecurityViolationError(f"Ownership contradiction: company {cid} references unknown owner {owner}")

    for raw_t in payload.get("trades", []):
        sid = validate_id(str(raw_t["shipment_id"]), field_name="shipment_id")
        val = money(raw_t["total_value"], field_name="total_value")
        if val < Decimal("0"):
            raise SecurityViolationError(f"Negative trade value contradiction for shipment {sid}")


def migrate_v0_to_v1(raw: dict[str, Any]) -> dict[str, Any]:
    """Migrate legacy schema_version 0 (or missing version) payloads to v1."""
    version = int(raw.get("schema_version", 0))
    if version == SCHEMA_VERSION:
        return raw
    if version != 0:
        raise ValidationError(f"Unsupported schema_version: {version}")

    migrated = dict(raw)
    migrated["schema_version"] = SCHEMA_VERSION
    migrated.setdefault("countries", [])
    migrated.setdefault("relations", [])
    migrated.setdefault("trades", [])
    migrated.setdefault("companies", [])
    migrated.setdefault("fx_rates", {})
    migrated.setdefault("travel_history", [])
    migrated.setdefault("event_log", {"events": []})
    migrated.setdefault("media", {"outlets": [], "programs": [], "interviews": [], "archive": []})
    migrated.setdefault("international_events", {"events": []})
    migrated.setdefault("cultural_events", {"programs": [], "results_archive": []})
    migrated.setdefault("npcs", {"npcs": []})
    migrated.setdefault("current_tick", 0)
    migrated["migrated_from"] = 0
    return migrated


def export_world_state(
    *,
    adapters: GlobalPackageAdapters,
    event_log: AuthoritativeEventLog,
    media_network: InternationalMediaNetwork,
    event_registry: InternationalEventRegistry,
    cultural_manager: CulturalEventsManager,
    npc_manager: GlobalNPCLifecycleManager,
    current_tick: int = 0,
) -> dict[str, Any]:
    """Serialize the complete integrated global world state with schema_version=1."""
    fin = adapters.multinationals_finance
    fx_rates = fin.list_fx_rates() if hasattr(fin, "list_fx_rates") else {}  # type: ignore[attr-defined]
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "current_tick": current_tick,
        "countries": [c.to_dict() for c in adapters.world_countries.list_countries()],
        "relations": [r.to_dict() for r in adapters.diplomacy.list_relations()],
        "trades": [t.to_dict() for t in adapters.trade_customs.list_shipments()],
        "companies": [m.to_dict() for m in adapters.multinationals_finance.list_companies()],
        "fx_rates": fx_rates,
        "travel_history": [m.to_dict() for m in adapters.travel_immigration.list_movements()],
        "event_log": event_log.to_dict(),
        "media": media_network.to_dict(),
        "international_events": event_registry.to_dict(),
        "cultural_events": cultural_manager.to_dict(),
        "npcs": npc_manager.to_dict(),
    }
    _validate_state_integrity(payload)
    return payload


def restore_world_state(
    raw_payload: dict[str, Any],
) -> dict[str, Any]:
    """Migrate (if v0), validate, and hydrate all subsystems from a state dict."""
    payload = migrate_v0_to_v1(raw_payload)
    _validate_state_integrity(payload)

    adapters = GlobalPackageAdapters()
    for c in payload.get("countries", []):
        adapters.world_countries.upsert_country(CountrySnapshot.from_dict(c))
    for r in payload.get("relations", []):
        rec = DiplomaticRelationRecord.from_dict(r)
        adapters.diplomacy._relations[tuple(sorted((rec.country_a, rec.country_b)))] = rec  # type: ignore[attr-defined]
    for t in payload.get("trades", []):
        adapters.trade_customs.create_shipment(TradeShipmentRecord.from_dict(t))
    for m in payload.get("companies", []):
        adapters.multinationals_finance.register_company(MultinationalCompanyRecord.from_dict(m))
    for pair, rate_str in payload.get("fx_rates", {}).items():
        base, quote = pair.split("/")
        adapters.multinationals_finance.set_fx_rate(base, quote, Decimal(rate_str))
    for tr in payload.get("travel_history", []):
        adapters.travel_immigration.record_movement(TravelMigrationRecord.from_dict(tr))

    event_log = AuthoritativeEventLog.from_dict(payload.get("event_log", {}))
    media_network = InternationalMediaNetwork.from_dict(payload.get("media", {}))
    event_registry = InternationalEventRegistry.from_dict(payload.get("international_events", {}), event_log)
    cultural_manager = CulturalEventsManager.from_dict(payload.get("cultural_events", {}), event_log)
    npc_manager = GlobalNPCLifecycleManager.from_dict(payload.get("npcs", {}))

    return {
        "schema_version": payload["schema_version"],
        "migrated_from": payload.get("migrated_from"),
        "current_tick": int(payload.get("current_tick", 0)),
        "adapters": adapters,
        "event_log": event_log,
        "media_network": media_network,
        "event_registry": event_registry,
        "cultural_manager": cultural_manager,
        "npc_manager": npc_manager,
    }


def save_json_with_backup(path: str | Path, payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and atomically write JSON state, creating a .bak copy of any prior file."""
    _validate_state_integrity(payload)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_suffix(target.suffix + ".bak")
    if target.exists():
        shutil.copy2(target, backup)
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(encoded, encoding="utf-8")
    tmp.replace(target)
    return {
        "path": str(target),
        "backup_path": str(backup) if backup.exists() else None,
        "bytes_written": len(encoded.encode("utf-8")),
    }


def load_json_with_recovery(path: str | Path) -> tuple[dict[str, Any], bool]:
    """Load JSON save with automatic fallback to .bak on corruption/truncation.

    Returns (payload, recovered_from_backup).
    """
    target = Path(path)
    backup = target.with_suffix(target.suffix + ".bak")
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        return migrate_v0_to_v1(raw), False
    except (OSError, json.JSONDecodeError, ValidationError, KeyError, TypeError):
        if backup.exists():
            try:
                raw_bak = json.loads(backup.read_text(encoding="utf-8"))
                return migrate_v0_to_v1(raw_bak), True
            except (OSError, json.JSONDecodeError, ValidationError, KeyError, TypeError) as exc:
                raise PersistenceError(f"Both primary save and backup are corrupted: {target}") from exc
        raise PersistenceError(f"Save file corrupted and no backup available: {target}")


def compute_delta(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Compute top-level delta JSON patch between two snapshots."""
    delta: dict[str, Any] = {"schema_version": SCHEMA_VERSION, "is_delta": True, "changes": {}}
    all_keys = set(previous.keys()) | set(current.keys())
    for key in sorted(all_keys):
        if key == "schema_version":
            continue
        if previous.get(key) != current.get(key):
            delta["changes"][key] = current.get(key)
    return delta


def apply_delta(base: dict[str, Any], delta: dict[str, Any]) -> dict[str, Any]:
    """Apply a delta JSON patch onto a base snapshot."""
    merged = dict(base)
    merged["schema_version"] = SCHEMA_VERSION
    for key, value in delta.get("changes", {}).items():
        merged[key] = value
    return merged
