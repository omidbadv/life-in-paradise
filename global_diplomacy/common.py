"""Shared primitives for global_diplomacy: schema versioning, Decimal math, delta JSON, i18n, accessibility, and country adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping
import json

SCHEMA_VERSION = 1
SUPPORTED_LANGUAGES = ("en", "fa")
MONEY_QUANT = Decimal("0.01")
RATE_QUANT = Decimal("0.0001")
DELETE_SENTINEL = {"__gd_deleted__": True}


def to_decimal(value: Decimal | int | str | float, quant: Decimal = MONEY_QUANT) -> Decimal:
    """Convert numeric input to a quantized Decimal without binary float drift when given str/int/Decimal."""
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, float):
        d = Decimal(str(value))
    else:
        d = Decimal(value)
    return d.quantize(quant, rounding=ROUND_HALF_UP)


def decimal_to_str(value: Decimal) -> str:
    """Serialize Decimal canonically as a string."""
    return str(value)


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def direction_for_lang(lang: str) -> str:
    """Return HTML/UI text direction for the selected language."""
    return "rtl" if lang == "fa" else "ltr"


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'en' or 'fa'."""
    cleaned = (lang or "en").strip().lower()
    if cleaned.startswith("fa") or cleaned == "per":
        return "fa"
    return "en"


def aria_live_payload(message: str, lang: str = "en", politeness: str = "polite") -> dict[str, str]:
    """Build a screen-reader-friendly aria-live payload (compatible with NVDA/system screen readers)."""
    norm_lang = normalize_lang(lang)
    level = politeness if politeness in ("polite", "assertive") else "polite"
    return {
        "lang": norm_lang,
        "dir": direction_for_lang(norm_lang),
        "aria_live": level,
        "role": "alert" if level == "assertive" else "status",
        "text": message,
    }


def format_accessible_text(message: str, lang: str = "en", politeness: str = "polite") -> str:
    """Format a keyboard-first, text-first status line with lang, dir, and aria-live metadata."""
    payload = aria_live_payload(message, lang=lang, politeness=politeness)
    return f"[{payload['lang']}|dir={payload['dir']}|aria-live={payload['aria_live']}] {payload['text']}"


