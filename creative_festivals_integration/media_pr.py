"""Section E — Media & PR: promos, previews, fictional ads, interviews, reviews, news & archive."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .models import LocalizedText, d_to_str, money


VALID_MEDIA_KINDS = {
    "radio_promo",
    "concert_preview",
    "film_preview",
    "theatre_preview",
    "expo_preview",
    "commercial_ad",
    "artist_interview",
    "review",
    "festival_news",
}


@dataclass(slots=True)
class MediaItem:
    """Single media or PR publication tied to an event, festival, or artist."""

    item_id: str
    kind: str
    title: LocalizedText
    body: LocalizedText
    related_id: str
    published_on: str
    channel: str
    sentiment_score: Decimal = Decimal("4.20")
    ad_value: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        if self.kind not in VALID_MEDIA_KINDS:
            raise ValueError(f"Unsupported media kind: {self.kind}")
        self.sentiment_score = money(self.sentiment_score)
        self.ad_value = money(self.ad_value)

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "kind": self.kind,
            "title": self.title.to_dict(),
            "body": self.body.to_dict(),
            "related_id": self.related_id,
            "published_on": self.published_on,
            "channel": self.channel,
            "sentiment_score": d_to_str(self.sentiment_score),
            "ad_value": d_to_str(self.ad_value),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MediaItem":
        return cls(
            item_id=data["item_id"],
            kind=data["kind"],
            title=LocalizedText.from_dict(data["title"]),
            body=LocalizedText.from_dict(data["body"]),
            related_id=data.get("related_id", ""),
            published_on=data.get("published_on", ""),
            channel=data.get("channel", "radio"),
            sentiment_score=money(data.get("sentiment_score", "4.20")),
            ad_value=money(data.get("ad_value", "0.00")),
        )


class MediaPREngine:
    """Manages PR campaigns, reviews, event archive, and media reputation score."""

    def __init__(self) -> None:
        self.items: list[MediaItem] = []
        self.event_archive: list[dict[str, Any]] = []

    def publish(self, item: MediaItem) -> MediaItem:
        self.items.append(item)
        return item

    def archive_event(self, event_id: str, title: LocalizedText, summary: LocalizedText, archived_on: str) -> None:
        self.event_archive.append(
            {
                "event_id": event_id,
                "title": title.to_dict(),
                "summary": summary.to_dict(),
                "archived_on": archived_on,
            }
        )

    def by_kind(self, kind: str) -> list[MediaItem]:
        return [item for item in self.items if item.kind == kind]

    def total_ad_value(self) -> Decimal:
        return money(sum((i.ad_value for i in self.items), Decimal("0.00")))

    def media_reputation_score(self) -> Decimal:
        """Compute aggregate media reputation score on a 0–100 scale."""
        if not self.items:
            return Decimal("50.00")
        avg_sentiment = sum((i.sentiment_score for i in self.items), Decimal("0.00")) / Decimal(len(self.items))
        coverage_bonus = min(Decimal("15.00"), Decimal(len(self.items)) * Decimal("1.50"))
        score = (avg_sentiment / Decimal("5.00")) * Decimal("85.00") + coverage_bonus
        return min(Decimal("100.00"), money(score))

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": [i.to_dict() for i in self.items],
            "event_archive": list(self.event_archive),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MediaPREngine":
        eng = cls()
        eng.items = [MediaItem.from_dict(x) for x in data.get("items", [])]
        eng.event_archive = list(data.get("event_archive", []))
        return eng
