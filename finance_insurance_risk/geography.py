"""Geographic hierarchy compatibility for Life in Paradise.

Supports:
- Paradise Province (`paradise_province`)
- 500 provinces (`province_001` .. `province_500`, also accepts `province_1`..`province_500`)
- 500 states (`state_001` .. `state_500`, also accepts `state_1`..`state_500`)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

PARADISE_PROVINCE_ID = "paradise_province"
MAX_PROVINCES = 500
MAX_STATES = 500


def _validate_indexed_id(value: str, prefix: str, maximum: int) -> bool:
    if not value or not value.startswith(f"{prefix}_"):
        return False
    suffix = value[len(prefix) + 1 :]
    if not suffix.isdigit():
        return False
    idx = int(suffix)
    return 1 <= idx <= maximum


def is_valid_province_id(province_id: Optional[str]) -> bool:
    if province_id is None:
        return False
    if province_id == PARADISE_PROVINCE_ID:
        return True
    return _validate_indexed_id(province_id, "province", MAX_PROVINCES)


def is_valid_state_id(state_id: Optional[str]) -> bool:
    if state_id is None:
        return False
    return _validate_indexed_id(state_id, "state", MAX_STATES)


@dataclass(frozen=True)
class GeoRef:
    """Geographic link compatible with 500 provinces + 500 states + Paradise Province."""

    province_id: str = PARADISE_PROVINCE_ID
    state_id: Optional[str] = None
    city_name: Optional[str] = None

    def __post_init__(self) -> None:
        if not is_valid_province_id(self.province_id):
            raise ValueError(
                f"Invalid province_id {self.province_id!r}. Expected "
                f"{PARADISE_PROVINCE_ID!r} or 'province_1'..'province_{MAX_PROVINCES}'."
            )
        if self.state_id is not None and not is_valid_state_id(self.state_id):
            raise ValueError(
                f"Invalid state_id {self.state_id!r}. Expected "
                f"'state_1'..'state_{MAX_STATES}'."
            )

    def key(self) -> str:
        if self.state_id:
            return f"{self.province_id}:{self.state_id}"
        return self.province_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "state_id": self.state_id,
            "city_name": self.city_name,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeoRef":
        return cls(
            province_id=data.get("province_id", PARADISE_PROVINCE_ID),
            state_id=data.get("state_id"),
            city_name=data.get("city_name"),
        )
