"""Section D: Deterministic Seeded Match Simulation Engine.

Factors team strength, player skill, physical fitness, home advantage, and
weather/fatigue conditions while guaranteeing realistic sport-specific scoring
bounds (zero impossible scores). Produces bilingual fa/en aria-live commentary
ready for screen readers (NVDA) without forcing any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Dict, List, Optional, Tuple

from .clubs import Club
from .core import clamp_float, clamp_int, make_aria_event
from .officiating import IncidentReview, OfficialMatchReport, Referee
from .sports_types import DEFAULT_SPORT_REGISTRY, SportDefinition, SportRegistry


@dataclass
class MatchConditions:
    """Environmental and fatigue conditions affecting match simulation."""

    weather: str = "clear"  # clear | rain | snow | wind | hot | indoor
    home_advantage: float = 4.5
    fatigue_factor: float = 1.0  # 0.7 (very fatigued) .. 1.0 (fresh)
    knockout_must_decide: bool = False

    def weather_penalty(self, sport: SportDefinition) -> float:
        if not sport.weather_sensitive or self.weather in ("clear", "indoor"):
            return 1.0
        penalties = {
            "rain": 0.90,
            "wind": 0.92,
            "hot": 0.93,
            "snow": 0.82,
        }
        return penalties.get(self.weather, 1.0)

    def to_dict(self) -> Dict[str, object]:
        return {
            "weather": self.weather,
            "home_advantage": self.home_advantage,
            "fatigue_factor": self.fatigue_factor,
            "knockout_must_decide": self.knockout_must_decide,
        }


@dataclass
class PlayerMatchRating:
    """Per-player performance metrics recorded during a match."""

    player_id: str
    name: str
    club_id: str
    rating: float
    scores: int
    assists: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "club_id": self.club_id,
            "rating": round(self.rating, 2),
            "scores": self.scores,
            "assists": self.assists,
        }


@dataclass
class MatchResult:
    """Full output of a simulated match."""

    match_id: str
    sport_id: str
    seed: int
    home_club_id: str
    away_club_id: str
    home_score: int
    away_score: int
    stats: Dict[str, object]
    player_ratings: List[PlayerMatchRating]
    commentary: List[Dict[str, object]]
    summary_en: str
    summary_fa: str
    official_report: OfficialMatchReport
    went_to_overtime: bool = False

    @property
    def winner_club_id(self) -> Optional[str]:
        if self.home_score > self.away_score:
            return self.home_club_id
        if self.away_score > self.home_score:
            return self.away_club_id
        return None

    def to_dict(self) -> Dict[str, object]:
        return {
            "match_id": self.match_id,
            "sport_id": self.sport_id,
            "seed": self.seed,
            "home_club_id": self.home_club_id,
            "away_club_id": self.away_club_id,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "winner_club_id": self.winner_club_id,
            "went_to_overtime": self.went_to_overtime,
            "stats": self.stats,
            "player_ratings": [pr.to_dict() for pr in self.player_ratings],
            "commentary": self.commentary,
            "summary_en": self.summary_en,
            "summary_fa": self.summary_fa,
            "official_report": self.official_report.to_dict(),
        }


def _poisson(rng: random.Random, lam: float) -> int:
    """Pure-stdlib Knuth Poisson sampler for realistic low-scoring sports."""
    lam = max(0.05, lam)
    if lam > 35.0:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    threshold = math.exp(-lam)
    k = 0
    p = 1.0
    while p > threshold:
        k += 1
        p *= rng.random()
    return k - 1


def _build_american_football_score(rng: random.Random, expected: float, min_s: int, max_s: int) -> int:
    """Compose a realistic gridiron football score from valid plays (no standalone 1)."""
    target = clamp_float(rng.gauss(expected, max(4.0, expected * 0.30)), float(min_s), float(max_s))
    score = 0
    increments = (7, 7, 7, 3, 3, 6, 2)
    while score + 3 <= target:
        inc = rng.choice(increments)
        if score + inc <= max_s:
            score += inc
        else:
            break
    if score == 1:
        score = 3
    return clamp_int(score, min_s, max_s)


def _generate_valid_scores(
    rng: random.Random,
    sport: SportDefinition,
    home_expected: float,
    away_expected: float,
    must_decide: bool,
) -> Tuple[int, int, bool]:
    """Generate realistic scores guaranteed to pass sport.validate_match_score()."""
    went_ot = False
    sid = sport.sport_id

    if sid == "volleyball":
        # Best-of-5 sets: winner always has 3, loser has 0, 1, or 2.
        total = max(0.1, home_expected + away_expected)
        p_home = clamp_float(home_expected / total, 0.12, 0.88)
        home_sets = 0
        away_sets = 0
        while home_sets < 3 and away_sets < 3:
            if rng.random() < p_home:
                home_sets += 1
            else:
                away_sets += 1
        return home_sets, away_sets, (home_sets + away_sets == 5)

    if sid == "american_football":
        hs = _build_american_football_score(rng, home_expected, sport.min_score, sport.max_score)
        as_ = _build_american_football_score(rng, away_expected, sport.min_score, sport.max_score)
        if hs == as_ and must_decide:
            went_ot = True
            if home_expected >= away_expected:
                hs = clamp_int(hs + rng.choice((3, 6)), sport.min_score, sport.max_score)
            else:
                as_ = clamp_int(as_ + rng.choice((3, 6)), sport.min_score, sport.max_score)
            if hs == as_:
                hs = min(sport.max_score, hs + 3) if hs < sport.max_score else max(0, hs - 3)
        return hs, as_, went_ot

    if sid in ("basketball", "cricket", "handball", "rugby"):
        spread = max(2.0, sport.typical_avg_score * (0.14 if sid in ("basketball", "handball") else 0.24))
        hs = clamp_int(int(round(rng.gauss(home_expected, spread))), sport.min_score, sport.max_score)
        as_ = clamp_int(int(round(rng.gauss(away_expected, spread))), sport.min_score, sport.max_score)
    else:
        hs = clamp_int(_poisson(rng, home_expected), sport.min_score, sport.max_score)
        as_ = clamp_int(_poisson(rng, away_expected), sport.min_score, sport.max_score)

    if hs == as_ and (not sport.allows_draw or must_decide):
        went_ot = True
        prob_home = clamp_float(
            home_expected / max(0.01, home_expected + away_expected), 0.15, 0.85
        )
        bonus = 1 if sid not in ("rugby", "basketball", "cricket") else rng.choice((1, 2, 3))
        if rng.random() < prob_home:
            if hs + bonus <= sport.max_score:
                hs += bonus
            else:
                as_ = max(sport.min_score, as_ - bonus)
        else:
            if as_ + bonus <= sport.max_score:
                as_ += bonus
            else:
                hs = max(sport.min_score, hs - bonus)

    return hs, as_, went_ot


class MatchEngine:
    """Reusable deterministic match simulator supporting all registered team sports."""

    def __init__(self, sport_registry: Optional[SportRegistry] = None) -> None:
        self.sport_registry = sport_registry or DEFAULT_SPORT_REGISTRY

    def simulate_match(
        self,
        match_id: str,
        home_club: Club,
        away_club: Club,
        seed: int,
        referee: Optional[Referee] = None,
        conditions: Optional[MatchConditions] = None,
        locale: str = "en",
        update_player_stats: bool = True,
    ) -> MatchResult:
        """Simulate a full match deterministically given a seed."""
        sport = self.sport_registry.get(home_club.sport_id)
        cond = conditions or MatchConditions()
        rng = random.Random(int(seed))
        ref = referee or Referee(
            referee_id=f"ref_auto_{sport.sport_id}",
            name="Arash Darvish",
            sport_id=sport.sport_id,
            skill=78,
        )

        # Compute effective team strengths
        home_raw = home_club.compute_team_strength()
        away_raw = away_club.compute_team_strength()
        weather_mult = cond.weather_penalty(sport)
        fatigue_mult = clamp_float(cond.fatigue_factor, 0.70, 1.05)

        home_eff = (home_raw + cond.home_advantage) * fatigue_mult
        away_eff = away_raw * fatigue_mult
        strength_diff = home_eff - away_eff

        # Convert strength differential into expected scoring multipliers
        ratio_home = clamp_float(math.exp(strength_diff / 22.0), 0.35, 2.8)
        ratio_away = clamp_float(math.exp(-strength_diff / 22.0), 0.35, 2.8)

        base_avg = sport.typical_avg_score * weather_mult
        home_expected = base_avg * (ratio_home ** 0.72)
        away_expected = base_avg * (ratio_away ** 0.72)

        home_score, away_score, went_ot = _generate_valid_scores(
            rng, sport, home_expected, away_expected, cond.knockout_must_decide
        )
        assert sport.validate_match_score(home_score, away_score), (
            f"Generated impossible score {home_score}-{away_score} for {sport.sport_id}"
        )

        # Match statistics
        possession_home = clamp_int(int(round(50.0 + strength_diff * 0.45 + rng.gauss(0, 4.0))), 28, 72)
        possession_away = 100 - possession_home
        fouls_home = clamp_int(int(round(rng.gauss(10.0, 2.8))), 2, 24)
        fouls_away = clamp_int(int(round(rng.gauss(11.0, 2.8))), 2, 24)
        shots_home = clamp_int(int(round(max(2, home_score * 3.5 + rng.uniform(2, 8)))), 1, 60)
        shots_away = clamp_int(int(round(max(2, away_score * 3.5 + rng.uniform(2, 8)))), 1, 60)
        if sport.sport_id in ("basketball", "cricket", "american_football"):
            shots_home = clamp_int(int(round(home_score * 0.85 + rng.uniform(5, 18))), 10, 400)
            shots_away = clamp_int(int(round(away_score * 0.85 + rng.uniform(5, 18))), 10, 400)

        stats: Dict[str, object] = {
            "possession_pct": {home_club.club_id: possession_home, away_club.club_id: possession_away},
            "attempts": {home_club.club_id: shots_home, away_club.club_id: shots_away},
            "fouls": {home_club.club_id: fouls_home, away_club.club_id: fouls_away},
            "weather": cond.weather,
            "home_strength_eff": round(home_eff, 2),
            "away_strength_eff": round(away_eff, 2),
        }

        # Per-player ratings & scoring contributions
        player_ratings: List[PlayerMatchRating] = []
        home_roster = home_club.active_players()
        away_roster = away_club.active_players()
        home_scorers = self._assign_contributions(rng, home_roster, home_score)
        away_scorers = self._assign_contributions(rng, away_roster, away_score)

        for club, roster, contrib_map, margin in (
            (home_club, home_roster, home_scorers, home_score - away_score),
            (away_club, away_roster, away_scorers, away_score - home_score),
        ):
            result_bonus = 0.35 if margin > 0 else (-0.25 if margin < 0 else 0.05)
            for p in roster:
                sc, ast = contrib_map.get(p.player_id, (0, 0))
                raw_rating = 6.2 + (p.skill - 65) * 0.025 + (p.fitness - 75) * 0.01 + result_bonus
                raw_rating += min(1.5, sc * 0.35 + ast * 0.2) + rng.gauss(0.0, 0.35)
                rating = round(clamp_float(raw_rating, 4.0, 10.0), 2)
                player_ratings.append(
                    PlayerMatchRating(
                        player_id=p.player_id,
                        name=p.name,
                        club_id=club.club_id,
                        rating=rating,
                        scores=sc,
                        assists=ast,
                    )
                )
                if update_player_stats:
                    fatigue_cost = 4 if cond.weather in ("clear", "indoor") else 6
                    p.record_match_performance(rating=rating, scores=sc, assists=ast, fatigue_cost=fatigue_cost)

        # Build bilingual live commentary stream with aria-live metadata
        commentary: List[Dict[str, object]] = [
            make_aria_event(
                f"Kickoff: {home_club.name} vs {away_club.name} ({sport.name_en}). Referee: {ref.name}. Weather: {cond.weather}.",
                f"شروع مسابقه: {home_club.name_fa} برابر {away_club.name_fa} ({sport.name_fa}). داور: {ref.name}. هوا: {cond.weather}.",
                locale=locale,
                politeness="polite",
                category="kickoff",
            )
        ]

        total_duration = max(10, sport.periods * sport.period_minutes)
        num_highlights = clamp_int(2 + min(4, (home_score + away_score) // max(1, int(sport.typical_avg_score))), 2, 6)
        highlight_minutes = sorted(rng.randint(3, total_duration - 2) for _ in range(num_highlights))
        for minute in highlight_minutes:
            acting = home_club if rng.random() < (possession_home / 100.0) else away_club
            commentary.append(
                make_aria_event(
                    f"Min {minute}: Strong attacking spell by {acting.name} builds pressure.",
                    f"دقیقه {minute}: حمله منظم {acting.name_fa} فشار روی دروازه حریف را افزایش می‌دهد.",
                    locale=locale,
                    politeness="polite",
                    category="highlight",
                )
            )

        # Incident review if fouls are elevated
        incidents: List[IncidentReview] = []
        if fouls_home + fouls_away >= 20:
            inc_min = rng.randint(25, max(30, total_duration - 5))
            decision = "warning" if ref.skill >= 75 else "upheld"
            inc = IncidentReview(
                incident_id=f"inc_{match_id}_1",
                match_id=match_id,
                minute=inc_min,
                description="Physical midfield challenge reviewed by match official.",
                severity="caution",
                referee_decision=decision,
                reviewed_by=ref.name,
            )
            incidents.append(inc)
            commentary.append(
                make_aria_event(
                    f"Min {inc_min}: Incident reviewed by {ref.name} — decision: {decision}.",
                    f"دقیقه {inc_min}: صحنه مشکوک توسط {ref.name} بررسی شد — تصمیم: {decision}.",
                    locale=locale,
                    politeness="assertive",
                    category="officiating",
                )
            )

        ot_en = " (after overtime)" if went_ot else ""
        ot_fa = " (در وقت اضافه)" if went_ot else ""
        summary_en = (
            f"Final Score{ot_en}: {home_club.name} {home_score} - {away_score} {away_club.name}. "
            f"Possession: {possession_home}%-{possession_away}%."
        )
        summary_fa = (
            f"نتیجه نهایی{ot_fa}: {home_club.name_fa} {home_score} - {away_score} {away_club.name_fa}. "
            f"مالکیت توپ: {possession_home}%-{possession_away}%."
        )
        commentary.append(
            make_aria_event(
                summary_en,
                summary_fa,
                locale=locale,
                politeness="assertive",
                category="full_time",
            )
        )

        report = OfficialMatchReport(
            match_id=match_id,
            referee_id=ref.referee_id,
            home_club_id=home_club.club_id,
            away_club_id=away_club.club_id,
            final_home_score=home_score,
            final_away_score=away_score,
            incidents=incidents,
            certified_by_board=True,
            notes=f"Certified deterministic simulation (seed={seed}).",
        )

        return MatchResult(
            match_id=match_id,
            sport_id=sport.sport_id,
            seed=int(seed),
            home_club_id=home_club.club_id,
            away_club_id=away_club.club_id,
            home_score=home_score,
            away_score=away_score,
            stats=stats,
            player_ratings=player_ratings,
            commentary=commentary,
            summary_en=summary_en,
            summary_fa=summary_fa,
            official_report=report,
            went_to_overtime=went_ot,
        )

    @staticmethod
    def _assign_contributions(
        rng: random.Random, roster: List[object], team_score: int
    ) -> Dict[str, Tuple[int, int]]:
        """Distribute individual score contributions and assists across a club roster."""
        contrib: Dict[str, Tuple[int, int]] = {}
        if not roster or team_score <= 0:
            return contrib
        events = min(team_score, 12)
        for _ in range(events):
            scorer = rng.choice(roster)
            sid = getattr(scorer, "player_id")
            sc, ast = contrib.get(sid, (0, 0))
            contrib[sid] = (sc + 1, ast)
            if len(roster) > 1 and rng.random() < 0.72:
                assister = rng.choice([p for p in roster if getattr(p, "player_id") != sid])
                aid = getattr(assister, "player_id")
                a_sc, a_ast = contrib.get(aid, (0, 0))
                contrib[aid] = (a_sc, a_ast + 1)
        return contrib
