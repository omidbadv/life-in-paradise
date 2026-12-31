"""Section E: Autonomous Athlete & Ecosystem AI.

Handles independent athlete training, coach daily schedules, club-switch
decisions, contract negotiations (Decimal), independent competition entry,
skill growth, decline, retirement, NPC-founded new clubs, independent sponsor
activity, fan attendance, player-absent venue activity, and character sports
memories (is_blind=False default).
"""

from __future__ import annotations

import random
from decimal import Decimal
from typing import Dict, List, Optional

from .adapters import UnifiedSportsAdapters
from .models import (
    CharacterMemory,
    ClubState,
    Contract,
    MatchRecord,
    NewsType,
    SimulationWorld,
    SponsorDeal,
    TeamState,
    money,
)


class AutonomousSportsAI:
    """Deterministic seedable AI driving independent sports ecosystem life."""

    def __init__(self, seed: int = 2026) -> None:
        self._rng = random.Random(seed)

    def run_daily_cycle(
        self,
        world: SimulationWorld,
        adapters: UnifiedSportsAdapters,
        player_present: bool = False,
    ) -> Dict[str, int]:
        summary = {
            "athletes_trained": 0,
            "coaches_scheduled": 0,
            "transfers": 0,
            "contracts_signed": 0,
            "retirements": 0,
            "matches_played": 0,
            "sponsors_signed": 0,
            "clubs_founded": 0,
        }

        # 1. Coach daily schedules
        for coach in world.coaches.values():
            coach.daily_schedule = [
                f"{world.current_date} 08:00 video analysis",
                f"{world.current_date} 10:00 {coach.sport} drills",
                f"{world.current_date} 15:00 conditioning",
            ]
            summary["coaches_scheduled"] += 1

        # 2. Independent athlete training, skill growth, decline, retirement
        for ath in list(world.athletes.values()):
            if ath.is_player or ath.retired:
                continue
            if ath.age >= 36:
                ath.skill = money(max(Decimal("30.00"), ath.skill - Decimal("0.80")))
                ath.career_history.append(f"{world.current_date}: age decline ({ath.skill})")
                if ath.age >= 39 or ath.skill <= Decimal("38.00"):
                    ath.retired = True
                    ath.career_history.append(f"{world.current_date}: retired from {ath.sport}")
                    summary["retirements"] += 1
                    continue
            else:
                adapters.athlete_dev.train_athlete(world, ath.athlete_id, Decimal("0.75"))
                summary["athletes_trained"] += 1

            # Optional autonomous club switch / contract negotiation
            if ath.skill >= Decimal("74.00") and ath.club_id and self._rng.random() < 0.08:
                candidates = [
                    c for c in world.clubs.values()
                    if c.sport == ath.sport and c.club_id != ath.club_id
                ]
                if candidates:
                    new_club = self._rng.choice(candidates)
                    self.transfer_athlete(world, ath.athlete_id, new_club.club_id)
                    summary["transfers"] += 1
                    salary = money(Decimal("12000.00") + ath.skill * Decimal("350.00"))
                    self.negotiate_contract(world, ath.athlete_id, new_club.club_id, salary, 24)
                    summary["contracts_signed"] += 1

        # 3. Independent sponsor activity
        if world.businesses and world.clubs and self._rng.random() < 0.25:
            biz = self._rng.choice(list(world.businesses.values()))
            club = self._rng.choice(list(world.clubs.values()))
            deal_id = f"SPN-{len(world.sponsor_deals) + 1:04d}"
            deal = SponsorDeal(
                deal_id=deal_id,
                sponsor_business_id=biz.business_id,
                target_club_id=club.club_id,
                amount=money(Decimal("45000.00") + Decimal(self._rng.randint(0, 55000))),
                start_date=world.current_date,
                duration_months=12,
            )
            adapters.business_economy.register_sponsor_deal(world, deal)
            summary["sponsors_signed"] += 1

        # 4. Player-absent venue activity (NPC vs NPC match)
        if not player_present:
            for league in world.leagues.values():
                if len(league.team_ids) >= 2:
                    t1, t2 = self._rng.sample(league.team_ids, 2)
                    match = self._play_npc_match(world, adapters, league.league_id, t1, t2)
                    if match:
                        summary["matches_played"] += 1
                        break

        return summary

    def transfer_athlete(self, world: SimulationWorld, athlete_id: str, new_club_id: str) -> None:
        ath = world.athletes[athlete_id]
        old_club_id = ath.club_id
        old_team_id = ath.team_id
        if old_team_id and old_team_id in world.teams and athlete_id in world.teams[old_team_id].roster_ids:
            world.teams[old_team_id].roster_ids.remove(athlete_id)

        new_club = world.clubs[new_club_id]
        new_team_id = new_club.team_ids[0] if new_club.team_ids else None
        ath.club_id = new_club_id
        ath.team_id = new_team_id
        if new_team_id and athlete_id not in world.teams[new_team_id].roster_ids:
            world.teams[new_team_id].roster_ids.append(athlete_id)

        old_name = world.clubs[old_club_id].name if old_club_id and old_club_id in world.clubs else "Free Agent"
        eid = f"EVT-TRF-{athlete_id}-{len(world.event_ledger) + 1:04d}"
        ath.career_history.append(f"{world.current_date}: transferred {old_name} -> {new_club.name}")
        ath.memories.append(
            CharacterMemory(
                memory_id=f"MEM-{len(ath.memories) + 1:03d}",
                character_id=athlete_id,
                event_id=eid,
                summary_en=f"Transferred from {old_name} to {new_club.name}.",
                summary_fa=f"انتقال از {old_name} به {new_club.name}.",
                recorded_date=world.current_date,
            )
        )
        world.record_event(
            event_id=eid,
            event_type=NewsType.TRANSFER,
            summary=f"{ath.name} transferred from {old_name} to {new_club.name}",
            payload={"athlete_id": athlete_id, "from_club_id": old_club_id, "to_club_id": new_club_id},
        )

    def negotiate_contract(
        self,
        world: SimulationWorld,
        athlete_id: str,
        club_id: str,
        salary: Decimal,
        term_months: int = 24,
        signing_bonus: Decimal = Decimal("5000.00"),
    ) -> Contract:
        ath = world.athletes[athlete_id]
        club = world.clubs[club_id]
        tid = club.team_ids[0]
        cid = f"CTR-{len(world.contracts) + 1:04d}"
        sal = money(salary)
        bonus = money(signing_bonus)
        contract = Contract(
            contract_id=cid,
            athlete_id=athlete_id,
            club_id=club_id,
            team_id=tid,
            salary=sal,
            signing_bonus=bonus,
            term_months=term_months,
            start_date=world.current_date,
            legal_ref=f"LEG-{cid}",
        )
        world.contracts[cid] = contract
        club.payroll_expense = money(club.payroll_expense + sal)
        club.cash_balance = money(club.cash_balance - bonus)

        eid = f"EVT-CTR-{cid}"
        world.record_event(
            event_id=eid,
            event_type=NewsType.NEW_CONTRACT,
            summary=f"{ath.name} signed a {term_months}-month contract with {club.name} at {sal}",
            payload={"contract_id": cid, "athlete_id": athlete_id, "club_id": club_id, "salary": str(sal)},
        )
        ath.memories.append(
            CharacterMemory(
                memory_id=f"MEM-{len(ath.memories) + 1:03d}",
                character_id=athlete_id,
                event_id=eid,
                summary_en=f"Signed pro contract with {club.name}.",
                summary_fa=f"امضای قرارداد حرفه‌ای با {club.name}.",
                recorded_date=world.current_date,
            )
        )
        return contract

    def npc_found_club(
        self,
        world: SimulationWorld,
        name: str,
        city: str,
        sport: str,
        stadium_id: str,
        seed_cash: Decimal = Decimal("300000.00"),
    ) -> ClubState:
        cid = f"CLB-NPC-{len(world.clubs) + 1:03d}"
        club = ClubState(
            club_id=cid,
            name=name,
            city=city,
            sport=sport,
            founded_date=world.current_date,
            stadium_id=stadium_id,
            cash_balance=money(seed_cash),
            npc_founded=True,
            fan_base=3200,
        )
        tid = f"TM-NPC-{len(world.teams) + 1:03d}"
        world.clubs[cid] = club
        world.teams[tid] = TeamState(team_id=tid, name=f"{name} Squad", club_id=cid, sport=sport, is_pro=False)
        club.team_ids.append(tid)
        world.active_sports.add(sport)
        world.record_event(
            event_id=f"EVT-CLB-{cid}",
            event_type=NewsType.CLUB_FOUNDING,
            summary=f"NPC-founded club {name} launched in {city} ({sport})",
            payload={"club_id": cid, "name": name, "city": city, "sport": sport},
        )
        return club

    def _play_npc_match(
        self,
        world: SimulationWorld,
        adapters: UnifiedSportsAdapters,
        league_id: str,
        home_team_id: str,
        away_team_id: str,
    ) -> Optional[MatchRecord]:
        home = world.teams[home_team_id]
        away = world.teams[away_team_id]
        home_club = world.clubs[home.club_id]
        stadium_id = home_club.stadium_id or "STD-001"
        cap = world.stadiums[stadium_id].capacity if stadium_id in world.stadiums else 20000
        attendance = min(cap, max(2500, int(home_club.fan_base * (0.65 + self._rng.random() * 0.35))))
        ticket_price = Decimal("28.00") if home.sport == "football" else Decimal("22.00")
        ticket_rev = money(Decimal(attendance) * ticket_price)

        hs = self._rng.randint(0, 4) if home.sport == "football" else self._rng.randint(72, 110)
        aws = self._rng.randint(0, 4) if home.sport == "football" else self._rng.randint(72, 110)
        mid = f"MCH-{len(world.matches) + 1:05d}"
        match = MatchRecord(
            match_id=mid,
            league_id=league_id,
            event_id=f"EVT-MCH-{mid}",
            sport=home.sport,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            home_score=hs,
            away_score=aws,
            stadium_id=stadium_id,
            date=world.current_date,
            attendance=attendance,
            ticket_revenue=ticket_rev,
            is_player_involved=False,
        )
        adapters.leagues_pro.record_match(world, match)
        return match
