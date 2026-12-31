"""Persistence layer with schema_version=1, Decimal-safe JSON, and delta diff/apply."""

from __future__ import annotations

import copy
import json
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional, Tuple

SCHEMA_VERSION = 1
DECIMAL_MARKER = "__decimal__"
_SENTINEL_DELETED = "__deleted__"


def to_decimal(value: Any, places: Optional[str] = None) -> Decimal:
    """Safely convert int/str/Decimal (or Decimal-dict) to Decimal."""
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, dict) and DECIMAL_MARKER in value:
        result = Decimal(str(value[DECIMAL_MARKER]))
    elif isinstance(value, bool):
        raise ValueError("Cannot convert boolean to Decimal")
    elif isinstance(value, (int, str)):
        try:
            result = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid decimal value: {value!r}") from exc
    elif isinstance(value, float):
        result = Decimal(str(value))
    else:
        raise ValueError(f"Unsupported type for Decimal conversion: {type(value).__name__}")
    if places is not None:
        return result.quantize(Decimal(places))
    return result


def quantize_money(value: Any) -> Decimal:
    """Standard 2-decimal-place monetary quantization."""
    return to_decimal(value, "0.01")


def encode_value(value: Any) -> Any:
    """Recursively encode Python objects (preserving Decimal exactness) for JSON."""
    if isinstance(value, Decimal):
        return {DECIMAL_MARKER: str(value)}
    if isinstance(value, dict):
        return {str(k): encode_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [encode_value(item) for item in value]
    if isinstance(value, tuple):
        return [encode_value(item) for item in value]
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return encode_value(value.to_dict())
    return value


def decode_value(value: Any) -> Any:
    """Recursively decode JSON structures back into Python objects with Decimals."""
    if isinstance(value, dict):
        if len(value) == 1 and DECIMAL_MARKER in value:
            return Decimal(value[DECIMAL_MARKER])
        return {k: decode_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [decode_value(item) for item in value]
    return value


def dumps_json(data: Any, indent: Optional[int] = 2) -> str:
    """Serialize data to Decimal-safe JSON string."""
    return json.dumps(encode_value(data), indent=indent, ensure_ascii=False, sort_keys=True)


def loads_json(raw: str) -> Any:
    """Deserialize Decimal-safe JSON string back to Python data."""
    return decode_value(json.loads(raw))


def compute_delta(
    base_state: Mapping[str, Any],
    new_state: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compute recursive delta diff between two state dicts.

    The returned dict carries ``schema_version`` and ``changes`` where:
    - modified/added keys hold their new value (or nested diff dict for mappings)
    - removed keys hold ``{"__deleted__": True}``
    """
    changes = _diff_mappings(base_state, new_state)
    return {
        "schema_version": SCHEMA_VERSION,
        "changes": changes,
    }


def _diff_mappings(base: Mapping[str, Any], new: Mapping[str, Any]) -> Dict[str, Any]:
    diff: Dict[str, Any] = {}
    for key, old_val in base.items():
        if key not in new:
            diff[key] = {_SENTINEL_DELETED: True}
        else:
            new_val = new[key]
            if isinstance(old_val, Mapping) and isinstance(new_val, Mapping):
                sub = _diff_mappings(old_val, new_val)
                if sub:
                    diff[key] = sub
            elif old_val != new_val or type(old_val) is not type(new_val):
                diff[key] = copy.deepcopy(new_val)
    for key, new_val in new.items():
        if key not in base:
            diff[key] = copy.deepcopy(new_val)
    return diff


def apply_delta(
    base_state: Mapping[str, Any],
    delta: Mapping[str, Any],
) -> Dict[str, Any]:
    """Apply a delta produced by ``compute_delta`` onto a copy of ``base_state``."""
    version = delta.get("schema_version", SCHEMA_VERSION)
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
    changes = delta.get("changes", {})
    result = copy.deepcopy(dict(base_state))
    _apply_changes(result, changes)
    return result


def _apply_changes(target: Dict[str, Any], changes: Mapping[str, Any]) -> None:
    for key, val in changes.items():
        if isinstance(val, Mapping) and val.get(_SENTINEL_DELETED) is True and len(val) == 1:
            target.pop(key, None)
        elif (
            isinstance(val, Mapping)
            and key in target
            and isinstance(target[key], dict)
            and DECIMAL_MARKER not in val
        ):
            _apply_changes(target[key], val)
        else:
            target[key] = copy.deepcopy(val)


def save_state_file(path: str, state: Mapping[str, Any]) -> None:
    """Write a full state snapshot to a UTF-8 JSON file."""
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "state": dict(state),
    }
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dumps_json(envelope))


def load_state_file(path: str) -> Dict[str, Any]:
    """Load a full state snapshot from a UTF-8 JSON file and validate schema_version."""
    with open(path, "r", encoding="utf-8") as fh:
        envelope = loads_json(fh.read())
    version = envelope.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
    return envelope["state"]
