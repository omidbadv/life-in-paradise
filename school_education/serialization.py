"""Serialization, Decimal helpers, and delta JSON save/load for school_education."""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1

_DELETE_SENTINEL = "__DELETE__"


def to_decimal(value: Decimal | int | float | str, precision: str | None = None) -> Decimal:
    """Safely convert numeric or string values to Decimal."""
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, bool):
        raise ValueError("Boolean cannot be converted to Decimal")
    else:
        try:
            dec = Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Invalid Decimal value: {value!r}") from exc
    if precision is not None:
        return dec.quantize(Decimal(precision), rounding=ROUND_HALF_UP)
    return dec


def decimal_to_str(value: Decimal | int | float | str, precision: str = "0.01") -> str:
    """Serialize a Decimal cleanly as a fixed-precision string."""
    return str(to_decimal(value, precision=precision))


def compute_delta(base: Any, current: Any) -> Any:
    """Compute a compact structural diff from base snapshot to current snapshot.

    Returns a dictionary containing only added, changed, or deleted keys when both
    inputs are dicts. For lists or scalar mismatches, returns the new value.
    """
    if isinstance(base, dict) and isinstance(current, dict):
        diff: dict[str, Any] = {}
        all_keys = set(base.keys()) | set(current.keys())
        for key in sorted(all_keys):
            if key not in current:
                diff[key] = _DELETE_SENTINEL
            elif key not in base:
                diff[key] = current[key]
            else:
                if base[key] != current[key]:
                    if isinstance(base[key], dict) and isinstance(current[key], dict):
                        nested = compute_delta(base[key], current[key])
                        if nested:
                            diff[key] = nested
                    else:
                        diff[key] = current[key]
        return diff
    return current


def apply_delta(base: Any, delta: Any) -> Any:
    """Apply a diff produced by compute_delta() to a base snapshot, returning a new copy."""
    if isinstance(base, dict) and isinstance(delta, dict):
        result = dict(base)
        for key, value in delta.items():
            if value == _DELETE_SENTINEL:
                result.pop(key, None)
            elif key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = apply_delta(result[key], value)
            else:
                result[key] = value
        return result
    return delta


def save_json(data: dict[str, Any], path: str | Path) -> Path:
    """Write a full snapshot dictionary to JSON."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(data)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_json(path: str | Path) -> dict[str, Any]:
    """Read and validate schema_version from a JSON snapshot file."""
    target = Path(path)
    payload = json.loads(target.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {payload.get('schema_version')!r} (expected {SCHEMA_VERSION})"
        )
    return payload


def save_delta_json(base: dict[str, Any], current: dict[str, Any], path: str | Path) -> Path:
    """Compute and save a delta JSON patch between base and current snapshots."""
    delta = compute_delta(base, current)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "format": "delta",
        "delta": delta,
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_delta_json(base: dict[str, Any], path: str | Path) -> dict[str, Any]:
    """Load a delta JSON patch and apply it on top of base snapshot."""
    target = Path(path)
    payload = json.loads(target.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {payload.get('schema_version')!r} (expected {SCHEMA_VERSION})"
        )
    if payload.get("format") != "delta":
        raise ValueError("JSON file is not a delta snapshot")
    merged = apply_delta(base, payload.get("delta", {}))
    merged["schema_version"] = SCHEMA_VERSION
    return merged
