"""Global World Registry: dynamic JSON country loader & delta state persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from .models import (
    Country,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    normalize_language,
)

DEFAULT_COUNTRIES_DIR = Path(__file__).resolve().parent / "data" / "countries"


class CountryRegistry:
    """Data-driven registry loading sovereign nations dynamically from JSON files."""

    def __init__(
        self,
        countries_dir: Optional[Path] = None,
        auto_load: bool = True,
    ) -> None:
        self.countries_dir: Path = Path(countries_dir) if countries_dir else DEFAULT_COUNTRIES_DIR
        self._countries: Dict[str, Country] = {}
        self._baseline_snapshot: Optional[Dict[str, object]] = None
        if auto_load and self.countries_dir.exists():
            self.load_directory(self.countries_dir)

    def load_directory(self, directory: Path) -> List[str]:
        """Load every *.json file in directory without touching engine code."""
        loaded_ids: List[str] = []
        target = Path(directory)
        if not target.is_dir():
            raise FileNotFoundError(f"Countries directory not found: {target}")
        for json_path in sorted(target.glob("*.json")):
            country = self.load_country_file(json_path)
            loaded_ids.append(country.country_id)
        return loaded_ids

    def load_country_file(self, file_path: Path | str) -> Country:
        """Load and register a single country JSON file at runtime."""
        path = Path(file_path)
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        country = Country.from_dict(raw)
        self.register(country)
        return country

    def register(self, country: Country) -> None:
        """Register or replace a Country object in the registry."""
        self._countries[country.country_id] = country

    def get(self, country_id: str) -> Optional[Country]:
        return self._countries.get(country_id)

    def require(self, country_id: str) -> Country:
        country = self._countries.get(country_id)
        if country is None:
            raise KeyError(f"Unknown country_id: {country_id!r}")
        return country

    def all_countries(self) -> List[Country]:
        return sorted(self._countries.values(), key=lambda c: c.country_id)

    def country_ids(self) -> List[str]:
        return sorted(self._countries.keys())

    def __len__(self) -> int:
        return len(self._countries)

    def __contains__(self, country_id: object) -> bool:
        return country_id in self._countries

    def search_countries(self, query: str, lang: str = "en") -> List[Country]:
        """Case-insensitive search across IDs, official/common names, tags, and capitals."""
        q = (query or "").strip().lower()
        if not q:
            return self.all_countries()
        code = normalize_language(lang)
        matches: List[Country] = []
        for country in self.all_countries():
            haystack: List[str] = [
                country.country_id.lower(),
                country.official_name.en.lower(),
                country.official_name.fa.lower(),
                country.common_name.en.lower(),
                country.common_name.fa.lower(),
                country.economy.currency_code.lower(),
                country.economy.archetype.value.lower(),
            ]
            haystack.extend(t.lower() for t in country.geographic_tags)
            cap = country.get_capital_city()
            if cap is not None:
                haystack.append(cap.name.en.lower())
                haystack.append(cap.name.fa.lower())
            # Prefer exact/substring match
            if any(q in item for item in haystack):
                matches.append(country)
        # Put matches on active language name first
        matches.sort(
            key=lambda c: (
                0 if q in c.common_name.get(code).lower() else 1,
                c.country_id,
            )
        )
        return matches

    def find_city(self, city_id: str) -> Optional[Tuple[Country, object]]:
        """Locate (Country, City) tuple by city_id."""
        for country in self.all_countries():
            city = country.get_city(city_id)
            if city is not None:
                return country, city
        return None

    def set_relation(self, country_a: str, country_b: str, status: str) -> None:
        """Update diplomatic relation status dynamically (used for delta saves)."""
        a = self.require(country_a)
        b = self.require(country_b)
        a.foreign_relations[country_b] = status
        b.foreign_relations[country_a] = status

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "countries": {
                cid: country.to_dict()
                for cid, country in sorted(self._countries.items())
            },
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CountryRegistry":
        version = int(data.get("schema_version", 0))  # type: ignore[arg-type]
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported registry schema_version: {version}")
        registry = cls(auto_load=False)
        raw_countries = data.get("countries", {})
        if not isinstance(raw_countries, Mapping):
            raise ValueError("Invalid 'countries' mapping in registry snapshot")
        for _cid, cdata in raw_countries.items():
            registry.register(Country.from_dict(cdata))
        return registry

    def capture_baseline(self) -> Dict[str, object]:
        snapshot = self.to_dict()
        self._baseline_snapshot = snapshot
        return snapshot

    def save_delta(self, base_snapshot: Optional[Mapping[str, object]] = None) -> Dict[str, object]:
        base = base_snapshot if base_snapshot is not None else (self._baseline_snapshot or {})
        current = self.to_dict()
        return {
            "schema_version": SCHEMA_VERSION,
            "delta": compute_delta(base, current),
        }

    def apply_delta_snapshot(
        self,
        base_snapshot: Mapping[str, object],
        delta_envelope: Mapping[str, object],
    ) -> "CountryRegistry":
        version = int(delta_envelope.get("schema_version", 0))  # type: ignore[arg-type]
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported delta schema_version: {version}")
        delta = delta_envelope.get("delta", {})
        if not isinstance(delta, Mapping):
            raise ValueError("Invalid delta payload")
        merged = apply_delta(base_snapshot, delta)
        return CountryRegistry.from_dict(merged)
