"""Section B: Industry Sectors — 18 Sectors.

Pure Python stdlib, Decimal financial parameters, bilingual fa/en names.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .core import D, dec_str, money, pct


@dataclass(frozen=True)
class IndustrySector:
    """Metadata and simulation parameters for one industry sector."""

    sector_id: str
    name_en: str
    name_fa: str
    min_capital_usd: Decimal
    base_profit_margin: Decimal
    volatility: Decimal
    capital_intensity: Decimal
    regulatory_level: Decimal

    def localized_name(self, lang: str = "en") -> str:
        return self.name_fa if (lang or "en").lower().startswith("fa") else self.name_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sector_id": self.sector_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "min_capital_usd": dec_str(self.min_capital_usd),
            "base_profit_margin": dec_str(self.base_profit_margin),
            "volatility": dec_str(self.volatility),
            "capital_intensity": dec_str(self.capital_intensity),
            "regulatory_level": dec_str(self.regulatory_level),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IndustrySector":
        return cls(
            sector_id=str(data["sector_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            min_capital_usd=money(data["min_capital_usd"]),
            base_profit_margin=pct(data["base_profit_margin"]),
            volatility=pct(data["volatility"]),
            capital_intensity=pct(data["capital_intensity"]),
            regulatory_level=pct(data["regulatory_level"]),
        )


def _build_default_sectors() -> Dict[str, IndustrySector]:
    raw = [
        ("technology", "Technology", "فناوری", "500000", "0.22", "0.28", "0.45", "0.35"),
        ("automotive", "Automotive", "خودروسازی", "2500000", "0.09", "0.18", "0.85", "0.70"),
        ("industrial_manufacturing", "Industrial Manufacturing", "تولید صنعتی", "1800000", "0.11", "0.15", "0.80", "0.60"),
        ("food_industry", "Food Industry", "صنایع غذایی", "600000", "0.10", "0.10", "0.55", "0.75"),
        ("agriculture", "Agriculture", "کشاورزی", "350000", "0.08", "0.16", "0.50", "0.55"),
        ("transport", "Transport", "حمل‌ونقل", "900000", "0.09", "0.14", "0.72", "0.65"),
        ("aviation", "Aviation", "هوانوردی", "5000000", "0.06", "0.24", "0.95", "0.90"),
        ("tourism", "Tourism", "گردشگری", "400000", "0.13", "0.22", "0.40", "0.45"),
        ("hospitality", "Hospitality", "هتلداری و مهمان‌نوازی", "1200000", "0.12", "0.17", "0.75", "0.55"),
        ("construction_real_estate", "Construction & Real Estate", "ساخت‌وساز و املاک", "2000000", "0.14", "0.19", "0.88", "0.72"),
        ("banking_insurance", "Banking & Insurance", "بانکداری و بیمه", "4000000", "0.16", "0.20", "0.65", "0.95"),
        ("media", "Media", "رسانه", "450000", "0.14", "0.23", "0.42", "0.50"),
        ("publishing", "Publishing", "نشر", "200000", "0.11", "0.13", "0.30", "0.35"),
        ("education", "Education", "آموزش", "300000", "0.12", "0.08", "0.38", "0.65"),
        ("healthcare_services", "Healthcare Services", "خدمات درمانی و سلامت", "1500000", "0.13", "0.11", "0.70", "0.90"),
        ("e_commerce", "E-Commerce", "تجارت الکترونیک", "350000", "0.15", "0.25", "0.40", "0.40"),
        ("energy", "Energy", "انرژی", "4500000", "0.14", "0.26", "0.92", "0.85"),
        ("professional_services", "Professional Services", "خدمات حرفه‌ای", "150000", "0.20", "0.12", "0.20", "0.40"),
    ]
    return {
        sid: IndustrySector(
            sector_id=sid,
            name_en=name_en,
            name_fa=name_fa,
            min_capital_usd=money(cap),
            base_profit_margin=pct(margin),
            volatility=pct(vol),
            capital_intensity=pct(ci),
            regulatory_level=pct(reg),
        )
        for sid, name_en, name_fa, cap, margin, vol, ci, reg in raw
    }


SECTORS: Dict[str, IndustrySector] = _build_default_sectors()


def list_sectors() -> List[IndustrySector]:
    """Return all 18 industry sectors."""
    return list(SECTORS.values())


def get_sector(sector_id: str) -> IndustrySector:
    """Look up a sector by ID, raising KeyError with context if missing."""
    key = (sector_id or "").strip().lower()
    if key not in SECTORS:
        raise KeyError(f"Unknown industry sector: {sector_id!r}")
    return SECTORS[key]


def sectors_to_dict() -> Dict[str, Any]:
    return {sid: s.to_dict() for sid, s in SECTORS.items()}
