"""Section E: Motorsports & Racing — tracks, teams, drivers, sponsors, tickets & records."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .core import BilingualText, money, fmt_money


F1_POINTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]


@dataclass
class RaceTrack:
    track_id: str
    name: BilingualText
    region_id: str
    length_km: Decimal
    capacity: int
    supported_categories: List[str]
    track_record_sec: Decimal
    record_holder: str

    def __post_init__(self) -> None:
        self.length_km = Decimal(str(self.length_km))
        self.track_record_sec = Decimal(str(self.track_record_sec))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_id": self.track_id,
            "name": self.name.to_dict(),
            "region_id": self.region_id,
            "length_km": str(self.length_km),
            "capacity": self.capacity,
            "supported_categories": list(self.supported_categories),
            "track_record_sec": str(self.track_record_sec),
            "record_holder": self.record_holder,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RaceTrack":
        return cls(
            track_id=str(data["track_id"]),
            name=BilingualText.from_dict(data["name"]),
            region_id=str(data["region_id"]),
            length_km=Decimal(str(data["length_km"])),
            capacity=int(data["capacity"]),
            supported_categories=[str(c) for c in data["supported_categories"]],
            track_record_sec=Decimal(str(data["track_record_sec"])),
            record_holder=str(data["record_holder"]),
        )


@dataclass
class RacingTeam:
    team_id: str
    name: str
    category: str  # car_racing | motorcycle_racing | karting | endurance_racing | pro_cycling
    drivers: List[str]
    crew_size: int
    sponsor_name: str
    sponsor_contract_value: Decimal
    maintenance_cost_per_race: Decimal
    vehicle_condition: int = 100

    def __post_init__(self) -> None:
        self.sponsor_contract_value = money(self.sponsor_contract_value)
        self.maintenance_cost_per_race = money(self.maintenance_cost_per_race)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "name": self.name,
            "category": self.category,
            "drivers": list(self.drivers),
            "crew_size": self.crew_size,
            "sponsor_name": self.sponsor_name,
            "sponsor_contract_value": fmt_money(self.sponsor_contract_value),
            "maintenance_cost_per_race": fmt_money(self.maintenance_cost_per_race),
            "vehicle_condition": self.vehicle_condition,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RacingTeam":
        return cls(
            team_id=str(data["team_id"]),
            name=str(data["name"]),
            category=str(data["category"]),
            drivers=[str(d) for d in data["drivers"]],
            crew_size=int(data["crew_size"]),
            sponsor_name=str(data["sponsor_name"]),
            sponsor_contract_value=money(data["sponsor_contract_value"]),
            maintenance_cost_per_race=money(data["maintenance_cost_per_race"]),
            vehicle_condition=int(data.get("vehicle_condition", 100)),
        )


@dataclass
class RaceEvent:
    event_id: str
    title: BilingualText
    track_id: str
    category: str
    season: str
    ticket_price: Decimal
    entry_fee: Decimal
    prize_pool: Decimal

    def __post_init__(self) -> None:
        self.ticket_price = money(self.ticket_price)
        self.entry_fee = money(self.entry_fee)
        self.prize_pool = money(self.prize_pool)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title.to_dict(),
            "track_id": self.track_id,
            "category": self.category,
            "season": self.season,
            "ticket_price": fmt_money(self.ticket_price),
            "entry_fee": fmt_money(self.entry_fee),
            "prize_pool": fmt_money(self.prize_pool),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RaceEvent":
        return cls(
            event_id=str(data["event_id"]),
            title=BilingualText.from_dict(data["title"]),
            track_id=str(data["track_id"]),
            category=str(data["category"]),
            season=str(data["season"]),
            ticket_price=money(data["ticket_price"]),
            entry_fee=money(data["entry_fee"]),
            prize_pool=money(data["prize_pool"]),
        )


def _default_tracks() -> Dict[str, RaceTrack]:
    return {
        "sunset_gp_circuit": RaceTrack(
            "sunset_gp_circuit",
            BilingualText("Sunset GP Circuit", "پیست بین‌المللی غروب"),
            "sunset_circuit",
            Decimal("4.60"),
            12000,
            ["car_racing", "motorcycle_racing", "endurance_racing", "pro_cycling"],
            Decimal("88.45"),
            "Kaveh Rahimi",
        ),
        "paradise_kart_park": RaceTrack(
            "paradise_kart_park",
            BilingualText("Paradise Karting Arena", "پیست کارتینگ بهشت"),
            "sunset_circuit",
            Decimal("1.15"),
            800,
            ["karting"],
            Decimal("42.80"),
            "Elena Costa",
        ),
    }


def _default_teams() -> Dict[str, RacingTeam]:
    return {
        "team_horizon": RacingTeam(
            "team_horizon", "Horizon Motorsport", "car_racing",
            ["Kaveh Rahimi", "Jonas Berg"], 14,
            "SolarTech Paradise", money("15000.00"), money("1200.00"), 96,
        ),
        "team_breeze_kart": RacingTeam(
            "team_breeze_kart", "Breeze Kart Club", "karting",
            ["Elena Costa", "Mina Tabrizi"], 5,
            "Citrus Energy", money("2500.00"), money("180.00"), 98,
        ),
        "team_peloton_pro": RacingTeam(
            "team_peloton_pro", "Paradise Peloton", "pro_cycling",
            ["Daniel Cho", "Ramin Farhadi"], 8,
            "AeroCycle", money("4000.00"), money("220.00"), 99,
        ),
    }


def _default_events() -> Dict[str, RaceEvent]:
    return {
        "spring_kart_open": RaceEvent(
            "spring_kart_open",
            BilingualText("Spring Karting Open", "مسابقات آزاد کارتینگ بهاره"),
            "paradise_kart_park", "karting", "spring",
            money("25.00"), money("45.00"), money("800.00"),
        ),
        "summer_gp_classic": RaceEvent(
            "summer_gp_classic",
            BilingualText("Summer Grand Prix Classic", "جایزه بزرگ کلاسیک تابستانه"),
            "sunset_gp_circuit", "car_racing", "summer",
            money("75.00"), money("180.00"), money("5000.00"),
        ),
        "autumn_endurance_6h": RaceEvent(
            "autumn_endurance_6h",
            BilingualText("Autumn 6-Hour Endurance (Game)", "مسابقه استقامت ۶ ساعته پاییزی"),
            "sunset_gp_circuit", "endurance_racing", "autumn",
            money("60.00"), money("150.00"), money("4200.00"),
        ),
        "spring_pro_cycling_tour": RaceEvent(
            "spring_pro_cycling_tour",
            BilingualText("Paradise Pro Cycling Stage", "مرحله دوچرخه‌سواری حرفه‌ای بهشت"),
            "sunset_gp_circuit", "pro_cycling", "spring",
            money("20.00"), money("30.00"), money("1200.00"),
        ),
    }


@dataclass
class MotorsportsModule:
    """Manages tracks, teams, drivers, sponsorship contracts, tickets, points & maintenance."""

    tracks: Dict[str, RaceTrack] = field(default_factory=_default_tracks)
    teams: Dict[str, RacingTeam] = field(default_factory=_default_teams)
    events: Dict[str, RaceEvent] = field(default_factory=_default_events)
    championship_points: Dict[str, int] = field(default_factory=dict)
    race_results: List[Dict[str, Any]] = field(default_factory=list)
    ticket_revenue_total: Decimal = field(default_factory=lambda: money("0.00"))
    sponsor_revenue_total: Decimal = field(default_factory=lambda: money("0.00"))
    maintenance_cost_total: Decimal = field(default_factory=lambda: money("0.00"))

    def __post_init__(self) -> None:
        self.ticket_revenue_total = money(self.ticket_revenue_total)
        self.sponsor_revenue_total = money(self.sponsor_revenue_total)
        self.maintenance_cost_total = money(self.maintenance_cost_total)

    def sell_tickets(self, event_id: str, quantity: int) -> Decimal:
        event = self.events[event_id]
        track = self.tracks[event.track_id]
        capped_qty = max(0, min(quantity, track.capacity))
        revenue = money(event.ticket_price * capped_qty)
        self.ticket_revenue_total = money(self.ticket_revenue_total + revenue)
        return revenue

    def perform_maintenance(self, team_id: str) -> Decimal:
        team = self.teams[team_id]
        team.vehicle_condition = 100
        self.maintenance_cost_total = money(self.maintenance_cost_total + team.maintenance_cost_per_race)
        return team.maintenance_cost_per_race

    def record_sponsor_payout(self, team_id: str, fraction: Decimal = Decimal("0.25")) -> Decimal:
        team = self.teams[team_id]
        payout = money(team.sponsor_contract_value * Decimal(str(fraction)))
        self.sponsor_revenue_total = money(self.sponsor_revenue_total + payout)
        return payout

    def run_race(
        self,
        event_id: str,
        driver_id: str,
        skill_level: int,
        tickets_sold: int = 120,
        team_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Simulate a safe fictional game-world race with lap records and championship points."""
        event = self.events[event_id]
        track = self.tracks[event.track_id]
        ticket_rev = self.sell_tickets(event_id, tickets_sold)

        lap_time = Decimal(
            f"{max(30.0, float(track.track_record_sec) + 3.2 - skill_level * 0.05):.2f}"
        )
        new_record = lap_time < track.track_record_sec
        if new_record:
            track.track_record_sec = lap_time
            track.record_holder = driver_id

        position = 1 if skill_level >= 75 else (2 if skill_level >= 60 else (3 if skill_level >= 45 else 5))
        points = F1_POINTS[position - 1] if position <= len(F1_POINTS) else 0
        self.championship_points[driver_id] = self.championship_points.get(driver_id, 0) + points

        prize = money(event.prize_pool * (Decimal("0.50") if position == 1 else Decimal("0.20") if position == 2 else Decimal("0.00")))
        if team_id and team_id in self.teams:
            team = self.teams[team_id]
            team.vehicle_condition = max(30, team.vehicle_condition - 8)

        result = {
            "event_id": event_id,
            "track_id": track.track_id,
            "category": event.category,
            "driver_id": driver_id,
            "position": position,
            "points_awarded": points,
            "best_lap_sec": str(lap_time),
            "new_track_record": new_record,
            "ticket_revenue": fmt_money(ticket_rev),
            "prize_awarded": fmt_money(prize),
        }
        self.race_results.append(result)
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tracks": {k: v.to_dict() for k, v in self.tracks.items()},
            "teams": {k: v.to_dict() for k, v in self.teams.items()},
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "championship_points": dict(self.championship_points),
            "race_results": list(self.race_results),
            "ticket_revenue_total": fmt_money(self.ticket_revenue_total),
            "sponsor_revenue_total": fmt_money(self.sponsor_revenue_total),
            "maintenance_cost_total": fmt_money(self.maintenance_cost_total),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MotorsportsModule":
        return cls(
            tracks={k: RaceTrack.from_dict(v) for k, v in data.get("tracks", {}).items()} or _default_tracks(),
            teams={k: RacingTeam.from_dict(v) for k, v in data.get("teams", {}).items()} or _default_teams(),
            events={k: RaceEvent.from_dict(v) for k, v in data.get("events", {}).items()} or _default_events(),
            championship_points={str(k): int(v) for k, v in data.get("championship_points", {}).items()},
            race_results=list(data.get("race_results", [])),
            ticket_revenue_total=money(data.get("ticket_revenue_total", "0.00")),
            sponsor_revenue_total=money(data.get("sponsor_revenue_total", "0.00")),
            maintenance_cost_total=money(data.get("maintenance_cost_total", "0.00")),
        )
