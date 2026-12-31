"""Section F: Public City Health Programs, Regional Reports & Underserved Expansion Planner."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping

from .health_economy import HealthEconomy
from .models import LocalizedText, clamp_score, decimal_to_str, to_decimal


@dataclass
class PublicHealthProgram:
    """City-level public health/wellbeing initiative (non-clinical)."""

    program_id: str
    category: str  # "education", "nutrition", "civic_sports", "family", "elder", "child", "occupational"
    district_id: str
    name: LocalizedText
    annual_budget: Decimal
    capacity: int
    enrolled_count: int = 0

    def __post_init__(self) -> None:
        self.annual_budget = to_decimal(self.annual_budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "program_id": self.program_id,
            "category": self.category,
            "district_id": self.district_id,
            "name": self.name.to_dict(),
            "annual_budget": decimal_to_str(self.annual_budget),
            "capacity": self.capacity,
            "enrolled_count": self.enrolled_count,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PublicHealthProgram":
        return cls(
            program_id=str(data["program_id"]),
            category=str(data["category"]),
            district_id=str(data["district_id"]),
            name=LocalizedText.from_dict(data["name"]),
            annual_budget=to_decimal(data["annual_budget"]),
            capacity=int(data["capacity"]),
            enrolled_count=int(data.get("enrolled_count", 0)),
        )


@dataclass
class ExpansionProposal:
    """Recommended facility expansion for an underserved district."""

    district_id: str
    current_facilities: int
    recommended_new_facilities: int
    estimated_cost: Decimal
    priority_score: float
    rationale_en: str
    rationale_fa: str

    def __post_init__(self) -> None:
        self.estimated_cost = to_decimal(self.estimated_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "district_id": self.district_id,
            "current_facilities": self.current_facilities,
            "recommended_new_facilities": self.recommended_new_facilities,
            "estimated_cost": decimal_to_str(self.estimated_cost),
            "priority_score": self.priority_score,
            "rationale_en": self.rationale_en,
            "rationale_fa": self.rationale_fa,
        }


class PublicHealthSystem:
    """Manages city public health programs, access evaluation, and underserved expansion."""

    def __init__(self) -> None:
        self.programs: Dict[str, PublicHealthProgram] = {
            "prog-edu": PublicHealthProgram(
                program_id="prog-edu",
                category="education",
                district_id="central",
                name=LocalizedText(en="City Wellness Education Center", fa="مرکز آموزش سلامت شهر"),
                annual_budget=Decimal("18000.00"),
                capacity=120,
                enrolled_count=48,
            ),
            "prog-nutr": PublicHealthProgram(
                program_id="prog-nutr",
                category="nutrition",
                district_id="harbor",
                name=LocalizedText(en="Public Nutrition Initiative", fa="برنامه تغذیه عمومی"),
                annual_budget=Decimal("24000.00"),
                capacity=150,
                enrolled_count=62,
            ),
            "prog-sports": PublicHealthProgram(
                program_id="prog-sports",
                category="civic_sports",
                district_id="central",
                name=LocalizedText(en="Civic Park Sports Program", fa="برنامه ورزش همگانی پارک"),
                annual_budget=Decimal("15000.00"),
                capacity=200,
                enrolled_count=110,
            ),
            "prog-family": PublicHealthProgram(
                program_id="prog-family",
                category="family",
                district_id="east_hills",
                name=LocalizedText(en="Family Wellbeing Hub", fa="کانون سلامت خانواده"),
                annual_budget=Decimal("20000.00"),
                capacity=90,
                enrolled_count=55,
            ),
            "prog-elder": PublicHealthProgram(
                program_id="prog-elder",
                category="elder",
                district_id="east_hills",
                name=LocalizedText(en="Elder Community Care Program", fa="برنامه مراقبت اجتماعی سالمندان"),
                annual_budget=Decimal("22000.00"),
                capacity=80,
                enrolled_count=41,
            ),
            "prog-child": PublicHealthProgram(
                program_id="prog-child",
                category="child",
                district_id="harbor",
                name=LocalizedText(en="Youth & Child Public Services", fa="خدمات عمومی کودکان و نوجوانان"),
                annual_budget=Decimal("19000.00"),
                capacity=110,
                enrolled_count=70,
            ),
            "prog-occ": PublicHealthProgram(
                program_id="prog-occ",
                category="occupational",
                district_id="central",
                name=LocalizedText(en="Occupational Balance Program", fa="برنامه تعادل کار و سلامت"),
                annual_budget=Decimal("16000.00"),
                capacity=140,
                enrolled_count=84,
            ),
        }

    def enroll_citizen(self, program_id: str) -> PublicHealthProgram:
        prog = self.programs[program_id]
        if prog.enrolled_count >= prog.capacity:
            raise ValueError(f"Program '{program_id}' is at full capacity")
        prog.enrolled_count += 1
        return prog

    def regional_health_report(self, economy: HealthEconomy) -> Dict[str, Any]:
        """Produce anonymized regional facility access and program participation report."""
        districts_summary: Dict[str, Dict[str, Any]] = {}
        for did, metric in economy.districts.items():
            district_programs = [p for p in self.programs.values() if p.district_id == did]
            access_score = clamp_score(
                100.0 - float(metric.avg_visit_distance_km) * 8.0 + metric.facility_count * 7.0
            )
            districts_summary[did] = {
                "district_id": did,
                "facility_count": metric.facility_count,
                "avg_visit_distance_km": decimal_to_str(metric.avg_visit_distance_km),
                "subsidy_rate": decimal_to_str(metric.subsidy_rate),
                "access_score": access_score,
                "program_count": len(district_programs),
                "total_enrolled": sum(p.enrolled_count for p in district_programs),
            }
        return {
            "health_equity_index": economy.compute_health_equity_index(),
            "districts": districts_summary,
        }

    def plan_underserved_expansion(
        self,
        economy: HealthEconomy,
        distance_threshold_km: Decimal = Decimal("4.00"),
        facility_cost: Decimal = Decimal("150000.00"),
    ) -> List[ExpansionProposal]:
        """Identify underserved districts and generate prioritized expansion proposals."""
        proposals: List[ExpansionProposal] = []
        for did, metric in economy.districts.items():
            if metric.avg_visit_distance_km > distance_threshold_km or metric.facility_count < 2:
                needed = 2 if metric.facility_count == 1 and metric.avg_visit_distance_km > Decimal("5.50") else 1
                priority = round(float(metric.avg_visit_distance_km) * 12.0 + (3 - min(3, metric.facility_count)) * 18.0, 2)
                proposals.append(
                    ExpansionProposal(
                        district_id=did,
                        current_facilities=metric.facility_count,
                        recommended_new_facilities=needed,
                        estimated_cost=to_decimal(facility_cost * needed),
                        priority_score=priority,
                        rationale_en=f"District '{did}' exceeds access target ({metric.avg_visit_distance_km} km avg, {metric.facility_count} facilities).",
                        rationale_fa=f"منطقه «{did}» فراتر از هدف دسترسی است (میانگین {metric.avg_visit_distance_km} کیلومتر، {metric.facility_count} مرکز).",
                    )
                )
        proposals.sort(key=lambda p: p.priority_score, reverse=True)
        return proposals

    def apply_expansion(self, economy: HealthEconomy, district_id: str, new_facilities: int = 1) -> None:
        """Apply approved facility expansion to district metrics, reducing average distance."""
        metric = economy.districts[district_id]
        metric.facility_count += new_facilities
        reduction = to_decimal(Decimal("1.50") * new_facilities)
        metric.avg_visit_distance_km = max(Decimal("1.00"), to_decimal(metric.avg_visit_distance_km - reduction))

    def to_dict(self) -> Dict[str, Any]:
        return {"programs": {k: v.to_dict() for k, v in self.programs.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PublicHealthSystem":
        sys = cls()
        if data.get("programs"):
            sys.programs = {k: PublicHealthProgram.from_dict(v) for k, v in data["programs"].items()}
        return sys
