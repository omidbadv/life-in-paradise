"""Section B: Athletes, coaches, clubs, leagues, rankings, contracts, transfers, and retirement."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .models import decimal_to_str, money


@dataclass
class CoachProfile:
    coach_id: str
    name: str
    sport: str
    certification_level: int = 1
    monthly_salary: Decimal = field(default_factory=lambda: money("3000.00"))
    is_blind: bool = False

    def to_dict(self) -> dict:
        return {
            "coach_id": self.coach_id,
            "name": self.name,
            "sport": self.sport,
            "certification_level": self.certification_level,
            "monthly_salary": decimal_to_str(self.monthly_salary),
            "is_blind": self.is_blind,
        }


@dataclass
class AthleteContract:
    contract_id: str
    athlete_id: str
    club_id: str
    monthly_salary: Decimal
    signing_bonus: Decimal
    duration_months: int
    active: bool = True

    def total_value(self) -> Decimal:
        return money(self.signing_bonus + (self.monthly_salary * self.duration_months))

    def to_dict(self) -> dict:
        return {
            "contract_id": self.contract_id,
            "athlete_id": self.athlete_id,
            "club_id": self.club_id,
            "monthly_salary": decimal_to_str(self.monthly_salary),
            "signing_bonus": decimal_to_str(self.signing_bonus),
            "duration_months": self.duration_months,
            "active": self.active,
        }


@dataclass
class AthleteProfile:
    athlete_id: str
    name: str
    sport: str
    club_id: str | None = None
    team_id: str | None = None
    is_blind: bool = False
    is_player: bool = False
    skill_level: int = 40
    fitness: int = 75
    readiness: int = 70
    career_stage: str = "amateur"  # amateur, semi_pro, pro, retired
    retired: bool = False
    total_income: Decimal = field(default_factory=lambda: money("0.00"))
    training_plan: str = "balanced"
    matches_played: int = 0

    def to_dict(self) -> dict:
        return {
            "athlete_id": self.athlete_id,
            "name": self.name,
            "sport": self.sport,
            "club_id": self.club_id,
            "team_id": self.team_id,
            "is_blind": self.is_blind,
            "is_player": self.is_player,
            "skill_level": self.skill_level,
            "fitness": self.fitness,
            "readiness": self.readiness,
            "career_stage": self.career_stage,
            "retired": self.retired,
            "total_income": decimal_to_str(self.total_income),
            "training_plan": self.training_plan,
            "matches_played": self.matches_played,
        }


@dataclass
class SportsClub:
    club_id: str
    name: str
    sport: str
    budget: Decimal
    coach_id: str | None = None
    roster: List[str] = field(default_factory=list)
    training_groups: Dict[str, List[str]] = field(default_factory=dict)


@dataclass
class LeagueMatch:
    match_id: str
    league_id: str
    home_club_id: str
    away_club_id: str
    home_score: int
    away_score: int


@dataclass
class LeagueStanding:
    club_id: str
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0


class AthleticsLeagueManager:
    """Handles athletes, coaches, clubs, contracts, transfers, leagues, and retirement."""

    def __init__(self) -> None:
        self.coaches: Dict[str, CoachProfile] = {}
        self.athletes: Dict[str, AthleteProfile] = {}
        self.clubs: Dict[str, SportsClub] = {}
        self.contracts: Dict[str, AthleteContract] = {}
        self.leagues: Dict[str, Dict[str, LeagueStanding]] = {}
        self.matches: List[LeagueMatch] = []
        self.transfer_fees_volume: Decimal = money("0.00")
        self._contract_seq = 0
        self._match_seq = 0

    def register_coach(self, coach: CoachProfile) -> None:
        coach.monthly_salary = money(coach.monthly_salary)
        self.coaches[coach.coach_id] = coach

    def register_club(self, club: SportsClub) -> None:
        club.budget = money(club.budget)
        self.clubs[club.club_id] = club

    def register_athlete(self, athlete: AthleteProfile) -> None:
        athlete.total_income = money(athlete.total_income)
        self.athletes[athlete.athlete_id] = athlete
        if athlete.club_id and athlete.club_id in self.clubs:
            club = self.clubs[athlete.club_id]
            if athlete.athlete_id not in club.roster:
                club.roster.append(athlete.athlete_id)

    def set_training_plan(self, athlete_id: str, plan: str, group_name: str = "first_team") -> AthleteProfile:
        athlete = self.athletes[athlete_id]
        if athlete.retired:
            raise ValueError("Retired athlete cannot receive active training plan")
        athlete.training_plan = plan
        boost = {"endurance": (2, 6, 4), "tactical": (4, 2, 5), "recovery": (0, 3, 10), "balanced": (3, 4, 4)}.get(plan, (2, 3, 3))
        athlete.skill_level = min(100, athlete.skill_level + boost[0])
        athlete.fitness = min(100, athlete.fitness + boost[1])
        athlete.readiness = min(100, athlete.readiness + boost[2])
        if athlete.club_id and athlete.club_id in self.clubs:
            grp = self.clubs[athlete.club_id].training_groups.setdefault(group_name, [])
            if athlete_id not in grp:
                grp.append(athlete_id)
        return athlete

    def sign_contract(
        self,
        athlete_id: str,
        club_id: str,
        monthly_salary: Decimal | str,
        signing_bonus: Decimal | str = "0.00",
        duration_months: int = 12,
    ) -> AthleteContract:
        athlete = self.athletes[athlete_id]
        if athlete.retired:
            raise ValueError("Retired athlete cannot sign a new playing contract")
        club = self.clubs[club_id]
        for existing in self.contracts.values():
            if existing.athlete_id == athlete_id and existing.active:
                existing.active = False

        self._contract_seq += 1
        cid = f"cnt_{self._contract_seq:04d}"
        salary = money(monthly_salary)
        bonus = money(signing_bonus)
        contract = AthleteContract(
            contract_id=cid,
            athlete_id=athlete_id,
            club_id=club_id,
            monthly_salary=salary,
            signing_bonus=bonus,
            duration_months=duration_months,
        )
        self.contracts[cid] = contract
        athlete.club_id = club_id
        athlete.team_id = f"{club_id}_main"
        athlete.career_stage = "pro" if salary >= money("2500.00") else "semi_pro"
        athlete.total_income = money(athlete.total_income + bonus)
        club.budget = money(club.budget - bonus)
        if athlete_id not in club.roster:
            club.roster.append(athlete_id)
        return contract

    def pay_monthly_salaries(self) -> Decimal:
        total_paid = money("0.00")
        for contract in self.contracts.values():
            if not contract.active:
                continue
            athlete = self.athletes[contract.athlete_id]
            club = self.clubs[contract.club_id]
            if athlete.retired:
                contract.active = False
                continue
            athlete.total_income = money(athlete.total_income + contract.monthly_salary)
            club.budget = money(club.budget - contract.monthly_salary)
            total_paid = money(total_paid + contract.monthly_salary)
        return total_paid

    def transfer_athlete(
        self,
        athlete_id: str,
        to_club_id: str,
        transfer_fee: Decimal | str,
        new_monthly_salary: Decimal | str,
    ) -> AthleteContract:
        athlete = self.athletes[athlete_id]
        if athlete.retired:
            raise ValueError("Cannot transfer a retired athlete")
        fee = money(transfer_fee)
        old_club_id = athlete.club_id
        if old_club_id and old_club_id in self.clubs:
            old_club = self.clubs[old_club_id]
            if athlete_id in old_club.roster:
                old_club.roster.remove(athlete_id)
            old_club.budget = money(old_club.budget + fee)
        new_club = self.clubs[to_club_id]
        new_club.budget = money(new_club.budget - fee)
        self.transfer_fees_volume = money(self.transfer_fees_volume + fee)
        return self.sign_contract(athlete_id, to_club_id, new_monthly_salary, signing_bonus=money("0.00"))

    def retire_athlete(self, athlete_id: str, transition_to_coach: bool = False) -> AthleteProfile:
        athlete = self.athletes[athlete_id]
        athlete.retired = True
        athlete.career_stage = "retired"
        for c in self.contracts.values():
            if c.athlete_id == athlete_id and c.active:
                c.active = False
        if athlete.club_id and athlete.club_id in self.clubs:
            club = self.clubs[athlete.club_id]
            if athlete_id in club.roster:
                club.roster.remove(athlete_id)
        if transition_to_coach:
            self.register_coach(
                CoachProfile(
                    coach_id=f"coach_{athlete_id}",
                    name=athlete.name,
                    sport=athlete.sport,
                    certification_level=max(1, athlete.skill_level // 25),
                    monthly_salary=money("3200.00"),
                    is_blind=athlete.is_blind,
                )
            )
        return athlete

    def record_match(
        self,
        league_id: str,
        home_club_id: str,
        away_club_id: str,
        home_score: int,
        away_score: int,
    ) -> LeagueMatch:
        self._match_seq += 1
        match = LeagueMatch(
            match_id=f"mat_{self._match_seq:04d}",
            league_id=league_id,
            home_club_id=home_club_id,
            away_club_id=away_club_id,
            home_score=home_score,
            away_score=away_score,
        )
        self.matches.append(match)
        table = self.leagues.setdefault(league_id, {})
        h = table.setdefault(home_club_id, LeagueStanding(club_id=home_club_id))
        a = table.setdefault(away_club_id, LeagueStanding(club_id=away_club_id))
        h.played += 1
        a.played += 1
        h.goals_for += home_score
        h.goals_against += away_score
        a.goals_for += away_score
        a.goals_against += home_score
        if home_score > away_score:
            h.wins += 1
            h.points += 3
            a.losses += 1
        elif away_score > home_score:
            a.wins += 1
            a.points += 3
            h.losses += 1
        else:
            h.draws += 1
            a.draws += 1
            h.points += 1
            a.points += 1

        for cid in (home_club_id, away_club_id):
            if cid in self.clubs:
                for aid in self.clubs[cid].roster:
                    self.athletes[aid].matches_played += 1
        return match

    def get_rankings(self, league_id: str) -> List[LeagueStanding]:
        table = self.leagues.get(league_id, {})
        return sorted(
            table.values(),
            key=lambda s: (s.points, s.goals_for - s.goals_against, s.goals_for),
            reverse=True,
        )

    def advance_player_career(self, player_id: str, skill_gain: int = 10) -> AthleteProfile:
        athlete = self.athletes[player_id]
        if athlete.retired:
            return athlete
        athlete.skill_level = min(100, athlete.skill_level + skill_gain)
        athlete.fitness = min(100, athlete.fitness + 4)
        if athlete.skill_level >= 80:
            athlete.career_stage = "pro"
        elif athlete.skill_level >= 60:
            athlete.career_stage = "semi_pro"
        return athlete

    def summary(self) -> dict:
        active_contracts = [c for c in self.contracts.values() if c.active]
        total_payroll = money(sum((c.monthly_salary for c in active_contracts), Decimal("0.00")))
        return {
            "athlete_count": len(self.athletes),
            "coach_count": len(self.coaches),
            "club_count": len(self.clubs),
            "active_contracts": len(active_contracts),
            "monthly_athlete_payroll": decimal_to_str(total_payroll),
            "transfer_fees_volume": decimal_to_str(self.transfer_fees_volume),
            "matches_played": len(self.matches),
            "retired_athletes": sum(1 for a in self.athletes.values() if a.retired),
        }
