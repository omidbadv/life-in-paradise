"""Section C: League System, 9 Competition Tiers, Scheduler, Standings, Promotion/Relegation & Archive.

All competitions, leagues, cups, and clubs are strictly fictional / in-world.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .clubs import Club
from .core import (
    SCHEMA_VERSION,
    DefaultStadiumVenueAdapter,
    IntegrationQAEventHook,
    StadiumVenueAdapter,
    to_decimal,
)
from .fans import FanEcosystem
from .match_engine import MatchConditions, MatchEngine, MatchResult
from .officiating import OrganizingBoard, Referee
from .sports_types import DEFAULT_SPORT_REGISTRY, SportRegistry

# All 9 required competition tier types
COMPETITION_TYPES: Tuple[str, ...] = (
    "pro_league",
    "second_division",
    "regional_league",
    "youth_league",
    "womens_league",
    "knockout_tournament",
    "domestic_cup",
    "super_cup",
    "international_championship",
)


@dataclass
class Fixture:
    """Single scheduled match in a round-robin or knockout competition."""

    match_id: str
    round_number: int
    home_club_id: str
    away_club_id: str
    played: bool = False
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    knockout: bool = False
    seed: int = 1000

    def to_dict(self) -> Dict[str, object]:
        return {
            "match_id": self.match_id,
            "round_number": self.round_number,
            "home_club_id": self.home_club_id,
            "away_club_id": self.away_club_id,
            "played": self.played,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "knockout": self.knockout,
            "seed": self.seed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Fixture":
        return cls(
            match_id=str(data["match_id"]),
            round_number=int(data["round_number"]),
            home_club_id=str(data["home_club_id"]),
            away_club_id=str(data["away_club_id"]),
            played=bool(data.get("played", False)),
            home_score=int(data["home_score"]) if data.get("home_score") is not None else None,
            away_score=int(data["away_score"]) if data.get("away_score") is not None else None,
            knockout=bool(data.get("knockout", False)),
            seed=int(data.get("seed", 1000)),
        )


@dataclass
class StandingRow:
    """League table row with tiebreaker metrics."""

    club_id: str
    club_name: str
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    ot_lost: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against

    def to_dict(self) -> Dict[str, object]:
        return {
            "club_id": self.club_id,
            "club_name": self.club_name,
            "played": self.played,
            "won": self.won,
            "drawn": self.drawn,
            "lost": self.lost,
            "ot_lost": self.ot_lost,
            "goals_for": self.goals_for,
            "goals_against": self.goals_against,
            "goal_difference": self.goal_difference,
            "points": self.points,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "StandingRow":
        return cls(
            club_id=str(data["club_id"]),
            club_name=str(data["club_name"]),
            played=int(data.get("played", 0)),
            won=int(data.get("won", 0)),
            drawn=int(data.get("drawn", 0)),
            lost=int(data.get("lost", 0)),
            ot_lost=int(data.get("ot_lost", 0)),
            goals_for=int(data.get("goals_for", 0)),
            goals_against=int(data.get("goals_against", 0)),
            points=int(data.get("points", 0)),
        )


@dataclass
class ArchivedSeason:
    """Immutable historical snapshot of a completed competition season."""

    season_id: str
    competition_id: str
    competition_name: str
    champion_club_id: str
    runner_up_club_id: Optional[str]
    standings: List[Dict[str, object]]
    matches_played: int
    promoted_club_ids: List[str] = field(default_factory=list)
    relegated_club_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "season_id": self.season_id,
            "competition_id": self.competition_id,
            "competition_name": self.competition_name,
            "champion_club_id": self.champion_club_id,
            "runner_up_club_id": self.runner_up_club_id,
            "standings": self.standings,
            "matches_played": self.matches_played,
            "promoted_club_ids": list(self.promoted_club_ids),
            "relegated_club_ids": list(self.relegated_club_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "ArchivedSeason":
        return cls(
            season_id=str(data["season_id"]),
            competition_id=str(data["competition_id"]),
            competition_name=str(data["competition_name"]),
            champion_club_id=str(data["champion_club_id"]),
            runner_up_club_id=str(data["runner_up_club_id"]) if data.get("runner_up_club_id") else None,
            standings=list(data.get("standings", [])),  # type: ignore[arg-type]
            matches_played=int(data.get("matches_played", 0)),
            promoted_club_ids=[str(x) for x in data.get("promoted_club_ids", [])],  # type: ignore[union-attr]
            relegated_club_ids=[str(x) for x in data.get("relegated_club_ids", [])],  # type: ignore[union-attr]
        )


class Competition:
    """Professional league, division, cup, or championship with scheduling & standings."""

    def __init__(
        self,
        competition_id: str,
        name: str,
        name_fa: str,
        sport_id: str,
        competition_type: str,
        season_id: str,
        tier: int = 1,
        promotion_spots: int = 0,
        relegation_spots: int = 0,
    ) -> None:
        if competition_type not in COMPETITION_TYPES:
            raise ValueError(f"Unsupported competition_type: {competition_type!r}")
        self.competition_id = competition_id
        self.name = name
        self.name_fa = name_fa
        self.sport_id = sport_id
        self.competition_type = competition_type
        self.season_id = season_id
        self.tier = int(tier)
        self.promotion_spots = max(0, int(promotion_spots))
        self.relegation_spots = max(0, int(relegation_spots))
        self.participating_club_ids: List[str] = []
        self.fixtures: List[Fixture] = []
        self.standings: Dict[str, StandingRow] = {}
        self.results_log: List[Dict[str, object]] = []
        self.archive: List[ArchivedSeason] = []

    def add_club(self, club: Club) -> None:
        if club.club_id not in self.participating_club_ids:
            self.participating_club_ids.append(club.club_id)
            self.standings[club.club_id] = StandingRow(club_id=club.club_id, club_name=club.name)

    def generate_round_robin_schedule(self, double_round: bool = True, base_seed: int = 2026) -> List[Fixture]:
        """Generate a balanced circle-method round-robin fixture schedule."""
        teams = list(self.participating_club_ids)
        if len(teams) < 2:
            raise ValueError("Need at least 2 clubs to generate a schedule")
        if len(teams) % 2 == 1:
            teams.append("__BYE__")

        n = len(teams)
        rounds = n - 1
        half = n // 2
        rotation = list(teams)
        fixtures: List[Fixture] = []
        match_counter = 1

        for r in range(rounds):
            for i in range(half):
                home = rotation[i]
                away = rotation[n - 1 - i]
                if home == "__BYE__" or away == "__BYE__":
                    continue
                if r % 2 == 1:
                    home, away = away, home
                fixtures.append(
                    Fixture(
                        match_id=f"{self.competition_id}_{self.season_id}_M{match_counter:03d}",
                        round_number=r + 1,
                        home_club_id=home,
                        away_club_id=away,
                        knockout=False,
                        seed=base_seed + match_counter * 17,
                    )
                )
                match_counter += 1
            rotation = [rotation[0]] + [rotation[-1]] + rotation[1:-1]

        if double_round:
            first_leg = list(fixtures)
            for fx in first_leg:
                fixtures.append(
                    Fixture(
                        match_id=f"{self.competition_id}_{self.season_id}_M{match_counter:03d}",
                        round_number=fx.round_number + rounds,
                        home_club_id=fx.away_club_id,
                        away_club_id=fx.home_club_id,
                        knockout=False,
                        seed=base_seed + match_counter * 17,
                    )
                )
                match_counter += 1

        self.fixtures = fixtures
        return fixtures

    def generate_knockout_bracket(self, base_seed: int = 5000) -> List[Fixture]:
        """Generate first-round single-elimination knockout pairings."""
        teams = list(self.participating_club_ids)
        if len(teams) < 2:
            raise ValueError("Need at least 2 clubs for a knockout bracket")
        fixtures: List[Fixture] = []
        for idx in range(0, len(teams) - 1, 2):
            fixtures.append(
                Fixture(
                    match_id=f"{self.competition_id}_{self.season_id}_KO{idx // 2 + 1:02d}",
                    round_number=1,
                    home_club_id=teams[idx],
                    away_club_id=teams[idx + 1],
                    knockout=True,
                    seed=base_seed + (idx + 1) * 31,
                )
            )
        self.fixtures = fixtures
        return fixtures

    def simulate_season(
        self,
        clubs_by_id: Dict[str, Club],
        match_engine: Optional[MatchEngine] = None,
        organizing_board: Optional[OrganizingBoard] = None,
        fan_ecosystem: Optional[FanEcosystem] = None,
        venue_adapter: Optional[StadiumVenueAdapter] = None,
        qa_hook: Optional[IntegrationQAEventHook] = None,
        sport_registry: Optional[SportRegistry] = None,
        locale: str = "en",
    ) -> List[MatchResult]:
        """Simulate all unplayed fixtures deterministically and update standings & economics."""
        engine = match_engine or MatchEngine(sport_registry or DEFAULT_SPORT_REGISTRY)
        board = organizing_board or OrganizingBoard()
        fans = fan_ecosystem or FanEcosystem()
        venues = venue_adapter or DefaultStadiumVenueAdapter()
        reg = sport_registry or DEFAULT_SPORT_REGISTRY
        sport = reg.get(self.sport_id)

        results: List[MatchResult] = []
        weather_cycle = ("clear", "clear", "rain", "wind", "clear", "hot")
        ref_pool = [r for r in board.referees.values() if r.sport_id == self.sport_id]

        for idx, fx in enumerate(self.fixtures):
            if fx.played:
                continue
            home = clubs_by_id[fx.home_club_id]
            away = clubs_by_id[fx.away_club_id]
            weather = "indoor" if not sport.weather_sensitive else weather_cycle[idx % len(weather_cycle)]
            ref = ref_pool[idx % len(ref_pool)] if ref_pool else None

            res = engine.simulate_match(
                match_id=fx.match_id,
                home_club=home,
                away_club=away,
                seed=fx.seed,
                referee=ref,
                conditions=MatchConditions(weather=weather, knockout_must_decide=fx.knockout),
                locale=locale,
                update_player_stats=True,
            )

            fx.played = True
            fx.home_score = res.home_score
            fx.away_score = res.away_score
            results.append(res)

            self._apply_result_to_standings(home, away, res, sport)
            board.record_official_report(res.official_report)
            econ = fans.simulate_matchday_economics(home, away, venues)

            # Gentle reputation adjustment after match
            if res.home_score > res.away_score:
                home.adjust_reputation(0.8)
                away.adjust_reputation(-0.3)
            elif res.away_score > res.home_score:
                away.adjust_reputation(1.0)
                home.adjust_reputation(-0.4)

            # Periodic recovery for squad freshness
            if (idx + 1) % max(1, len(self.participating_club_ids) // 2) == 0:
                for cid in self.participating_club_ids:
                    for pl in clubs_by_id[cid].active_players():
                        pl.recover_fitness(6)

            self.results_log.append(
                {
                    "match_id": fx.match_id,
                    "round": fx.round_number,
                    "home_club_id": home.club_id,
                    "away_club_id": away.club_id,
                    "home_score": res.home_score,
                    "away_score": res.away_score,
                    "seed": fx.seed,
                    "attendance": econ["total_attendance"],
                    "ticket_revenue": econ["ticket_revenue"],
                }
            )
            if qa_hook is not None:
                qa_hook.emit(
                    "match_completed",
                    {
                        "competition_id": self.competition_id,
                        "match_id": fx.match_id,
                        "score": f"{res.home_score}-{res.away_score}",
                    },
                )

        return results

    def simulate_knockout_tournament(
        self,
        clubs_by_id: Dict[str, Club],
        match_engine: Optional[MatchEngine] = None,
        organizing_board: Optional[OrganizingBoard] = None,
        base_seed: int = 7000,
    ) -> Dict[str, object]:
        """Run a full single-elimination knockout cup to a single champion."""
        engine = match_engine or MatchEngine()
        board = organizing_board or OrganizingBoard()
        contenders = list(self.participating_club_ids)
        if len(contenders) < 2:
            raise ValueError("Knockout tournament requires at least 2 clubs")

        round_num = 1
        all_results: List[Dict[str, object]] = []
        counter = 1
        while len(contenders) > 1:
            next_round: List[str] = []
            for i in range(0, len(contenders), 2):
                if i + 1 >= len(contenders):
                    next_round.append(contenders[i])
                    continue
                home = clubs_by_id[contenders[i]]
                away = clubs_by_id[contenders[i + 1]]
                res = engine.simulate_match(
                    match_id=f"{self.competition_id}_{self.season_id}_R{round_num}_M{counter:02d}",
                    home_club=home,
                    away_club=away,
                    seed=base_seed + counter * 29,
                    conditions=MatchConditions(knockout_must_decide=True),
                    update_player_stats=False,
                )
                board.record_official_report(res.official_report)
                winner_id = res.winner_club_id or home.club_id
                next_round.append(winner_id)
                all_results.append(
                    {
                        "round": round_num,
                        "match_id": res.match_id,
                        "home": home.club_id,
                        "away": away.club_id,
                        "score": f"{res.home_score}-{res.away_score}",
                        "winner": winner_id,
                    }
                )
                counter += 1
            contenders = next_round
            round_num += 1

        champion_id = contenders[0]
        return {
            "competition_id": self.competition_id,
            "competition_type": self.competition_type,
            "champion_club_id": champion_id,
            "matches": all_results,
        }

    def _apply_result_to_standings(
        self, home: Club, away: Club, res: MatchResult, sport: object
    ) -> None:
        hrow = self.standings.setdefault(home.club_id, StandingRow(club_id=home.club_id, club_name=home.name))
        arow = self.standings.setdefault(away.club_id, StandingRow(club_id=away.club_id, club_name=away.name))
        hrow.played += 1
        arow.played += 1
        hrow.goals_for += res.home_score
        hrow.goals_against += res.away_score
        arow.goals_for += res.away_score
        arow.goals_against += res.home_score

        win_pts = getattr(sport, "win_points", 3)
        draw_pts = getattr(sport, "draw_points", 1)
        loss_pts = getattr(sport, "loss_points", 0)
        ot_loss_pts = getattr(sport, "ot_loss_points", 0)

        if res.home_score > res.away_score:
            hrow.won += 1
            hrow.points += win_pts
            if res.went_to_overtime and ot_loss_pts > 0:
                arow.ot_lost += 1
                arow.points += ot_loss_pts
            else:
                arow.lost += 1
                arow.points += loss_pts
        elif res.away_score > res.home_score:
            arow.won += 1
            arow.points += win_pts
            if res.went_to_overtime and ot_loss_pts > 0:
                hrow.ot_lost += 1
                hrow.points += ot_loss_pts
            else:
                hrow.lost += 1
                hrow.points += loss_pts
        else:
            hrow.drawn += 1
            arow.drawn += 1
            hrow.points += draw_pts
            arow.points += draw_pts

    def get_standings_table(self) -> List[StandingRow]:
        """Return standings sorted by Points, Goal Difference, Goals For, Club Name."""
        rows = list(self.standings.values())
        rows.sort(key=lambda r: (-r.points, -r.goal_difference, -r.goals_for, r.club_name))
        return rows

    def archive_season(
        self,
        promoted_club_ids: Optional[List[str]] = None,
        relegated_club_ids: Optional[List[str]] = None,
    ) -> ArchivedSeason:
        table = self.get_standings_table()
        champion = table[0].club_id if table else ""
        runner_up = table[1].club_id if len(table) > 1 else None
        snapshot = ArchivedSeason(
            season_id=self.season_id,
            competition_id=self.competition_id,
            competition_name=self.name,
            champion_club_id=champion,
            runner_up_club_id=runner_up,
            standings=[row.to_dict() for row in table],
            matches_played=len(self.results_log),
            promoted_club_ids=list(promoted_club_ids or []),
            relegated_club_ids=list(relegated_club_ids or []),
        )
        self.archive.append(snapshot)
        return snapshot

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "competition_id": self.competition_id,
            "name": self.name,
            "name_fa": self.name_fa,
            "sport_id": self.sport_id,
            "competition_type": self.competition_type,
            "season_id": self.season_id,
            "tier": self.tier,
            "promotion_spots": self.promotion_spots,
            "relegation_spots": self.relegation_spots,
            "participating_club_ids": list(self.participating_club_ids),
            "fixtures": [fx.to_dict() for fx in self.fixtures],
            "standings": {cid: row.to_dict() for cid, row in sorted(self.standings.items())},
            "results_log": list(self.results_log),
            "archive": [a.to_dict() for a in self.archive],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Competition":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Unsupported Competition schema_version")
        comp = cls(
            competition_id=str(data["competition_id"]),
            name=str(data["name"]),
            name_fa=str(data.get("name_fa", data["name"])),
            sport_id=str(data["sport_id"]),
            competition_type=str(data["competition_type"]),
            season_id=str(data["season_id"]),
            tier=int(data.get("tier", 1)),
            promotion_spots=int(data.get("promotion_spots", 0)),
            relegation_spots=int(data.get("relegation_spots", 0)),
        )
        comp.participating_club_ids = [str(x) for x in data.get("participating_club_ids", [])]  # type: ignore[union-attr]
        comp.fixtures = [Fixture.from_dict(fx) for fx in data.get("fixtures", [])]  # type: ignore[union-attr]
        comp.standings = {
            cid: StandingRow.from_dict(row) for cid, row in data.get("standings", {}).items()  # type: ignore[union-attr]
        }
        comp.results_log = list(data.get("results_log", []))  # type: ignore[arg-type]
        comp.archive = [ArchivedSeason.from_dict(a) for a in data.get("archive", [])]  # type: ignore[union-attr]
        return comp


def apply_promotion_relegation(
    upper_league: Competition,
    lower_league: Competition,
    clubs_by_id: Dict[str, Club],
    spots: int = 2,
) -> Tuple[List[str], List[str]]:
    """Swap bottom `spots` clubs of upper_league with top `spots` clubs of lower_league."""
    upper_table = upper_league.get_standings_table()
    lower_table = lower_league.get_standings_table()
    count = min(int(spots), len(upper_table), len(lower_table))
    if count <= 0:
        return [], []

    relegated = [row.club_id for row in upper_table[-count:]]
    promoted = [row.club_id for row in lower_table[:count]]

    upper_keep = [cid for cid in upper_league.participating_club_ids if cid not in relegated]
    lower_keep = [cid for cid in lower_league.participating_club_ids if cid not in promoted]

    upper_league.participating_club_ids = upper_keep + promoted
    lower_league.participating_club_ids = lower_keep + relegated

    for cid in promoted:
        if cid in clubs_by_id:
            clubs_by_id[cid].add_history(f"Promoted from {lower_league.name} to {upper_league.name} ({upper_league.season_id})")
    for cid in relegated:
        if cid in clubs_by_id:
            clubs_by_id[cid].add_history(f"Relegated from {upper_league.name} to {lower_league.name} ({upper_league.season_id})")

    return promoted, relegated
