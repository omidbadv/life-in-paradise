"""Clean adapter compatibility layer for Package 01 (global_world_countries)
and Package 02 (global_diplomacy).

Adapters accept real instances from those packages via duck typing when present,
and gracefully fall back to built-in fictional country/diplomacy registries for
standalone execution and testing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional, Protocol, Tuple

from .models import D, q_rate


class CountriesProvider(Protocol):
    """Protocol matching key methods of global_world_countries."""

    def get_currency(self, country_id: str) -> str: ...
    def has_country(self, country_id: str) -> bool: ...
    def get_economy_index(self, country_id: str) -> Decimal: ...


class DiplomacyProvider(Protocol):
    """Protocol matching key methods of global_diplomacy."""

    def get_relation_score(self, country_a: str, country_b: str) -> Decimal: ...
    def get_fta_tariff_modifier(self, country_a: str, country_b: str) -> Decimal: ...


@dataclass
class CountryStub:
    country_id: str
    name_en: str
    name_fa: str
    currency: str
    region: str
    economy_index: Decimal = Decimal("1.000000")

    def to_dict(self) -> Dict[str, str]:
        return {
            "country_id": self.country_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "currency": self.currency,
            "region": self.region,
            "economy_index": format(self.economy_index, "f"),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, str]) -> "CountryStub":
        return cls(
            country_id=str(data["country_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data.get("name_fa", data["name_en"])),
            currency=str(data["currency"]),
            region=str(data.get("region", "Global")),
            economy_index=q_rate(data.get("economy_index", "1.0")),
        )


DEFAULT_COUNTRIES: Dict[str, CountryStub] = {
    "ARI": CountryStub("ARI", "Ariana Republic", "جمهوری آریانا", "ARD", "Central Meridian", Decimal("1.050000")),
    "VEL": CountryStub("VEL", "Veloria Federation", "فدراسیون ولوریا", "VLR", "West Harbor", Decimal("1.120000")),
    "SOL": CountryStub("SOL", "Solis Union", "اتحادیه سولیس", "SLD", "East Coast", Decimal("0.980000")),
    "NOR": CountryStub("NOR", "Nordhaven", "نوردهاون", "NHD", "North Bay", Decimal("1.080000")),
}


class WorldCountriesAdapter:
    """Adapter bridging global_world_countries/ or standalone country registry."""

    def __init__(self, external_world: Optional[object] = None, countries: Optional[Dict[str, CountryStub]] = None):
        self._external = external_world
        self._countries: Dict[str, CountryStub] = dict(countries) if countries else {
            k: CountryStub(v.country_id, v.name_en, v.name_fa, v.currency, v.region, v.economy_index)
            for k, v in DEFAULT_COUNTRIES.items()
        }

    def has_country(self, country_id: str) -> bool:
        if self._external is not None and hasattr(self._external, "has_country"):
            return bool(self._external.has_country(country_id))
        return country_id in self._countries

    def get_currency(self, country_id: str) -> str:
        if self._external is not None and hasattr(self._external, "get_currency"):
            return str(self._external.get_currency(country_id))
        if country_id in self._countries:
            return self._countries[country_id].currency
        return "USD"

    def get_region(self, country_id: str) -> str:
        if self._external is not None and hasattr(self._external, "get_region"):
            return str(self._external.get_region(country_id))
        if country_id in self._countries:
            return self._countries[country_id].region
        return "Global"

    def get_economy_index(self, country_id: str) -> Decimal:
        if self._external is not None and hasattr(self._external, "get_economy_index"):
            return q_rate(self._external.get_economy_index(country_id))
        if country_id in self._countries:
            return self._countries[country_id].economy_index
        return Decimal("1.000000")

    def list_countries(self) -> List[str]:
        if self._external is not None and hasattr(self._external, "list_countries"):
            return list(self._external.list_countries())
        return sorted(self._countries.keys())

    def get_country_info(self, country_id: str) -> Optional[CountryStub]:
        return self._countries.get(country_id)

    def to_dict(self) -> Dict[str, Dict[str, str]]:
        return {cid: c.to_dict() for cid, c in sorted(self._countries.items())}

    def load_dict(self, data: Mapping[str, Mapping[str, str]]) -> None:
        self._countries = {cid: CountryStub.from_dict(v) for cid, v in data.items()}


class DiplomacyAdapter:
    """Adapter bridging global_diplomacy/ for bilateral relation & FTA modifiers.

    Relation score is expected in [-100, +100].
    """

    def __init__(self, external_diplomacy: Optional[object] = None):
        self._external = external_diplomacy
        self._relations: Dict[str, Decimal] = {}
        self._fta_modifiers: Dict[str, Decimal] = {}

    @staticmethod
    def _pair_key(a: str, b: str) -> str:
        x, y = sorted((a, b))
        return f"{x}:{y}"

    def set_relation(self, country_a: str, country_b: str, score: Decimal) -> None:
        val = max(Decimal("-100"), min(Decimal("100"), D(score)))
        self._relations[self._pair_key(country_a, country_b)] = val

    def get_relation_score(self, country_a: str, country_b: str) -> Decimal:
        if country_a == country_b:
            return Decimal("100")
        if self._external is not None and hasattr(self._external, "get_relation_score"):
            return D(self._external.get_relation_score(country_a, country_b))
        return self._relations.get(self._pair_key(country_a, country_b), Decimal("10"))

    def set_fta_modifier(self, country_a: str, country_b: str, tariff_multiplier: Decimal) -> None:
        """0.0 = zero tariff, 0.5 = 50% tariff reduction, 1.0 = no discount."""
        mult = max(Decimal("0"), min(Decimal("1"), D(tariff_multiplier)))
        self._fta_modifiers[self._pair_key(country_a, country_b)] = q_rate(mult)

    def get_fta_tariff_modifier(self, country_a: str, country_b: str) -> Decimal:
        if self._external is not None and hasattr(self._external, "get_fta_tariff_modifier"):
            return q_rate(self._external.get_fta_tariff_modifier(country_a, country_b))
        return self._fta_modifiers.get(self._pair_key(country_a, country_b), Decimal("1.000000"))

    def relation_tariff_multiplier(self, country_a: str, country_b: str) -> Decimal:
        """Translate bilateral relation [-100, +100] into a tariff factor.

        +100 friendly -> 0.80 (20% discount)
           0 neutral  -> 1.00
        -100 hostile  -> 1.50 (50% surcharge)
        """
        score = self.get_relation_score(country_a, country_b)
        if score >= 0:
            # 0 -> 1.00, 100 -> 0.80
            return q_rate(Decimal("1") - (score / Decimal("500")))
        # 0 -> 1.00, -100 -> 1.50
        return q_rate(Decimal("1") + (abs(score) / Decimal("200")))

    def to_dict(self) -> Dict[str, Dict[str, str]]:
        return {
            "relations": {k: format(v, "f") for k, v in sorted(self._relations.items())},
            "fta_modifiers": {k: format(v, "f") for k, v in sorted(self._fta_modifiers.items())},
        }

    def load_dict(self, data: Mapping[str, Mapping[str, str]]) -> None:
        self._relations = {k: D(v) for k, v in data.get("relations", {}).items()}
        self._fta_modifiers = {k: q_rate(v) for k, v in data.get("fta_modifiers", {}).items()}
