"""Section B: Full Research Project Lifecycle (Strictly Fictional In-World Data).

Supports topic selection, problem definition, team formation (project manager,
advisor, team members), Decimal budgets & grant deduction, schedule/milestones,
resources, stage logging, research activities, deterministic fictional data
generation, simulation-level analysis, report drafting, abstract peer review,
result presentation, archiving, reproducibility metadata, and industry linkage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import hashlib
import random
from typing import Any, Dict, List, Optional

from .core import D, money_from, money_str

LIFECYCLE_STAGES = (
    "topic_selection",
    "problem_definition",
    "team_formation",
    "funding_approved",
    "in_progress",
    "data_collected",
    "analysis_complete",
    "report_drafted",
    "peer_review",
    "presented",
    "archived",
)


@dataclass
class Milestone:
    milestone_id: str
    title: str
    due_day: int
    completed: bool = False
    completion_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "milestone_id": self.milestone_id,
            "title": self.title,
            "due_day": self.due_day,
            "completed": self.completed,
            "completion_notes": self.completion_notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Milestone":
        return cls(
            milestone_id=str(data["milestone_id"]),
            title=str(data["title"]),
            due_day=int(data["due_day"]),
            completed=bool(data.get("completed", False)),
            completion_notes=str(data.get("completion_notes", "")),
        )


@dataclass
class AbstractPeerReview:
    """In-world abstract peer review record (fictional only)."""

    review_id: str
    reviewer_id: str
    score: Decimal  # 0.00 - 10.00
    decision: str  # 'accept', 'minor_revision', 'major_revision', 'reject'
    comments: str = ""
    is_fictional: bool = True

    def __post_init__(self) -> None:
        self.score = D(self.score)
        if self.decision not in ("accept", "minor_revision", "major_revision", "reject"):
            raise ValueError(f"Invalid peer review decision: {self.decision!r}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "review_id": self.review_id,
            "reviewer_id": self.reviewer_id,
            "score": money_str(self.score),
            "decision": self.decision,
            "comments": self.comments,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AbstractPeerReview":
        return cls(
            review_id=str(data["review_id"]),
            reviewer_id=str(data["reviewer_id"]),
            score=money_from(data["score"]),
            decision=str(data["decision"]),
            comments=str(data.get("comments", "")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class ResearchProject:
    """End-to-end fictional research project."""

    project_id: str
    title: str
    topic: str
    problem_statement: str
    field_id: str
    center_id: str
    project_manager_id: str
    advisor_id: Optional[str] = None
    team_member_ids: List[str] = field(default_factory=list)
    stage: str = "topic_selection"
    budget_total: Decimal = field(default_factory=lambda: D("0.00"))
    budget_spent: Decimal = field(default_factory=lambda: D("0.00"))
    grant_ids: List[str] = field(default_factory=list)
    resources: List[str] = field(default_factory=list)
    milestones: List[Milestone] = field(default_factory=list)
    stage_log: List[Dict[str, str]] = field(default_factory=list)
    activities: List[str] = field(default_factory=list)
    fictional_dataset: List[Dict[str, Any]] = field(default_factory=list)
    analysis_summary: Dict[str, Any] = field(default_factory=dict)
    report_draft: str = ""
    abstract_text: str = ""
    peer_reviews: List[AbstractPeerReview] = field(default_factory=list)
    presentation_venue: str = ""
    archived: bool = False
    reproducibility_metadata: Dict[str, str] = field(default_factory=dict)
    industry_partner_id: Optional[str] = None
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if not self.stage_log:
            self.log_stage(self.stage, "Project initialized (fictional in-world research).")

    @property
    def budget_remaining(self) -> Decimal:
        return D(self.budget_total - self.budget_spent)

    def log_stage(self, new_stage: str, note: str = "") -> None:
        if new_stage not in LIFECYCLE_STAGES:
            raise ValueError(f"Unknown lifecycle stage: {new_stage!r}")
        self.stage = new_stage
        self.stage_log.append({"stage": new_stage, "note": note})

    def form_team(
        self,
        advisor_id: Optional[str],
        member_ids: List[str],
    ) -> None:
        if advisor_id:
            self.advisor_id = advisor_id
        for mid in member_ids:
            if mid not in self.team_member_ids and mid != self.project_manager_id:
                self.team_member_ids.append(mid)
        self.log_stage(
            "team_formation",
            f"PM={self.project_manager_id}, advisor={self.advisor_id}, members={len(self.team_member_ids)}",
        )

    def attach_grant(self, grant_id: str, amount: Decimal) -> Decimal:
        amt = D(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Grant amount must be positive.")
        if grant_id not in self.grant_ids:
            self.grant_ids.append(grant_id)
        self.budget_total = D(self.budget_total + amt)
        self.log_stage("funding_approved", f"Grant {grant_id} attached: {money_str(amt)}")
        return self.budget_total

    def spend_budget(self, amount: Decimal, reason: str = "") -> Decimal:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Spend amount cannot be negative.")
        if amt > self.budget_remaining:
            raise ValueError(
                f"Insufficient project budget for '{self.project_id}': "
                f"requested {money_str(amt)}, remaining {money_str(self.budget_remaining)}."
            )
        self.budget_spent = D(self.budget_spent + amt)
        if reason:
            self.activities.append(f"Spend {money_str(amt)}: {reason}")
        return self.budget_remaining

    def add_resource(self, resource_name: str) -> None:
        if resource_name not in self.resources:
            self.resources.append(resource_name)

    def add_milestone(self, milestone_id: str, title: str, due_day: int) -> Milestone:
        ms = Milestone(milestone_id=milestone_id, title=title, due_day=due_day)
        self.milestones.append(ms)
        return ms

    def complete_milestone(self, milestone_id: str, notes: str = "") -> Milestone:
        for ms in self.milestones:
            if ms.milestone_id == milestone_id:
                ms.completed = True
                ms.completion_notes = notes
                self.activities.append(f"Milestone completed: {ms.title}")
                return ms
        raise KeyError(f"Unknown milestone_id: {milestone_id!r}")

    def all_milestones_completed(self) -> bool:
        return bool(self.milestones) and all(m.completed for m in self.milestones)

    def record_activity(self, description: str) -> None:
        self.activities.append(description)
        if self.stage == "funding_approved":
            self.log_stage("in_progress", "Research activities started.")

    def generate_fictional_data(self, sample_size: int = 8, seed: int = 42) -> List[Dict[str, Any]]:
        """Generate deterministic, explicitly fictional simulation observations."""
        if sample_size <= 0:
            raise ValueError("sample_size must be positive.")
        rng = random.Random(seed)
        rows: List[Dict[str, Any]] = []
        for idx in range(1, sample_size + 1):
            control = round(10.0 + rng.uniform(-1.5, 1.5), 3)
            treatment = round(control + rng.uniform(1.2, 4.0), 3)
            rows.append(
                {
                    "trial": idx,
                    "control_unit": control,
                    "fictional_variant_unit": treatment,
                    "delta": round(treatment - control, 3),
                    "is_fictional": True,
                }
            )
        self.fictional_dataset = rows
        self.log_stage("data_collected", f"Generated {sample_size} fictional trials (seed={seed}).")
        return rows

    def run_simulation_analysis(self) -> Dict[str, Any]:
        """Run lightweight simulation-level descriptive analysis on fictional data."""
        if not self.fictional_dataset:
            raise ValueError("No fictional dataset available to analyze.")
        deltas = [Decimal(str(r["delta"])) for r in self.fictional_dataset]
        mean_delta = (sum(deltas) / Decimal(len(deltas))).quantize(Decimal("0.001"))
        min_delta = min(deltas).quantize(Decimal("0.001"))
        max_delta = max(deltas).quantize(Decimal("0.001"))
        digest = hashlib.sha256(
            str(self.fictional_dataset).encode("utf-8")
        ).hexdigest()[:16]
        self.analysis_summary = {
            "n_trials": len(deltas),
            "mean_fictional_delta": str(mean_delta),
            "min_delta": str(min_delta),
            "max_delta": str(max_delta),
            "simulation_verdict": "promising_in_world_signal" if mean_delta > 0 else "inconclusive",
            "is_fictional": True,
        }
        self.reproducibility_metadata = {
            "dataset_checksum_sha256_prefix": digest,
            "protocol_version": "sim-v1.0",
            "environment": "life-in-paradise-stdlib",
            "fictional_only": "true",
        }
        self.log_stage("analysis_complete", f"Simulated mean delta={mean_delta}.")
        return self.analysis_summary

    def draft_report(self, abstract_text: str, report_draft: str) -> None:
        self.abstract_text = abstract_text
        self.report_draft = report_draft
        self.log_stage("report_drafted", "Fictional report and abstract drafted.")

    def submit_peer_review(
        self,
        review_id: str,
        reviewer_id: str,
        score: Decimal,
        decision: str,
        comments: str = "",
    ) -> AbstractPeerReview:
        review = AbstractPeerReview(
            review_id=review_id,
            reviewer_id=reviewer_id,
            score=score,
            decision=decision,
            comments=comments,
        )
        self.peer_reviews.append(review)
        self.log_stage("peer_review", f"Review {review_id}: {decision} ({money_str(review.score)})")
        return review

    def peer_review_passed(self) -> bool:
        return any(r.decision in ("accept", "minor_revision") for r in self.peer_reviews)

    def present_results(self, venue: str) -> None:
        self.presentation_venue = venue
        self.log_stage("presented", f"Presented at {venue} (fictional).")

    def link_industry_partner(self, partner_id: str) -> None:
        self.industry_partner_id = partner_id
        self.activities.append(f"Linked to industry partner: {partner_id}")

    def archive_project(self) -> None:
        self.archived = True
        self.log_stage("archived", "Project archived with reproducibility metadata.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title": self.title,
            "topic": self.topic,
            "problem_statement": self.problem_statement,
            "field_id": self.field_id,
            "center_id": self.center_id,
            "project_manager_id": self.project_manager_id,
            "advisor_id": self.advisor_id,
            "team_member_ids": list(self.team_member_ids),
            "stage": self.stage,
            "budget_total": money_str(self.budget_total),
            "budget_spent": money_str(self.budget_spent),
            "grant_ids": list(self.grant_ids),
            "resources": list(self.resources),
            "milestones": [m.to_dict() for m in self.milestones],
            "stage_log": list(self.stage_log),
            "activities": list(self.activities),
            "fictional_dataset": list(self.fictional_dataset),
            "analysis_summary": dict(self.analysis_summary),
            "report_draft": self.report_draft,
            "abstract_text": self.abstract_text,
            "peer_reviews": [r.to_dict() for r in self.peer_reviews],
            "presentation_venue": self.presentation_venue,
            "archived": self.archived,
            "reproducibility_metadata": dict(self.reproducibility_metadata),
            "industry_partner_id": self.industry_partner_id,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResearchProject":
        proj = cls(
            project_id=str(data["project_id"]),
            title=str(data["title"]),
            topic=str(data["topic"]),
            problem_statement=str(data["problem_statement"]),
            field_id=str(data["field_id"]),
            center_id=str(data["center_id"]),
            project_manager_id=str(data["project_manager_id"]),
            advisor_id=data.get("advisor_id"),
            team_member_ids=list(data.get("team_member_ids", [])),
            stage=str(data.get("stage", "topic_selection")),
            budget_total=money_from(data.get("budget_total", "0.00")),
            budget_spent=money_from(data.get("budget_spent", "0.00")),
            grant_ids=list(data.get("grant_ids", [])),
            resources=list(data.get("resources", [])),
            milestones=[Milestone.from_dict(m) for m in data.get("milestones", [])],
            stage_log=list(data.get("stage_log", [])),
            activities=list(data.get("activities", [])),
            fictional_dataset=list(data.get("fictional_dataset", [])),
            analysis_summary=dict(data.get("analysis_summary", {})),
            report_draft=str(data.get("report_draft", "")),
            abstract_text=str(data.get("abstract_text", "")),
            peer_reviews=[AbstractPeerReview.from_dict(r) for r in data.get("peer_reviews", [])],
            presentation_venue=str(data.get("presentation_venue", "")),
            archived=bool(data.get("archived", False)),
            reproducibility_metadata=dict(data.get("reproducibility_metadata", {})),
            industry_partner_id=data.get("industry_partner_id"),
            is_fictional=bool(data.get("is_fictional", True)),
        )
        return proj


class ResearchManager:
    """Manages all in-world research projects."""

    def __init__(self) -> None:
        self.projects: Dict[str, ResearchProject] = {}

    def create_project(
        self,
        project_id: str,
        title: str,
        topic: str,
        problem_statement: str,
        field_id: str,
        center_id: str,
        project_manager_id: str,
    ) -> ResearchProject:
        if project_id in self.projects:
            raise ValueError(f"Project '{project_id}' already exists.")
        proj = ResearchProject(
            project_id=project_id,
            title=title,
            topic=topic,
            problem_statement=problem_statement,
            field_id=field_id,
            center_id=center_id,
            project_manager_id=project_manager_id,
        )
        self.projects[project_id] = proj
        return proj

    def get(self, project_id: str) -> Optional[ResearchProject]:
        return self.projects.get(project_id)

    def to_dict(self) -> Dict[str, Any]:
        return {pid: p.to_dict() for pid, p in self.projects.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResearchManager":
        mgr = cls()
        for pid, pdata in data.items():
            mgr.projects[pid] = ResearchProject.from_dict(pdata)
        return mgr
