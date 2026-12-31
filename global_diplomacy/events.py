"""Section F: Official Events & Summits — delegations, registrations, resulting agreements, and generated in-world news."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .agreements import AgreementsRegistry, InternationalAgreement
from .common import LocalizedText, SCHEMA_VERSION, utc_now_iso

EVENT_TYPES = (
    "leaders_summit",
    "economic_ministers_meeting",
    "cultural_conference",
    "university_symposium",
    "business_forum",
    "tourism_summit",
    "bilateral_meeting",
    "international_expo",
)


@dataclass
class NewsItem:
    """Generated in-world news bulletin announcing a diplomatic event or agreement."""

    news_id: str
    headline: LocalizedText
    body: LocalizedText
    source_event_id: str | None = None
    published_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "news_id": self.news_id,
            "headline": self.headline.to_dict(),
            "body": self.body.to_dict(),
            "source_event_id": self.source_event_id,
            "published_at": self.published_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NewsItem":
        return cls(
            news_id=str(data["news_id"]),
            headline=LocalizedText.from_dict(data["headline"]),
            body=LocalizedText.from_dict(data["body"]),
            source_event_id=data.get("source_event_id"),
            published_at=str(data.get("published_at", utc_now_iso())),
        )


@dataclass
class DiplomaticEvent:
    """Official summit, conference, meeting, or expo hosted by a country."""

    event_id: str
    event_type: str
    title: LocalizedText
    host_country_id: str
    venue: LocalizedText
    scheduled_time: str
    invited_delegations: list[str] = field(default_factory=list)
    registered_delegations: list[str] = field(default_factory=list)
    registered_participants: list[str] = field(default_factory=list)
    resulting_agreement_ids: list[str] = field(default_factory=list)
    status: str = "scheduled"  # scheduled, live, concluded

    def __post_init__(self) -> None:
        if self.event_type not in EVENT_TYPES:
            raise ValueError(f"Unsupported event_type: {self.event_type}")

    def register_delegation(self, country_id: str, participant_ids: list[str] | None = None) -> None:
        if country_id not in self.invited_delegations:
            self.invited_delegations.append(country_id)
        if country_id not in self.registered_delegations:
            self.registered_delegations.append(country_id)
        for pid in participant_ids or []:
            if pid not in self.registered_participants:
                self.registered_participants.append(pid)

    def conclude_with_agreement(
        self,
        agreement: InternationalAgreement | None = None,
        agreements_registry: AgreementsRegistry | None = None,
    ) -> NewsItem:
        """Mark the event concluded, optionally record a resulting agreement, and generate a news item."""
        self.status = "concluded"
        if agreement is not None:
            if agreements_registry is not None:
                agreements_registry.register(agreement)
            if agreement.agreement_id not in self.resulting_agreement_ids:
                self.resulting_agreement_ids.append(agreement.agreement_id)
            headline = LocalizedText(
                en=f"{self.title.en} concludes with new agreement: {agreement.title.en}",
                fa=f"«{self.title.fa}» با امضای توافق‌نامه جدید پایان یافت: {agreement.title.fa}",
            )
            body = LocalizedText(
                en=(
                    f"Delegations ({', '.join(self.registered_delegations)}) finalized "
                    f"'{agreement.title.en}' at {self.venue.en}."
                ),
                fa=(
                    f"هیئت‌های دیپلماتیک ({'، '.join(self.registered_delegations)}) "
                    f"توافق‌نامه «{agreement.title.fa}» را در {self.venue.fa} نهایی کردند."
                ),
            )
        else:
            headline = LocalizedText(
                en=f"{self.title.en} concludes in {self.venue.en}",
                fa=f"«{self.title.fa}» در {self.venue.fa} به پایان رسید",
            )
            body = LocalizedText(
                en=f"Delegates from {', '.join(self.registered_delegations)} completed formal sessions.",
                fa=f"نمایندگان {'، '.join(self.registered_delegations)} نشست‌های رسمی را به پایان رساندند.",
            )
        return NewsItem(
            news_id=f"news_{self.event_id}",
            headline=headline,
            body=body,
            source_event_id=self.event_id,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "title": self.title.to_dict(),
            "host_country_id": self.host_country_id,
            "venue": self.venue.to_dict(),
            "scheduled_time": self.scheduled_time,
            "invited_delegations": list(self.invited_delegations),
            "registered_delegations": list(self.registered_delegations),
            "registered_participants": list(self.registered_participants),
            "resulting_agreement_ids": list(self.resulting_agreement_ids),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticEvent":
        return cls(
            event_id=str(data["event_id"]),
            event_type=str(data["event_type"]),
            title=LocalizedText.from_dict(data["title"]),
            host_country_id=str(data["host_country_id"]),
            venue=LocalizedText.from_dict(data["venue"]),
            scheduled_time=str(data["scheduled_time"]),
            invited_delegations=[str(x) for x in data.get("invited_delegations", [])],
            registered_delegations=[str(x) for x in data.get("registered_delegations", [])],
            registered_participants=[str(x) for x in data.get("registered_participants", [])],
            resulting_agreement_ids=[str(x) for x in data.get("resulting_agreement_ids", [])],
            status=str(data.get("status", "scheduled")),
        )


class EventsRegistry:
    """Registry managing official events, summits, and generated in-world news."""

    def __init__(self) -> None:
        self.events: dict[str, DiplomaticEvent] = {}
        self.news_feed: list[NewsItem] = []

    def register_event(self, event: DiplomaticEvent) -> None:
        self.events[event.event_id] = event

    def get_event(self, event_id: str) -> DiplomaticEvent:
        if event_id not in self.events:
            raise KeyError(f"Unknown event_id: {event_id}")
        return self.events[event_id]

    def publish_news(self, item: NewsItem) -> None:
        self.news_feed.append(item)

    def conclude_event(
        self,
        event_id: str,
        agreement: InternationalAgreement | None = None,
        agreements_registry: AgreementsRegistry | None = None,
    ) -> NewsItem:
        ev = self.get_event(event_id)
        news = ev.conclude_with_agreement(agreement=agreement, agreements_registry=agreements_registry)
        self.publish_news(news)
        return news

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "events": {eid: e.to_dict() for eid, e in sorted(self.events.items())},
            "news_feed": [n.to_dict() for n in self.news_feed],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EventsRegistry":
        reg = cls()
        for edata in data.get("events", {}).values():
            reg.register_event(DiplomaticEvent.from_dict(edata))
        reg.news_feed = [NewsItem.from_dict(n) for n in data.get("news_feed", [])]
        return reg
