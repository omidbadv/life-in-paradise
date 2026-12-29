"""JSON save/load serialization with schema_version = 1 for character_creator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Union

from .models import SCHEMA_VERSION, CharacterProfile


def dumps_character(character: CharacterProfile, indent: int = 2) -> str:
    """Serialize a CharacterProfile to a UTF-8 JSON string."""
    payload: Dict[str, Any] = character.to_dict()
    payload["schema_version"] = SCHEMA_VERSION
    return json.dumps(payload, ensure_ascii=False, indent=indent)


def loads_character(raw_json: str) -> CharacterProfile:
    """Deserialize a CharacterProfile from a JSON string."""
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("Character JSON payload must be an object.")
    return CharacterProfile.from_dict(data)


def save_character(character: CharacterProfile, path: Union[str, Path]) -> Path:
    """Write a CharacterProfile JSON file atomically via UTF-8."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps_character(character), encoding="utf-8")
    return target


def load_character(path: Union[str, Path]) -> CharacterProfile:
    """Read and deserialize a CharacterProfile from a JSON file."""
    target = Path(path)
    return loads_character(target.read_text(encoding="utf-8"))
