"""Schema v1 serialization, JSON save/load, delta diff & apply, and integrity checks."""

from __future__ import annotations

import copy
import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Union

from .models import SCHEMA_VERSION

DELETE_SENTINEL = {"__fcm_op__": "delete"}


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta from ``old_state`` to ``new_state``."""
    delta: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in sorted(all_keys):
        if key not in new_state:
            delta[key] = copy.deepcopy(DELETE_SENTINEL)
        elif key not in old_state:
            delta[key] = copy.deepcopy(new_state[key])
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub_delta = compute_delta(old_val, new_val)
                if sub_delta:
                    delta[key] = sub_delta
            elif old_val != new_val:
                delta[key] = copy.deepcopy(new_val)
    return delta


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by :func:`compute_delta` onto a copy of ``base_state``."""
    result = copy.deepcopy(base_state)
    _apply_in_place(result, delta)
    return result


def _apply_in_place(target: Dict[str, Any], delta: Dict[str, Any]) -> None:
    for key, val in delta.items():
        if val == DELETE_SENTINEL:
            target.pop(key, None)
        elif isinstance(val, dict) and isinstance(target.get(key), dict) and "__fcm_op__" not in val:
            _apply_in_place(target[key], val)
        else:
            target[key] = copy.deepcopy(val)


def save_json(data: Dict[str, Any], path: Union[str, Path]) -> Path:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
    return dest


def load_json(path: Union[str, Path]) -> Dict[str, Any]:
    src = Path(path)
    with src.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object at root of {src}")
    return data


def validate_snapshot_schema(data: Dict[str, Any]) -> List[str]:
    """Validate schema_version and required top-level sections of a serialized snapshot."""
    errors: List[str] = []
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"Unsupported schema_version: expected {SCHEMA_VERSION}, got {data.get('schema_version')!r}"
        )
    required_sections = (
        "market_structure",
        "equities",
        "bonds_and_funds",
        "investors",
        "matching_engine",
        "news_and_reports",
        "adapters",
    )
    for section in required_sections:
        if section not in data or not isinstance(data[section], dict):
            errors.append(f"Missing or invalid section: {section!r}")
    return errors


def assert_no_floats(obj: Any, path: str = "$") -> None:
    """Recursively verify that no raw Python ``float`` exists in serialized state."""
    if isinstance(obj, float):
        raise ValueError(f"Floating-point value detected at {path}: {obj!r}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_no_floats(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            assert_no_floats(item, f"{path}[{idx}]")
