"""Global Geographic Structure: adjacency graph, BFS routing, Paradise scale descriptor, and location tracker."""

from __future__ import annotations

from collections import deque
import hashlib
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .models import (
    AccessibleMessage,
    AdministrativeDivision,
    CharacterProfile,
    City,
    Country,
    I18nText,
    normalize_language,
)
from .registry import CountryRegistry


@dataclass(frozen=True)
class ParadiseScaleRegion:
    """Deterministically generated Paradise province or state descriptor."""

    region_id: str
    region_type: str  # "province" or "state"
    index: int
    name: I18nText
    terrain: str
    climate: str
    coastal: bool
    featured: bool = False


class ParadiseScaleGenerator:
    """Deterministic descriptor preserving Paradise's 500 provinces + 500 states without RAM bloat."""

    TERRAINS = ("coastal_plain", "mountain_ridge", "river_valley", "highland_plateau", "archipelago", "steppe")
    CLIMATES = ("temperate", "mediterranean", "alpine", "subtropical", "maritime", "continental")

    def __init__(self, country: Country) -> None:
        if country.scale_metadata is None:
            raise ValueError(f"Country {country.country_id!r} has no scale_metadata")
        self.country = country
        self.meta = country.scale_metadata

    @property
    def province_count(self) -> int:
        return self.meta.province_count

    @property
    def state_count(self) -> int:
        return self.meta.state_count

    @property
    def total_divisions(self) -> int:
        return self.province_count + self.state_count

    def _pick_index(self, region_type: str, index: int, modulo: int) -> int:
        digest = hashlib.sha256(
            f"{self.meta.deterministic_seed}:{region_type}:{index}".encode("utf-8")
        ).digest()
        return int.from_bytes(digest[:4], "big") % modulo

    def get_province(self, index: int) -> ParadiseScaleRegion:
        if not (1 <= index <= self.province_count):
            raise IndexError(f"Province index out of range: 1..{self.province_count}")
        region_id = f"{self.meta.province_prefix}_{index:03d}"
        if self.meta.featured_province_id and index == 1:
            return ParadiseScaleRegion(
                region_id=self.meta.featured_province_id,
                region_type="province",
                index=1,
                name=I18nText(en="Paradise Province (Featured)", fa="استان بهشت (ویژه)"),
                terrain="coastal_plain",
                climate="mediterranean",
                coastal=True,
                featured=True,
            )
        terrain = self.TERRAINS[self._pick_index("province_terrain", index, len(self.TERRAINS))]
        climate = self.CLIMATES[self._pick_index("province_climate", index, len(self.CLIMATES))]
        coastal = terrain in ("coastal_plain", "archipelago")
        return ParadiseScaleRegion(
            region_id=region_id,
            region_type="province",
            index=index,
            name=I18nText(
                en=f"Paradise Province {index:03d}",
                fa=f"استان بهشت {index:03d}",
            ),
            terrain=terrain,
            climate=climate,
            coastal=coastal,
            featured=False,
        )

    def get_state(self, index: int) -> ParadiseScaleRegion:
        if not (1 <= index <= self.state_count):
            raise IndexError(f"State index out of range: 1..{self.state_count}")
        region_id = f"{self.meta.state_prefix}_{index:03d}"
        terrain = self.TERRAINS[self._pick_index("state_terrain", index, len(self.TERRAINS))]
        climate = self.CLIMATES[self._pick_index("state_climate", index, len(self.CLIMATES))]
        coastal = terrain in ("coastal_plain", "archipelago")
        return ParadiseScaleRegion(
            region_id=region_id,
            region_type="state",
            index=index,
            name=I18nText(
                en=f"Paradise State {index:03d}",
                fa=f"ایالت بهشت {index:03d}",
            ),
            terrain=terrain,
            climate=climate,
            coastal=coastal,
            featured=False,
        )

    def summary(self) -> Dict[str, object]:
        return {
            "country_id": self.country.country_id,
            "province_count": self.province_count,
            "state_count": self.state_count,
            "total_divisions": self.total_divisions,
            "featured_province_id": self.meta.featured_province_id,
            "deterministic_seed": self.meta.deterministic_seed,
        }


