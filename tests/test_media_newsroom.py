from pathlib import Path

import pytest

from life_in_paradise.systems.media import MediaDataError, MediaNetwork


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def media():
    return MediaNetwork(ROOT)


def event(event_id, headline, occurred_at, **overrides):
    value = {
        "event_id": event_id,
        "settlement_id": "city_paradise",
        "category": "public_service",
        "headline_fa": headline,
        "headline_en": f"English: {headline}",
        "occurred_at": occurred_at,
        "verified": True,
    }
    value.update(overrides)
    return value


def test_verified_events_appear_in_local_bulletin(media):
    media.record_simulation_event(event("evt-1", "ایستگاه تازه مترو افتتاح شد", "08:30"))
    bulletin = media.local_news_notice("city_paradise")
    assert "ایستگاه تازه مترو افتتاح شد" in bulletin
    assert "1 رویداد تأییدشده" in bulletin
    assert "\n" not in bulletin


def test_bulletin_is_local_and_newest_first(media):
    media.record_simulation_event(event("evt-old", "خبر قدیمی", "07:00"))
    media.record_simulation_event(event("evt-new", "خبر تازه", "09:00"))
    bulletin = media.local_news_notice("city_paradise")
    assert bulletin.index("خبر تازه") < bulletin.index("خبر قدیمی")
    other_settlement = next(item["id"] for item in media.settlements.values() if item["id"] != "city_paradise")\n    assert media.local_news_events(other_settlement) == []


def test_unverified_or_unknown_events_are_rejected(media):
    with pytest.raises(MediaDataError):
        media.record_simulation_event(event("evt-1", "خبر تأییدنشده", "09:00", verified=False))
    with pytest.raises(MediaDataError):
        media.record_simulation_event(event("evt-2", "خبر با مکان نامعتبر", "09:00", settlement_id="missing-place"))
    assert "خبر تأییدشده‌ای" in media.local_news_notice("city_paradise")


def test_reingesting_event_updates_existing_story(media):
    media.record_simulation_event(event("evt-1", "عنوان اولیه", "09:00"))
    media.record_simulation_event(event("evt-1", "عنوان اصلاح‌شده", "09:05"))
    bulletin = media.local_news_notice("city_paradise")
    assert "عنوان اصلاح‌شده" in bulletin
    assert "عنوان اولیه" not in bulletin
