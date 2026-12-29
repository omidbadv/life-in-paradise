from copy import deepcopy
from pathlib import Path

import pytest

from life_in_paradise.systems.media import MediaDataError, MediaNetwork


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def media():
    return MediaNetwork(ROOT)


def test_national_catalogue_has_radio_and_television(media):
    summary = media.summary()
    assert summary["national_radio"] == 14
    assert summary["national_television"] == 15
    assert len(media.national_channels("radio")) == 14
    assert len(media.national_channels("television")) == 15


def test_local_media_is_scaled_to_settlement_type(media):
    city = media.local_media("city_paradise")
    assert city["radio"]["id"].startswith("local_radio_")
    assert city["television"]["id"].startswith("local_tv_")

    village = next(item for item in media.settlements.values() if item["kind"] == "village")
    local = media.local_media(village["id"])
    assert local["radio"]
    assert local["television"] is None
    assert local["service_model"] == "village_bulletin_relay"


def test_schedule_is_deterministic_and_validates_time(media):
    result = media.schedule_at("radio_news", "07:30")
    assert result["program"] == "صبحگاهی و اخبار"
    with pytest.raises(MediaDataError):
        media.schedule_at("unknown-channel", "07:30")
    with pytest.raises(MediaDataError):
        media.schedule_at("radio_news", "25:00")


def test_local_news_does_not_fabricate_events(media):
    notice = media.local_news_notice("city_paradise")
    assert "خبر تأییدشده‌ای" in notice


def test_english_channel_catalogue_has_translated_focus(media):
    channels = media.national_channels("radio", "en")
    assert all(item["focus"] and item["focus"].isascii() for item in channels)
    assert next(item for item in channels if item["id"] == "radio_news")["focus"] == "News and public information"


def test_schedule_requires_zero_padded_hhmm(media):
    for invalid_time in ("7:30", "07:3", "7:3", "24:00", "12:60", "0730"):
        with pytest.raises(MediaDataError):
            media.schedule_at("radio_news", invalid_time)


def test_invalid_language_and_empty_settlement_reference_are_reported(media):
    with pytest.raises(MediaDataError):
        media.national_channels(language="fr")
    with pytest.raises(MediaDataError):
        media.local_media("")


def test_catalogue_rejects_gaps_in_daily_schedule(media):
    candidate = MediaNetwork.__new__(MediaNetwork)
    candidate.catalogue = deepcopy(media.catalogue)
    candidate.catalogue["schedule"][1]["start"] = "06:01"
    with pytest.raises(MediaDataError):
        candidate._validate_catalogue()


def test_unknown_settlement_tier_is_rejected(media, monkeypatch):
    monkeypatch.setitem(
        media.settlements,
        "unsupported_place",
        {
            "id": "unsupported_place", "name": "مکان آزمایشی",
            "name_en": "Test Place", "kind": "island",
        },
    )
    with pytest.raises(MediaDataError):
        media.local_media("unsupported_place")
