"""Section A: Regional Climate Engine (strictly fictional in-world climate data)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import math
from typing import Any, Dict, List, Optional

from .i18n import SEASONS
from .schema import (
    AccessibleMessage,
    HUNDRED,
    LocalizedText,
    ZERO,
    clamp_decimal,
    dec_str,
    to_decimal,
)

SEASON_ORDER = ("spring", "summer", "autumn", "winter")
DAYS_PER_SEASON = 30
DAYS_PER_YEAR = DAYS_PER_SEASON * len(SEASON_ORDER)


@dataclass
class WeatherSnapshot:
    """Daily meteorological state for a single fictional region."""

    day: int
    region_id: str
    season: str
    temp_day_c: Decimal
    temp_night_c: Decimal
    temp_avg_c: Decimal
    humidity_pct: Decimal
    rainfall_mm: Decimal
    snow_cm: Decimal
    wind_kmh: Decimal
    fog_density_pct: Decimal
    cloud_cover_pct: Decimal
    aridity_index: Decimal
    climate_drift_c: Decimal

    @property
    def day_night_delta_c(self) -> Decimal:
        return to_decimal(self.temp_day_c - self.temp_night_c, "0.1")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "day": self.day,
            "region_id": self.region_id,
            "season": self.season,
            "temp_day_c": dec_str(self.temp_day_c, "0.1"),
            "temp_night_c": dec_str(self.temp_night_c, "0.1"),
            "temp_avg_c": dec_str(self.temp_avg_c, "0.1"),
            "humidity_pct": dec_str(self.humidity_pct, "0.1"),
            "rainfall_mm": dec_str(self.rainfall_mm, "0.1"),
            "snow_cm": dec_str(self.snow_cm, "0.1"),
            "wind_kmh": dec_str(self.wind_kmh, "0.1"),
            "fog_density_pct": dec_str(self.fog_density_pct, "0.1"),
            "cloud_cover_pct": dec_str(self.cloud_cover_pct, "0.1"),
            "aridity_index": dec_str(self.aridity_index, "0.01"),
            "climate_drift_c": dec_str(self.climate_drift_c, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherSnapshot":
        return cls(
            day=int(data["day"]),
            region_id=str(data["region_id"]),
            season=str(data["season"]),
            temp_day_c=to_decimal(data["temp_day_c"], "0.1"),
            temp_night_c=to_decimal(data["temp_night_c"], "0.1"),
            temp_avg_c=to_decimal(data["temp_avg_c"], "0.1"),
            humidity_pct=to_decimal(data["humidity_pct"], "0.1"),
            rainfall_mm=to_decimal(data["rainfall_mm"], "0.1"),
            snow_cm=to_decimal(data["snow_cm"], "0.1"),
            wind_kmh=to_decimal(data["wind_kmh"], "0.1"),
            fog_density_pct=to_decimal(data["fog_density_pct"], "0.1"),
            cloud_cover_pct=to_decimal(data["cloud_cover_pct"], "0.1"),
            aridity_index=to_decimal(data["aridity_index"], "0.01"),
            climate_drift_c=to_decimal(data["climate_drift_c"], "0.01"),
        )


@dataclass
class RegionalClimate:
    """Independent climate profile for a fictional region in Life in Paradise."""

    region_id: str
    name: LocalizedText
    base_temp_c: Decimal
    seasonal_swing_c: Decimal
    day_night_delta_c: Decimal
    base_humidity_pct: Decimal
    base_rainfall_mm: Decimal
    base_wind_kmh: Decimal
    base_aridity_index: Decimal
    drift_per_year_c: Decimal = Decimal("0.20")
    humidity_drift_per_year_pct: Decimal = Decimal("-0.50")
    current_day: int = 1
    current_snapshot: Optional[WeatherSnapshot] = None

    def season_for_day(self, day: int) -> str:
        season_idx = ((max(day, 1) - 1) // DAYS_PER_SEASON) % len(SEASON_ORDER)
        return SEASON_ORDER[season_idx]

    def _compute_snapshot(self, day: int) -> WeatherSnapshot:
        day_index = max(day, 1) - 1
        season = self.season_for_day(day)
        year_fraction = day_index / DAYS_PER_YEAR
        phase = (day_index % DAYS_PER_YEAR) / DAYS_PER_YEAR * 2.0 * math.pi
        # Peaks near mid-summer (day ~45), troughs near mid-winter (day ~105)
        seasonal_factor = Decimal(str(round(math.sin(phase - 0.1), 4)))
        micro_wave = Decimal(str(round(math.sin(day_index * 0.65), 4)))
        rain_wave = Decimal(str(round(math.cos(phase + 0.8), 4)))

        climate_drift_c = to_decimal(
            Decimal(str(round(year_fraction, 4))) * self.drift_per_year_c, "0.01"
        )
        temp_avg = to_decimal(
            self.base_temp_c
            + self.seasonal_swing_c * seasonal_factor
            + micro_wave * Decimal("1.5")
            + climate_drift_c,
            "0.1",
        )
        half_delta = self.day_night_delta_c / Decimal("2")
        temp_day = to_decimal(temp_avg + half_delta, "0.1")
        temp_night = to_decimal(temp_avg - half_delta, "0.1")

        humidity_drift = Decimal(str(round(year_fraction, 4))) * self.humidity_drift_per_year_pct
        humidity = clamp_decimal(
            to_decimal(
                self.base_humidity_pct
                - seasonal_factor * Decimal("8.0")
                + micro_wave * Decimal("4.0")
                + humidity_drift,
                "0.1",
            ),
            Decimal("5.0"),
            Decimal("100.0"),
        )

        # Precipitation favors cooler/more humid phases
        raw_rain = self.base_rainfall_mm * (
            Decimal("1.0") + rain_wave * Decimal("0.55") + micro_wave * Decimal("0.30")
        )
        raw_rain = max(ZERO, raw_rain)
        if temp_avg <= Decimal("1.0"):
            rainfall = ZERO
            snow = to_decimal(raw_rain * Decimal("0.85"), "0.1")
        else:
            rainfall = to_decimal(raw_rain, "0.1")
            snow = ZERO

        cloud_cover = clamp_decimal(
            to_decimal(
                humidity * Decimal("0.65") + min(raw_rain, Decimal("30")) * Decimal("1.4"),
                "0.1",
            ),
            Decimal("0.0"),
            HUNDRED,
        )
        wind = clamp_decimal(
            to_decimal(
                self.base_wind_kmh + abs(micro_wave) * Decimal("11.0"),
                "0.1",
            ),
            Decimal("2.0"),
            Decimal("130.0"),
        )
        fog_raw = ZERO
        if humidity >= Decimal("72.0") and wind <= Decimal("16.0"):
            fog_raw = (humidity - Decimal("65.0")) * Decimal("2.2")
        fog_density = clamp_decimal(to_decimal(fog_raw, "0.1"), ZERO, HUNDRED)

        aridity = clamp_decimal(
            to_decimal(
                self.base_aridity_index
                + max(ZERO, temp_avg - Decimal("20.0")) * Decimal("0.02")
                - min(rainfall, Decimal("40.0")) * Decimal("0.01")
                + max(ZERO, climate_drift_c) * Decimal("0.05"),
                "0.01",
            ),
            Decimal("0.05"),
            Decimal("1.00"),
        )

        return WeatherSnapshot(
            day=day,
            region_id=self.region_id,
            season=season,
            temp_day_c=temp_day,
            temp_night_c=temp_night,
            temp_avg_c=temp_avg,
            humidity_pct=humidity,
            rainfall_mm=rainfall,
            snow_cm=snow,
            wind_kmh=wind,
            fog_density_pct=fog_density,
            cloud_cover_pct=cloud_cover,
            aridity_index=aridity,
            climate_drift_c=climate_drift_c,
        )

    def ensure_snapshot(self) -> WeatherSnapshot:
        if self.current_snapshot is None:
            self.current_snapshot = self._compute_snapshot(self.current_day)
        return self.current_snapshot

    def advance_day(self) -> WeatherSnapshot:
        self.current_day += 1
        self.current_snapshot = self._compute_snapshot(self.current_day)
        return self.current_snapshot

    def forecast(self, days: int = 5) -> List[WeatherSnapshot]:
        """Generate multi-day deterministic forecast starting from current_day + 1."""
        return [self._compute_snapshot(self.current_day + offset) for offset in range(1, max(1, days) + 1)]

    def apply_event_overrides(
        self,
        *,
        temp_delta_c: Decimal = ZERO,
        humidity_delta_pct: Decimal = ZERO,
        rainfall_override_mm: Optional[Decimal] = None,
        rainfall_multiplier: Decimal = Decimal("1"),
        snow_add_cm: Decimal = ZERO,
        wind_add_kmh: Decimal = ZERO,
        fog_override_pct: Optional[Decimal] = None,
        aridity_delta: Decimal = ZERO,
    ) -> WeatherSnapshot:
        snap = self.ensure_snapshot()
        snap.temp_day_c = to_decimal(snap.temp_day_c + temp_delta_c, "0.1")
        snap.temp_night_c = to_decimal(snap.temp_night_c + temp_delta_c, "0.1")
        snap.temp_avg_c = to_decimal((snap.temp_day_c + snap.temp_night_c) / Decimal("2"), "0.1")
        snap.humidity_pct = clamp_decimal(
            to_decimal(snap.humidity_pct + humidity_delta_pct, "0.1"),
            Decimal("3.0"),
            HUNDRED,
        )
        if rainfall_override_mm is not None:
            snap.rainfall_mm = max(ZERO, to_decimal(rainfall_override_mm, "0.1"))
        else:
            snap.rainfall_mm = max(ZERO, to_decimal(snap.rainfall_mm * rainfall_multiplier, "0.1"))
        snap.snow_cm = max(ZERO, to_decimal(snap.snow_cm + snow_add_cm, "0.1"))
        snap.wind_kmh = clamp_decimal(
            to_decimal(snap.wind_kmh + wind_add_kmh, "0.1"), ZERO, Decimal("160.0")
        )
        if fog_override_pct is not None:
            snap.fog_density_pct = clamp_decimal(to_decimal(fog_override_pct, "0.1"), ZERO, HUNDRED)
        snap.aridity_index = clamp_decimal(
            to_decimal(snap.aridity_index + aridity_delta, "0.01"),
            Decimal("0.05"),
            Decimal("1.00"),
        )
        return snap

    def meteorological_report(self) -> AccessibleMessage:
        snap = self.ensure_snapshot()
        season_en = SEASONS[snap.season].en
        season_fa = SEASONS[snap.season].fa
        en = (
            f"Day {snap.day} meteorological report for {self.name.en} ({season_en}): "
            f"day {snap.temp_day_c}°C, night {snap.temp_night_c}°C (delta {snap.day_night_delta_c}°C), "
            f"humidity {snap.humidity_pct}%, rain {snap.rainfall_mm} mm, snow {snap.snow_cm} cm, "
            f"wind {snap.wind_kmh} km/h, fog {snap.fog_density_pct}%, cloud cover {snap.cloud_cover_pct}%, "
            f"aridity {snap.aridity_index}, long-term drift +{snap.climate_drift_c}°C."
        )
        fa = (
            f"گزارش هواشناسی روز {snap.day} برای {self.name.fa} ({season_fa}): "
            f"دمای روز {snap.temp_day_c} درجه، شب {snap.temp_night_c} درجه (اختلاف {snap.day_night_delta_c} درجه)، "
            f"رطوبت {snap.humidity_pct} درصد، باران {snap.rainfall_mm} میلی‌متر، برف {snap.snow_cm} سانتی‌متر، "
            f"باد {snap.wind_kmh} کیلومتر بر ساعت، مه {snap.fog_density_pct} درصد، ابرناکی {snap.cloud_cover_pct} درصد، "
            f"خشکی {snap.aridity_index}، رانش اقلیمی بلندمدت +{snap.climate_drift_c} درجه."
        )
        return AccessibleMessage(
            message_id=f"meteo-{self.region_id}-d{snap.day}",
            text=LocalizedText(en=en, fa=fa),
            aria_live="polite",
            category="meteorology",
            day=snap.day,
        )

    def forecast_report(self, days: int = 5) -> AccessibleMessage:
        upcoming = self.forecast(days)
        en_parts = [
            f"D{s.day}({SEASONS[s.season].en}: {s.temp_avg_c}°C, rain {s.rainfall_mm}mm, wind {s.wind_kmh}km/h)"
            for s in upcoming
        ]
        fa_parts = [
            f"روز {s.day} ({SEASONS[s.season].fa}: {s.temp_avg_c}°C، باران {s.rainfall_mm} میلی‌متر، باد {s.wind_kmh} km/h)"
            for s in upcoming
        ]
        return AccessibleMessage(
            message_id=f"forecast-{self.region_id}-d{self.current_day}",
            text=LocalizedText(
                en=f"{days}-day forecast for {self.name.en}: " + "; ".join(en_parts) + ".",
                fa=f"پیش‌بینی {days} روزه {self.name.fa}: " + "؛ ".join(fa_parts) + ".",
            ),
            aria_live="polite",
            category="forecast",
            day=self.current_day,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region_id": self.region_id,
            "name": self.name.to_dict(),
            "base_temp_c": dec_str(self.base_temp_c, "0.1"),
            "seasonal_swing_c": dec_str(self.seasonal_swing_c, "0.1"),
            "day_night_delta_c": dec_str(self.day_night_delta_c, "0.1"),
            "base_humidity_pct": dec_str(self.base_humidity_pct, "0.1"),
            "base_rainfall_mm": dec_str(self.base_rainfall_mm, "0.1"),
            "base_wind_kmh": dec_str(self.base_wind_kmh, "0.1"),
            "base_aridity_index": dec_str(self.base_aridity_index, "0.01"),
            "drift_per_year_c": dec_str(self.drift_per_year_c, "0.01"),
            "humidity_drift_per_year_pct": dec_str(self.humidity_drift_per_year_pct, "0.01"),
            "current_day": self.current_day,
            "current_snapshot": self.current_snapshot.to_dict() if self.current_snapshot else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegionalClimate":
        snap_data = data.get("current_snapshot")
        return cls(
            region_id=str(data["region_id"]),
            name=LocalizedText.from_dict(data["name"]),
            base_temp_c=to_decimal(data["base_temp_c"], "0.1"),
            seasonal_swing_c=to_decimal(data["seasonal_swing_c"], "0.1"),
            day_night_delta_c=to_decimal(data["day_night_delta_c"], "0.1"),
            base_humidity_pct=to_decimal(data["base_humidity_pct"], "0.1"),
            base_rainfall_mm=to_decimal(data["base_rainfall_mm"], "0.1"),
            base_wind_kmh=to_decimal(data["base_wind_kmh"], "0.1"),
            base_aridity_index=to_decimal(data["base_aridity_index"], "0.01"),
            drift_per_year_c=to_decimal(data.get("drift_per_year_c", "0.20"), "0.01"),
            humidity_drift_per_year_pct=to_decimal(
                data.get("humidity_drift_per_year_pct", "-0.50"), "0.01"
            ),
            current_day=int(data.get("current_day", 1)),
            current_snapshot=WeatherSnapshot.from_dict(snap_data) if snap_data else None,
        )


def create_default_regions() -> Dict[str, RegionalClimate]:
    """Create strictly fictional regions with independent climates."""
    regions = [
        RegionalClimate(
            region_id="marj_basin",
            name=LocalizedText(en="Marj Basin", fa="حوضه مرج"),
            base_temp_c=Decimal("21.5"),
            seasonal_swing_c=Decimal("10.0"),
            day_night_delta_c=Decimal("11.0"),
            base_humidity_pct=Decimal("44.0"),
            base_rainfall_mm=Decimal("7.5"),
            base_wind_kmh=Decimal("15.0"),
            base_aridity_index=Decimal("0.42"),
            drift_per_year_c=Decimal("0.35"),
        ),
        RegionalClimate(
            region_id="sarv_highlands",
            name=LocalizedText(en="Sarv Highlands", fa="ارتفاعات سرو"),
            base_temp_c=Decimal("9.5"),
            seasonal_swing_c=Decimal("12.0"),
            day_night_delta_c=Decimal("9.0"),
            base_humidity_pct=Decimal("68.0"),
            base_rainfall_mm=Decimal("14.0"),
            base_wind_kmh=Decimal("20.0"),
            base_aridity_index=Decimal("0.20"),
            drift_per_year_c=Decimal("0.22"),
        ),
        RegionalClimate(
            region_id="neel_coast",
            name=LocalizedText(en="Neel Coast", fa="ساحل نیل"),
            base_temp_c=Decimal("19.0"),
            seasonal_swing_c=Decimal("6.5"),
            day_night_delta_c=Decimal("6.0"),
            base_humidity_pct=Decimal("76.0"),
            base_rainfall_mm=Decimal("11.5"),
            base_wind_kmh=Decimal("23.0"),
            base_aridity_index=Decimal("0.24"),
            drift_per_year_c=Decimal("0.28"),
        ),
    ]
    for region in regions:
        region.ensure_snapshot()
    return {r.region_id: r for r in regions}
