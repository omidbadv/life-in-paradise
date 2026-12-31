"""Section A: Team Sports registry with realistic scoring bounds and rules.

Covers 11 core team sports plus an extensible custom sport registry so
impossible scores cannot occur during match simulation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .core import SCHEMA_VERSION


@dataclass(frozen=True)
class SportDefinition:
    """Metadata and simulation constraints for a single team sport."""

    sport_id: str
    name_en: str
    name_fa: str
    players_on_field: int
    min_squad_size: int
    periods: int
    period_minutes: int
    allows_draw: bool
    scoring_increments: Tuple[int, ...]
    min_score: int
    max_score: int
    typical_avg_score: float
    win_points: int = 3
    draw_points: int = 1
    loss_points: int = 0
    ot_loss_points: int = 0
    positions: Tuple[str, ...] = ("player",)
    weather_sensitive: bool = True

    def is_valid_score(self, score: int) -> bool:
        """Check whether a score is physically possible for this sport."""
        if not isinstance(score, int) or isinstance(score, bool):
            return False
        if score < self.min_score or score > self.max_score:
            return False
        if self.sport_id == "american_football" and score == 1:
            # In gridiron football a standalone team score of 1 is impossible.
            return False
        return True

    def validate_match_score(self, home_score: int, away_score: int) -> bool:
        """Validate both team scores and draw legality."""
        if not (self.is_valid_score(home_score) and self.is_valid_score(away_score)):
            return False
        if not self.allows_draw and home_score == away_score:
            return False
        return True

    def to_dict(self) -> Dict[str, object]:
        return {
            "sport_id": self.sport_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "players_on_field": self.players_on_field,
            "min_squad_size": self.min_squad_size,
            "periods": self.periods,
            "period_minutes": self.period_minutes,
            "allows_draw": self.allows_draw,
            "scoring_increments": list(self.scoring_increments),
            "min_score": self.min_score,
            "max_score": self.max_score,
            "typical_avg_score": self.typical_avg_score,
            "win_points": self.win_points,
            "draw_points": self.draw_points,
            "loss_points": self.loss_points,
            "ot_loss_points": self.ot_loss_points,
            "positions": list(self.positions),
            "weather_sensitive": self.weather_sensitive,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "SportDefinition":
        return cls(
            sport_id=str(data["sport_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            players_on_field=int(data["players_on_field"]),
            min_squad_size=int(data["min_squad_size"]),
            periods=int(data["periods"]),
            period_minutes=int(data["period_minutes"]),
            allows_draw=bool(data["allows_draw"]),
            scoring_increments=tuple(int(x) for x in data["scoring_increments"]),  # type: ignore[union-attr]
            min_score=int(data["min_score"]),
            max_score=int(data["max_score"]),
            typical_avg_score=float(data["typical_avg_score"]),
            win_points=int(data.get("win_points", 3)),
            draw_points=int(data.get("draw_points", 1)),
            loss_points=int(data.get("loss_points", 0)),
            ot_loss_points=int(data.get("ot_loss_points", 0)),
            positions=tuple(str(p) for p in data.get("positions", ("player",))),  # type: ignore[union-attr]
            weather_sensitive=bool(data.get("weather_sensitive", True)),
        )


CORE_SPORTS: Tuple[SportDefinition, ...] = (
    SportDefinition(
        sport_id="football",
        name_en="Football",
        name_fa="فوتبال",
        players_on_field=11,
        min_squad_size=18,
        periods=2,
        period_minutes=45,
        allows_draw=True,
        scoring_increments=(1,),
        min_score=0,
        max_score=12,
        typical_avg_score=1.45,
        win_points=3,
        draw_points=1,
        loss_points=0,
        positions=("GK", "DF", "MF", "FW"),
        weather_sensitive=True,
    ),
    SportDefinition(
        sport_id="futsal",
        name_en="Futsal",
        name_fa="فوتسال",
        players_on_field=5,
        min_squad_size=10,
        periods=2,
        period_minutes=20,
        allows_draw=True,
        scoring_increments=(1,),
        min_score=0,
        max_score=18,
        typical_avg_score=3.2,
        win_points=3,
        draw_points=1,
        loss_points=0,
        positions=("GK", "FIXO", "ALA", "PIVOT"),
        weather_sensitive=False,
    ),
    SportDefinition(
        sport_id="basketball",
        name_en="Basketball",
        name_fa="بسکتبال",
        players_on_field=5,
        min_squad_size=10,
        periods=4,
        period_minutes=10,
        allows_draw=False,
        scoring_increments=(1, 2, 3),
        min_score=35,
        max_score=160,
        typical_avg_score=84.0,
        win_points=2,
        draw_points=0,
        loss_points=1,
        positions=("PG", "SG", "SF", "PF", "C"),
        weather_sensitive=False,
    ),
    SportDefinition(
        sport_id="volleyball",
        name_en="Volleyball",
        name_fa="والیبال",
        players_on_field=6,
        min_squad_size=12,
        periods=5,
        period_minutes=25,
        allows_draw=False,
        scoring_increments=(1,),
        min_score=0,
        max_score=3,  # Sets won (best-of-5)
        typical_avg_score=2.0,
        win_points=3,
        draw_points=0,
        loss_points=0,
        positions=("S", "OH", "MB", "OP", "L"),
        weather_sensitive=False,
    ),
    SportDefinition(
        sport_id="handball",
        name_en="Handball",
        name_fa="هندبال",
        players_on_field=7,
        min_squad_size=12,
        periods=2,
        period_minutes=30,
        allows_draw=True,
        scoring_increments=(1,),
        min_score=10,
        max_score=55,
        typical_avg_score=27.5,
        win_points=2,
        draw_points=1,
        loss_points=0,
        positions=("GK", "LW", "RW", "LB", "CB", "RB", "PV"),
        weather_sensitive=False,
    ),
    SportDefinition(
        sport_id="rugby",
        name_en="Rugby",
        name_fa="راگبی",
        players_on_field=15,
        min_squad_size=22,
        periods=2,
        period_minutes=40,
        allows_draw=True,
        scoring_increments=(2, 3, 5),
        min_score=0,
        max_score=85,
        typical_avg_score=22.0,
        win_points=4,
        draw_points=2,
        loss_points=0,
        positions=("PROP", "HOOK", "LOCK", "FLANK", "SH", "FH", "CTR", "WING", "FB"),
        weather_sensitive=True,
    ),
    SportDefinition(
        sport_id="baseball",
        name_en="Baseball",
        name_fa="بیسبال",
        players_on_field=9,
        min_squad_size=16,
        periods=9,
        period_minutes=18,
        allows_draw=False,
        scoring_increments=(1, 2, 3, 4),
        min_score=0,
        max_score=25,
        typical_avg_score=4.5,
        win_points=2,
        draw_points=0,
        loss_points=0,
        positions=("P", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF"),
        weather_sensitive=True,
    ),
    SportDefinition(
        sport_id="hockey",
        name_en="Hockey",
        name_fa="هاکی",
        players_on_field=6,
        min_squad_size=14,
        periods=3,
        period_minutes=20,
        allows_draw=False,
        scoring_increments=(1,),
        min_score=0,
        max_score=14,
        typical_avg_score=3.1,
        win_points=2,
        draw_points=0,
        loss_points=0,
        ot_loss_points=1,
        positions=("G", "D", "LW", "C", "RW"),
        weather_sensitive=False,
    ),
    SportDefinition(
        sport_id="cricket",
        name_en="Cricket",
        name_fa="کریکت",
        players_on_field=11,
        min_squad_size=15,
        periods=2,
        period_minutes=90,
        allows_draw=True,
        scoring_increments=(1, 2, 3, 4, 6),
        min_score=40,
        max_score=450,
        typical_avg_score=165.0,
        win_points=2,
        draw_points=1,
        loss_points=0,
        positions=("BAT", "BOWL", "AR", "WK"),
        weather_sensitive=True,
    ),
    SportDefinition(
        sport_id="american_football",
        name_en="American Football",
        name_fa="فوتبال آمریکایی",
        players_on_field=11,
        min_squad_size=22,
        periods=4,
        period_minutes=15,
        allows_draw=True,
        scoring_increments=(2, 3, 6, 7),
        min_score=0,
        max_score=70,
        typical_avg_score=22.5,
        win_points=2,
        draw_points=1,
        loss_points=0,
        positions=("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB", "K"),
        weather_sensitive=True,
    ),
    SportDefinition(
        sport_id="water_polo",
        name_en="Water Polo",
        name_fa="واترپلو",
        players_on_field=7,
        min_squad_size=12,
        periods=4,
        period_minutes=8,
        allows_draw=True,
        scoring_increments=(1,),
        min_score=0,
        max_score=28,
        typical_avg_score=9.5,
        win_points=3,
        draw_points=1,
        loss_points=0,
        positions=("GK", "CB", "DR", "CF", "W"),
        weather_sensitive=False,
    ),
)


class SportRegistry:
    """Extensible registry of team sports supporting custom in-world sports."""

    def __init__(self, include_defaults: bool = True) -> None:
        self._sports: Dict[str, SportDefinition] = {}
        if include_defaults:
            for sport in CORE_SPORTS:
                self._sports[sport.sport_id] = sport

    def register(self, sport: SportDefinition) -> None:
        if not sport.sport_id or not sport.sport_id.strip():
            raise ValueError("sport_id must be non-empty")
        if sport.min_score < 0 or sport.max_score < sport.min_score:
            raise ValueError(f"Invalid score bounds for {sport.sport_id}")
        self._sports[sport.sport_id] = sport

    def get(self, sport_id: str) -> SportDefinition:
        if sport_id not in self._sports:
            raise KeyError(f"Unknown sport_id: {sport_id!r}")
        return self._sports[sport_id]

    def has(self, sport_id: str) -> bool:
        return sport_id in self._sports

    def list_sports(self) -> List[SportDefinition]:
        return list(self._sports.values())

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "sports": {sid: sp.to_dict() for sid, sp in sorted(self._sports.items())},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "SportRegistry":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Unsupported SportRegistry schema_version")
        reg = cls(include_defaults=False)
        sports_map = data.get("sports", {})
        if isinstance(sports_map, dict):
            for sid, sp_data in sports_map.items():
                reg.register(SportDefinition.from_dict(sp_data))
        return reg


DEFAULT_SPORT_REGISTRY = SportRegistry(include_defaults=True)
