"""Typed adapter bridges linking Sports Packages 01-05 to Package 06.

Packages linked:
  01. sports_infrastructure
  02. sports_leagues_pro
  03. sports_athlete_dev
  04. sports_individual_outdoor
  05. sports_business_economy

Default in-world adapters run cleanly with pure stdlib so Package 06 executes
standalone while supporting drop-in replacement by live Package 01-05 modules.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Protocol, runtime_checkable

from .models import (
    AthleteState,
    ClubState,
    CoachState,
    LeagueStanding,
    LeagueState,
    MatchRecord,
    NewsType,
    SimulationWorld,
    SponsorDeal,
    SportsBusiness,
    StadiumSpec,
    TeamState,
    TrainingCenterSpec,
    WorldRecord,
    money,
)


@runtime_checkable
class SportsInfrastructureAdapter(Protocol):
    package_name: str

    def list_stadiums(self) -> List[StadiumSpec]: ...
    def list_training_centers(self) -> List[TrainingCenterSpec]: ...
    def open_stadium(self, world: SimulationWorld, spec: StadiumSpec) -> StadiumSpec: ...


@runtime_checkable
class SportsLeaguesProAdapter(Protocol):
    package_name: str

    def seed_leagues(self, world: SimulationWorld) -> List[LeagueState]: ...
    def record_match(self, world: SimulationWorld, match: MatchRecord) -> None: ...


@runtime_checkable
class SportsAthleteDevAdapter(Protocol):
    package_name: str

    def train_athlete(self, world: SimulationWorld, athlete_id: str, intensity: Decimal) -> Decimal: ...
    def open_academy(self, world: SimulationWorld, center: TrainingCenterSpec) -> TrainingCenterSpec: ...


@runtime_checkable
class SportsIndividualOutdoorAdapter(Protocol):
    package_name: str

    def list_outdoor_disciplines(self) -> List[str]: ...
    def record_outdoor_mark(
        self,
        world: SimulationWorld,
        record_id: str,
        sport: str,
        category: str,
        athlete_id: str,
        value: Decimal,
        unit: str,
    ) -> WorldRecord: ...


@runtime_checkable
class SportsBusinessEconomyAdapter(Protocol):
    package_name: str

    def list_businesses(self) -> List[SportsBusiness]: ...
    def register_sponsor_deal(self, world: SimulationWorld, deal: SponsorDeal) -> SponsorDeal: ...
    def record_equipment_sale(self, world: SimulationWorld, amount: Decimal) -> Decimal: ...


class DefaultInfrastructureAdapter:
    package_name = "sports_infrastructure"

    def list_stadiums(self) -> List[StadiumSpec]:
        return [
            StadiumSpec(
                stadium_id="STD-001",
                name="Solstice Grand Arena",
                city="Veridian Bay",
                capacity=48000,
                sports_supported=["football", "athletics", "rugby"],
                transit_line="Blue Line Express",
                transit_station="Solstice Gate",
                map_coordinates=(Decimal("35.7012"), Decimal("51.3910")),
                opened_date="2024-09-12",
            ),
            StadiumSpec(
                stadium_id="STD-002",
                name="Azure Aquatics Dome",
                city="Coral Haven",
                capacity=16000,
                sports_supported=["swimming", "diving", "water_polo"],
                transit_line="Harbor Tram",
                transit_station="Aquatics Wharf",
                map_coordinates=(Decimal("35.6890"), Decimal("51.4225")),
                opened_date="2025-03-20",
            ),
            StadiumSpec(
                stadium_id="STD-003",
                name="Summit Velodrome & Hall",
                city="Northcrest",
                capacity=12500,
                sports_supported=["cycling", "basketball", "volleyball", "winter_sports"],
                transit_line="Alpine Rail",
                transit_station="Summit Plaza",
                map_coordinates=(Decimal("35.7521"), Decimal("51.4114")),
                opened_date="2025-11-05",
            ),
            StadiumSpec(
                stadium_id="STD-004",
                name="Amberwood Equestrian Park",
                city="Cedar Valley",
                capacity=9500,
                sports_supported=["equestrian", "archery", "trail_running"],
                transit_line="Valley Loop Bus",
                transit_station="Amberwood Green",
                map_coordinates=(Decimal("35.6420"), Decimal("51.3318")),
                opened_date="2024-05-18",
            ),
        ]

    def list_training_centers(self) -> List[TrainingCenterSpec]:
        return [
            TrainingCenterSpec(
                center_id="TC-001",
                name="Veridian Performance Institute",
                city="Veridian Bay",
                focus_sports=["football", "athletics", "basketball"],
                daily_capacity=300,
                equipment_grade="elite",
            ),
            TrainingCenterSpec(
                center_id="TC-002",
                name="Coral Tide Aquatic Academy",
                city="Coral Haven",
                focus_sports=["swimming", "water_polo", "rowing"],
                daily_capacity=180,
                equipment_grade="elite",
            ),
            TrainingCenterSpec(
                center_id="TC-003",
                name="Northcrest Alpine Lab",
                city="Northcrest",
                focus_sports=["cycling", "winter_sports", "volleyball"],
                daily_capacity=140,
                equipment_grade="advanced",
            ),
        ]

    def open_stadium(self, world: SimulationWorld, spec: StadiumSpec) -> StadiumSpec:
        world.stadiums[spec.stadium_id] = spec
        for sp in spec.sports_supported:
            world.active_sports.add(sp)
        world.record_event(
            event_id=f"EVT-STD-{spec.stadium_id}",
            event_type=NewsType.STADIUM_OPENING,
            summary=f"Opened stadium {spec.name} in {spec.city}",
            payload={"stadium_id": spec.stadium_id, "name": spec.name, "city": spec.city, "capacity": spec.capacity},
            date=spec.opened_date,
        )
        return spec


class DefaultLeaguesProAdapter:
    package_name = "sports_leagues_pro"

    def seed_leagues(self, world: SimulationWorld) -> List[LeagueState]:
        football_teams = [tid for tid, t in world.teams.items() if t.sport == "football"]
        league = LeagueState(
            league_id="LG-FTB-01",
            name="Paradise Premier Football League",
            sport="football",
            season="2026",
            team_ids=list(football_teams),
            standings={
                tid: LeagueStanding(team_id=tid, team_name=world.teams[tid].name)
                for tid in football_teams
            },
        )
        bball_teams = [tid for tid, t in world.teams.items() if t.sport == "basketball"]
        bball_league = LeagueState(
            league_id="LG-BSK-01",
            name="Solstice Pro Basketball League",
            sport="basketball",
            season="2026",
            team_ids=list(bball_teams),
            standings={
                tid: LeagueStanding(team_id=tid, team_name=world.teams[tid].name)
                for tid in bball_teams
            },
        )
        world.leagues[league.league_id] = league
        world.leagues[bball_league.league_id] = bball_league
        return [league, bball_league]

    def record_match(self, world: SimulationWorld, match: MatchRecord) -> None:
        if match.match_id in world.matches:
            return
        fp = match.fingerprint()
        for existing in world.matches.values():
            if existing.fingerprint() == fp:
                return

        world.matches[match.match_id] = match
        home_team = world.teams.get(match.home_team_id)
        away_team = world.teams.get(match.away_team_id)

        if home_team and home_team.club_id in world.clubs:
            club = world.clubs[home_team.club_id]
            club.ticket_revenue = money(club.ticket_revenue + match.ticket_revenue)
            club.cash_balance = money(club.cash_balance + match.ticket_revenue)

        if match.league_id and match.league_id in world.leagues:
            league = world.leagues[match.league_id]
            for tid, tname in [
                (match.home_team_id, home_team.name if home_team else match.home_team_id),
                (match.away_team_id, away_team.name if away_team else match.away_team_id),
            ]:
                if tid not in league.standings:
                    league.standings[tid] = LeagueStanding(team_id=tid, team_name=tname)

            hs = league.standings[match.home_team_id]
            aws = league.standings[match.away_team_id]
            hs.played += 1
            aws.played += 1
            hs.goals_for += match.home_score
            hs.goals_against += match.away_score
            aws.goals_for += match.away_score
            aws.goals_against += match.home_score
            if match.home_score > match.away_score:
                hs.won += 1
                aws.lost += 1
                hs.points += 3
            elif match.home_score < match.away_score:
                aws.won += 1
                hs.lost += 1
                aws.points += 3
            else:
                hs.drawn += 1
                aws.drawn += 1
                hs.points += 1
                aws.points += 1

        world.record_event(
            event_id=match.event_id,
            event_type=NewsType.MATCH_EVENT,
            summary=f"{home_team.name if home_team else match.home_team_id} {match.home_score}-{match.away_score} {away_team.name if away_team else match.away_team_id}",
            payload={
                "match_id": match.match_id,
                "home_team_id": match.home_team_id,
                "away_team_id": match.away_team_id,
                "home_score": match.home_score,
                "away_score": match.away_score,
                "sport": match.sport,
                "attendance": match.attendance,
                "ticket_revenue": str(match.ticket_revenue),
            },
            date=match.date,
        )


class DefaultAthleteDevAdapter:
    package_name = "sports_athlete_dev"

    def train_athlete(self, world: SimulationWorld, athlete_id: str, intensity: Decimal = Decimal("1.00")) -> Decimal:
        athlete = world.athletes[athlete_id]
        if athlete.retired:
            return athlete.skill
        gain = money(Decimal("1.25") * money(intensity))
        athlete.skill = money(min(Decimal("100.00"), athlete.skill + gain))
        athlete.stamina = money(max(Decimal("20.00"), athlete.stamina - money(Decimal("2.00") * money(intensity))))
        athlete.health = money(min(Decimal("100.00"), athlete.health + Decimal("0.50")))
        athlete.training_sessions += 1
        athlete.career_history.append(
            f"{world.current_date}: trained (+{gain} skill -> {athlete.skill})"
        )
        return athlete.skill

    def open_academy(self, world: SimulationWorld, center: TrainingCenterSpec) -> TrainingCenterSpec:
        world.training_centers[center.center_id] = center
        world.record_event(
            event_id=f"EVT-ACAD-{center.center_id}",
            event_type=NewsType.ACADEMY_OPENING,
            summary=f"Opened academy {center.name} in {center.city}",
            payload={"center_id": center.center_id, "name": center.name, "city": center.city},
        )
        return center


class DefaultIndividualOutdoorAdapter:
    package_name = "sports_individual_outdoor"

    def list_outdoor_disciplines(self) -> List[str]:
        return [
            "cycling",
            "trail_running",
            "equestrian",
            "rowing",
            "winter_sports",
            "archery",
            "swimming",
            "athletics",
        ]

    def record_outdoor_mark(
        self,
        world: SimulationWorld,
        record_id: str,
        sport: str,
        category: str,
        athlete_id: str,
        value: Decimal,
        unit: str,
    ) -> WorldRecord:
        rec = WorldRecord(
            record_id=record_id,
            sport=sport,
            category=category,
            athlete_id=athlete_id,
            value=money(value),
            unit=unit,
            achieved_date=world.current_date,
            event_id=f"EVT-REC-{record_id}",
        )
        world.records[record_id] = rec
        world.active_sports.add(sport)
        world.record_event(
            event_id=rec.event_id,
            event_type=NewsType.RECORD,
            summary=f"New {sport} record in {category}: {rec.value} {unit}",
            payload={"record_id": record_id, "athlete_id": athlete_id, "sport": sport, "value": str(rec.value), "unit": unit},
        )
        return rec


class DefaultBusinessEconomyAdapter:
    package_name = "sports_business_economy"

    def list_businesses(self) -> List[SportsBusiness]:
        return [
            SportsBusiness("BIZ-001", "Aurelia Athletic Gear", "equipment", Decimal("1850000.00"), Decimal("240000.00")),
            SportsBusiness("BIZ-002", "Vanguard Sports Apparel", "apparel", Decimal("2400000.00"), Decimal("310000.00")),
            SportsBusiness("BIZ-003", "Paradise Sports Network", "media", Decimal("3200000.00"), Decimal("180000.00")),
            SportsBusiness("BIZ-004", "Horizon Hospitality Group", "hospitality", Decimal("1120000.00"), Decimal("95000.00")),
            SportsBusiness("BIZ-005", "Meridian BioAnalytics", "analytics", Decimal("890000.00"), Decimal("75000.00")),
        ]

    def register_sponsor_deal(self, world: SimulationWorld, deal: SponsorDeal) -> SponsorDeal:
        world.sponsor_deals[deal.deal_id] = deal
        club = world.clubs.get(deal.target_club_id)
        if club:
            club.sponsorship_revenue = money(club.sponsorship_revenue + deal.amount)
            club.cash_balance = money(club.cash_balance + deal.amount)
        biz = world.businesses.get(deal.sponsor_business_id)
        if biz:
            biz.sponsorship_spend = money(biz.sponsorship_spend + deal.amount)
        world.sports_investment_total = money(world.sports_investment_total + deal.amount)
        return deal

    def record_equipment_sale(self, world: SimulationWorld, amount: Decimal) -> Decimal:
        amt = money(amount)
        world.equipment_market_sales = money(world.equipment_market_sales + amt)
        return world.equipment_market_sales


@dataclass
class UnifiedSportsAdapters:
    infrastructure: SportsInfrastructureAdapter
    leagues_pro: SportsLeaguesProAdapter
    athlete_dev: SportsAthleteDevAdapter
    individual_outdoor: SportsIndividualOutdoorAdapter
    business_economy: SportsBusinessEconomyAdapter

    def package_names(self) -> List[str]:
        return [
            self.infrastructure.package_name,
            self.leagues_pro.package_name,
            self.athlete_dev.package_name,
            self.individual_outdoor.package_name,
            self.business_economy.package_name,
        ]


def build_default_adapters() -> UnifiedSportsAdapters:
    return UnifiedSportsAdapters(
        infrastructure=DefaultInfrastructureAdapter(),
        leagues_pro=DefaultLeaguesProAdapter(),
        athlete_dev=DefaultAthleteDevAdapter(),
        individual_outdoor=DefaultIndividualOutdoorAdapter(),
        business_economy=DefaultBusinessEconomyAdapter(),
    )


def seed_integrated_world(adapters: UnifiedSportsAdapters | None = None) -> SimulationWorld:
    """Seed a strictly fictional integrated world linked via Packages 01-05 adapters."""
    ad = adapters or build_default_adapters()
    world = SimulationWorld(current_date="2026-06-01")

    for spec in ad.infrastructure.list_stadiums():
        ad.infrastructure.open_stadium(world, spec)
    for center in ad.infrastructure.list_training_centers():
        world.training_centers[center.center_id] = center
        for sp in center.focus_sports:
            world.active_sports.add(sp)
    for sp in ad.individual_outdoor.list_outdoor_disciplines():
        world.active_sports.add(sp)
    for biz in ad.business_economy.list_businesses():
        world.businesses[biz.business_id] = biz

    # Seed fictional clubs & teams
    clubs_seed = [
        ("CLB-001", "Veridian Harbor FC", "Veridian Bay", "football", "STD-001", "2018-02-10", Decimal("850000.00"), 18000),
        ("CLB-002", "Solstice Athletic Club", "Veridian Bay", "football", "STD-001", "2016-07-01", Decimal("920000.00"), 21500),
        ("CLB-003", "Northcrest Falcons", "Northcrest", "football", "STD-003", "2019-04-15", Decimal("640000.00"), 14200),
        ("CLB-004", "Coral Haven Tides", "Coral Haven", "football", "STD-002", "2020-01-22", Decimal("580000.00"), 12800),
        ("CLB-005", "Amberwood Stags", "Cedar Valley", "basketball", "STD-003", "2017-09-09", Decimal("510000.00"), 9600),
        ("CLB-006", "Zenith Peak Hoops", "Northcrest", "basketball", "STD-003", "2021-03-14", Decimal("470000.00"), 8400),
    ]
    for cid, name, city, sport, sid, founded, cash, fans in clubs_seed:
        world.clubs[cid] = ClubState(
            club_id=cid,
            name=name,
            city=city,
            sport=sport,
            stadium_id=sid,
            founded_date=founded,
            cash_balance=cash,
            fan_base=fans,
        )
        tid = f"TM-{cid[-3:]}"
        world.teams[tid] = TeamState(team_id=tid, name=f"{name} First XI" if sport == "football" else f"{name} Pro", club_id=cid, sport=sport, is_pro=True)
        world.clubs[cid].team_ids.append(tid)

    # Seed coaches
    for idx, cid in enumerate(world.clubs, start=1):
        club = world.clubs[cid]
        coach_id = f"CCH-{idx:03d}"
        world.coaches[coach_id] = CoachState(
            coach_id=coach_id,
            name=f"Coach Rowan Vance {idx}",
            sport=club.sport,
            club_id=cid,
            daily_schedule=["08:00 tactical film", "10:00 pitch drills", "14:00 fitness review"],
        )
        club.coach_ids.append(coach_id)

    # Seed NPC athletes across clubs (all sighted by default: is_blind=False)
    sample_names = [
        "Darius Halstead", "Nadia Mehr", "Kian Soltani", "Tessa Lind", "Arjun Patel",
        "Farid Karimi", "Helena Brooks", "Samir Azar", "Caleb Mercer", "Mina Rahimi",
        "Devon Hart", "Layla Nouri", "Owen Gallagher", "Sora Takahashi", "Rami Haddad",
        "Iris Kowalski", "Tariq Mansoor", "Elena Novak", "Jude Whitman", "Parisa Adib",
        "Noah Bergman", "Zara Darvish", "Leo Castellano", "Hana Moradi",
    ]
    club_list = list(world.clubs.values())
    for i, nm in enumerate(sample_names, start=1):
        club = club_list[(i - 1) % len(club_list)]
        tid = club.team_ids[0]
        aid = f"ATH-{i:03d}"
        ath = AthleteState(
            athlete_id=aid,
            name=nm,
            sport=club.sport,
            age=19 + (i % 14),
            skill=money(Decimal("58.00") + Decimal(i % 25)),
            club_id=club.club_id,
            team_id=tid,
            is_player=False,
            is_blind=False,
        )
        world.athletes[aid] = ath
        world.teams[tid].roster_ids.append(aid)

    ad.leagues_pro.seed_leagues(world)
    return world