class GeographicGraph:
    """Adjacency graph across countries supporting BFS border distance and shortest paths."""

    def __init__(self, registry: CountryRegistry) -> None:
        self.registry = registry

    def adjacency(self) -> Dict[str, List[str]]:
        graph: Dict[str, List[str]] = {cid: [] for cid in self.registry.country_ids()}
        for country in self.registry.all_countries():
            for neighbor in country.borders:
                if neighbor in graph and neighbor not in graph[country.country_id]:
                    graph[country.country_id].append(neighbor)
                if neighbor in graph and country.country_id not in graph[neighbor]:
                    graph[neighbor].append(country.country_id)
        for cid in graph:
            graph[cid].sort()
        return graph

    def neighbors(self, country_id: str) -> List[str]:
        return self.adjacency().get(country_id, [])

    def shortest_border_path(self, start_id: str, target_id: str) -> Optional[List[str]]:
        """BFS shortest border path between two sovereign nations."""
        graph = self.adjacency()
        if start_id not in graph or target_id not in graph:
            return None
        if start_id == target_id:
            return [start_id]
        visited = {start_id}
        queue: deque[List[str]] = deque([[start_id]])
        while queue:
            path = queue.popleft()
            current = path[-1]
            for nxt in graph.get(current, []):
                if nxt == target_id:
                    return path + [nxt]
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(path + [nxt])
        return None

    def border_distance(self, start_id: str, target_id: str) -> Optional[int]:
        path = self.shortest_border_path(start_id, target_id)
        if path is None:
            return None
        return len(path) - 1

    def countries_by_tag(self, tag: str) -> List[Country]:
        target = tag.strip().lower()
        return [
            c
            for c in self.registry.all_countries()
            if any(t.lower() == target for t in c.geographic_tags)
        ]

    def search_cities(self, query: str, lang: str = "en") -> List[Tuple[Country, City]]:
        q = (query or "").strip().lower()
        results: List[Tuple[Country, City]] = []
        for country in self.registry.all_countries():
            for city in country.cities:
                haystack = [
                    city.city_id.lower(),
                    city.name.en.lower(),
                    city.name.fa.lower(),
                    *(t.lower() for t in city.city_types),
                ]
                if not q or any(q in item for item in haystack):
                    results.append((country, city))
        code = normalize_language(lang)
        results.sort(key=lambda pair: (0 if q in pair[1].name.get(code).lower() else 1, pair[1].city_id))
        return results


class LocationTracker:
    """Tracks a character's active country, city, and optional district with NVDA-ready announcements."""

    def __init__(self, registry: CountryRegistry, profile: CharacterProfile) -> None:
        self.registry = registry
        self.profile = profile

    def current_location(self) -> Tuple[Country, Optional[City]]:
        country = self.registry.require(self.profile.current_country_id)
        city = country.get_city(self.profile.current_city_id) or country.get_capital_city()
        return country, city

    def move_to(
        self,
        country_id: str,
        city_id: Optional[str] = None,
        district_id: Optional[str] = None,
    ) -> AccessibleMessage:
        country = self.registry.require(country_id)
        city = country.get_city(city_id) if city_id else country.get_capital_city()
        if city is None:
            raise KeyError(f"City {city_id!r} not found in country {country_id!r}")
        if district_id is not None and all(d.district_id != district_id for d in city.districts):
            raise KeyError(f"District {district_id!r} not found in city {city.city_id!r}")
        self.profile.current_country_id = country.country_id
        self.profile.current_city_id = city.city_id
        self.profile.current_district_id = district_id
        return self.announce_location(aria_live="assertive")

    def announce_location(
        self,
        lang: Optional[str] = None,
        aria_live: str = "polite",
    ) -> AccessibleMessage:
        code = normalize_language(lang or self.profile.preferred_language)
        country, city = self.current_location()
        c_name = country.common_name.get(code)
        city_name = city.name.get(code) if city else ""
        district_label = ""
        if city and self.profile.current_district_id:
            for d in city.districts:
                if d.district_id == self.profile.current_district_id:
                    district_label = d.name.get(code)
                    break
        if code == "fa":
            if district_label:
                text = f"موقعیت فعلی: {district_label}، {city_name}، {c_name}."
            else:
                text = f"موقعیت فعلی: {city_name}، {c_name}."
        else:
            if district_label:
                text = f"Current location: {district_label}, {city_name}, {c_name}."
            else:
                text = f"Current location: {city_name}, {c_name}."
        return AccessibleMessage(text=text, language=code, aria_live=aria_live)
