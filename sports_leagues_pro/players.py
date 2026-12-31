"""Section E: Professional Players, contracts, aging, retirement & transfer market.

Characters are sighted by default (is_blind=False).
All monetary amounts use Decimal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from .core import SCHEMA_VERSION, clamp_int, decimal_to_str, to_decimal


@dataclass
class PlayerContract:
    """Professional player contract tied to a club and salary."""

    club_id: str
    annual_salary: Decimal
    years_remaining: int
    release_clause: Decimal = Decimal("0.00")
    is_active: bool = True

    def __post_init__(self) -> None:
        self.annual_salary = to_decimal(self.annual_salary)
        self.release_clause = to_decimal(self.release_clause)
        self.years_remaining = max(0, int(self.years_remaining))

    def renew(self, new_years: int, new_salary: Optional[Decimal] = None) -> None:
        if new_years <= 0:
            raise ValueError("Renewal duration must be positive")
        self.years_remaining = int(new_years)
        if new_salary is not None:
            self.annual_salary = to_decimal(new_salary)
        self.is_active = True

    def tick_year(self) -> bool:
        """Advance contract by one season. Returns True if contract expired."""
        if not self.is_active:
            return True
        if self.years_remaining > 0:
            self.years_remaining -= 1
        if self.years_remaining == 0:
            self.is_active = False
            return True
        return False

    def to_dict(self) -> Dict[str, object]:
        return {
            "club_id": self.club_id,
            "annual_salary": decimal_to_str(self.annual_salary),
            "years_remaining": self.years_remaining,
            "release_clause": decimal_to_str(self.release_clause),
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "PlayerContract":
        return cls(
            club_id=str(data["club_id"]),
            annual_salary=to_decimal(data["annual_salary"]),
            years_remaining=int(data["years_remaining"]),
            release_clause=to_decimal(data.get("release_clause", "0.00")),
            is_active=bool(data.get("is_active", True)),
        )


@dataclass
class CareerRecord:
    """Single season summary entry in a player's career history."""

    season_id: str
    club_id: str
    appearances: int = 0
    score_contributions: int = 0
    assists: int = 0
    avg_rating: float = 6.5

    def to_dict(self) -> Dict[str, object]:
        return {
            "season_id": self.season_id,
            "club_id": self.club_id,
            "appearances": self.appearances,
            "score_contributions": self.score_contributions,
            "assists": self.assists,
            "avg_rating": round(self.avg_rating, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CareerRecord":
        return cls(
            season_id=str(data["season_id"]),
            club_id=str(data["club_id"]),
            appearances=int(data.get("appearances", 0)),
            score_contributions=int(data.get("score_contributions", 0)),
            assists=int(data.get("assists", 0)),
            avg_rating=float(data.get("avg_rating", 6.5)),
        )


@dataclass
class Player:
    """NPC professional athlete (sighted by default: is_blind=False)."""

    player_id: str
    name: str
    sport_id: str
    position: str
    specialty: str
    skill: int
    fitness: int
    sports_age: int
    potential: int = 80
    retirement_age: int = 36
    is_retired: bool = False
    is_blind: bool = False
    contract: Optional[PlayerContract] = None
    career_history: List[CareerRecord] = field(default_factory=list)
    season_appearances: int = 0
    season_scores: int = 0
    season_assists: int = 0
    season_rating_sum: float = 0.0
    season_rating_count: int = 0

    def __post_init__(self) -> None:
        self.skill = clamp_int(self.skill, 1, 99)
        self.fitness = clamp_int(self.fitness, 1, 100)
        self.sports_age = clamp_int(self.sports_age, 15, 50)
        self.potential = clamp_int(self.potential, self.skill, 99)
        self.retirement_age = clamp_int(self.retirement_age, 28, 48)

    @property
    def current_club_id(self) -> Optional[str]:
        if self.contract and self.contract.is_active:
            return self.contract.club_id
        return None

    @property
    def salary(self) -> Decimal:
        if self.contract and self.contract.is_active:
            return self.contract.annual_salary
        return Decimal("0.00")

    @property
    def season_avg_rating(self) -> float:
        if self.season_rating_count == 0:
            return 6.5
        return round(self.season_rating_sum / self.season_rating_count, 2)

    def record_match_performance(
        self, rating: float, scores: int = 0, assists: int = 0, fatigue_cost: int = 4
    ) -> None:
        """Update per-season stats and post-match physical fitness."""
        self.season_appearances += 1
        self.season_scores += max(0, int(scores))
        self.season_assists += max(0, int(assists))
        self.season_rating_sum += float(rating)
        self.season_rating_count += 1
        self.fitness = clamp_int(self.fitness - max(0, int(fatigue_cost)), 20, 100)

    def recover_fitness(self, amount: int = 12) -> None:
        self.fitness = clamp_int(self.fitness + max(0, int(amount)), 20, 100)

    def advance_season(self, season_id: str) -> Dict[str, object]:
        """Archive current season stats, age player, apply growth/decline, check expiry/retirement."""
        archived_club = self.current_club_id or "free_agent"
        if self.season_appearances > 0:
            self.career_history.append(
                CareerRecord(
                    season_id=season_id,
                    club_id=archived_club,
                    appearances=self.season_appearances,
                    score_contributions=self.season_scores,
                    assists=self.season_assists,
                    avg_rating=self.season_avg_rating,
                )
            )
        # Reset season counters
        self.season_appearances = 0
        self.season_scores = 0
        self.season_assists = 0
        self.season_rating_sum = 0.0
        self.season_rating_count = 0

        old_skill = self.skill
        self.sports_age += 1
        if self.sports_age <= 24:
            # Career growth phase
            gain = max(1, (self.potential - self.skill) // 4) if self.skill < self.potential else 0
            self.skill = clamp_int(self.skill + gain, 1, 99)
        elif self.sports_age >= 31:
            # Performance decline phase
            decline = 2 if self.sports_age >= 34 else 1
            self.skill = clamp_int(self.skill - decline, 1, 99)
            self.fitness = clamp_int(self.fitness - decline, 30, 100)

        contract_expired = False
        if self.contract:
            contract_expired = self.contract.tick_year()

        retired_now = False
        if not self.is_retired and (self.sports_age >= self.retirement_age or self.skill <= 28):
            self.is_retired = True
            retired_now = True
            if self.contract:
                self.contract.is_active = False
                self.contract.years_remaining = 0

        return {
            "player_id": self.player_id,
            "age": self.sports_age,
            "old_skill": old_skill,
            "new_skill": self.skill,
            "contract_expired": contract_expired,
            "retired": retired_now,
        }

    def estimate_market_value(self) -> Decimal:
        """Compute deterministic Decimal market valuation based on skill, age, and potential."""
        base = Decimal(self.skill * self.skill) * Decimal("250.00")
        if self.sports_age <= 23:
            age_factor = Decimal("1.25")
        elif self.sports_age <= 28:
            age_factor = Decimal("1.10")
        elif self.sports_age <= 31:
            age_factor = Decimal("0.85")
        else:
            age_factor = Decimal("0.55")
        if self.is_retired:
            return Decimal("0.00")
        return to_decimal(base * age_factor)

    def to_dict(self) -> Dict[str, object]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "sport_id": self.sport_id,
            "position": self.position,
            "specialty": self.specialty,
            "skill": self.skill,
            "fitness": self.fitness,
            "sports_age": self.sports_age,
            "potential": self.potential,
            "retirement_age": self.retirement_age,
            "is_retired": self.is_retired,
            "is_blind": self.is_blind,
            "contract": self.contract.to_dict() if self.contract else None,
            "career_history": [r.to_dict() for r in self.career_history],
            "season_appearances": self.season_appearances,
            "season_scores": self.season_scores,
            "season_assists": self.season_assists,
            "season_rating_sum": round(self.season_rating_sum, 4),
            "season_rating_count": self.season_rating_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Player":
        contract_raw = data.get("contract")
        contract = PlayerContract.from_dict(contract_raw) if isinstance(contract_raw, dict) else None
        history_raw = data.get("career_history", [])
        history = [CareerRecord.from_dict(item) for item in history_raw]  # type: ignore[union-attr]
        return cls(
            player_id=str(data["player_id"]),
            name=str(data["name"]),
            sport_id=str(data["sport_id"]),
            position=str(data["position"]),
            specialty=str(data.get("specialty", "balanced")),
            skill=int(data["skill"]),
            fitness=int(data["fitness"]),
            sports_age=int(data["sports_age"]),
            potential=int(data.get("potential", data["skill"])),
            retirement_age=int(data.get("retirement_age", 36)),
            is_retired=bool(data.get("is_retired", False)),
            is_blind=bool(data.get("is_blind", False)),
            contract=contract,
            career_history=history,
            season_appearances=int(data.get("season_appearances", 0)),
            season_scores=int(data.get("season_scores", 0)),
            season_assists=int(data.get("season_assists", 0)),
            season_rating_sum=float(data.get("season_rating_sum", 0.0)),
            season_rating_count=int(data.get("season_rating_count", 0)),
        )


@dataclass
class TransferBid:
    """A club's competing transfer bid for a player."""

    bid_id: str
    player_id: str
    buying_club_id: str
    selling_club_id: Optional[str]
    fee: Decimal
    offered_salary: Decimal
    contract_years: int
    status: str = "pending"  # pending | accepted | rejected | outbid

    def __post_init__(self) -> None:
        self.fee = to_decimal(self.fee)
        self.offered_salary = to_decimal(self.offered_salary)
        self.contract_years = max(1, int(self.contract_years))

    def to_dict(self) -> Dict[str, object]:
        return {
            "bid_id": self.bid_id,
            "player_id": self.player_id,
            "buying_club_id": self.buying_club_id,
            "selling_club_id": self.selling_club_id,
            "fee": decimal_to_str(self.fee),
            "offered_salary": decimal_to_str(self.offered_salary),
            "contract_years": self.contract_years,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "TransferBid":
        return cls(
            bid_id=str(data["bid_id"]),
            player_id=str(data["player_id"]),
            buying_club_id=str(data["buying_club_id"]),
            selling_club_id=str(data["selling_club_id"]) if data.get("selling_club_id") else None,
            fee=to_decimal(data["fee"]),
            offered_salary=to_decimal(data["offered_salary"]),
            contract_years=int(data["contract_years"]),
            status=str(data.get("status", "pending")),
        )


class TransferMarket:
    """Competitive transfer market handling bidding wars and club-to-club settlements."""

    def __init__(self) -> None:
        self.bids: Dict[str, List[TransferBid]] = {}
        self.completed_transfers: List[Dict[str, object]] = []

    def submit_bid(self, bid: TransferBid) -> None:
        if bid.fee < Decimal("0.00"):
            raise ValueError("Transfer fee cannot be negative")
        self.bids.setdefault(bid.player_id, []).append(bid)

    def resolve_player_auction(
        self,
        player: Player,
        clubs_by_id: Dict[str, object],
        reserve_price: Optional[Decimal] = None,
    ) -> Optional[TransferBid]:
        """Select the winning bid among competing clubs and transfer player + Decimal funds."""
        if player.is_retired:
            return None
        player_bids = [b for b in self.bids.get(player.player_id, []) if b.status == "pending"]
        if not player_bids:
            return None

        floor = to_decimal(reserve_price) if reserve_price is not None else player.estimate_market_value()
        # Sort by fee descending, then offered salary descending, then bid_id for determinism
        player_bids.sort(key=lambda b: (-b.fee, -b.offered_salary, b.bid_id))
        winner: Optional[TransferBid] = None

        for bid in player_bids:
            buyer = clubs_by_id.get(bid.buying_club_id)
            if buyer is None:
                bid.status = "rejected"
                continue
            if bid.fee < floor and bid.selling_club_id is not None:
                bid.status = "rejected"
                continue
            if getattr(buyer, "budget") < bid.fee:
                bid.status = "rejected"
                continue
            if winner is None:
                winner = bid
                bid.status = "accepted"
            else:
                bid.status = "outbid"

        if winner is None:
            return None

        buyer = clubs_by_id[winner.buying_club_id]
        seller = clubs_by_id.get(winner.selling_club_id) if winner.selling_club_id else None

        # Deduct fee from buyer, credit seller
        buyer.record_expense(winner.fee, f"Transfer fee for {player.name}")  # type: ignore[attr-defined]
        if seller is not None:
            seller.record_revenue(winner.fee, f"Transfer sale of {player.name}")  # type: ignore[attr-defined]
            seller.remove_player(player.player_id)  # type: ignore[attr-defined]

        # Update player contract and add to buying club
        player.contract = PlayerContract(
            club_id=winner.buying_club_id,
            annual_salary=winner.offered_salary,
            years_remaining=winner.contract_years,
            release_clause=to_decimal(winner.fee * Decimal("1.50")),
            is_active=True,
        )
        buyer.add_player(player)  # type: ignore[attr-defined]

        self.completed_transfers.append(
            {
                "player_id": player.player_id,
                "player_name": player.name,
                "from_club_id": winner.selling_club_id,
                "to_club_id": winner.buying_club_id,
                "fee": decimal_to_str(winner.fee),
                "salary": decimal_to_str(winner.offered_salary),
                "years": winner.contract_years,
            }
        )
        return winner

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "bids": {pid: [b.to_dict() for b in blist] for pid, blist in sorted(self.bids.items())},
            "completed_transfers": list(self.completed_transfers),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "TransferMarket":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Unsupported TransferMarket schema_version")
        tm = cls()
        bids_map = data.get("bids", {})
        if isinstance(bids_map, dict):
            for pid, blist in bids_map.items():
                tm.bids[pid] = [TransferBid.from_dict(item) for item in blist]
        tm.completed_transfers = list(data.get("completed_transfers", []))  # type: ignore[arg-type]
        return tm
