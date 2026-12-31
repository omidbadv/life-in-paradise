"""Section D: Fictional Publications & Scientific Events.

Covers fictional scientific & university journals, research papers, review papers,
technical reports, scientific books, conferences, symposia, panels, abstract
peer review workflow, paper archive, researcher profiles, academic track records,
inter-university collaboration links, and scientific awards.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, money_from, money_str

PUBLICATION_TYPES = (
    "research_paper",
    "review_paper",
    "technical_report",
    "scientific_book",
)

EVENT_TYPES = ("conference", "symposium", "panel")


@dataclass
class FictionalJournal:
    """Explicitly fictional scientific or university journal."""

    journal_id: str
    title: str
    field_id: str
    publisher_center_id: str
    is_university_journal: bool = True
    impact_index: Decimal = field(default_factory=lambda: D("1.00"))
    published_ids: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "journal_id": self.journal_id,
            "title": self.title,
            "field_id": self.field_id,
            "publisher_center_id": self.publisher_center_id,
            "is_university_journal": self.is_university_journal,
            "impact_index": money_str(self.impact_index),
            "published_ids": list(self.published_ids),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalJournal":
        return cls(
            journal_id=str(data["journal_id"]),
            title=str(data["title"]),
            field_id=str(data["field_id"]),
            publisher_center_id=str(data["publisher_center_id"]),
            is_university_journal=bool(data.get("is_university_journal", True)),
            impact_index=money_from(data.get("impact_index", "1.00")),
            published_ids=list(data.get("published_ids", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class Publication:
    """Fictional paper, review, technical report, or scientific book."""

    pub_id: str
    title: str
    pub_type: str
    field_id: str
    author_ids: List[str]
    abstract: str
    journal_id: Optional[str] = None
    source_project_id: Optional[str] = None
    peer_review_status: str = "submitted"  # submitted, under_review, accepted, rejected, published
    citations_count: int = 0
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.pub_type not in PUBLICATION_TYPES:
            raise ValueError(f"Invalid pub_type {self.pub_type!r}; expected one of {PUBLICATION_TYPES}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pub_id": self.pub_id,
            "title": self.title,
            "pub_type": self.pub_type,
            "field_id": self.field_id,
            "author_ids": list(self.author_ids),
            "abstract": self.abstract,
            "journal_id": self.journal_id,
            "source_project_id": self.source_project_id,
            "peer_review_status": self.peer_review_status,
            "citations_count": self.citations_count,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Publication":
        return cls(
            pub_id=str(data["pub_id"]),
            title=str(data["title"]),
            pub_type=str(data["pub_type"]),
            field_id=str(data["field_id"]),
            author_ids=list(data.get("author_ids", [])),
            abstract=str(data.get("abstract", "")),
            journal_id=data.get("journal_id"),
            source_project_id=data.get("source_project_id"),
            peer_review_status=str(data.get("peer_review_status", "submitted")),
            citations_count=int(data.get("citations_count", 0)),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class ScientificEvent:
    """Fictional conference, symposium, or panel discussion."""

    event_id: str
    title: str
    event_type: str
    field_id: str
    host_center_ids: List[str]
    presented_pub_ids: List[str] = field(default_factory=list)
    attendee_ids: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.event_type not in EVENT_TYPES:
            raise ValueError(f"Invalid event_type {self.event_type!r}; expected one of {EVENT_TYPES}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "event_type": self.event_type,
            "field_id": self.field_id,
            "host_center_ids": list(self.host_center_ids),
            "presented_pub_ids": list(self.presented_pub_ids),
            "attendee_ids": list(self.attendee_ids),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScientificEvent":
        return cls(
            event_id=str(data["event_id"]),
            title=str(data["title"]),
            event_type=str(data["event_type"]),
            field_id=str(data["field_id"]),
            host_center_ids=list(data.get("host_center_ids", [])),
            presented_pub_ids=list(data.get("presented_pub_ids", [])),
            attendee_ids=list(data.get("attendee_ids", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class ResearcherProfile:
    """Academic track record and publication profile for an in-world researcher."""

    researcher_id: str
    name: str
    affiliation_center_id: str
    field_ids: List[str] = field(default_factory=list)
    publication_ids: List[str] = field(default_factory=list)
    awards: List[str] = field(default_factory=list)
    h_index_fictional: int = 0
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "researcher_id": self.researcher_id,
            "name": self.name,
            "affiliation_center_id": self.affiliation_center_id,
            "field_ids": list(self.field_ids),
            "publication_ids": list(self.publication_ids),
            "awards": list(self.awards),
            "h_index_fictional": self.h_index_fictional,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResearcherProfile":
        return cls(
            researcher_id=str(data["researcher_id"]),
            name=str(data["name"]),
            affiliation_center_id=str(data["affiliation_center_id"]),
            field_ids=list(data.get("field_ids", [])),
            publication_ids=list(data.get("publication_ids", [])),
            awards=list(data.get("awards", [])),
            h_index_fictional=int(data.get("h_index_fictional", 0)),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class ScientificAward:
    award_id: str
    title: str
    recipient_id: str
    field_id: str
    prize_amount: Decimal = field(default_factory=lambda: D("0.00"))
    reason: str = ""
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "award_id": self.award_id,
            "title": self.title,
            "recipient_id": self.recipient_id,
            "field_id": self.field_id,
            "prize_amount": money_str(self.prize_amount),
            "reason": self.reason,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScientificAward":
        return cls(
            award_id=str(data["award_id"]),
            title=str(data["title"]),
            recipient_id=str(data["recipient_id"]),
            field_id=str(data["field_id"]),
            prize_amount=money_from(data.get("prize_amount", "0.00")),
            reason=str(data.get("reason", "")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class PublicationSystem:
    """Manages fictional journals, peer-reviewed papers, events, profiles, and awards."""

    def __init__(self) -> None:
        self.journals: Dict[str, FictionalJournal] = {}
        self.publications: Dict[str, Publication] = {}
        self.events: Dict[str, ScientificEvent] = {}
        self.researchers: Dict[str, ResearcherProfile] = {}
        self.awards: Dict[str, ScientificAward] = {}
        self.paper_archive: List[str] = []

    def register_journal(self, journal: FictionalJournal) -> FictionalJournal:
        self.journals[journal.journal_id] = journal
        return journal

    def register_researcher(self, profile: ResearcherProfile) -> ResearcherProfile:
        self.researchers[profile.researcher_id] = profile
        return profile

    def submit_publication(self, pub: Publication) -> Publication:
        self.publications[pub.pub_id] = pub
        return pub

    def complete_peer_review_and_publish(
        self,
        pub_id: str,
        accepted: bool = True,
    ) -> Publication:
        pub = self.publications[pub_id]
        if not accepted:
            pub.peer_review_status = "rejected"
            return pub
        pub.peer_review_status = "published"
        if pub.journal_id and pub.journal_id in self.journals:
            j = self.journals[pub.journal_id]
            if pub_id not in j.published_ids:
                j.published_ids.append(pub_id)
        if pub_id not in self.paper_archive:
            self.paper_archive.append(pub_id)
        for aid in pub.author_ids:
            if aid in self.researchers:
                rp = self.researchers[aid]
                if pub_id not in rp.publication_ids:
                    rp.publication_ids.append(pub_id)
                    rp.h_index_fictional = min(len(rp.publication_ids), rp.h_index_fictional + 1)
        return pub

    def register_event(self, event: ScientificEvent) -> ScientificEvent:
        self.events[event.event_id] = event
        return event

    def grant_award(self, award: ScientificAward) -> ScientificAward:
        self.awards[award.award_id] = award
        if award.recipient_id in self.researchers:
            rp = self.researchers[award.recipient_id]
            if award.title not in rp.awards:
                rp.awards.append(award.title)
        return award

    def to_dict(self) -> Dict[str, Any]:
        return {
            "journals": {k: v.to_dict() for k, v in self.journals.items()},
            "publications": {k: v.to_dict() for k, v in self.publications.items()},
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "researchers": {k: v.to_dict() for k, v in self.researchers.items()},
            "awards": {k: v.to_dict() for k, v in self.awards.items()},
            "paper_archive": list(self.paper_archive),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublicationSystem":
        sys = cls()
        sys.journals = {k: FictionalJournal.from_dict(v) for k, v in data.get("journals", {}).items()}
        sys.publications = {k: Publication.from_dict(v) for k, v in data.get("publications", {}).items()}
        sys.events = {k: ScientificEvent.from_dict(v) for k, v in data.get("events", {}).items()}
        sys.researchers = {k: ResearcherProfile.from_dict(v) for k, v in data.get("researchers", {}).items()}
        sys.awards = {k: ScientificAward.from_dict(v) for k, v in data.get("awards", {}).items()}
        sys.paper_archive = list(data.get("paper_archive", []))
        return sys
