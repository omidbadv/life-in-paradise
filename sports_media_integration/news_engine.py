"""Section B: Dynamic Sports News Engine with Anti-Misinformation Guard.

Every published news item MUST link to a real recorded event_id inside
world.event_ledger. Fabricated events, unmatched match scores, and duplicate
headlines are strictly rejected.
"""

from __future__ import annotations

from typing import Optional, Set, Tuple

from .models import NewsItem, NewsType, SimulationWorld


class AntiMisinformationError(ValueError):
    """Raised when a news item attempts to publish fabricated or unverified facts."""


class DynamicSportsNewsEngine:
    """Publishes verified bilingual sports news for all 12 NewsType categories."""

    AGENCY_NAME = "Veridian Sports Wire"
    DEFAULT_JOURNALIST = "Leila Ramezani"

    def __init__(self) -> None:
        self._published_keys: Set[Tuple[str, str]] = set()
        self._published_headlines_en: Set[str] = set()

    def sync_existing(self, world: SimulationWorld) -> None:
        """Rebuild duplicate indexes after loading persisted state."""
        self._published_keys = {(n.news_type.value, n.source_event_id) for n in world.news_items}
        self._published_headlines_en = {n.headline_en.strip().lower() for n in world.news_items}

    def publish_from_event(
        self,
        world: SimulationWorld,
        event_id: str,
        headline_en: str,
        headline_fa: str,
        body_en: str,
        body_fa: str,
        expected_news_type: Optional[NewsType] = None,
        claimed_score: Optional[Tuple[int, int]] = None,
        journalist_name: Optional[str] = None,
    ) -> NewsItem:
        if event_id not in world.event_ledger:
            raise AntiMisinformationError(
                f"Rejected unverified news: event_id '{event_id}' not found in simulation event ledger."
            )

        rec = world.event_ledger[event_id]
        ntype = expected_news_type or rec.event_type
        if ntype != rec.event_type:
            raise AntiMisinformationError(
                f"Event type mismatch for '{event_id}': ledger has '{rec.event_type.value}', got '{ntype.value}'."
            )

        # Strict score verification against recorded MatchRecord when claiming match score
        if claimed_score is not None:
            if rec.event_type != NewsType.MATCH_EVENT:
                raise AntiMisinformationError(
                    f"Score claim supplied for non-match event '{event_id}'."
                )
            recorded_home = rec.payload.get("home_score")
            recorded_away = rec.payload.get("away_score")
            if (recorded_home, recorded_away) != claimed_score:
                raise AntiMisinformationError(
                    f"Fabricated score rejected for '{event_id}': claimed {claimed_score}, recorded {(recorded_home, recorded_away)}."
                )

        dedup_key = (ntype.value, event_id)
        if dedup_key in self._published_keys:
            raise AntiMisinformationError(
                f"Duplicate news rejected for ({ntype.value}, {event_id})."
            )
        norm_headline = headline_en.strip().lower()
        if norm_headline in self._published_headlines_en:
            raise AntiMisinformationError(
                f"Duplicate headline rejected: '{headline_en}'."
            )

        item = NewsItem(
            news_id=f"NWS-{len(world.news_items) + 1:05d}",
            news_type=ntype,
            source_event_id=event_id,
            headline_en=headline_en.strip(),
            headline_fa=headline_fa.strip(),
            body_en=body_en.strip(),
            body_fa=body_fa.strip(),
            agency_name=self.AGENCY_NAME,
            journalist_name=journalist_name or self.DEFAULT_JOURNALIST,
            published_date=rec.date,
            verified=True,
        )
        world.news_items.append(item)
        self._published_keys.add(dedup_key)
        self._published_headlines_en.add(norm_headline)
        return item

    def publish_auto_for_event(self, world: SimulationWorld, event_id: str) -> Optional[NewsItem]:
        """Auto-generate a verified bilingual news item directly from a ledger record."""
        if event_id not in world.event_ledger:
            raise AntiMisinformationError(
                f"Cannot auto-publish: event_id '{event_id}' not recorded."
            )
        rec = world.event_ledger[event_id]
        key = (rec.event_type.value, event_id)
        if key in self._published_keys:
            return None

        label_fa = {
            NewsType.TRANSFER: "انتقال",
            NewsType.NEW_CONTRACT: "قرارداد جدید",
            NewsType.STADIUM_OPENING: "افتتاح ورزشگاه",
            NewsType.CHAMPIONSHIP: "قهرمانی",
            NewsType.RECORD: "رکورد جدید",
            NewsType.CLUB_FOUNDING: "تأسیس باشگاه",
            NewsType.COACH_HIRING: "انتصاب سرمربی",
            NewsType.MATCH_EVENT: "گزارش مسابقه",
            NewsType.LEAGUE_TABLE_SHIFT: "تغییر جدول لیگ",
            NewsType.EVENT_WEATHER_CLOSURE: "تعطیلی جوی رویداد",
            NewsType.PRODUCT_LAUNCH: "معرفی محصول ورزشی",
            NewsType.ACADEMY_OPENING: "افتتاح آکادمی",
        }.get(rec.event_type, "خبر ورزشی")

        claimed_score = None
        if rec.event_type == NewsType.MATCH_EVENT and "home_score" in rec.payload and "away_score" in rec.payload:
            claimed_score = (int(rec.payload["home_score"]), int(rec.payload["away_score"]))

        headline_en = f"[{rec.event_type.value.replace('_', ' ').title()}] {rec.summary} ({rec.date})"
        headline_fa = f"[{label_fa}] {rec.summary} ({rec.date})"
        body_en = f"Verified dispatch from event {rec.event_id} on {rec.date}: {rec.summary}."
        body_fa = f"گزارش تأییدشده رویداد {rec.event_id} در تاریخ {rec.date}: {rec.summary}."
        return self.publish_from_event(
            world=world,
            event_id=event_id,
            headline_en=headline_en,
            headline_fa=headline_fa,
            body_en=body_en,
            body_fa=body_fa,
            expected_news_type=rec.event_type,
            claimed_score=claimed_score,
        )

    def publish_all_pending(self, world: SimulationWorld) -> int:
        count = 0
        for eid in list(world.event_ledger.keys()):
            if self.publish_auto_for_event(world, eid) is not None:
                count += 1
        return count
