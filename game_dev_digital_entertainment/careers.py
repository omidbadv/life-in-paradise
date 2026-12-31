"""Section B: Industry Careers — 13 Roles.

Each role defines:
- specialization
- primary team (matching studios.SPECIALIST_TEAMS)
- base Decimal monthly income
- duties
- promotion ladder
- bilingual labels (en / fa)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, d_from_str, d_to_str
from .studios import Employee


@dataclass(frozen=True)
class CareerRole:
    """Definition of one of the 13 game industry career roles."""

    role_id: str
    title_en: str
    title_fa: str
    specialization: str
    team: str
    base_monthly_income: Decimal
    duties: List[str]
    promotion_ladder: List[str]
    min_skill: int = 35

    def salary_for_level(self, level: int) -> Decimal:
        """Compute monthly Decimal salary for a given career level (1-based)."""
        if level < 1:
            raise ValueError("Career level must be >= 1.")
        multiplier = Decimal("1.00") + (Decimal("0.22") * Decimal(level - 1))
        return D(self.base_monthly_income * multiplier)

    def title_for_level(self, level: int) -> str:
        idx = max(0, min(level - 1, len(self.promotion_ladder) - 1))
        return self.promotion_ladder[idx]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role_id": self.role_id,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "specialization": self.specialization,
            "team": self.team,
            "base_monthly_income": d_to_str(self.base_monthly_income),
            "duties": list(self.duties),
            "promotion_ladder": list(self.promotion_ladder),
            "min_skill": self.min_skill,
        }


CAREER_ROLES: Dict[str, CareerRole] = {
    "game_programmer": CareerRole(
        role_id="game_programmer",
        title_en="Game Programmer",
        title_fa="برنامه‌نویس بازی",
        specialization="gameplay_and_engine_code",
        team="programming",
        base_monthly_income=D("5800.00"),
        duties=["Implement core gameplay loops", "Optimize frame rate", "Fix engine bugs"],
        promotion_ladder=["Junior Programmer", "Game Programmer", "Senior Programmer", "Principal Engineer"],
        min_skill=45,
    ),
    "level_designer": CareerRole(
        role_id="level_designer",
        title_en="Level Designer",
        title_fa="طراح مراحل",
        specialization="spatial_flow_and_pacing",
        team="game_design",
        base_monthly_income=D("4900.00"),
        duties=["Block out playable levels", "Tune encounter pacing", "Ensure clear signposting"],
        promotion_ladder=["Associate Level Designer", "Level Designer", "Senior Level Designer", "Lead Level Designer"],
        min_skill=40,
    ),
    "systems_designer": CareerRole(
        role_id="systems_designer",
        title_en="Systems Designer",
        title_fa="طراح سیستم‌ها",
        specialization="economy_and_mechanics",
        team="game_design",
        base_monthly_income=D("5200.00"),
        duties=["Balance progression curves", "Design resource economies", "Document rule interactions"],
        promotion_ladder=["Junior Systems Designer", "Systems Designer", "Senior Systems Designer", "Principal Systems Designer"],
        min_skill=45,
    ),
    "game_writer": CareerRole(
        role_id="game_writer",
        title_en="Game Writer",
        title_fa="نویسنده بازی",
        specialization="narrative_and_dialogue",
        team="game_design",
        base_monthly_income=D("4400.00"),
        duties=["Write branching quests", "Build world lore", "Edit character dialogue"],
        promotion_ladder=["Junior Writer", "Game Writer", "Senior Writer", "Narrative Director"],
        min_skill=35,
    ),
    "character_designer": CareerRole(
        role_id="character_designer",
        title_en="Character Designer",
        title_fa="طراح شخصیت",
        specialization="visual_character_art",
        team="art",
        base_monthly_income=D("4800.00"),
        duties=["Create character silhouettes", "Prepare expression sheets", "Guide costume palettes"],
        promotion_ladder=["Junior Character Artist", "Character Designer", "Senior Character Artist", "Lead Character Artist"],
        min_skill=40,
    ),
    "sound_designer": CareerRole(
        role_id="sound_designer",
        title_en="Sound Designer",
        title_fa="طراح صدا",
        specialization="sfx_and_spatial_audio",
        team="audio",
        base_monthly_income=D("4700.00"),
        duties=["Craft UI & foley effects", "Mix spatial audio cues", "Validate audio clarity"],
        promotion_ladder=["Junior Sound Designer", "Sound Designer", "Senior Sound Designer", "Audio Director"],
        min_skill=40,
    ),
    "game_composer": CareerRole(
        role_id="game_composer",
        title_en="Game Composer",
        title_fa="آهنگساز بازی",
        specialization="original_interactive_score",
        team="audio",
        base_monthly_income=D("5100.00"),
        duties=["Compose adaptive themes", "Score boss & menu cues", "Coordinate with music_industry/"],
        promotion_ladder=["Assistant Composer", "Game Composer", "Lead Composer", "Executive Music Director"],
        min_skill=45,
    ),
    "qa_tester": CareerRole(
        role_id="qa_tester",
        title_en="QA Tester",
        title_fa="آزمونگر تضمین کیفیت",
        specialization="defect_detection_and_regression",
        team="qa_testing",
        base_monthly_income=D("3600.00"),
        duties=["Execute test plans", "File reproducible bug reports", "Verify patch builds"],
        promotion_ladder=["QA Tester", "Senior QA Analyst", "QA Lead", "Head of Quality"],
        min_skill=30,
    ),
    "project_manager": CareerRole(
        role_id="project_manager",
        title_en="Project Manager",
        title_fa="مدیر پروژه",
        specialization="schedule_and_delivery",
        team="project_management",
        base_monthly_income=D("5600.00"),
        duties=["Track sprint milestones", "Manage production risks", "Coordinate 6 specialist teams"],
        promotion_ladder=["Associate Project Manager", "Project Manager", "Senior Producer", "Executive Producer"],
        min_skill=45,
    ),
    "product_manager": CareerRole(
        role_id="product_manager",
        title_en="Product Manager",
        title_fa="مدیر محصول",
        specialization="liveops_and_market_fit",
        team="project_management",
        base_monthly_income=D("5900.00"),
        duties=["Define store pricing & DLC roadmap", "Analyze player retention", "Prioritize feature backlog"],
        promotion_ladder=["Associate Product Manager", "Product Manager", "Senior Product Manager", "VP of Product"],
        min_skill=45,
    ),
    "marketing_manager": CareerRole(
        role_id="marketing_manager",
        title_en="Marketing Manager",
        title_fa="مدیر بازاریابی",
        specialization="launch_campaigns_and_community",
        team="project_management",
        base_monthly_income=D("5300.00"),
        duties=["Run launch campaigns", "Coordinate creators & press", "Track wishlist conversion"],
        promotion_ladder=["Marketing Specialist", "Marketing Manager", "Head of Marketing", "Chief Marketing Officer"],
        min_skill=40,
    ),
    "studio_director": CareerRole(
        role_id="studio_director",
        title_en="Studio Director",
        title_fa="مدیر استودیو",
        specialization="executive_vision_and_pnl",
        team="project_management",
        base_monthly_income=D("8500.00"),
        duties=["Set creative direction", "Approve budgets & branches", "Oversee studio P&L"],
        promotion_ladder=["Associate Director", "Studio Director", "Managing Director", "Executive Chair"],
        min_skill=65,
    ),
    "publishing_manager": CareerRole(
        role_id="publishing_manager",
        title_en="Publishing Manager",
        title_fa="مدیر نشر",
        specialization="storefront_and_distribution",
        team="project_management",
        base_monthly_income=D("6100.00"),
        duties=["Manage storefront deals", "Schedule regional launches", "Coordinate publisher partnerships"],
        promotion_ladder=["Publishing Coordinator", "Publishing Manager", "Director of Publishing", "VP of Publishing"],
        min_skill=50,
    ),
}


def list_roles() -> List[CareerRole]:
    """Return all 13 industry career roles."""
    return list(CAREER_ROLES.values())


def get_role(role_id: str) -> CareerRole:
    """Lookup a career role by ID."""
    if role_id not in CAREER_ROLES:
        raise KeyError(f"Unknown career role: {role_id!r}")
    return CAREER_ROLES[role_id]


def promote_employee(employee: Employee, skill_boost: int = 8) -> Dict[str, Any]:
    """Promote an employee one rung up their role's promotion ladder."""
    role = get_role(employee.role_id)
    max_level = len(role.promotion_ladder)
    if employee.level >= max_level:
        return {
            "promoted": False,
            "reason": "Already at top rung of promotion ladder",
            "title": role.title_for_level(employee.level),
            "level": employee.level,
            "monthly_salary": d_to_str(employee.monthly_salary),
        }
    employee.level += 1
    employee.skill = min(100, employee.skill + skill_boost)
    employee.monthly_salary = role.salary_for_level(employee.level)
    return {
        "promoted": True,
        "title": role.title_for_level(employee.level),
        "level": employee.level,
        "skill": employee.skill,
        "monthly_salary": d_to_str(employee.monthly_salary),
    }
