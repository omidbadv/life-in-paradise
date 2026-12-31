"""Shared constants, bilingual i18n (fa/en), accessibility metadata, and delta JSON helpers.

Part of Grand Autonomous World Expansion (Chapter 10 Sec. 32 + Chapter 17 Sec. 48-49)
for ``omidbadv/life-in-paradise``. Pure Python stdlib only.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Tuple

SCHEMA_VERSION: int = 1
SUPPORTED_LOCALES: Tuple[str, ...] = ("en", "fa")
DEFAULT_LOCALE: str = "en"
DEFAULT_SIGHTED_MODE: bool = True

_MISSING = object()


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_iso_timestamp(value: str) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_locale(locale: Optional[str]) -> str:
    """Normalize a locale code to ``'en'`` or ``'fa'``."""
    if not locale:
        return DEFAULT_LOCALE
    low = locale.strip().lower()
    if low.startswith("fa") or low.startswith("per") or low in {"ir", "prs", "dari"}:
        return "fa"
    return "en"


def text_direction(locale: str) -> str:
    """Return HTML ``dir`` attribute value (``'rtl'`` for Persian, ``'ltr'`` for English)."""
    return "rtl" if normalize_locale(locale) == "fa" else "ltr"


def pick_text(locale: str, en: str, fa: str) -> str:
    """Select localized text string for the active locale."""
    return fa if normalize_locale(locale) == "fa" else en


def normalize_aria_live(priority: str = "polite") -> str:
    """Normalize aria-live politeness value to ``'polite'`` or ``'assertive'``."""
    p = (priority or "polite").strip().lower()
    if p == "assertive":
        return "assertive"
    return "polite"


@dataclass(frozen=True)
class AccessibleMessage:
    """Structured message with bilingual copy, direction, and ARIA live politeness."""

    key: str
    en: str
    fa: str
    aria_live: str = "polite"
    level: str = "info"

    def render(self, locale: str = DEFAULT_LOCALE) -> Dict[str, Any]:
        loc = normalize_locale(locale)
        return {
            "key": self.key,
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": normalize_aria_live(self.aria_live),
            "level": self.level,
            "text": pick_text(loc, self.en, self.fa),
        }

    def format_cli(self, locale: str = DEFAULT_LOCALE, sighted: bool = DEFAULT_SIGHTED_MODE) -> str:
        loc = normalize_locale(locale)
        direction = text_direction(loc)
        live = normalize_aria_live(self.aria_live)
        text = pick_text(loc, self.en, self.fa)
        if sighted:
            return f'[{live} | dir="{direction}"] {text}'
        # NVDA / screen-reader friendly linear announcement without decorative clutter
        prefix = "هشدار فوری" if (loc == "fa" and live == "assertive") else (
            "اعلان" if loc == "fa" else ("ALERT" if live == "assertive" else "INFO")
        )
        return f"{prefix}: {text}"


class _DecimalEncoder(json.JSONEncoder):
    """JSON encoder that preserves Decimal values exactly as strings."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


def dumps_json(data: Any, *, indent: Optional[int] = 2) -> str:
    """Serialize data to UTF-8 friendly JSON supporting Decimal values."""
    return json.dumps(data, ensure_ascii=False, indent=indent, cls=_DecimalEncoder)


def loads_json(raw: str) -> Any:
    """Deserialize JSON string."""
    return json.loads(raw)


def compute_delta(base: Mapping[str, Any], current: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive delta between ``base`` and ``current`` dicts.

    Removed keys are stored under the special sentinel ``{"__deleted__": True}``.
    """
    delta: Dict[str, Any] = {}
    all_keys = set(base.keys()) | set(current.keys())
    for key in sorted(all_keys):
        in_base = key in base
        in_curr = key in current
        if in_base and not in_curr:
            delta[key] = {"__deleted__": True}
        elif not in_base and in_curr:
            delta[key] = copy.deepcopy(current[key])
        else:
            b_val = base[key]
            c_val = current[key]
            if isinstance(b_val, Mapping) and isinstance(c_val, Mapping):
                sub = compute_delta(b_val, c_val)
                if sub:
                    delta[key] = sub
            elif b_val != c_val:
                delta[key] = copy.deepcopy(c_val)
    return delta


def apply_delta(base: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a recursive delta produced by :func:`compute_delta` onto ``base``."""
    result: Dict[str, Any] = copy.deepcopy(dict(base))
    for key, patch in delta.items():
        if isinstance(patch, Mapping) and patch.get("__deleted__") is True and len(patch) == 1:
            result.pop(key, None)
        elif (
            isinstance(patch, Mapping)
            and key in result
            and isinstance(result[key], Mapping)
        ):
            result[key] = apply_delta(result[key], patch)
        else:
            result[key] = copy.deepcopy(patch)
    return result


def wrap_envelope(
    module: str,
    payload: Dict[str, Any],
    *,
    is_delta: bool = False,
    base_revision: Optional[int] = None,
    revision: int = 1,
) -> Dict[str, Any]:
    """Wrap a snapshot or delta payload with schema metadata."""
    return {
        "schema_version": SCHEMA_VERSION,
        "module": module,
        "is_delta": bool(is_delta),
        "base_revision": base_revision,
        "revision": revision,
        "saved_at": utc_now_iso(),
        "data": payload,
    }


def unwrap_envelope(envelope: Mapping[str, Any], expected_module: str) -> Tuple[Dict[str, Any], bool, int]:
    """Validate envelope schema_version and module name, returning ``(data, is_delta, revision)``."""
    version = envelope.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version={version!r}; expected {SCHEMA_VERSION}."
        )
    mod = envelope.get("module")
    if mod != expected_module:
        raise ValueError(
            f"Envelope module mismatch: got {mod!r}, expected {expected_module!r}."
        )
    data = envelope.get("data")
    if not isinstance(data, dict):
        raise ValueError("Envelope 'data' must be a JSON object.")
    return copy.deepcopy(data), bool(envelope.get("is_delta", False)), int(envelope.get("revision", 1))


def format_bilingual_lines(locale: str, items: List[Tuple[str, str]], aria_live: str = "polite") -> Dict[str, Any]:
    """Format a list of ``(en, fa)`` pairs into an accessible bilingual block."""
    loc = normalize_locale(locale)
    return {
        "locale": loc,
        "dir": text_direction(loc),
        "aria_live": normalize_aria_live(aria_live),
        "lines": [pick_text(loc, en, fa) for en, fa in items],
    }
