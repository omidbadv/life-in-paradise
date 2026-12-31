"""Section B: Crisis Management organization, alerts, coordination, and assessments."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from .disasters import DisasterEvent
from .models import AlertSeverity, AriaLive, LocalizedText, direction_for_lang

CORE_AGENCIES: List[str] = [
    "municipality",
    "healthcare",
    "fire_service",
    "water_utility",
    "power_utility",
]


@dataclass
class CrisisDirector:
    director_id: str
    name: str
    agency: str
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "director_id": self.director_id,
            "name": self.name,
            "agency": self.agency,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CrisisDirector":
        return cls(
            director_id=str(data["director_id"]),
            name=str(data["name"]),
            agency=str(data["agency"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class PublicAlert:
    """Strictly fictional voice-ready alert with aria-live semantics."""

    alert_id: str
    event_id: str
    tick: int
    severity: AlertSeverity
    message: LocalizedText
    affected_zones: List[str]
    aria_live: AriaLive = "assertive"
    fictional_only: bool = True

    def render_accessible(self, lang: str = "en") -> str:
        direction = direction_for_lang(lang)
        prefix = "هشدار بحران فرضی" if lang == "fa" else "FICTIONAL GAME ALERT"
        return (
            f'[dir="{direction}" aria-live="{self.aria_live}" role="alert"] '
            f"{prefix} [{self.severity.value.upper()}]: {self.message.get(lang)}"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "event_id": self.event_id,
            "tick": self.tick,
            "severity": self.severity.value,
            "message": self.message.to_dict(),
            "affected_zones": list(self.affected_zones),
            "aria_live": self.aria_live,
            "fictional_only": self.fictional_only,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublicAlert":
        return cls(
            alert_id=str(data["alert_id"]),
            event_id=str(data["event_id"]),
            tick=int(data["tick"]),
            severity=AlertSeverity(data["severity"]),
            message=LocalizedText.from_dict(data["message"]),
            affected_zones=list(data.get("affected_zones", [])),
            aria_live=str(data.get("aria_live", "assertive")),  # type: ignore[arg-type]
            fictional_only=bool(data.get("fictional_only", True)),
        )


@dataclass
class CommandCenter:
    center_id: str
    name: LocalizedText
    district_id: str
    capacity_teams: int
    available_teams: int
    status: str = "standby"  # standby, mobilized, restoring

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "district_id": self.district_id,
            "capacity_teams": self.capacity_teams,
            "available_teams": self.available_teams,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CommandCenter":
        return cls(
            center_id=str(data["center_id"]),
            name=LocalizedText.from_dict(data["name"]),
            district_id=str(data["district_id"]),
            capacity_teams=int(data["capacity_teams"]),
            available_teams=int(data["available_teams"]),
            status=str(data.get("status", "standby")),
        )


@dataclass
class PreparednessPlan:
    plan_id: str
    disaster_type: str
    priority_agencies: List[str]
    target_response_ticks: int
    readiness_score: float  # 0..100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "disaster_type": self.disaster_type,
            "priority_agencies": list(self.priority_agencies),
            "target_response_ticks": self.target_response_ticks,
            "readiness_score": round(self.readiness_score, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PreparednessPlan":
        return cls(
            plan_id=str(data["plan_id"]),
            disaster_type=str(data["disaster_type"]),
            priority_agencies=list(data.get("priority_agencies", [])),
            target_response_ticks=int(data["target_response_ticks"]),
            readiness_score=float(data["readiness_score"]),
        )


@dataclass
class PostCrisisAssessment:
    event_id: str
    response_score: float  # 0..100
    coordination_score: float  # 0..100
    restoration_steps: List[str]
    lessons_learned: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "response_score": round(self.response_score, 2),
            "coordination_score": round(self.coordination_score, 2),
            "restoration_steps": list(self.restoration_steps),
            "lessons_learned": list(self.lessons_learned),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PostCrisisAssessment":
        return cls(
            event_id=str(data["event_id"]),
            response_score=float(data["response_score"]),
            coordination_score=float(data["coordination_score"]),
            restoration_steps=list(data.get("restoration_steps", [])),
            lessons_learned=list(data.get("lessons_learned", [])),
        )


class CrisisManagementAgency:
    """Coordinates fictional municipal crisis response across 5 core agencies."""

    def __init__(self) -> None:
        self.directors: List[CrisisDirector] = [
            CrisisDirector("dir_mun", "Elena Rostam", "municipality"),
            CrisisDirector("dir_hlt", "Dr. Samira Farah", "healthcare"),
            CrisisDirector("dir_fir", "Arash Kiani", "fire_service"),
            CrisisDirector("dir_wat", "Mina Tabrizi", "water_utility"),
            CrisisDirector("dir_pwr", "David Chen", "power_utility"),
        ]
        self.command_centers: List[CommandCenter] = [
            CommandCenter("cc_central", LocalizedText("Central Crisis Hub", "مرکز بحران مرکزی"), "dist_central", 16, 16),
            CommandCenter("cc_north", LocalizedText("North Utility Command", "فرماندهی شمال"), "dist_north", 10, 10),
            CommandCenter("cc_harbor", LocalizedText("Harbor Service Center", "مرکز خدمات بندر"), "dist_harbor", 12, 12),
        ]
        self.preparedness_plans: Dict[str, PreparednessPlan] = {
            "flood": PreparednessPlan("pp_flood", "flood", ["municipality", "fire_service", "water_utility"], 2, 78.0),
            "drought": PreparednessPlan("pp_drought", "drought", ["water_utility", "municipality"], 3, 74.0),
            "wildfire": PreparednessPlan("pp_wildfire", "wildfire", ["fire_service", "healthcare", "municipality"], 1, 80.0),
            "power_grid_disruption": PreparednessPlan("pp_power", "power_grid_disruption", ["power_utility", "healthcare"], 1, 82.0),
            "water_source_disruption": PreparednessPlan("pp_water", "water_source_disruption", ["water_utility", "municipality", "healthcare"], 2, 76.0),
        }
        self.alerts: List[PublicAlert] = []
        self.allocations: Dict[str, Dict[str, int]] = {}  # event_id -> agency -> units
        self.status_reports: List[Dict[str, Any]] = []
        self.restoration_plans: Dict[str, List[str]] = {}
        self.assessments: List[PostCrisisAssessment] = []
        self._alert_seq: int = 0

    def issue_alert(self, event: DisasterEvent, tick: int) -> PublicAlert:
        self._alert_seq += 1
        zones_str = ", ".join(event.affected_zones)
        sev = event.alert_severity
        # Crisis alerts default to assertive aria-live for warning/critical and polite otherwise
        aria: AriaLive = "assertive" if sev in (AlertSeverity.WARNING, AlertSeverity.CRITICAL) else "polite"
        msg = LocalizedText(
            en=f"{event.title.en} active in zones [{zones_str}] (severity {event.severity:.0f}/100). Municipal response coordinated.",
            fa=f"{event.title.fa} در مناطق [{zones_str}] فعال است (شدت {event.severity:.0f} از 100). هماهنگی خدمات شهری فعال شد.",
        )
        alert = PublicAlert(
            alert_id=f"alrt_{tick}_{self._alert_seq}",
            event_id=event.event_id,
            tick=tick,
            severity=sev,
            message=msg,
            affected_zones=list(event.affected_zones),
            aria_live=aria,
        )
        self.alerts.append(alert)
        return alert

    def coordinate_response(self, event: DisasterEvent, tick: int) -> Dict[str, Any]:
        """Allocate resources across all 5 core agencies and create restoration plan."""
        units_base = max(2, int(event.severity // 15))
        agency_alloc = {
            agency: units_base + (2 if agency in ("fire_service", "healthcare") else 1)
            for agency in CORE_AGENCIES
        }
        self.allocations[event.event_id] = agency_alloc

        teams_needed = min(sum(c.available_teams for c in self.command_centers), max(2, len(event.affected_zones) * 2))
        remaining = teams_needed
        for center in self.command_centers:
            if remaining <= 0:
                break
            deploy = min(center.available_teams, remaining)
            if deploy > 0:
                center.available_teams -= deploy
                center.status = "mobilized"
                remaining -= deploy

        restoration = [
            "Isolate impacted zone utilities safely",
            "Verify hospital and relief center continuity",
            "Restore primary water and power feeders",
            "Clear alternate accessible transit corridors",
            "Run post-event infrastructure inspection",
        ]
        self.restoration_plans[event.event_id] = restoration

        report = {
            "event_id": event.event_id,
            "tick": tick,
            "agencies_coordinated": list(CORE_AGENCIES),
            "teams_deployed": teams_needed,
            "allocations": agency_alloc,
            "restoration_steps": len(restoration),
        }
        self.status_reports.append(report)
        return report

    def release_teams(self) -> None:
        for center in self.command_centers:
            center.available_teams = center.capacity_teams
            center.status = "standby"

    def run_post_crisis_assessment(self, event: DisasterEvent) -> PostCrisisAssessment:
        plan = self.preparedness_plans.get(event.disaster_type.value)
        base_readiness = plan.readiness_score if plan else 70.0
        coord_score = min(100.0, 72.0 + len(self.allocations.get(event.event_id, {})) * 5.0)
        resp_score = round((base_readiness * 0.55) + (coord_score * 0.45), 2)
        assessment = PostCrisisAssessment(
            event_id=event.event_id,
            response_score=resp_score,
            coordination_score=round(coord_score, 2),
            restoration_steps=self.restoration_plans.get(event.event_id, []),
            lessons_learned=[
                f"Maintain pre-positioned teams for {event.disaster_type.value}",
                "Keep alternate accessible routes audited before storm season",
            ],
        )
        self.assessments.append(assessment)
        self.release_teams()
        return assessment

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_seq": self._alert_seq,
            "directors": [d.to_dict() for d in self.directors],
            "command_centers": [c.to_dict() for c in self.command_centers],
            "preparedness_plans": {k: v.to_dict() for k, v in self.preparedness_plans.items()},
            "alerts": [a.to_dict() for a in self.alerts],
            "allocations": self.allocations,
            "status_reports": list(self.status_reports),
            "restoration_plans": self.restoration_plans,
            "assessments": [a.to_dict() for a in self.assessments],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self._alert_seq = int(data.get("alert_seq", 0))
        if "directors" in data:
            self.directors = [CrisisDirector.from_dict(x) for x in data["directors"]]
        if "command_centers" in data:
            self.command_centers = [CommandCenter.from_dict(x) for x in data["command_centers"]]
        if "preparedness_plans" in data:
            self.preparedness_plans = {
                k: PreparednessPlan.from_dict(v) for k, v in data["preparedness_plans"].items()
            }
        self.alerts = [PublicAlert.from_dict(x) for x in data.get("alerts", [])]
        self.allocations = {k: dict(v) for k, v in data.get("allocations", {}).items()}
        self.status_reports = list(data.get("status_reports", []))
        self.restoration_plans = {k: list(v) for k, v in data.get("restoration_plans", {}).items()}
        self.assessments = [PostCrisisAssessment.from_dict(x) for x in data.get("assessments", [])]
