"""Section G: Green Policies (STRICTLY FICTIONAL / IN-WORLD).

Models clean energy incentives, clean transit support, recycling support,
sustainable agriculture support, green building standards, energy
consumption standards, pollution reduction programs, fictional green
taxes & incentives (Decimal), city green performance index, inter-city
green competition leaderboard, and annual sustainability reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import ZERO, clamp_dec, d2s, dec, money, s2d


class GreenPolicyType(str, Enum):
    CLEAN_ENERGY_INCENTIVE = "clean_energy_incentive"
    CLEAN_TRANSIT_SUPPORT = "clean_transit_support"
    RECYCLING_SUPPORT = "recycling_support"
    SUSTAINABLE_AGRICULTURE = "sustainable_agriculture_support"
    GREEN_BUILDING_STANDARD = "green_building_standard"
    ENERGY_CONSUMPTION_STANDARD = "energy_consumption_standard"
    POLLUTION_REDUCTION_PROGRAM = "pollution_reduction_program"


@dataclass
class GreenPolicyMeasure:
    policy_id: str
    policy_type: GreenPolicyType
    title_en: str
    title_fa: str
    active: bool = True
    incentive_budget: Decimal = ZERO
    green_tax_rate_pct: Decimal = ZERO
    pollution_reduction_bonus: Decimal = Decimal("0.25")
    green_score_weight: Decimal = Decimal("10.00")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "policy_type": self.policy_type.value,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "active": self.active,
            "incentive_budget": d2s(self.incentive_budget),
            "green_tax_rate_pct": d2s(self.green_tax_rate_pct),
            "pollution_reduction_bonus": d2s(self.pollution_reduction_bonus),
            "green_score_weight": d2s(self.green_score_weight),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GreenPolicyMeasure":
        return cls(
            policy_id=str(data["policy_id"]),
            policy_type=GreenPolicyType(data["policy_type"]),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            active=bool(data.get("active", True)),
            incentive_budget=s2d(data.get("incentive_budget", "0.00")),
            green_tax_rate_pct=s2d(data.get("green_tax_rate_pct", "0.00")),
            pollution_reduction_bonus=s2d(data.get("pollution_reduction_bonus", "0.25")),
            green_score_weight=s2d(data.get("green_score_weight", "10.00")),
        )


@dataclass
class CityGreenProfile:
    city_id: str
    name_en: str
    name_fa: str
    clean_energy_share_pct: Decimal = Decimal("35.00")
    recycling_rate_pct: Decimal = Decimal("30.00")
    clean_transit_pct: Decimal = Decimal("28.00")
    green_building_pct: Decimal = Decimal("22.00")
    green_taxes_collected: Decimal = ZERO
    incentives_disbursed: Decimal = ZERO

    def green_performance_index(self) -> Decimal:
        """Weighted 0-100 city green performance index."""
        score = (
            self.clean_energy_share_pct * Decimal("0.35")
            + self.recycling_rate_pct * Decimal("0.25")
            + self.clean_transit_pct * Decimal("0.20")
            + self.green_building_pct * Decimal("0.20")
        )
        return clamp_dec(score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_id": self.city_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "clean_energy_share_pct": d2s(self.clean_energy_share_pct),
            "recycling_rate_pct": d2s(self.recycling_rate_pct),
            "clean_transit_pct": d2s(self.clean_transit_pct),
            "green_building_pct": d2s(self.green_building_pct),
            "green_taxes_collected": d2s(self.green_taxes_collected),
            "incentives_disbursed": d2s(self.incentives_disbursed),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CityGreenProfile":
        return cls(
            city_id=str(data["city_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            clean_energy_share_pct=s2d(data.get("clean_energy_share_pct", "35.00")),
            recycling_rate_pct=s2d(data.get("recycling_rate_pct", "30.00")),
            clean_transit_pct=s2d(data.get("clean_transit_pct", "28.00")),
            green_building_pct=s2d(data.get("green_building_pct", "22.00")),
            green_taxes_collected=s2d(data.get("green_taxes_collected", "0.00")),
            incentives_disbursed=s2d(data.get("incentives_disbursed", "0.00")),
        )


@dataclass
class AnnualSustainabilityReport:
    year: int
    top_city_id: str
    average_green_index: Decimal
    total_green_taxes: Decimal
    total_incentives_paid: Decimal
    total_fines_collected: Decimal
    active_policies_count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "year": self.year,
            "top_city_id": self.top_city_id,
            "average_green_index": d2s(self.average_green_index),
            "total_green_taxes": d2s(self.total_green_taxes),
            "total_incentives_paid": d2s(self.total_incentives_paid),
            "total_fines_collected": d2s(self.total_fines_collected),
            "active_policies_count": self.active_policies_count,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AnnualSustainabilityReport":
        return cls(
            year=int(data["year"]),
            top_city_id=str(data["top_city_id"]),
            average_green_index=s2d(data["average_green_index"]),
            total_green_taxes=s2d(data["total_green_taxes"]),
            total_incentives_paid=s2d(data["total_incentives_paid"]),
            total_fines_collected=s2d(data["total_fines_collected"]),
            active_policies_count=int(data["active_policies_count"]),
        )


@dataclass
class GreenPolicySystem:
    policies: Dict[str, GreenPolicyMeasure] = field(default_factory=dict)
    cities: Dict[str, CityGreenProfile] = field(default_factory=dict)
    annual_reports: List[AnnualSustainabilityReport] = field(default_factory=list)

    def register_policy(self, policy: GreenPolicyMeasure) -> None:
        self.policies[policy.policy_id] = policy

    def register_city(self, city: CityGreenProfile) -> None:
        self.cities[city.city_id] = city

    def assess_green_tax(self, city_id: str, taxable_emissions_value: Decimal, rate_pct: Decimal) -> Decimal:
        """Compute and record a fictional green tax using Decimal arithmetic."""
        tax = money(dec(taxable_emissions_value) * (dec(rate_pct) / Decimal("100")))
        city = self.cities[city_id]
        city.green_taxes_collected = money(city.green_taxes_collected + tax)
        return tax

    def disburse_incentive(self, city_id: str, amount: Decimal) -> Decimal:
        """Disburse a fictional green incentive and boost city metrics slightly."""
        amt = money(amount)
        city = self.cities[city_id]
        city.incentives_disbursed = money(city.incentives_disbursed + amt)
        city.clean_energy_share_pct = clamp_dec(city.clean_energy_share_pct + Decimal("1.50"))
        city.recycling_rate_pct = clamp_dec(city.recycling_rate_pct + Decimal("1.00"))
        return city.incentives_disbursed

    def active_pollution_bonus(self) -> Decimal:
        return dec(
            sum(
                (p.pollution_reduction_bonus for p in self.policies.values() if p.active),
                ZERO,
            )
        )

    def leaderboard(self) -> List[Dict[str, str]]:
        """Inter-city green competition leaderboard ranked highest to lowest."""
        ranked = sorted(
            self.cities.values(),
            key=lambda c: c.green_performance_index(),
            reverse=True,
        )
        return [
            {
                "rank": str(idx + 1),
                "city_id": c.city_id,
                "name_en": c.name_en,
                "name_fa": c.name_fa,
                "green_index": d2s(c.green_performance_index()),
            }
            for idx, c in enumerate(ranked)
        ]

    def generate_annual_report(
        self, year: int, total_fines_collected: Decimal = ZERO
    ) -> AnnualSustainabilityReport:
        board = self.leaderboard()
        top_city_id = board[0]["city_id"] if board else ""
        if self.cities:
            avg_idx = dec(
                sum((c.green_performance_index() for c in self.cities.values()), ZERO)
                / Decimal(len(self.cities))
            )
        else:
            avg_idx = ZERO
        total_taxes = money(sum((c.green_taxes_collected for c in self.cities.values()), ZERO))
        total_inc = money(sum((c.incentives_disbursed for c in self.cities.values()), ZERO))
        active_count = sum(1 for p in self.policies.values() if p.active)
        rep = AnnualSustainabilityReport(
            year=year,
            top_city_id=top_city_id,
            average_green_index=avg_idx,
            total_green_taxes=total_taxes,
            total_incentives_paid=total_inc,
            total_fines_collected=money(total_fines_collected),
            active_policies_count=active_count,
        )
        self.annual_reports.append(rep)
        return rep

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policies": {k: v.to_dict() for k, v in self.policies.items()},
            "cities": {k: v.to_dict() for k, v in self.cities.items()},
            "annual_reports": [r.to_dict() for r in self.annual_reports],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GreenPolicySystem":
        return cls(
            policies={
                k: GreenPolicyMeasure.from_dict(v)
                for k, v in data.get("policies", {}).items()
            },
            cities={
                k: CityGreenProfile.from_dict(v)
                for k, v in data.get("cities", {}).items()
            },
            annual_reports=[
                AnnualSustainabilityReport.from_dict(r)
                for r in data.get("annual_reports", [])
            ],
        )


def build_default_green_policies() -> GreenPolicySystem:
    sys = GreenPolicySystem()
    measures = [
        GreenPolicyMeasure("pol_clean_energy", GreenPolicyType.CLEAN_ENERGY_INCENTIVE, "Solar & Wind Rebate (Fictional)", "مشوق انرژی خورشیدی و بادی (داستانی)", True, money("150000.00"), dec("0.00"), dec("0.20")),
        GreenPolicyMeasure("pol_clean_transit", GreenPolicyType.CLEAN_TRANSIT_SUPPORT, "Electric Transit Support (Fictional)", "حمایت از حمل‌ونقل پاک (داستانی)", True, money("120000.00"), dec("0.00"), dec("0.15")),
        GreenPolicyMeasure("pol_recycling", GreenPolicyType.RECYCLING_SUPPORT, "Circular Recycling Grant (Fictional)", "حمایت از بازیافت چرخه‌ای (داستانی)", True, money("80000.00"), dec("0.00"), dec("0.10")),
        GreenPolicyMeasure("pol_agri", GreenPolicyType.SUSTAINABLE_AGRICULTURE, "Regenerative Farming Support (Fictional)", "حمایت از کشاورزی پایدار (داستانی)", True, money("90000.00"), dec("0.00"), dec("0.10")),
        GreenPolicyMeasure("pol_building", GreenPolicyType.GREEN_BUILDING_STANDARD, "Eco-Building Code (Fictional)", "استاندارد ساختمان سبز (داستانی)", True, money("60000.00"), dec("1.50"), dec("0.10")),
        GreenPolicyMeasure("pol_energy_std", GreenPolicyType.ENERGY_CONSUMPTION_STANDARD, "Efficiency Tier Mandate (Fictional)", "استاندارد بهینه‌سازی مصرف انرژی (داستانی)", True, money("50000.00"), dec("2.00"), dec("0.10")),
        GreenPolicyMeasure("pol_pollution_red", GreenPolicyType.POLLUTION_REDUCTION_PROGRAM, "Clean Basin Reduction Plan (Fictional)", "برنامه کاهش آلودگی حوزه (داستانی)", True, money("110000.00"), dec("3.50"), dec("0.25")),
    ]
    for m in measures:
        sys.register_policy(m)

    sys.register_city(CityGreenProfile("city_emerald", "Emerald Bay", "خلیج زمرد", dec("62.00"), dec("55.00"), dec("58.00"), dec("48.00")))
    sys.register_city(CityGreenProfile("city_paradise", "Paradise Central", "پارادایس مرکزی", dec("42.00"), dec("38.00"), dec("45.00"), dec("33.00")))
    sys.register_city(CityGreenProfile("city_cedar", "Cedar Hills", "تپه‌های سدر", dec("54.00"), dec("49.00"), dec("40.00"), dec("44.00")))
    return sys