@dataclass(frozen=True)
class LocalizedText:
    """Bilingual English / Persian text container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if normalize_lang(lang) == "fa" else self.en

    def to_dict(self) -> dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | str) -> "LocalizedText":
        if isinstance(data, str):
            return cls(en=data, fa=data)
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", data.get("en", ""))))


@dataclass(frozen=True)
class CountryRef:
    """Lightweight adapter representation compatible with global_world_countries/."""

    country_id: str
    name: LocalizedText
    currency: str
    languages: tuple[str, ...]
    timezone: str
    capital: LocalizedText

    def to_dict(self) -> dict[str, Any]:
        return {
            "country_id": self.country_id,
            "name": self.name.to_dict(),
            "currency": self.currency,
            "languages": list(self.languages),
            "timezone": self.timezone,
            "capital": self.capital.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CountryRef":
        return cls(
            country_id=str(data["country_id"]),
            name=LocalizedText.from_dict(data["name"]),
            currency=str(data.get("currency", "USD")),
            languages=tuple(str(x) for x in data.get("languages", ("en",))),
            timezone=str(data.get("timezone", "UTC")),
            capital=LocalizedText.from_dict(data.get("capital", "")),
        )


class CountryAdapter:
    """Adapter bridging global_world_countries/ records into global_diplomacy without hard coupling."""

    def __init__(self, countries: list[CountryRef] | None = None) -> None:
        self._countries: dict[str, CountryRef] = {}
        for c in countries or []:
            self.register(c)

    def register(self, country: CountryRef) -> None:
        self._countries[country.country_id] = country

    def register_external_record(self, record: Mapping[str, Any] | Any) -> CountryRef:
        """Accept either a dict or an object from global_world_countries/ and normalize it."""
        if isinstance(record, Mapping):
            cid = str(record.get("country_id") or record.get("id") or record.get("iso_code"))
            name_raw = record.get("name", cid)
            name = (
                LocalizedText.from_dict(name_raw)
                if isinstance(name_raw, (dict, str))
                else LocalizedText(en=str(name_raw), fa=str(record.get("name_fa", name_raw)))
            )
            capital_raw = record.get("capital", "")
            capital = (
                LocalizedText.from_dict(capital_raw)
                if isinstance(capital_raw, (dict, str))
                else LocalizedText(en=str(capital_raw), fa=str(record.get("capital_fa", capital_raw)))
            )
            currency = str(record.get("currency") or record.get("currency_code") or "USD")
            langs_raw = record.get("languages") or record.get("official_languages") or ("en",)
            if isinstance(langs_raw, str):
                languages = (langs_raw,)
            else:
                languages = tuple(str(x) for x in langs_raw)
            tz = str(record.get("timezone") or record.get("primary_timezone") or "UTC")
        else:
            cid = str(getattr(record, "country_id", None) or getattr(record, "id", None) or getattr(record, "iso_code"))
            name_en = getattr(record, "name_en", None) or getattr(record, "name", cid)
            name_fa = getattr(record, "name_fa", name_en)
            cap_en = getattr(record, "capital_en", None) or getattr(record, "capital", "")
            cap_fa = getattr(record, "capital_fa", cap_en)
            currency = str(getattr(record, "currency", None) or getattr(record, "currency_code", "USD"))
            langs_raw = getattr(record, "languages", None) or getattr(record, "official_languages", ("en",))
            languages = (langs_raw,) if isinstance(langs_raw, str) else tuple(str(x) for x in langs_raw)
            tz = str(getattr(record, "timezone", None) or getattr(record, "primary_timezone", "UTC"))
            name = LocalizedText(en=str(name_en), fa=str(name_fa))
            capital = LocalizedText(en=str(cap_en), fa=str(cap_fa))

        ref = CountryRef(
            country_id=cid,
            name=name,
            currency=currency,
            languages=languages,
            timezone=tz,
            capital=capital,
        )
        self.register(ref)
        return ref

    def get(self, country_id: str) -> CountryRef:
        if country_id not in self._countries:
            raise KeyError(f"Unknown country_id: {country_id}")
        return self._countries[country_id]

    def has(self, country_id: str) -> bool:
        return country_id in self._countries

    def all(self) -> list[CountryRef]:
        return list(self._countries.values())

    def ids(self) -> list[str]:
        return list(self._countries.keys())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "countries": {cid: c.to_dict() for cid, c in sorted(self._countries.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CountryAdapter":
        adapter = cls()
        for cdata in data.get("countries", {}).values():
            adapter.register(CountryRef.from_dict(cdata))
        return adapter


@dataclass
class DiplomaticCharacter:
    """Base character profile for officials and player characters. Characters are sighted by default."""

    character_id: str
    name: LocalizedText
    nationality_id: str
    languages: dict[str, int] = field(default_factory=dict)  # lang_code -> proficiency 1..5
    is_blind: bool = False  # Sighted by default per user preference
    preferred_lang: str = "en"

    def meets_language_requirements(self, requirements: Mapping[str, int]) -> bool:
        return all(self.languages.get(lang, 0) >= level for lang, level in requirements.items())

    def to_dict(self) -> dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name.to_dict(),
            "nationality_id": self.nationality_id,
            "languages": dict(sorted(self.languages.items())),
            "is_blind": bool(self.is_blind),
            "preferred_lang": self.preferred_lang,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticCharacter":
        return cls(
            character_id=str(data["character_id"]),
            name=LocalizedText.from_dict(data["name"]),
            nationality_id=str(data["nationality_id"]),
            languages={str(k): int(v) for k, v in data.get("languages", {}).items()},
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=normalize_lang(str(data.get("preferred_lang", "en"))),
        )


def compute_delta(old: Mapping[str, Any], new: Mapping[str, Any]) -> dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff between two state dictionaries."""
    patch: dict[str, Any] = {}
    old_keys = set(old.keys())
    new_keys = set(new.keys())

    for key in sorted(old_keys - new_keys):
        patch[key] = dict(DELETE_SENTINEL)

    for key in sorted(new_keys):
        if key not in old:
            patch[key] = new[key]
        else:
            old_val = old[key]
            new_val = new[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                nested = compute_delta(old_val, new_val)
                if nested:
                    patch[key] = nested
            elif old_val != new_val:
                patch[key] = new_val
    return patch


def apply_delta(base: Mapping[str, Any], delta: Mapping[str, Any]) -> dict[str, Any]:
    """Apply a delta diff produced by compute_delta onto a base state dictionary."""
    result: dict[str, Any] = json.loads(json.dumps(dict(base)))
    for key, val in delta.items():
        if isinstance(val, dict) and val == DELETE_SENTINEL:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = json.loads(json.dumps(val))
    return result


def dumps_json(data: Mapping[str, Any]) -> str:
    """Serialize state dictionary to deterministic UTF-8 JSON (preserving Persian characters)."""
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)


def loads_json(raw: str) -> dict[str, Any]:
    """Deserialize JSON text and validate schema_version when present."""
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object for diplomatic state.")
    version = parsed.get("schema_version")
    if version is not None and version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
    return parsed
