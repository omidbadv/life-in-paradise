"""Text-first national and local media directory and broadcast schedule."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from life_in_paradise.systems.healthcare import load_national_settlements


class MediaDataError(ValueError):
    """Raised when media catalogue data or a channel reference is invalid."""


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MediaDataError(f"Cannot load media catalogue: {path}") from exc
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        raise MediaDataError("Unsupported media catalogue schema")
    return data


def _plain_line(value: str) -> str:
    """Collapse all whitespace so one event headline always stays one output line."""
    return " ".join(value.split())


def _minute_of_day(value: str) -> int:
    if not isinstance(value, str) or re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value) is None:
        raise MediaDataError("Time must use zero-padded 24-hour HH:MM format")
    hour, minute = (int(part) for part in value.split(":"))
    return hour * 60 + minute


class MediaNetwork:
    """Expose national channels and verified local simulation news as plain text."""

    VALID_CATEGORIES = {
        "public_service", "transport", "health", "emergency", "culture",
        "sport", "economy", "weather", "community",
    }
    SUPPORTED_SETTLEMENT_KINDS = {"major_city", "satellite_city", "township", "village"}
    CATEGORY_LABELS = {
        "public_service": ("خدمات عمومی", "Public services"),
        "transport": ("حمل‌ونقل", "Transport"),
        "health": ("سلامت", "Health"),
        "emergency": ("امداد و وضعیت اضطراری", "Emergency response"),
        "culture": ("فرهنگ و هنر", "Culture and arts"),
        "sport": ("ورزش", "Sports"),
        "economy": ("اقتصاد", "Economy"),
        "weather": ("آب‌وهوا", "Weather"),
        "community": ("رویدادهای اجتماعی", "Community"),
    }

    def __init__(self, repository_root: str | Path) -> None:
        self.repository_root = Path(repository_root).expanduser().resolve()
        self.catalogue = _load_json(self.repository_root / "data/world/media_network.json")
        self._validate_catalogue()
        self.settlements = {
            item["id"]: item
            for item in load_national_settlements(self.repository_root)
        }
        unsupported_kinds = {
            item.get("kind") for item in self.settlements.values()
            if item.get("kind") not in self.SUPPORTED_SETTLEMENT_KINDS
        }
        if unsupported_kinds:
            raise MediaDataError(f"Unsupported settlement kinds in national atlas: {sorted(map(str, unsupported_kinds))}")
        self.channels = {
            channel["id"]: channel
            for channel in (
                self.catalogue["national_radio"]
                + self.catalogue["national_television"]
            )
        }
        self._simulation_events: dict[str, dict[str, Any]] = {}
        if len(self.channels) != len(self.catalogue["national_radio"]) + len(self.catalogue["national_television"]):
            raise MediaDataError("National channel IDs must be unique")

    def _validate_catalogue(self) -> None:
        """Reject incomplete channel records and gaps or overlaps in the daily schedule."""
        radio = self.catalogue.get("national_radio")
        television = self.catalogue.get("national_television")
        schedule = self.catalogue.get("schedule")
        if not isinstance(radio, list) or not isinstance(television, list) or not isinstance(schedule, list):
            raise MediaDataError("Media catalogue must contain radio, television and schedule lists")
        if not radio or not television or not schedule:
            raise MediaDataError("Media catalogue lists cannot be empty")

        seen_ids: set[str] = set()
        for expected_kind, collection in (("radio", radio), ("television", television)):
            for channel in collection:
                required = ("id", "name_fa", "name_en", "focus", "focus_en", "kind", "scope")
                if not isinstance(channel, dict) or any(
                    not isinstance(channel.get(key), str) or not channel[key].strip()
                    for key in required
                ):
                    raise MediaDataError(f"Invalid {expected_kind} channel record in media catalogue")
                if channel["kind"] != expected_kind or channel["scope"] != "national":
                    raise MediaDataError(f"Invalid type or scope for channel {channel['id']}")
                if channel["id"] in seen_ids:
                    raise MediaDataError(f"Duplicate national channel ID: {channel['id']}")
                seen_ids.add(channel["id"])

        expected_start = 0
        for slot in schedule:
            if not isinstance(slot, dict) or any(
                not isinstance(slot.get(key), str) or not slot[key].strip()
                for key in ("start", "end", "program_fa", "program_en", "genre")
            ):
                raise MediaDataError("Invalid programme slot in media catalogue")
            start = _minute_of_day(slot["start"])
            end = _minute_of_day(slot["end"])
            if start != expected_start or end < start:
                raise MediaDataError("Programme schedule contains a gap, overlap or reversed interval")
            expected_start = end + 1
        if expected_start != 1440:
            raise MediaDataError("Programme schedule must cover the complete 24-hour day")

    @staticmethod
    def _validate_language(language: str) -> None:
        if not isinstance(language, str) or language not in {"fa", "en"}:
            raise MediaDataError("Language must be 'fa' or 'en'")

    def summary(self) -> dict[str, int]:
        """Return counts without materialising a second local-station registry."""
        counts = {"major_city": 0, "satellite_city": 0, "township": 0, "village": 0}
        for settlement in self.settlements.values():
            kind = settlement.get("kind")
            if kind in counts:
                counts[kind] += 1
        return {
            "national_radio": len(self.catalogue["national_radio"]),
            "national_television": len(self.catalogue["national_television"]),
            "settlements": len(self.settlements),
            "local_radio": sum(counts.values()),
            "local_television": counts["major_city"] + counts["satellite_city"],
        }

    def national_channels(self, kind: str | None = None, language: str = "fa") -> list[dict[str, str]]:
        """List national channels, optionally filtered by radio or television."""
        self._validate_language(language)
        if kind is not None and (not isinstance(kind, str) or kind not in {"radio", "television"}):
            raise MediaDataError("Channel type must be radio or television")
        result = [
            item for item in self.channels.values()
            if kind is None or item["kind"] == kind
        ]
        name_key = "name_fa" if language == "fa" else "name_en"
        return [
            {
                "id": item["id"],
                "name": item[name_key],
                "kind": item["kind"],
                "focus": item["focus" if language == "fa" else "focus_en"],
            }
            for item in result
        ]

    def local_media(self, settlement_reference: str, language: str = "fa") -> dict[str, Any]:
        """Return local media appropriate to a mapped settlement's hierarchy."""
        self._validate_language(language)
        if not isinstance(settlement_reference, str) or not settlement_reference.strip():
            raise MediaDataError("Settlement reference must be a non-empty ID or name")
        key = settlement_reference.strip()
        settlement = self.settlements.get(key)
        if settlement is None:
            folded = key.casefold()
            matches = [
                item for item in self.settlements.values()
                if item.get("name", "").casefold() == folded
                or item.get("name_en", "").casefold() == folded
            ]
            if len(matches) != 1:
                if matches:
                    raise MediaDataError(f"Settlement name is ambiguous; use its ID: {key}")
                raise MediaDataError(f"Unknown settlement: {key}")
            settlement = matches[0]

        name = settlement.get("name") if language == "fa" else settlement.get("name_en", settlement.get("name"))
        kind = settlement.get("kind")
        if kind not in self.SUPPORTED_SETTLEMENT_KINDS:
            raise MediaDataError(f"Unsupported settlement kind for media coverage: {kind}")
        radio = {
            "id": f"local_radio_{settlement['id']}",
            "name": f"رادیو {name}" if language == "fa" else f"{name} Radio",
            "focus": "اخبار و خدمات محلی" if language == "fa" else "Local news and services",
        }
        television = None
        if kind in {"major_city", "satellite_city"}:
            television = {
                "id": f"local_tv_{settlement['id']}",
                "name": f"تلویزیون {name}" if language == "fa" else f"{name} Television",
                "focus": "خبر، فرهنگ و رویدادهای محلی" if language == "fa" else "Local news, culture and events",
            }
        return {
            "settlement": {"id": settlement["id"], "name": name, "kind": kind},
            "radio": radio,
            "television": television,
            "service_model": (
                "full_local_station" if kind == "major_city"
                else "city_station" if kind == "satellite_city"
                else "community_radio" if kind == "township"
                else "village_bulletin_relay"
            ),
        }

    def schedule_at(self, channel_id: str, time: str, language: str = "fa") -> dict[str, str]:
        """Resolve the current scheduled programme for a national channel."""
        self._validate_language(language)
        if not isinstance(channel_id, str) or not channel_id.strip():
            raise MediaDataError("Channel ID must be a non-empty string")
        channel = self.channels.get(channel_id)
        if channel is None:
            raise MediaDataError(f"Unknown national channel: {channel_id}")
        minute = _minute_of_day(time)
        for slot in self.catalogue["schedule"]:
            if _minute_of_day(slot["start"]) <= minute <= _minute_of_day(slot["end"]):
                return {
                    "channel": channel["name_fa"] if language == "fa" else channel["name_en"],
                    "time": time,
                    "program": slot["program_fa"] if language == "fa" else slot["program_en"],
                    "genre": slot["genre"],
                }
        raise MediaDataError(f"No programme slot covers {time}")

    def record_simulation_event(self, event: dict[str, Any]) -> None:
        """Ingest a verified event using the simulation clock's elapsed-minute value.

        Required fields: event_id, settlement_id, category, headline_fa,
        headline_en, occurred_at_minute. The trusted simulation producer must
        set verified=True. The minute value is absolute within the current simulation timeline,
        so ordering remains correct across in-world day boundaries.
        """
        if not isinstance(event, dict):
            raise MediaDataError("Simulation event must be a dictionary")
        text_fields = ("event_id", "settlement_id", "category", "headline_fa", "headline_en")
        missing = [
            key for key in text_fields
            if not isinstance(event.get(key), str) or not event[key].strip()
        ]
        if missing:
            raise MediaDataError(f"Simulation event is missing required fields: {', '.join(missing)}")
        occurred_at_minute = event.get("occurred_at_minute")
        if isinstance(occurred_at_minute, bool) or not isinstance(occurred_at_minute, int) or occurred_at_minute < 0:
            raise MediaDataError("occurred_at_minute must be a non-negative integer")
        if event.get("verified") is not True:
            raise MediaDataError("Only verified simulation events can enter a news bulletin")

        event_id = event["event_id"].strip()
        settlement_id = event["settlement_id"].strip()
        category = event["category"].strip()
        if settlement_id not in self.settlements:
            raise MediaDataError(f"Unknown event settlement: {settlement_id}")
        if category not in self.VALID_CATEGORIES:
            raise MediaDataError(f"Unsupported simulation event category: {category}")
        existing = self._simulation_events.get(event_id)
        if existing is not None and existing["settlement_id"] != settlement_id:
            raise MediaDataError("An existing event ID cannot be reassigned to another settlement")

        self._simulation_events[event_id] = {
            "event_id": event_id,
            "settlement_id": settlement_id,
            "category": category,
            "headline_fa": _plain_line(event["headline_fa"]),
            "headline_en": _plain_line(event["headline_en"]),
            "occurred_at_minute": occurred_at_minute,
        }

    def local_news_events(self, settlement_reference: str, language: str = "fa") -> list[dict[str, Any]]:
        """Return verified event headlines for one settlement, newest first."""
        self._validate_language(language)
        local = self.local_media(settlement_reference, language)
        settlement_id = local["settlement"]["id"]
        headline_key = "headline_fa" if language == "fa" else "headline_en"
        events = [
            event for event in self._simulation_events.values()
            if event["settlement_id"] == settlement_id
        ]
        events.sort(
            key=lambda item: (item["occurred_at_minute"], item["event_id"]),
            reverse=True,
        )
        results: list[dict[str, Any]] = []
        for event in events:
            day = event["occurred_at_minute"] // 1440 + 1
            hour, minute = divmod(event["occurred_at_minute"] % 1440, 60)
            time = f"{hour:02d}:{minute:02d}"
            occurred_at = f"روز {day}، ساعت {time}" if language == "fa" else f"Day {day}, {time}"
            results.append({
                "event_id": event["event_id"],
                "category": event["category"],
                "headline": event[headline_key],
                "occurred_at": occurred_at,
                "occurred_at_minute": event["occurred_at_minute"],
            })
        return results

    def local_news_notice(self, settlement_reference: str, language: str = "fa") -> str:
        """Render a local bulletin from verified events without inventing news."""
        self._validate_language(language)
        local = self.local_media(settlement_reference, language)
        events = self.local_news_events(settlement_reference, language)
        if language == "fa":
            if not events:
                return (
                    f"برای {local['settlement']['name']} خدمت رسانه‌ای محلی در فهرست شبکه تعریف شده است. "
                    "بولتن‌های محلی از رویدادهای تأییدشدهٔ شبیه‌سازی ساخته می‌شوند؛ "
                    "در حال حاضر خبر تأییدشده‌ای برای اعلام وجود ندارد."
                )
            lines = [f"بولتن خبری {local['settlement']['name']}؛ {len(events)} رویداد تأییدشده:"]
            lines.extend(
                f"{index}. {item['headline']}؛ دسته: {self.CATEGORY_LABELS[item['category']][0]}؛ زمان ثبت: {item['occurred_at']}."
                for index, item in enumerate(events, start=1)
            )
            return "\n".join(lines)
        if not events:
            return (
                f"A local media service is listed for {local['settlement']['name']}. "
                "Bulletins use verified simulation events; there are currently no verified events to announce."
            )
        lines = [f"{local['settlement']['name']} news bulletin; {len(events)} verified events:"]
        lines.extend(
            f"{index}. {item['headline']} (category: {self.CATEGORY_LABELS[item['category']][1]}; recorded: {item['occurred_at']})."
            for index, item in enumerate(events, start=1)
        )
        return "\n".join(lines)
