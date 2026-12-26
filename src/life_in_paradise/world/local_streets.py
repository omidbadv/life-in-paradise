"""Load and validate Paradise's sharded metropolitan local street network."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any


class LocalStreetDataError(ValueError):
    """Raised when the local-street index or one of its shards is invalid."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise LocalStreetDataError(f"Unable to read local-street data: {path}") from exc
    if not isinstance(value, dict):
        raise LocalStreetDataError(f"Expected a JSON object in {path}")
    return value


def _decode(rows: Any, fields: list[str], collection: str, source: Path) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        raise LocalStreetDataError(f"{collection} must be a list in {source}")
    decoded = []
    for row in rows:
        if not isinstance(row, list) or len(row) != len(fields):
            raise LocalStreetDataError(f"Invalid compact {collection} record in {source}")
        decoded.append(dict(zip(fields, row, strict=True)))
    return decoded


def _merge(destination: dict[str, dict[str, Any]], records: list[dict[str, Any]], collection: str, source: Path) -> None:
    for record in records:
        record_id = record.get("id")
        if not isinstance(record_id, str):
            raise LocalStreetDataError(f"{collection} record has no string id in {source}")
        existing = destination.get(record_id)
        if existing is not None and existing != record:
            raise LocalStreetDataError(f"Conflicting duplicate {collection} id {record_id!r} in {source}")
        destination[record_id] = record


def load_paradise_local_street_network(repository_root: str | Path) -> dict[str, Any]:
    """Load all local-street shards and merge shared boundaries by stable ID."""
    root = Path(repository_root).expanduser().resolve()
    index_path = root / "data/world/cities/paradise_metropolitan_local_streets.json"
    index = _read_json(index_path)
    if index.get("encoding") != "compact_tuple_v1":
        raise LocalStreetDataError("Unsupported local-street encoding")
    manifest, schemas = index.get("shard_manifest"), index.get("record_schemas")
    if not isinstance(manifest, list) or not manifest or not isinstance(schemas, dict):
        raise LocalStreetDataError("The local-street index is incomplete")

    merged = {key: {} for key in ("junctions", "road_segments", "street_registry", "blocks", "district_access_connectors")}
    loaded_districts: set[str] = set()
    normalized_shards = []
    defaults = index.get("defaults", {})
    for entry in manifest:
        if not isinstance(entry, dict):
            raise LocalStreetDataError("Invalid shard manifest entry")
        relative_path, district_ids = entry.get("path"), entry.get("district_ids")
        if not isinstance(relative_path, str) or not isinstance(district_ids, list):
            raise LocalStreetDataError("Shard entries need path and district_ids")
        shard_path = (root / relative_path).resolve()
        if root not in shard_path.parents:
            raise LocalStreetDataError(f"Shard path escapes project root: {relative_path}")
        shard = _read_json(shard_path)
        if shard.get("encoding") != "compact_tuple_v1" or shard.get("district_ids") != district_ids:
            raise LocalStreetDataError(f"Shard header does not match manifest: {relative_path}")
        for district_id in district_ids:
            if not isinstance(district_id, str) or district_id in loaded_districts:
                raise LocalStreetDataError(f"Duplicate or invalid district id in {relative_path}")
            loaded_districts.add(district_id)

        decoded = {}
        for collection in ("junctions", "road_segments", "street_registry", "blocks", "district_access_connectors"):
            decoded[collection] = _decode(shard.get(collection), schemas[collection], collection, shard_path)
        for road in decoded["road_segments"]:
            road["allowed_modes"] = defaults.get("local_road_allowed_modes", [])
            road["surface"] = defaults.get("surface", "asphalt")
            road["one_way"] = defaults.get("one_way", False)
        for collection, records in decoded.items():
            _merge(merged[collection], records, collection, shard_path)
        normalized_shards.append({"district_ids": district_ids, **decoded})

    junctions, roads, blocks = merged["junctions"], merged["road_segments"], merged["blocks"]
    for road in roads.values():
        if road.get("from") not in junctions or road.get("to") not in junctions or road.get("length_km", 0) <= 0:
            raise LocalStreetDataError(f"Road {road['id']} has invalid endpoints or length")
    for block in blocks.values():
        corners, frontages = block.get("corner_junctions"), block.get("frontages")
        if not isinstance(corners, list) or len(corners) != 4:
            raise LocalStreetDataError(f"Block {block['id']} must have four corners")
        if not isinstance(frontages, list) or len(frontages) != 4:
            raise LocalStreetDataError(f"Block {block['id']} must have four frontages")
        if any(corner not in junctions for corner in corners):
            raise LocalStreetDataError(f"Block {block['id']} references an unknown corner")
        if any(frontage not in roads for frontage in frontages):
            raise LocalStreetDataError(f"Block {block['id']} references an unknown frontage")

    return {"index": index, **{key: list(value.values()) for key, value in merged.items()},
            "district_ids": sorted(loaded_districts), "shards": normalized_shards}
