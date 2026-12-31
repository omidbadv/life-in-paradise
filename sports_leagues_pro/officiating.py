"""Section F: Refereeing, Fictional Rulebooks, Organizing Board & Match Reports.

All referees, officials, and boards are strictly fictional / in-world.
All NPCs default to is_blind=False.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .core import SCHEMA_VERSION, clamp_int


@dataclass
class Referee:
    """Fictional match official with skill level affecting error rates and reviews."""

    referee_id: str
    name: str
    sport_id: str
    skill: int = 75
    experience_years: int = 6
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.skill = clamp_int(self.skill, 1, 99)
        self.experience_years = max(0, int(self.experience_years))

    def to_dict(self) -> Dict[str, object]:
        return {
            "referee_id": self.referee_id,
            "name": self.name,
            "sport_id": self.sport_id,
            "skill": self.skill,
            "experience_years": self.experience_years,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Referee":
        return cls(
            referee_id=str(data["referee_id"]),
            name=str(data["name"]),
            sport_id=str(data["sport_id"]),
            skill=int(data.get("skill", 75)),
            experience_years=int(data.get("experience_years", 6)),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class SportRulebook:
    """Fictional in-world rulebook for a specific team sport."""

    sport_id: str
    title_en: str
    title_fa: str
    edition: str
    max_fouls_before_suspension: int = 5
    video_review_enabled: bool = True
    protest_window_hours: int = 48
    articles: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "sport_id": self.sport_id,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "edition": self.edition,
            "max_fouls_before_suspension": self.max_fouls_before_suspension,
            "video_review_enabled": self.video_review_enabled,
            "protest_window_hours": self.protest_window_hours,
            "articles": list(self.articles),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "SportRulebook":
        return cls(
            sport_id=str(data["sport_id"]),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            edition=str(data["edition"]),
            max_fouls_before_suspension=int(data.get("max_fouls_before_suspension", 5)),
            video_review_enabled=bool(data.get("video_review_enabled", True)),
            protest_window_hours=int(data.get("protest_window_hours", 48)),
            articles=[str(a) for a in data.get("articles", [])],  # type: ignore[union-attr]
        )


@dataclass
class IncidentReview:
    """Foul or officiating incident review record."""

    incident_id: str
    match_id: str
    minute: int
    description: str
    severity: str  # minor | caution | ejection | eligibility
    referee_decision: str  # upheld | overturned | warning | penalty_awarded
    reviewed_by: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "match_id": self.match_id,
            "minute": self.minute,
            "description": self.description,
            "severity": self.severity,
            "referee_decision": self.referee_decision,
            "reviewed_by": self.reviewed_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "IncidentReview":
        return cls(
            incident_id=str(data["incident_id"]),
            match_id=str(data["match_id"]),
            minute=int(data["minute"]),
            description=str(data["description"]),
            severity=str(data["severity"]),
            referee_decision=str(data["referee_decision"]),
            reviewed_by=str(data["reviewed_by"]),
        )


@dataclass
class ResultProtest:
    """Official club protest challenging a match result or incident."""

    protest_id: str
    match_id: str
    filing_club_id: str
    reason: str
    evidence_strength: int  # 1..100
    status: str = "submitted"  # submitted | upheld | dismissed
    ruling_notes: str = ""

    def __post_init__(self) -> None:
        self.evidence_strength = clamp_int(self.evidence_strength, 1, 100)

    def to_dict(self) -> Dict[str, object]:
        return {
            "protest_id": self.protest_id,
            "match_id": self.match_id,
            "filing_club_id": self.filing_club_id,
            "reason": self.reason,
            "evidence_strength": self.evidence_strength,
            "status": self.status,
            "ruling_notes": self.ruling_notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "ResultProtest":
        return cls(
            protest_id=str(data["protest_id"]),
            match_id=str(data["match_id"]),
            filing_club_id=str(data["filing_club_id"]),
            reason=str(data["reason"]),
            evidence_strength=int(data["evidence_strength"]),
            status=str(data.get("status", "submitted")),
            ruling_notes=str(data.get("ruling_notes", "")),
        )


@dataclass
class OfficialMatchReport:
    """Formal post-match record certified by the referee and organizing board."""

    match_id: str
    referee_id: str
    home_club_id: str
    away_club_id: str
    final_home_score: int
    final_away_score: int
    incidents: List[IncidentReview] = field(default_factory=list)
    certified_by_board: bool = True
    notes: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "match_id": self.match_id,
            "referee_id": self.referee_id,
            "home_club_id": self.home_club_id,
            "away_club_id": self.away_club_id,
            "final_home_score": self.final_home_score,
            "final_away_score": self.final_away_score,
            "incidents": [inc.to_dict() for inc in self.incidents],
            "certified_by_board": self.certified_by_board,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "OfficialMatchReport":
        return cls(
            match_id=str(data["match_id"]),
            referee_id=str(data["referee_id"]),
            home_club_id=str(data["home_club_id"]),
            away_club_id=str(data["away_club_id"]),
            final_home_score=int(data["final_home_score"]),
            final_away_score=int(data["final_away_score"]),
            incidents=[IncidentReview.from_dict(i) for i in data.get("incidents", [])],  # type: ignore[union-attr]
            certified_by_board=bool(data.get("certified_by_board", True)),
            notes=str(data.get("notes", "")),
        )


class OrganizingBoard:
    """Fictional governing board managing rulebooks, referees, protests, and match reports."""

    def __init__(self, board_name: str = "Paradise Sporting Confederation") -> None:
        self.board_name = board_name
        self.rulebooks: Dict[str, SportRulebook] = {}
        self.referees: Dict[str, Referee] = {}
        self.protests: Dict[str, ResultProtest] = {}
        self.reports: Dict[str, OfficialMatchReport] = {}

    def register_rulebook(self, rulebook: SportRulebook) -> None:
        self.rulebooks[rulebook.sport_id] = rulebook

    def register_referee(self, referee: Referee) -> None:
        self.referees[referee.referee_id] = referee

    def get_rulebook(self, sport_id: str) -> SportRulebook:
        if sport_id not in self.rulebooks:
            return SportRulebook(
                sport_id=sport_id,
                title_en=f"Paradise Standard Rules — {sport_id.replace('_', ' ').title()}",
                title_fa=f"آیین‌نامه استاندارد پارادایس — {sport_id}",
                edition="2026-Fictional-v1",
                articles=[
                    "Article 1: All clubs must adhere to fair play and respectful competition.",
                    "Article 2: Match results require certification by the assigned referee.",
                    "Article 3: Protests must be submitted within the official review window.",
                ],
            )
        return self.rulebooks[sport_id]

    def file_protest(self, protest: ResultProtest) -> ResultProtest:
        self.protests[protest.protest_id] = protest
        return protest

    def adjudicate_protest(
        self,
        protest_id: str,
        referee_skill: Optional[int] = None,
    ) -> ResultProtest:
        """Deterministically evaluate a result protest based on evidence strength vs referee skill."""
        protest = self.protests[protest_id]
        report = self.reports.get(protest.match_id)
        effective_ref_skill = referee_skill
        if effective_ref_skill is None and report and report.referee_id in self.referees:
            effective_ref_skill = self.referees[report.referee_id].skill
        if effective_ref_skill is None:
            effective_ref_skill = 75

        threshold = max(55, int(effective_ref_skill * 0.85))
        if protest.evidence_strength >= threshold:
            protest.status = "upheld"
            protest.ruling_notes = (
                f"Protest upheld by {self.board_name}: evidence ({protest.evidence_strength}) "
                f"met threshold ({threshold})."
            )
            if report:
                report.notes = f"{report.notes} | Protest {protest_id} upheld.".strip(" |")
        else:
            protest.status = "dismissed"
            protest.ruling_notes = (
                f"Protest dismissed by {self.board_name}: evidence ({protest.evidence_strength}) "
                f"below threshold ({threshold})."
            )
        return protest

    def record_official_report(self, report: OfficialMatchReport) -> None:
        self.reports[report.match_id] = report

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "board_name": self.board_name,
            "rulebooks": {sid: rb.to_dict() for sid, rb in sorted(self.rulebooks.items())},
            "referees": {rid: r.to_dict() for rid, r in sorted(self.referees.items())},
            "protests": {pid: p.to_dict() for pid, p in sorted(self.protests.items())},
            "reports": {mid: rep.to_dict() for mid, rep in sorted(self.reports.items())},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "OrganizingBoard":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Unsupported OrganizingBoard schema_version")
        board = cls(board_name=str(data.get("board_name", "Paradise Sporting Confederation")))
        for sid, rb_data in data.get("rulebooks", {}).items():  # type: ignore[union-attr]
            board.rulebooks[sid] = SportRulebook.from_dict(rb_data)
        for rid, r_data in data.get("referees", {}).items():  # type: ignore[union-attr]
            board.referees[rid] = Referee.from_dict(r_data)
        for pid, p_data in data.get("protests", {}).items():  # type: ignore[union-attr]
            board.protests[pid] = ResultProtest.from_dict(p_data)
        for mid, rep_data in data.get("reports", {}).items():  # type: ignore[union-attr]
            board.reports[mid] = OfficialMatchReport.from_dict(rep_data)
        return board
