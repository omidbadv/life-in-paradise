"""International Cities query & directory layer covering city types, districts, transit, and services."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .models import City, Country, District, normalize_language
from .registry import CountryRegistry


class CityDirectory:
    """Indexes and queries international cities, districts, neighborhoods, jobs, and municipal services."""

    KNOWN_CITY_TYPES: tuple[str, ...] = (
        "capital",
        "megacity",
        "medium",
        "small",
        "tourism",
        "industrial",
        "port",
        "university",
        "commercial_hub",
    )

    def __init__(self, registry: CountryRegistry) -> None:
        self.registry = registry

    def all_cities(self) -> List[Tuple[Country, City]]:
        pairs: List[Tuple[Country, City]] = []
        for country in self.registry.all_countries():
            for city in country.cities:
                pairs.append((country, city))
        return pairs

    def by_type(self, city_type: str) -> List[Tuple[Country, City]]:
        target = city_type.strip().lower()
        return [
            (country, city)
            for country, city in self.all_cities()
            if any(t.lower() == target for t in city.city_types)
        ]

    def capitals(self) -> List[Tuple[Country, City]]:
        return [(country, city) for country, city in self.all_cities() if city.is_capital]

    def find_district(self, country_id: str, city_id: str, district_id: str) -> Optional[District]:
        country = self.registry.get(country_id)
        if not country:
            return None
        city = country.get_city(city_id)
        if not city:
            return None
        for d in city.districts:
            if d.district_id == district_id:
                return d
        return None

    def find_jobs(self, job_keyword: str) -> List[Dict[str, str]]:
        kw = (job_keyword or "").strip().lower()
        hits: List[Dict[str, str]] = []
        for country, city in self.all_cities():
            for job in city.local_jobs:
                if not kw or kw in job.lower():
                    hits.append(
                        {
                            "country_id": country.country_id,
                            "city_id": city.city_id,
                            "district_id": "",
                            "job": job,
                        }
                    )
            for district in city.districts:
                for job in district.local_jobs:
                    if not kw or kw in job.lower():
                        hits.append(
                            {
                                "country_id": country.country_id,
                                "city_id": city.city_id,
                                "district_id": district.district_id,
                                "job": job,
                            }
                        )
        return hits

    def describe_city(self, country_id: str, city_id: str, lang: str = "en") -> Dict[str, object]:
        code = normalize_language(lang)
        country = self.registry.require(country_id)
        city = country.get_city(city_id)
        if city is None:
            raise KeyError(f"City {city_id!r} not found in {country_id!r}")
        return {
            "country_id": country.country_id,
            "country_name": country.common_name.get(code),
            "city_id": city.city_id,
            "city_name": city.name.get(code),
            "is_capital": city.is_capital,
            "city_types": list(city.city_types),
            "population": city.population,
            "district_count": len(city.districts),
            "local_transit": list(city.local_transit),
            "municipal_services": list(city.municipal_services),
            "cultural_centers": list(city.cultural_centers),
            "recreation_centers": list(city.recreation_centers),
            "local_jobs": list(city.local_jobs),
        }
