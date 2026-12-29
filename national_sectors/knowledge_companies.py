"""Knowledge-Based Companies subsystem (`knowledge_companies.py` — شرکت‌های دانش‌بنیان).

Covers deep-tech startups & R&D enterprises across all 1,000 regions:
- Sectors: `biotech`, `robotics`, `clean_energy`, `aerospace_tech`,
  `ai_software`, `agri_tech`, `medical_devices`
- Funding stages, patents, products, tax incentives (`economy_banking/` hooks),
  hiring/talent links (`education_system/` & `jobs_sim/`), revenue & innovation index.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import AccessibilityHub
from .registry import NationRegistry


TECH_SECTORS: Tuple[str, ...] = (
    "biotech",
    "robotics",
    "clean_energy",
    "aerospace_tech",
    "ai_software",
    "agri_tech",
    "medical_devices",
)

FUNDING_STAGES: Tuple[str, ...] = (
    "seed",
    "series_a",
    "series_b",
    "growth",
    "public",
)


@dataclass(slots=True)
class KnowledgeCompany:
    company_id: str
    region_id: str
    sector: str
    name_fa: str
    name_en: str
    funding_stage: str  # seed | series_a | series_b | growth | public
    patents: int
    products: List[str] = field(default_factory=list)
    tax_incentive_pct: float = 15.0  # hook for economy_banking/
    employees: int = 24
    open_roles: int = 3  # hook for education_system/ & jobs_sim/
    annual_revenue_musd: float = 1.2
    rd_spend_pct: float = 18.0
    innovation_index: float = 70.0  # 0.0 .. 100.0


class KnowledgeCompaniesSubsystem:
    """Deep-tech startups & R&D enterprises across all 1,000 regions."""

    def __init__(
        self,
        registry: NationRegistry,
        a11y: AccessibilityHub,
        seed: int = 42,
    ) -> None:
        self._registry = registry
        self._a11y = a11y
        self._seed = seed
        self._companies: Dict[str, KnowledgeCompany] = {}
        self._region_companies: Dict[str, List[str]] = {}
        self._dirty_companies: set[str] = set()
        self._build_baseline()

    def _build_baseline(self) -> None:
        rng = random.Random(self._seed + 404)
        for spec in self._registry.regions:
            rid = spec.region_id
            # 1 company per region baseline; 2 companies in high-GDP regions
            count = 2 if spec.gdp_index >= 1.5 else 1
            cids: List[str] = []
            for j in range(1, count + 1):
                sector = TECH_SECTORS[(spec.index + j) % len(TECH_SECTORS)]
                stage = rng.choice(FUNDING_STAGES)
                cid = f"kb_{rid}_{j}"
                revenue = round(rng.uniform(0.4, 18.5) * spec.gdp_index, 2)
                self._companies[cid] = KnowledgeCompany(
                    company_id=cid,
                    region_id=rid,
                    sector=sector,
                    name_fa=f"شرکت دانش‌بنیان {sector} {spec.name_fa} #{j}",
                    name_en=f"{sector.replace('_', ' ').title()} DeepTech {spec.name_en} #{j}",
                    funding_stage=stage,
                    patents=rng.randint(1, 14),
                    products=[f"{sector}_platform_v1", f"{sector}_kit_pro"],
                    tax_incentive_pct=round(rng.uniform(10.0, 35.0), 1),
                    employees=rng.randint(12, 220),
                    open_roles=rng.randint(1, 18),
                    annual_revenue_musd=revenue,
                    rd_spend_pct=round(rng.uniform(12.0, 32.0), 1),
                    innovation_index=round(rng.uniform(62.0, 94.0), 1),
                )
                cids.append(cid)
            self._region_companies[rid] = cids

    def get_region_companies(self, region_id: str) -> List[KnowledgeCompany]:
        return [self._companies[cid] for cid in self._region_companies.get(region_id, ())]

    def get_company(self, company_id: str) -> Optional[KnowledgeCompany]:
        return self._companies.get(company_id)

    def register_patent(
        self,
        company_id: str,
        count: int = 1,
        *,
        tick: int = 0,
    ) -> KnowledgeCompany:
        comp = self._companies[company_id]
        comp.patents += max(1, count)
        comp.innovation_index = round(min(100.0, comp.innovation_index + 1.5 * count), 1)
        self._dirty_companies.add(company_id)
        self._a11y.emit(
            message_fa=f"ثبت {count} اختراع جدید برای {comp.name_fa}. مجموع اختراعات: {comp.patents}.",
            message_en=f"Registered {count} new patent(s) for {comp.name_en}. Total patents: {comp.patents}.",
            aria_live="polite",
            sound_key="kb.patent.registered",
            category="knowledge_companies",
            region_id=comp.region_id,
            tick=tick,
        )
        return comp

    def grant_tax_incentive(
        self,
        company_id: str,
        incentive_pct: float,
        *,
        tick: int = 0,
    ) -> KnowledgeCompany:
        """Apply `economy_banking/` tax incentive policy to a knowledge-based firm."""
        comp = self._companies[company_id]
        comp.tax_incentive_pct = round(max(0.0, min(100.0, float(incentive_pct))), 1)
        self._dirty_companies.add(company_id)
        self._a11y.emit(
            message_fa=(
                f"معافیت مالیاتی {comp.tax_incentive_pct:.1f} درصد برای {comp.name_fa} تصویب شد."
            ),
            message_en=(
                f"Tax incentive of {comp.tax_incentive_pct:.1f}% granted to {comp.name_en}."
            ),
            aria_live="polite",
            sound_key="kb.tax.incentive",
            category="knowledge_companies",
            region_id=comp.region_id,
            tick=tick,
        )
        return comp

    def advance_funding_stage(self, company_id: str, *, tick: int = 0) -> KnowledgeCompany:
        comp = self._companies[company_id]
        idx = FUNDING_STAGES.index(comp.funding_stage)
        if idx < len(FUNDING_STAGES) - 1:
            comp.funding_stage = FUNDING_STAGES[idx + 1]
            comp.employees += 10
            comp.open_roles += 4
            comp.annual_revenue_musd = round(comp.annual_revenue_musd * 1.25, 2)
            self._dirty_companies.add(company_id)
            self._a11y.emit(
                message_fa=f"ارتقای مرحله تأمین مالی {comp.name_fa} به {comp.funding_stage}.",
                message_en=f"{comp.name_en} advanced funding stage to {comp.funding_stage}.",
                aria_live="polite",
                sound_key="kb.funding.round",
                category="knowledge_companies",
                region_id=comp.region_id,
                tick=tick,
            )
        return comp

    def tick(self, *, economy_signals: Optional[Dict[str, object]] = None) -> None:
        growth_mult = 1.0 + float((economy_signals or {}).get("rd_growth_rate", 0.005))
        for comp in self._companies.values():
            incentive_bonus = 1.0 + (comp.tax_incentive_pct / 1000.0)
            comp.annual_revenue_musd = round(comp.annual_revenue_musd * growth_mult * incentive_bonus, 2)

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        comps = self.get_region_companies(region_id)
        return {
            "companies_count": len(comps),
            "total_patents": sum(c.patents for c in comps),
            "total_employees": sum(c.employees for c in comps),
            "total_open_roles": sum(c.open_roles for c in comps),
            "total_revenue_musd": round(sum(c.annual_revenue_musd for c in comps), 2),
            "companies": [asdict(c) for c in comps],
        }

    def get_summary(self) -> Dict[str, object]:
        by_sector: Dict[str, int] = {}
        total_patents = 0
        total_employees = 0
        total_roles = 0
        total_revenue = 0.0
        innov_sum = 0.0
        for c in self._companies.values():
            by_sector[c.sector] = by_sector.get(c.sector, 0) + 1
            total_patents += c.patents
            total_employees += c.employees
            total_roles += c.open_roles
            total_revenue += c.annual_revenue_musd
            innov_sum += c.innovation_index
        n = len(self._companies)
        return {
            "total_companies": n,
            "companies_by_sector": by_sector,
            "total_patents": total_patents,
            "total_employees": total_employees,
            "total_open_roles": total_roles,
            "total_annual_revenue_musd": round(total_revenue, 2),
            "avg_innovation_index": round(innov_sum / n, 1) if n else 0.0,
        }

    def export_delta(self) -> Dict[str, object]:
        return {
            "companies": {
                cid: {
                    "funding_stage": self._companies[cid].funding_stage,
                    "patents": self._companies[cid].patents,
                    "tax_incentive_pct": self._companies[cid].tax_incentive_pct,
                    "employees": self._companies[cid].employees,
                    "open_roles": self._companies[cid].open_roles,
                    "annual_revenue_musd": self._companies[cid].annual_revenue_musd,
                    "innovation_index": self._companies[cid].innovation_index,
                }
                for cid in sorted(self._dirty_companies)
                if cid in self._companies
            }
        }

    def apply_delta(self, delta: Dict[str, object]) -> None:
        for cid, patch in dict(delta.get("companies", {})).items():
            comp = self._companies.get(cid)
            if comp is None:
                continue
            for key, value in patch.items():
                if hasattr(comp, key):
                    setattr(comp, key, value)
            self._dirty_companies.add(cid)
