"""Fictional police, police law and armed forces for the game world."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SecurityError(ValueError):
    """Raised for invalid security data or an unknown security reference."""


class PublicSecurity:
    """Police stations, offences, incident records and military bases."""

    def __init__(self, repository_root: str | Path) -> None:
        root = Path(repository_root).expanduser().resolve()
        try:
            data = json.loads((root / "data/world/public_security.json").read_text(encoding="utf-8"))
            atlas = json.loads((root / "data/world/atlas.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SecurityError("Unable to read public security data") from exc
        self.cities = {city["id"]: city for city in atlas["cities"]}
        self.emergency_number = data["police"]["emergency_number"]
        self.rights = data["police"]["rights"]
        self.offences = {item["id"]: item for item in data["police"]["offences"]}
        self.branches = data["military"]["branches"]
        for branch in self.branches:
            for base in branch["bases"]:
                if base["city_id"] not in self.cities:
                    raise SecurityError(f"Unknown base city: {base['city_id']}")
        self.records: list[dict[str, Any]] = []

    def station_at(self, city_id: str) -> dict[str, Any]:
        """Return the police station of a major city."""
        if city_id not in self.cities:
            raise SecurityError(f"Unknown city: {city_id}")
        city = self.cities[city_id]
        return {
            "id": f"police_{city_id}",
            "city_id": city_id,
            "name": f"فرماندهی پلیس {city['name']}",
            "name_en": f"{city.get('en', city['name'])} Police Command",
        }

    def record_offence(self, person_id: str, offence_id: str, city_id: str, *, minute: int) -> dict[str, Any]:
        """Record an alleged offence. Guilt is for a court, not the police."""
        if not person_id.strip():
            raise SecurityError("Person ID is required")
        if offence_id not in self.offences:
            raise SecurityError(f"Unknown offence: {offence_id}")
        if minute < 0:
            raise SecurityError("Minute must not be negative")
        offence = self.offences[offence_id]
        record = {
            "id": f"case_{len(self.records) + 1:05d}",
            "person_id": person_id,
            "offence_id": offence_id,
            "station_id": self.station_at(city_id)["id"],
            "minute": minute,
            "fine_credits": offence["fine_credits"],
            "max_custody_days": offence["max_custody_days"],
            "status": "alleged_pending_review",
        }
        self.records.append(record)
        return dict(record)

    def records_for(self, person_id: str) -> list[dict[str, Any]]:
        return [dict(item) for item in self.records if item["person_id"] == person_id]
