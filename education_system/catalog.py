"""Deterministic nationwide catalog covering all 500 provinces and 500 states (5,000 institutions)."""

from __future__ import annotations

import random
from typing import List, Optional

from nation_registry import (
    REGION_COUNT_PROVINCES,
    REGION_COUNT_STATES,
    TOTAL_REGIONS,
    RegionRecord,
    build_nation_registry,
)

from .models import EducationLevel, HighSchoolTrack, Institution, InstitutionType, Major

PARADISE_REGIONS: List[RegionRecord] = build_nation_registry(seed=42)

ALL_TRACKS = list(HighSchoolTrack)
ALL_MAJORS = [
    Major.COMPUTER_SCIENCE,
    Major.MEDICINE,
    Major.CIVIL_ENGINEERING,
    Major.ELECTRICAL_ENGINEERING,
    Major.LAW,
    Major.LITERATURE,
    Major.ECONOMICS,
]
TECH_MAJORS = [
    Major.INDUSTRIAL_TECH,
    Major.COMPUTER_SCIENCE,
    Major.ELECTRICAL_ENGINEERING,
    Major.CIVIL_ENGINEERING,
]

_TIER_CAP_MULT = {
    "metro": 1.6,
    "urban": 1.2,
    "semi_urban": 0.9,
    "rural": 0.65,
}


def build_default_catalog(
    seed: int = 42,
    regions: Optional[List[RegionRecord]] = None,
) -> List[Institution]:
    """Generate 5 institutions per region across all 500 provinces + 500 states (5,000 total)."""
    rng = random.Random(seed)
    reg_list = regions if regions is not None else build_nation_registry(seed=seed)
    institutions: List[Institution] = []
    append = institutions.append

    for reg in reg_list:
        rid = reg.region_id
        cid = reg.capital_id
        c_fa = reg.capital_name_fa
        c_en = reg.capital_name_en
        mult = _TIER_CAP_MULT.get(reg.urban_tier, 1.0)
        lat = reg.latitude
        lon = reg.longitude

        elm_cap = int(300 * mult)
        mid_cap = int(260 * mult)
        hs_cap = int(340 * mult)
        tech_cap = int(220 * mult)
        uni_cap = int(900 * mult)

        acc_base = 88 if reg.urban_tier == "metro" else (84 if reg.urban_tier == "urban" else 78)

        append(
            Institution(
                institution_id=f"elm_{rid}",
                name_fa=f"دبستان {c_fa}",
                name_en=f"{c_en} Elementary School",
                institution_type=InstitutionType.ELEMENTARY_SCHOOL,
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                climate_zone=reg.climate_zone,
                latitude=round(lat + rng.uniform(-0.02, 0.02), 4),
                longitude=round(lon + rng.uniform(-0.02, 0.02), 4),
                levels=[EducationLevel.ELEMENTARY],
                capacity=elm_cap,
                enrolled_count=int(elm_cap * rng.uniform(0.35, 0.72)),
                tuition_per_term=0,
                scholarship_max_rate=0.0,
                accessibility_rating=min(100, acc_base + rng.randint(0, 11)),
                region_kind=reg.region_kind,
                urban_tier=reg.urban_tier,
            )
        )
        append(
            Institution(
                institution_id=f"mid_{rid}",
                name_fa=f"مدرسه متوسطه اول {c_fa}",
                name_en=f"{c_en} Middle School",
                institution_type=InstitutionType.MIDDLE_SCHOOL,
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                climate_zone=reg.climate_zone,
                latitude=round(lat + rng.uniform(-0.02, 0.02), 4),
                longitude=round(lon + rng.uniform(-0.02, 0.02), 4),
                levels=[EducationLevel.MIDDLE_SCHOOL],
                capacity=mid_cap,
                enrolled_count=int(mid_cap * rng.uniform(0.35, 0.70)),
                tuition_per_term=0,
                scholarship_max_rate=0.0,
                accessibility_rating=min(100, acc_base + rng.randint(-1, 10)),
                region_kind=reg.region_kind,
                urban_tier=reg.urban_tier,
            )
        )
        append(
            Institution(
                institution_id=f"hs_{rid}",
                name_fa=f"دبیرستان و هنرستان {c_fa}",
                name_en=f"{c_en} High School & Academy",
                institution_type=InstitutionType.HIGH_SCHOOL,
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                climate_zone=reg.climate_zone,
                latitude=round(lat + rng.uniform(-0.02, 0.02), 4),
                longitude=round(lon + rng.uniform(-0.02, 0.02), 4),
                levels=[EducationLevel.HIGH_SCHOOL],
                capacity=hs_cap,
                enrolled_count=int(hs_cap * rng.uniform(0.35, 0.72)),
                tuition_per_term=150,
                scholarship_max_rate=0.5,
                accessibility_rating=min(100, acc_base + rng.randint(0, 10)),
                tracks=ALL_TRACKS,
                region_kind=reg.region_kind,
                urban_tier=reg.urban_tier,
            )
        )
        append(
            Institution(
                institution_id=f"tech_{rid}",
                name_fa=f"دانشکده فنی و حرفه‌ای {c_fa}",
                name_en=f"{c_en} Technical College",
                institution_type=InstitutionType.TECHNICAL_COLLEGE,
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                climate_zone=reg.climate_zone,
                latitude=round(lat + rng.uniform(-0.02, 0.02), 4),
                longitude=round(lon + rng.uniform(-0.02, 0.02), 4),
                levels=[EducationLevel.ASSOCIATE],
                capacity=tech_cap,
                enrolled_count=int(tech_cap * rng.uniform(0.30, 0.68)),
                tuition_per_term=600,
                scholarship_max_rate=0.6,
                accessibility_rating=min(100, acc_base + rng.randint(0, 11)),
                majors=TECH_MAJORS,
                region_kind=reg.region_kind,
                urban_tier=reg.urban_tier,
            )
        )
        append(
            Institution(
                institution_id=f"uni_{rid}",
                name_fa=f"دانشگاه جامع و مرکز دکتری {c_fa}",
                name_en=f"{c_en} University & PhD Center",
                institution_type=InstitutionType.UNIVERSITY,
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                climate_zone=reg.climate_zone,
                latitude=round(lat + rng.uniform(-0.02, 0.02), 4),
                longitude=round(lon + rng.uniform(-0.02, 0.02), 4),
                levels=[
                    EducationLevel.BACHELOR,
                    EducationLevel.MASTER,
                    EducationLevel.PHD,
                ],
                capacity=uni_cap,
                enrolled_count=int(uni_cap * rng.uniform(0.35, 0.70)),
                tuition_per_term=1200,
                scholarship_max_rate=0.85,
                accessibility_rating=min(100, acc_base + rng.randint(2, 12)),
                majors=ALL_MAJORS,
                region_kind=reg.region_kind,
                urban_tier=reg.urban_tier,
            )
        )

    return institutions


__all__ = [
    "REGION_COUNT_PROVINCES",
    "REGION_COUNT_STATES",
    "TOTAL_REGIONS",
    "PARADISE_REGIONS",
    "ALL_TRACKS",
    "ALL_MAJORS",
    "TECH_MAJORS",
    "build_default_catalog",
]
