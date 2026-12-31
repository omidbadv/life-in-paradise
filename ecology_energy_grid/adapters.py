"""Clean adapter hooks for integrating with ecology_climate_water/ and city/jobs/banking systems.

Uses pure Python stdlib dataclasses and optional callback protocols so there are zero hard imports
or circular dependencies across packages.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Dict, Optional

from .types_and_decimal import clamp_decimal, q_ratio, to_decimal


@dataclass
class WeatherSnapshot:
    """Snapshot produced by ecology_climate_water/ adapter."""

    temperature_c: Decimal = Decimal("22.0")
    solar_irradiance_ratio: Decimal = Decimal("0.85")  # 0.0 to 1.0
    wind_speed_ms: Decimal = Decimal("7.5")            # meters/second
    hydro_inflow_ratio: Decimal = Decimal("0.90")      # 0.0 to 1.2
    season: str = "spring"  # spring, summer, autumn, winter
    condition: str = "clear"

    def solar_factor(self) -> Decimal:
        """Capacity factor multiplier for solar PV plants."""
        return q_ratio(clamp_decimal(self.solar_irradiance_ratio, Decimal("0"), Decimal("1.0")))

    def wind_factor(self) -> Decimal:
        """Simple cut-in/rated/cut-out wind curve multiplier (0.0 to 1.0)."""
        v = self.wind_speed_ms
        if v < Decimal("3.0") or v > Decimal("25.0"):
            return Decimal("0.0000")
        if v >= Decimal("12.0"):
            return Decimal("1.0000")
        return q_ratio((v - Decimal("3.0")) / Decimal("9.0"))

    def hydro_factor(self) -> Decimal:
        """Capacity factor multiplier for hydroelectric plants."""
        return q_ratio(clamp_decimal(self.hydro_inflow_ratio, Decimal("0.1"), Decimal("1.15")))

    def temperature_demand_multiplier(self) -> Decimal:
        """HVAC load shift driven by ambient temperature away from comfortable 21°C."""
        diff = abs(self.temperature_c - Decimal("21.0"))
        if diff <= Decimal("4.0"):
            return Decimal("1.0000")
        # +1.8% demand per degree beyond 4°C comfort band, capped at 1.55x
        mult = Decimal("1.0") + (diff - Decimal("4.0")) * Decimal("0.018")
        return q_ratio(clamp_decimal(mult, Decimal("1.0"), Decimal("1.55")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "temperature_c": str(self.temperature_c),
            "solar_irradiance_ratio": str(self.solar_irradiance_ratio),
            "wind_speed_ms": str(self.wind_speed_ms),
            "hydro_inflow_ratio": str(self.hydro_inflow_ratio),
            "season": self.season,
            "condition": self.condition,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherSnapshot":
        return cls(
            temperature_c=to_decimal(data.get("temperature_c", "22.0")),
            solar_irradiance_ratio=to_decimal(data.get("solar_irradiance_ratio", "0.85")),
            wind_speed_ms=to_decimal(data.get("wind_speed_ms", "7.5")),
            hydro_inflow_ratio=to_decimal(data.get("hydro_inflow_ratio", "0.90")),
            season=str(data.get("season", "spring")),
            condition=str(data.get("condition", "clear")),
        )


@dataclass
class ClimateWaterAdapter:
    """Adapter hook reading weather/water metrics from ecology_climate_water/."""

    provider: Optional[Callable[[], WeatherSnapshot]] = None
    last_snapshot: WeatherSnapshot = field(default_factory=WeatherSnapshot)

    def fetch_weather(self) -> WeatherSnapshot:
        if self.provider is not None:
            self.last_snapshot = self.provider()
        return self.last_snapshot

    def set_snapshot(self, snapshot: WeatherSnapshot) -> None:
        self.last_snapshot = snapshot


@dataclass
class CityAdapter:
    """Adapter hook notifying city simulation about outages, new plants, or grid expansions."""

    on_event: Optional[Callable[[str, Dict[str, Any]], None]] = None
    event_log: list[Dict[str, Any]] = field(default_factory=list)

    def emit(self, event_name: str, payload: Dict[str, Any]) -> None:
        entry = {"event": event_name, "payload": dict(payload)}
        self.event_log.append(entry)
        if self.on_event is not None:
            self.on_event(event_name, payload)


@dataclass
class JobsAdapter:
    """Adapter hook for assigning energy jobs to the wider employment system."""

    on_hire: Optional[Callable[[str, str, Decimal], None]] = None

    def register_hire(self, character_id: str, role_id: str, salary: Decimal) -> None:
        if self.on_hire is not None:
            self.on_hire(character_id, role_id, salary)


@dataclass
class BankingAdapter:
    """Adapter hook for settling energy bills, capex, incentives, and payroll."""

    on_transaction: Optional[Callable[[str, str, Decimal, str], bool]] = None
    ledger: list[Dict[str, Any]] = field(default_factory=list)

    def record_transaction(
        self,
        payer: str,
        payee: str,
        amount: Decimal,
        memo: str,
    ) -> bool:
        ok = True
        if self.on_transaction is not None:
            ok = bool(self.on_transaction(payer, payee, amount, memo))
        self.ledger.append(
            {
                "payer": payer,
                "payee": payee,
                "amount": str(amount),
                "memo": memo,
                "settled": ok,
            }
        )
        return ok
