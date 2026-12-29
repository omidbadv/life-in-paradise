"""JSON save/load serialization with schema_version = 1 for mission_gen."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Union

from .models import SCHEMA_VERSION, DailyMissionBoard, Mission, StoryArc
from .tracker import MissionTracker


def dumps_mission(mission: Mission, indent: int = 2) -> str:
    payload = mission.to_dict()
    payload["schema_version"] = SCHEMA_VERSION
    return json.dumps(payload, ensure_ascii=False, indent=indent)


def loads_mission(raw_json: str) -> Mission:
    return Mission.from_dict(json.loads(raw_json))


def save_mission(mission: Mission, path: Union[str, Path]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps_mission(mission), encoding="utf-8")
    return target


def load_mission(path: Union[str, Path]) -> Mission:
    return loads_mission(Path(path).read_text(encoding="utf-8"))


def save_story_arc(arc: StoryArc, path: Union[str, Path]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(arc.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_story_arc(path: Union[str, Path]) -> StoryArc:
    return StoryArc.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def save_daily_board(board: DailyMissionBoard, path: Union[str, Path]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(board.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_daily_board(path: Union[str, Path]) -> DailyMissionBoard:
    return DailyMissionBoard.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def save_tracker(tracker: MissionTracker, path: Union[str, Path]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(tracker.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_tracker(path: Union[str, Path]) -> MissionTracker:
    return MissionTracker.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
