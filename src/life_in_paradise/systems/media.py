"""Text-first national and local media directory and broadcast schedule."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from life_in_paradise.systems.healthcare import load_national_settlements


class MediaDataError(ValueError):
    """Raised when media catalogue data or a channel reference is invalid."""


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise MediaDataError(f"Cannot load media catalogue: {path}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise MediaDataError("Unsupported media catalogue schema")
    return data


def _minute_of_day(value: str) -> int:
    try:
        hour_text, minute_text = value.split(":", 1)
        hour, minute = int(hour_text), int(minute_text)
    except (AttributeError, TypeError, ValueError) as exc:
        raise MediaDataError("Time must use 24-hour HH:MM format") from exc
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise MediaDataError("Time must use 24-hour HH:MM format")
    return hour * 60 + minute


class MediaNetwork:
    """Expose national channels and verified local simulation news as plain text."""

    def __init__(self, repository_root: str | Path) -> None:
        self.repository_root = Path(repository_root).expanduser().resolve()
        self.catalogue = _load_json(self.repository_root / "data/world/media_network.json")
        self.settlements = {
            item["id"]: item
            for item in load_national_settlements(self.repository_root)
        }
        self.channels = {
            channel["id"]: channel
            for channel in (
                self.catalogue["national_radio"]
                + self.catalogue["national_television"]
            )
        }
        self._simulation_events: dict[str, dict[str, str]] = {}
        if len(self.channels) != len(self.catalogue["national_radio"]) + len(self.catalogue["national_television"]):
            raise MediaDataError("National channel IDs must be unique")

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
        if kind not in {None, "radio", "television"}:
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
                "focus": item.get("focus" if language == "fa" else "focus_en", item["focus"]),
            }
            for item in result
        ]

    def local_media(self, settlement_reference: str, language: str = "fa") -> dict[str, Any]:
        """Return local media appropriate to a mapped settlement's hierarchy."""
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
        kind = settlement.get("kind", "village")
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
        """Ingest a verified world event for newsroom use.

        Required fields: event_id, settlement_id, category, headline_fa,
        headline_en, occurred_at. The simulation event producer must set
        verified=True; unverified events are deliberately rejected.
        """
        if not isinstance(event, dict):
            raise MediaDataError("Simulation event must be a dictionary")
        required = ("event_id", "settlement_id", "category", "headline_fa", "headline_en", "occurred_at")
        missing = [key for key in required if not isinstance(event.get(key), str) or not event[key].strip()]
        if missing:
            raise MediaDataError(f"Simulation event is missing required fields: {', '.join(missing)}")
        if event.get("verified") is not True:
            raise MediaDataError("Only verified simulation events can enter a news bulletin")
        if event["settlement_id"] not in self.settlements:
            raise MediaDataError(f"Unknown event settlement: {event['settlement_id']}")
        if event["category"].strip() not in {"public_service", "transport", "health", "emergency", "culture", "sport", "economy", "weather", "community"}:
            raise MediaDataError(f"Unsupported simulation event category: {event['category']}")
        self._simulation_events[event["event_id"].strip()] = {
            key: event[key].strip() if isinstance(event[key], str) else event[key]
            for key in required
        }

    def local_news_events(self, settlement_reference: str, language: str = "fa") -> list[dict[str, str]]:
        """Return verified event headlines for one settlement, newest first."""
        local = self.local_media(settlement_reference, language)
        settlement_id = local["settlement"]["id"]
        headline_key = "headline_fa" if language == "fa" else "headline_en"
        events = [
            event for event in self._simulation_events.values()
            if event["settlement_id"] == settlement_id
        ]
        events.sort(key=lambda item: (item["occurred_at"], item["event_id"]), reverse=True)
        return [
            {
                "event_id": event["event_id"],
                "category": event["category"],
                "headline": event[headline_key],
                "occurred_at": event["occurred_at"],
            }
            for event in events
        ]

    def local_news_notice(self, settlement_reference: str, language: str = "fa") -> str:
        """Render a local bulletin from verified events without inventing news."""
        local = self.local_media(settlement_reference, language)
        events = self.local_news_events(settlement_reference, language)
        if language == "fa":
            if not events:
                return (
                    f"رسانهٔ محلی {local['settlement']['name']} فعال است. "
                    "بولتن‌های محلی از رویدادهای تأییدشدهٔ شبیه‌سازی ساخته می‌شوند؛ "
                    "در حال حاضر خبر تأییدشده‌ای برای اعلام وجود ندارد."
                )
            lines = [f"بولتن خبری {local['settlement']['name']}؛ {len(events)} رویداد تأییدشده:"]
            lines.extend(
                f"{index}. {item['headline']}؛ دسته: {item['category']}؛ زمان ثبت: {item['occurred_at']}."
                for index, item in enumerate(events, start=1)
            )
            return "\\n".join(lines)
        if not events:
            return (
                f"Local media for {local['settlement']['name']} is available. "
                "Bulletins use verified simulation events; there are currently no verified events to announce."
            )
        lines = [f"{local['settlement']['name']} news bulletin; {len(events)} verified events:"]
        lines.extend(
            f"{index}. {item['headline']} (category: {item['category']}; recorded: {item['occurred_at']})."
            for index, item in enumerate(events, start=1)
        )
        return "\\n".join(lines)
