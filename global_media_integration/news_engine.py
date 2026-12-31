"""Section B: Grounded World News Engine with strict anti-hallucination guard.

Only verified simulation events present in the AuthoritativeEventLog may be
turned into published NewsArticles. Attempts to publish news for missing or
unverified event IDs raise HallucinatedNewsError and are logged as blocked.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .media import InternationalMediaNetwork, NewsArticle
from .models import (
    AuthoritativeEventLog,
    BilingualText,
    HallucinatedNewsError,
    VerifiedSimulationEvent,
)

SUPPORTED_NEWS_EVENT_TYPES = frozenset(
    {
        "factory_opening",
        "trade_deal",
        "university_opening",
        "international_conference",
        "tech_expo",
        "city_expansion",
        "foreign_company_entry",
        "commodity_price_change",
        "tourism_event",
        "sports_event",
        "cultural_event",
        "science_achievement",
        "environmental_project",
        "international_event",
        "migration_wave",
    }
)

_EVENT_CATEGORY_MAP = {
    "factory_opening": "economic",
    "trade_deal": "trade",
    "university_opening": "science",
    "international_conference": "general",
    "tech_expo": "science",
    "city_expansion": "economic",
    "foreign_company_entry": "trade",
    "commodity_price_change": "economic",
    "tourism_event": "tourism",
    "sports_event": "sports",
    "cultural_event": "cultural",
    "science_achievement": "science",
    "environmental_project": "science",
    "international_event": "general",
    "migration_wave": "tourism",
}

_HEADLINE_TEMPLATES: dict[str, tuple[str, str]] = {
    "factory_opening": ("New factory opens in {city}, {country}", "افتتاح کارخانه جدید در {city}، {country}"),
    "trade_deal": ("Trade deal signed involving {country}", "امضای توافق‌نامه تجاری با مشارکت {country}"),
    "university_opening": ("New university opens in {city}", "افتتاح دانشگاه جدید در {city}"),
    "international_conference": ("International conference convenes in {city}", "برگزاری کنفرانس بین‌المللی در {city}"),
    "tech_expo": ("World tech expo opens in {city}", "گشایش نمایشگاه جهانی فناوری در {city}"),
    "city_expansion": ("City expansion phase launched in {city}", "آغاز فاز توسعه شهری در {city}"),
    "foreign_company_entry": ("Foreign company enters {country} market", "ورود شرکت خارجی به بازار {country}"),
    "commodity_price_change": ("Commodity price shift reported in {country}", "تغییر قیمت کالا در {country} گزارش شد"),
    "tourism_event": ("Tourism milestone recorded in {city}", "رکورد گردشگری در {city} ثبت شد"),
    "sports_event": ("International sports event hosted in {city}", "میزبانی رویداد ورزشی بین‌المللی در {city}"),
    "cultural_event": ("Cultural festival celebrated in {city}", "برگزاری جشنواره فرهنگی در {city}"),
    "science_achievement": ("Science achievement announced in {country}", "اعلام دستاورد علمی در {country}"),
    "environmental_project": ("Environmental project launched in {city}", "آغاز پروژه محیط‌زیستی در {city}"),
    "international_event": ("International event hosted in {city}, {country}", "میزبانی رویداد بین‌المللی در {city}، {country}"),
    "migration_wave": ("International workforce arrival in {city}", "ورود نیروی کار بین‌المللی به {city}"),
}


@dataclass
class BlockedAttempt:
    event_id: str
    reason: str
    outlet_id: str


class GroundedWorldNewsEngine:
    """Generates news strictly from verified authoritative simulation events."""

    def __init__(
        self,
        event_log: AuthoritativeEventLog,
        media_network: InternationalMediaNetwork,
        default_outlet_id: str = "OUT-GWN-01",
    ) -> None:
        self.event_log = event_log
        self.media_network = media_network
        self.default_outlet_id = default_outlet_id
        self._published_event_ids: set[str] = set()
        self.blocked_attempts: list[BlockedAttempt] = []
        self._counter = 0

    def publish_from_event_id(
        self,
        event_id: str,
        *,
        outlet_id: str | None = None,
    ) -> NewsArticle:
        """Anti-hallucination gate: blocks any event_id not verified in event_log."""
        target_outlet = outlet_id or self.default_outlet_id
        event = self.event_log.get(event_id)
        if event is None or not event.verified:
            reason = f"Blocked hallucinated news for non-existent or unverified event_id={event_id!r}"
            self.blocked_attempts.append(BlockedAttempt(event_id=event_id, reason=reason, outlet_id=target_outlet))
            raise HallucinatedNewsError(reason)

        if event.event_type not in SUPPORTED_NEWS_EVENT_TYPES:
            reason = f"Unsupported news event_type={event.event_type!r} for event_id={event_id!r}"
            self.blocked_attempts.append(BlockedAttempt(event_id=event_id, reason=reason, outlet_id=target_outlet))
            raise HallucinatedNewsError(reason)

        return self._create_article(event, outlet_id=target_outlet)

    def _create_article(self, event: VerifiedSimulationEvent, *, outlet_id: str) -> NewsArticle:
        self._counter += 1
        article_id = f"NEWS-{event.tick:04d}-{self._counter:04d}"
        en_tpl, fa_tpl = _HEADLINE_TEMPLATES[event.event_type]
        headline = BilingualText(
            en=en_tpl.format(city=event.city, country=event.country_code),
            fa=fa_tpl.format(city=event.city, country=event.country_code),
        )
        metrics_text = ", ".join(f"{k}={v}" for k, v in sorted(event.metrics.items()))
        en_body = event.summary.en or f"Verified event {event.event_id} occurred in {event.city}, {event.country_code}."
        fa_body = event.summary.fa or f"رویداد تاییدشده {event.event_id} در {event.city}، {event.country_code} رخ داد."
        if metrics_text:
            en_body = f"{en_body} ({metrics_text})"
            fa_body = f"{fa_body} ({metrics_text})"

        article = NewsArticle(
            article_id=article_id,
            source_event_id=event.event_id,
            outlet_id=outlet_id,
            category=_EVENT_CATEGORY_MAP[event.event_type],
            country_code=event.country_code,
            city=event.city,
            published_at=event.timestamp,
            tick=event.tick,
            headline=headline,
            body=BilingualText(en=en_body, fa=fa_body),
            languages=["en", "fa"],
            listenable_transcript=True,
            verified_grounded=True,
        )
        self.media_network.archive_article(article)
        self._published_event_ids.add(event.event_id)
        return article

    def process_new_events(self, *, outlet_id: str | None = None) -> list[NewsArticle]:
        """Publish news for all un-published verified events currently in the authoritative log."""
        created: list[NewsArticle] = []
        for event in self.event_log.list_all():
            if event.event_id in self._published_event_ids:
                continue
            if event.event_type in SUPPORTED_NEWS_EVENT_TYPES and event.verified:
                created.append(self.publish_from_event_id(event.event_id, outlet_id=outlet_id))
        return created

    def stats(self) -> dict[str, Any]:
        return {
            "published_articles": len(self.media_network.archive),
            "unique_verified_events_covered": len(self._published_event_ids),
            "blocked_hallucination_attempts": len(self.blocked_attempts),
        }
