"""Section G — Environmental Indicators & Monthly Reporting.

Computes city waste generation, source-separation rate (%), recycling rate (%),
processing capacity, landfill volume, district cleanliness index (0-100),
collection efficiency index, poor-management impact penalty, monthly report,
and actionable improvement plan.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .core import D, SCHEMA_VERSION, clamp_decimal, kg, money, pct, serialize_with_schema, tr, validate_schema


@dataclass
class EnvironmentalMetrics:
    period_label: str
    total_generated_kg: Decimal
    total_collected_kg: Decimal
    source_separated_kg: Decimal
    recycled_output_kg: Decimal
    repair_diverted_kg: Decimal
    processing_capacity_kg: Decimal
    landfill_volume_kg: Decimal
    source_separation_rate_pct: Decimal
    recycling_rate_pct: Decimal
    collection_efficiency_index: Decimal
    poor_management_penalty: Decimal
    district_cleanliness_indices: Dict[str, Decimal]
    city_cleanliness_index: Decimal
    improvement_plan_en: List[str] = field(default_factory=list)
    improvement_plan_fa: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "period_label": self.period_label,
                "total_generated_kg": str(self.total_generated_kg),
                "total_collected_kg": str(self.total_collected_kg),
                "source_separated_kg": str(self.source_separated_kg),
                "recycled_output_kg": str(self.recycled_output_kg),
                "repair_diverted_kg": str(self.repair_diverted_kg),
                "processing_capacity_kg": str(self.processing_capacity_kg),
                "landfill_volume_kg": str(self.landfill_volume_kg),
                "source_separation_rate_pct": str(self.source_separation_rate_pct),
                "recycling_rate_pct": str(self.recycling_rate_pct),
                "collection_efficiency_index": str(self.collection_efficiency_index),
                "poor_management_penalty": str(self.poor_management_penalty),
                "district_cleanliness_indices": {
                    k: str(v) for k, v in self.district_cleanliness_indices.items()
                },
                "city_cleanliness_index": str(self.city_cleanliness_index),
                "improvement_plan_en": list(self.improvement_plan_en),
                "improvement_plan_fa": list(self.improvement_plan_fa),
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "EnvironmentalMetrics":
        validate_schema(data, SCHEMA_VERSION)
        return cls(
            period_label=str(data["period_label"]),
            total_generated_kg=D(data["total_generated_kg"]),
            total_collected_kg=D(data["total_collected_kg"]),
            source_separated_kg=D(data["source_separated_kg"]),
            recycled_output_kg=D(data["recycled_output_kg"]),
            repair_diverted_kg=D(data["repair_diverted_kg"]),
            processing_capacity_kg=D(data["processing_capacity_kg"]),
            landfill_volume_kg=D(data["landfill_volume_kg"]),
            source_separation_rate_pct=D(data["source_separation_rate_pct"]),
            recycling_rate_pct=D(data["recycling_rate_pct"]),
            collection_efficiency_index=D(data["collection_efficiency_index"]),
            poor_management_penalty=D(data["poor_management_penalty"]),
            district_cleanliness_indices={
                k: D(v) for k, v in data.get("district_cleanliness_indices", {}).items()  # type: ignore[attr-defined]
            },
            city_cleanliness_index=D(data["city_cleanliness_index"]),
            improvement_plan_en=list(data.get("improvement_plan_en", [])),  # type: ignore[arg-type]
            improvement_plan_fa=list(data.get("improvement_plan_fa", [])),  # type: ignore[arg-type]
        )


class EnvironmentalIndicatorEngine:
    """Computes city-wide and district-level ecological metrics and monthly plans."""

    def compute(
        self,
        period_label: str,
        total_generated_kg: Decimal,
        total_collected_kg: Decimal,
        source_separated_kg: Decimal,
        recycled_output_kg: Decimal,
        repair_diverted_kg: Decimal,
        processing_capacity_kg: Decimal,
        district_backlogs_kg: Dict[str, Decimal],
        district_generated_kg: Dict[str, Decimal],
    ) -> EnvironmentalMetrics:
        gen = kg(max(Decimal("0.000"), D(total_generated_kg)))
        col = kg(max(Decimal("0.000"), D(total_collected_kg)))
        sep = kg(max(Decimal("0.000"), D(source_separated_kg)))
        rec = kg(max(Decimal("0.000"), D(recycled_output_kg)))
        rep = kg(max(Decimal("0.000"), D(repair_diverted_kg)))
        cap = kg(max(Decimal("0.000"), D(processing_capacity_kg)))

        diverted = kg(rec + rep)
        landfill = kg(max(Decimal("0.000"), gen - diverted))

        sep_rate = pct((sep / col) * Decimal("100")) if col > 0 else Decimal("0.00")
        rec_rate = pct((diverted / gen) * Decimal("100")) if gen > 0 else Decimal("0.00")
        col_eff = pct(clamp_decimal((col / gen) * Decimal("100") if gen > 0 else Decimal("100"), Decimal("0"), Decimal("100")))

        uncollected_ratio = (max(Decimal("0.000"), gen - col) / gen) if gen > 0 else Decimal("0")
        penalty = money(clamp_decimal(uncollected_ratio * Decimal("40.00"), Decimal("0.00"), Decimal("40.00")))

        district_indices: Dict[str, Decimal] = {}
        for district, d_gen in district_generated_kg.items():
            backlog = max(Decimal("0.000"), D(district_backlogs_kg.get(district, Decimal("0.000"))))
            if d_gen > 0:
                backlog_ratio = backlog / D(d_gen)
            else:
                backlog_ratio = Decimal("0")
            raw_score = Decimal("100.00") - (backlog_ratio * Decimal("65.00")) - (penalty * Decimal("0.40"))
            raw_score += (rec_rate * Decimal("0.10"))
            district_indices[district] = pct(clamp_decimal(raw_score, Decimal("0.00"), Decimal("100.00")))

        if district_indices:
            city_idx = pct(
                sum(district_indices.values(), Decimal("0.00")) / D(len(district_indices))
            )
        else:
            city_idx = pct(clamp_decimal(col_eff - penalty, Decimal("0.00"), Decimal("100.00")))

        plan_en: List[str] = []
        plan_fa: List[str] = []

        if sep_rate < Decimal("70.00"):
            plan_en.append("Expand household source-separation bins and neighborhood workshops.")
            plan_fa.append("گسترش سطل‌های تفکیک از مبدأ خانگی و کارگاه‌های محلی.")
        if rec_rate < Decimal("60.00"):
            plan_en.append("Increase recycling plant shifts and add optical sorting lines.")
            plan_fa.append("افزایش شیفت کاری کارخانه‌های بازیافت و افزودن خطوط تفکیک نوری.")
        if col_eff < Decimal("90.00"):
            plan_en.append("Deploy backup trucks on high-volume routes to clear backlogs.")
            plan_fa.append("اعزام کامیون‌های کمکی در مسیرهای پرتراکم برای رفع پسماند انباشته.")
        if city_idx < Decimal("75.00"):
            plan_en.append("Issue urgent district sanitation dispatch and review contractor SLAs.")
            plan_fa.append("اعزام فوری تیم نظافت منطقه‌ای و بازنگری قراردادهای پیمانکاران.")
        if not plan_en:
            plan_en.append("Maintain current collection cadence and preventive plant maintenance.")
            plan_fa.append("حفظ ریتم فعلی جمع‌آوری و نگهداری پیشگیرانه کارخانه‌ها.")

        return EnvironmentalMetrics(
            period_label=period_label,
            total_generated_kg=gen,
            total_collected_kg=col,
            source_separated_kg=sep,
            recycled_output_kg=rec,
            repair_diverted_kg=rep,
            processing_capacity_kg=cap,
            landfill_volume_kg=landfill,
            source_separation_rate_pct=sep_rate,
            recycling_rate_pct=rec_rate,
            collection_efficiency_index=col_eff,
            poor_management_penalty=penalty,
            district_cleanliness_indices=district_indices,
            city_cleanliness_index=city_idx,
            improvement_plan_en=plan_en,
            improvement_plan_fa=plan_fa,
        )

    def format_monthly_report(self, metrics: EnvironmentalMetrics, lang: str = "en") -> str:
        header = tr(
            lang,
            f"Monthly Ecology Report ({metrics.period_label})",
            f"گزارش ماهانه محیط‌زیست ({metrics.period_label})",
        )
        lines = [
            header,
            f"{tr(lang, 'Generated', 'تولید کل')}: {metrics.total_generated_kg} kg",
            f"{tr(lang, 'Collected', 'جمع‌آوری‌شده')}: {metrics.total_collected_kg} kg",
            f"{tr(lang, 'Source Separation', 'تفکیک از مبدأ')}: {metrics.source_separation_rate_pct}%",
            f"{tr(lang, 'Recycling Rate', 'نرخ بازیافت')}: {metrics.recycling_rate_pct}%",
            f"{tr(lang, 'Landfill Volume', 'حجم دفن')}: {metrics.landfill_volume_kg} kg",
            f"{tr(lang, 'City Cleanliness Index', 'شاخص پاکیزگی شهر')}: {metrics.city_cleanliness_index}/100",
            f"{tr(lang, 'Collection Efficiency', 'کارایی جمع‌آوری')}: {metrics.collection_efficiency_index}/100",
            f"{tr(lang, 'Poor-Management Penalty', 'جریمه سوءمدیریت')}: {metrics.poor_management_penalty}",
        ]
        plan = metrics.improvement_plan_fa if lang == "fa" else metrics.improvement_plan_en
        lines.append(tr(lang, "Improvement Plan:", "برنامه بهبود:"))
        for item in plan:
            lines.append(f"- {item}")
        return "\n".join(lines)
