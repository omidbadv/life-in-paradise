from pathlib import Path

import pytest

from life_in_paradise.systems.media import MediaDataError, MediaNetwork


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def media_network():
    return MediaNetwork(ROOT)


@pytest.fixture
def media(media_network):
    media_network._simulation_events.clear()
    yield media_network
    media_network._simulation_events.clear()


def event(event_id, headline, occurred_at_minute, **overrides):
    value = {
        "event_id": event_id,
        "settlement_id": "city_paradise",
        "category": "public_service",
        "headline_fa": headline,
        "headline_en": f"English: {headline}",
        "occurred_at_minute": occurred_at_minute,
        "verified": True,
    }
    value.update(overrides)
    return value


def test_verified_events_appear_in_local_bulletin(media):
    media.record_simulation_event(event("evt-1", "ایستگاه تازه مترو افتتاح شد", 510))
    bulletin = media.local_news_notice("city_paradise")
    assert "ایستگاه تازه مترو افتتاح شد" in bulletin
    assert "1 رویداد تأییدشده" in bulletin
    assert "روز 1، ساعت 08:30" in bulletin
    assert "دسته: خدمات عمومی" in bulletin
    assert "\n" in bulletin


def test_bulletin_is_local_and_newest_first_across_days(media):
    media.record_simulation_event(event("evt-old", "خبر قدیمی", 1430))
    media.record_simulation_event(event("evt-new", "خبر تازه", 1450))
    bulletin = media.local_news_notice("city_paradise")
    assert bulletin.index("خبر تازه") < bulletin.index("خبر قدیمی")
    assert "روز 2، ساعت 00:10" in bulletin
    other_settlement = next(
        item["id"] for item in media.settlements.values()
        if item["id"] != "city_paradise"
    )
    assert media.local_news_events(other_settlement) == []


def test_unverified_or_unknown_events_are_rejected(media):
    with pytest.raises(MediaDataError):
        media.record_simulation_event(event("evt-1", "خبر تأییدنشده", 540, verified=False))
    with pytest.raises(MediaDataError):
        media.record_simulation_event(
            event("evt-2", "خبر با مکان نامعتبر", 540, settlement_id="missing-place")
        )
    with pytest.raises(MediaDataError):
        media.record_simulation_event(
            event("evt-3", "زمان متنی نامعتبر", "09:00")
        )
    with pytest.raises(MediaDataError):
        media.record_simulation_event(
            event("evt-4", "زمان بولی نامعتبر", True)
        )
    with pytest.raises(MediaDataError):
        media.record_simulation_event(
            event("evt-5", "دسته نامعتبر", 540, category="rumour")
        )
    assert "خبر تأییدشده‌ای" in media.local_news_notice("city_paradise")


def test_event_id_cannot_move_between_settlements(media):
    media.record_simulation_event(event("evt-1", "عنوان اولیه", 540))
    other_settlement = next(
        item["id"] for item in media.settlements.values()
        if item["id"] != "city_paradise"
    )
    with pytest.raises(MediaDataError):
        media.record_simulation_event(
            event("evt-1", "عنوان با مکان متفاوت", 550, settlement_id=other_settlement)
        )


def test_reingesting_event_updates_existing_story(media):
    media.record_simulation_event(event("evt-1", "عنوان اولیه", 540))
    media.record_simulation_event(event("evt-1", "عنوان اصلاح‌شده", 545))
    bulletin = media.local_news_notice("city_paradise")
    assert "عنوان اصلاح‌شده" in bulletin
    assert "عنوان اولیه" not in bulletin


def test_english_bulletin_uses_english_headline_and_clock_label(media):
    media.record_simulation_event(event("evt-en", "خبر فارسی", 1500))
    bulletin = media.local_news_notice("city_paradise", "en")
    assert "English: خبر فارسی" in bulletin
    assert "category: Public services" in bulletin
    assert "Day 2, 01:00" in bulletin


def test_invalid_language_and_settlement_reference_are_reported(media):
    with pytest.raises(MediaDataError):
        media.local_media(None)
    with pytest.raises(MediaDataError):
        media.local_news_notice("city_paradise", "fr")


def test_multiline_headline_is_normalized_for_screen_readers(media):
    media.record_simulation_event(
        event("evt-lines", "  افتتاح مرکز جدید\nخدمات شهری  ", 600)
    )
    lines = media.local_news_notice("city_paradise").splitlines()
    assert len(lines) == 2
    assert "افتتاح مرکز جدید خدمات شهری" in lines[1]
