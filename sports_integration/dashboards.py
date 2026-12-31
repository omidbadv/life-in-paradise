"""Section J: 4 Text-First NVDA-Friendly Developer Dashboards with JSON & Markdown export."""

from __future__ import annotations

import json
from typing import Any, Dict

from .athletes import AthleticsLeagueManager
from .ecosystem_bridge import EcosystemBridge
from .facilities import SportsInfrastructureManager
from .models import direction_for, tr
from .recreation import PublicRecreationManager


class DeveloperDashboards:
    """Exports Education, Health, Science & Tech, and Sports dashboards in JSON & Markdown."""

    def __init__(
        self,
        bridge: EcosystemBridge,
        facilities: SportsInfrastructureManager,
        athletics: AthleticsLeagueManager,
        recreation: PublicRecreationManager,
        lang: str = "en",
    ) -> None:
        self.bridge = bridge
        self.facilities = facilities
        self.athletics = athletics
        self.recreation = recreation
        self.lang = "fa" if lang == "fa" else "en"

    def education_dashboard(self) -> Dict[str, Any]:
        edu = self.bridge.education
        return {
            "dashboard": "education",
            "title": tr("Education & Labor Dashboard", "داشبورد آموزش و بازار کار", self.lang),
            "aria_live": "polite",
            "dir": direction_for(self.lang),
            "metrics": {
                "enrollments": len(edu.enrollments),
                "total_graduates": edu.total_graduates,
                "internships": len(edu.internships),
                "retraining_events": len(edu.retraining_events),
                "part_time_students": sum(1 for v in edu.part_time_students.values() if v),
                "projected_economic_growth": str(edu.university_economic_growth(edu.total_graduates)),
            },
        }

    def health_dashboard(self) -> Dict[str, Any]:
        return {
            "dashboard": "health",
            "title": tr("Health & Economy Dashboard", "داشبورد سلامت و اقتصاد", self.lang),
            "aria_live": "polite",
            "dir": direction_for(self.lang),
            "metrics": self.bridge.health.city_health_economy_report(),
        }

    def science_tech_dashboard(self) -> Dict[str, Any]:
        return {
            "dashboard": "science_tech",
            "title": tr("Science & Tech Dashboard", "داشبورد علم و فناوری", self.lang),
            "aria_live": "polite",
            "dir": direction_for(self.lang),
            "metrics": self.bridge.research.summary(),
        }

    def sports_dashboard(self) -> Dict[str, Any]:
        return {
            "dashboard": "sports",
            "title": tr("Sports & Wellbeing Dashboard", "داشبورد ورزش و تندرستی", self.lang),
            "aria_live": "polite",
            "dir": direction_for(self.lang),
            "metrics": {
                **self.facilities.summary(),
                **self.athletics.summary(),
                **self.recreation.summary(),
            },
        }

    def all_dashboards(self) -> Dict[str, Dict[str, Any]]:
        return {
            "education": self.education_dashboard(),
            "health": self.health_dashboard(),
            "science_tech": self.science_tech_dashboard(),
            "sports": self.sports_dashboard(),
        }

    def export_json(self, dashboard_name: str | None = None) -> str:
        data = self.all_dashboards() if dashboard_name is None else self.all_dashboards()[dashboard_name]
        return json.dumps(data, ensure_ascii=False, indent=2)

    def export_markdown(self, dashboard_name: str) -> str:
        d = self.all_dashboards()[dashboard_name]
        lines = [
            f'<!-- dir="{d["dir"]}" aria-live="{d["aria_live"]}" -->',
            f"# {d['title']}",
            "",
        ]
        for key, value in d["metrics"].items():
            lines.append(f"- {key}: {value}")
        return "\n".join(lines)
