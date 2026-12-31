"""Section F: Esports.

Competitive teams, pro NPC players (is_blind=False), coach, team manager, league,
seasonal tournaments, tournament arena, sponsors (Decimal), player contracts (Decimal),
prize pools (Decimal), specialized esports media, and team revenue (Decimal).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .core import Character, D, d_from_str, d_to_str


@dataclass
class ProPlayer(Character):
    """Competitive esports NPC player (sighted by default: is_blind=False)."""

    handle: str = ""
    role: str = "flex"
    rating: int = 75
    contract_monthly: Decimal = field(default_factory=lambda: D("3200.00"))
    contract_months: int = 12

    def __post_init__(self) -> None:
        self.contract_monthly = D(self.contract_monthly)

    def total_contract_value(self) -> Decimal:
        return D(self.contract_monthly * Decimal(self.contract_months))

    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update(
            {
                "handle": self.handle,
                "role": self.role,
                "rating": self.rating,
                "contract_monthly": d_to_str(self.contract_monthly),
                "contract_months": self.contract_months,
            }
        )
        return base

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProPlayer":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            accessibility_notes=data.get("accessibility_notes", ""),
            handle=data.get("handle", ""),
            role=data.get("role", "flex"),
            rating=int(data.get("rating", 75)),
            contract_monthly=d_from_str(data.get("contract_monthly", "3200.00")),
            contract_months=int(data.get("contract_months", 12)),
        )


@dataclass
class SponsorDeal:
    """Decimal sponsorship contract for an esports team or tournament."""

    sponsor_name: str
    amount: Decimal
    season: str = "2026-Spring"

    def __post_init__(self) -> None:
        self.amount = D(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sponsor_name": self.sponsor_name,
            "amount": d_to_str(self.amount),
            "season": self.season,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SponsorDeal":
        return cls(
            sponsor_name=data["sponsor_name"],
            amount=d_from_str(data["amount"]),
            season=data.get("season", "2026-Spring"),
        )


@dataclass
class EsportsTeam:
    """Competitive esports organization."""

    team_id: str
    name: str
    coach_name: str
    manager_name: str
    players: List[ProPlayer] = field(default_factory=list)
    sponsors: List[SponsorDeal] = field(default_factory=list)
    prize_winnings: Decimal = field(default_factory=lambda: D("0.00"))
    wins: int = 0
    losses: int = 0
    media_mentions: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.prize_winnings = D(self.prize_winnings)

    def add_sponsor(self, sponsor: SponsorDeal) -> None:
        self.sponsors.append(sponsor)

    def total_sponsorship_revenue(self) -> Decimal:
        total = Decimal("0.00")
        for sp in self.sponsors:
            total += sp.amount
        return D(total)

    def total_team_revenue(self) -> Decimal:
        return D(self.total_sponsorship_revenue() + self.prize_winnings)

    def monthly_player_payroll(self) -> Decimal:
        total = Decimal("0.00")
        for player in self.players:
            total += player.contract_monthly
        return D(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "name": self.name,
            "coach_name": self.coach_name,
            "manager_name": self.manager_name,
            "players": [p.to_dict() for p in self.players],
            "sponsors": [s.to_dict() for s in self.sponsors],
            "prize_winnings": d_to_str(self.prize_winnings),
            "wins": self.wins,
            "losses": self.losses,
            "media_mentions": list(self.media_mentions),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EsportsTeam":
        return cls(
            team_id=data["team_id"],
            name=data["name"],
            coach_name=data["coach_name"],
            manager_name=data["manager_name"],
            players=[ProPlayer.from_dict(p) for p in data.get("players", [])],
            sponsors=[SponsorDeal.from_dict(s) for s in data.get("sponsors", [])],
            prize_winnings=d_from_str(data.get("prize_winnings", "0.00")),
            wins=int(data.get("wins", 0)),
            losses=int(data.get("losses", 0)),
            media_mentions=list(data.get("media_mentions", [])),
        )


@dataclass
class TournamentMatch:
    """Result of an esports league or seasonal tournament match."""

    match_id: str
    season: str
    arena_name: str
    team_a_id: str
    team_b_id: str
    winner_id: str
    score: str
    media_headline: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "match_id": self.match_id,
            "season": self.season,
            "arena_name": self.arena_name,
            "team_a_id": self.team_a_id,
            "team_b_id": self.team_b_id,
            "winner_id": self.winner_id,
            "score": self.score,
            "media_headline": self.media_headline,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TournamentMatch":
        return cls(**data)


@dataclass
class EsportsLeague:
    """Esports league with seasonal tournaments, arena, prize pool, and specialized media."""

    league_id: str
    name: str
    game_title: str
    arena_name: str
    media_outlet: str
    prize_pool: Decimal
    teams: Dict[str, EsportsTeam] = field(default_factory=dict)
    matches: List[TournamentMatch] = field(default_factory=list)
    league_sponsors: List[SponsorDeal] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.prize_pool = D(self.prize_pool)

    def register_team(self, team: EsportsTeam) -> None:
        self.teams[team.team_id] = team

    def play_match(
        self,
        match_id: str,
        season: str,
        team_a_id: str,
        team_b_id: str,
        winner_id: str,
        score: str,
        prize_award: Decimal = Decimal("0.00"),
    ) -> TournamentMatch:
        if winner_id not in (team_a_id, team_b_id):
            raise ValueError("Winner must be one of the competing teams.")
        loser_id = team_b_id if winner_id == team_a_id else team_a_id
        winner = self.teams[winner_id]
        loser = self.teams[loser_id]
        winner.wins += 1
        loser.losses += 1
        award = D(prize_award)
        if award > Decimal("0.00"):
            winner.prize_winnings = D(winner.prize_winnings + award)
        headline = (
            f"{self.media_outlet}: {winner.name} defeats {loser.name} ({score}) "
            f"at {self.arena_name}"
        )
        winner.media_mentions.append(headline)
        loser.media_mentions.append(headline)
        match = TournamentMatch(
            match_id=match_id,
            season=season,
            arena_name=self.arena_name,
            team_a_id=team_a_id,
            team_b_id=team_b_id,
            winner_id=winner_id,
            score=score,
            media_headline=headline,
        )
        self.matches.append(match)
        return match

    def standings(self) -> List[Dict[str, Any]]:
        ordered = sorted(
            self.teams.values(),
            key=lambda team: (team.wins, team.prize_winnings, -team.losses),
            reverse=True,
        )
        return [
            {
                "rank": idx,
                "team_id": team.team_id,
                "name": team.name,
                "wins": team.wins,
                "losses": team.losses,
                "prize_winnings": d_to_str(team.prize_winnings),
                "total_revenue": d_to_str(team.total_team_revenue()),
            }
            for idx, team in enumerate(ordered, start=1)
        ]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "league_id": self.league_id,
            "name": self.name,
            "game_title": self.game_title,
            "arena_name": self.arena_name,
            "media_outlet": self.media_outlet,
            "prize_pool": d_to_str(self.prize_pool),
            "teams": {tid: team.to_dict() for tid, team in self.teams.items()},
            "matches": [m.to_dict() for m in self.matches],
            "league_sponsors": [s.to_dict() for s in self.league_sponsors],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EsportsLeague":
        return cls(
            league_id=data["league_id"],
            name=data["name"],
            game_title=data["game_title"],
            arena_name=data["arena_name"],
            media_outlet=data["media_outlet"],
            prize_pool=d_from_str(data["prize_pool"]),
            teams={tid: EsportsTeam.from_dict(t) for tid, t in data.get("teams", {}).items()},
            matches=[TournamentMatch.from_dict(m) for m in data.get("matches", [])],
            league_sponsors=[SponsorDeal.from_dict(s) for s in data.get("league_sponsors", [])],
        )
