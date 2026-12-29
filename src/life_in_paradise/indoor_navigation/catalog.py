"""Load validated illustrative indoor building layouts from the game data tree."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import IndoorLayout, IndoorNavigationError


BUILTIN_LAYOUT_FILES = {
    "home": "home_apartment.json",
    "hospital": "general_hospital.json",
    "shopping_mall": "shopping_mall.json",
    "office": "office_building.json",
}
INDOOR_DATA_DIRECTORY = Path("data") / "world" / "buildings" / "indoor"


def load_layout_file(path: str | Path) -> IndoorLayout:
    """Read a JSON layout file and validate it through :class:`IndoorLayout`."""
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8") as stream:
            data: Any = json.load(stream)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IndoorNavigationError(f"Cannot load indoor layout: {source}") from exc

    if not isinstance(data, dict):
        raise IndoorNavigationError("Indoor layout JSON root must be an object")
    try:
        return IndoorLayout.from_dict(data)
    except (TypeError, KeyError) as exc:
        raise IndoorNavigationError(f"Invalid indoor layout structure: {source}") from exc


def load_builtin_layout(repository_root: str | Path, building_type: str) -> IndoorLayout:
    """Load one of the four curated sample building layouts by type."""
    if not isinstance(building_type, str) or building_type not in BUILTIN_LAYOUT_FILES:
        supported = ", ".join(sorted(BUILTIN_LAYOUT_FILES))
        raise IndoorNavigationError(
            f"Unknown built-in building type: {building_type!r}; supported: {supported}"
        )

    path = Path(repository_root) / INDOOR_DATA_DIRECTORY / BUILTIN_LAYOUT_FILES[building_type]
    layout = load_layout_file(path)
    declared_type = getattr(layout, "building_type", None)
    if declared_type is not None and declared_type != building_type:
        raise IndoorNavigationError(
            f"Indoor layout type mismatch in {path}: expected {building_type}, found {declared_type}"
        )
    return layout


def load_builtin_layouts(repository_root: str | Path) -> dict[str, IndoorLayout]:
    """Load all built-in samples in deterministic building-type order."""
    return {
        building_type: load_builtin_layout(repository_root, building_type)
        for building_type in sorted(BUILTIN_LAYOUT_FILES)
    }
