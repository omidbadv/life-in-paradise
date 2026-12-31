"""Schema versioning, Decimal-safe JSON helpers, and delta diff/apply engine.

All serializable models carry `schema_version = 1`.
"""

from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, InvalidOperation
import json
from typing import Any, Dict

SCHEMA_VERSION = 1

_MISSING = object()


def to_decimal(value: Decimal | int | str | None, default: str = "0.00") -> Decimal:
    """Convert a numeric or string value to a Decimal safely without float drift."""
    if value is None:
        return Decimal(default)
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Decimal string: {value!r}") from exc
    raise TypeError(f"Cannot convert {type(value).__name__} to Decimal without float loss")


def money(value: Decimal | int | str) -> Decimal:
    """Quantize a monetary value to two decimal places."""
    return to_decimal(value).quantize(Decimal("0.01"))


def decimal_to_str(value: Decimal) -> str:
    """Serialize a Decimal cleanly as a fixed string."""
    return str(value)


def dumps_json(data: Dict[str, Any], indent: int = 2) -> str:
    """Serialize a dict to UTF-8 JSON preserving Persian text."""
    return json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=True)


def loads_json(raw: str) -> Dict[str, Any]:
    """Deserialize JSON text and validate schema_version."""
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("Expected top-level JSON object.")
    version = payload.get("schema_version")
    if version is not None and version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version {version!r}; expected {SCHEMA_VERSION}."
        )
    return payload


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta between two state dicts.

    Format:
    {
        "schema_version": 1,
        "set": { ... nested updates ... },
        "delete": [ ["path", "to", "key"], ... ],
    }
    """
    set_ops: Dict[str, Any] = {}
    delete_paths: list[list[str]] = []

    def _diff(old_node: Dict[str, Any], new_node: Dict[str, Any], target_set: Dict[str, Any], prefix: list[str]) -> None:
        for key, old_val in old_node.items():
            if key == "schema_version":
                continue
            if key not in new_node:
                delete_paths.append(prefix + [key])
                continue
            new_val = new_node[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                nested: Dict[str, Any] = {}
                _diff(old_val, new_val, nested, prefix + [key])
                if nested:
                    target_set[key] = nested
            elif old_val != new_val:
                target_set[key] = deepcopy(new_val)

        for key, new_val in new_node.items():
            if key == "schema_version":
                continue
            if key not in old_node:
                target_set[key] = deepcopy(new_val)

    _diff(old_state, new_state, set_ops, [])
    return {
        "schema_version": SCHEMA_VERSION,
        "set": set_ops,
        "delete": delete_paths,
    }


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by `compute_delta` to a copy of `base_state`."""
    version = delta.get("schema_version", SCHEMA_VERSION)
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported delta schema_version {version!r}; expected {SCHEMA_VERSION}.")

    result = deepcopy(base_state)
    result["schema_version"] = SCHEMA_VERSION

    for path in delta.get("delete", []):
        cursor: Any = result
        for segment in path[:-1]:
            if isinstance(cursor, dict) and segment in cursor:
                cursor = cursor[segment]
            else:
                cursor = _MISSING
                break
        if cursor is not _MISSING and isinstance(cursor, dict):
            cursor.pop(path[-1], None)

    def _merge(dst: Dict[str, Any], updates: Dict[str, Any]) -> None:
        for key, val in updates.items():
            if isinstance(val, dict) and isinstance(dst.get(key), dict):
                _merge(dst[key], val)
            else:
                dst[key] = deepcopy(val)

    _merge(result, delta.get("set", {}))
    return result
