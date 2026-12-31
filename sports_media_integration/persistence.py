"""Section H: Persistence, Schema v0 -> v1 Migration & Duplicate-Result Guard.

Safely serializes Decimal values as exact strings, supports schema_version = 1
with automatic v0 -> v1 migration, and enforces idempotent reload deduplication
so match results can never be duplicated across save/load cycles.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Set, Tuple

from .models import (
    AthleteState,
    CharacterMemory,
    ClubMembership,
    ClubState,
    CoachState,
    Contract,
    EventArchiveEntry,
    EventEconomicReport,
    EventResultEntry,
    LeagueStanding,
    LeagueState,
    MajorEvent,
    MajorEventType,
    MatchRecord,
    NewsItem,
    NewsType,
    SimulationWorld,
    SponsorDeal,
    SportsBusiness,
    StadiumSpec,
    TeamState,
    TrainingCenterSpec,
    WorldEventRecord,
    WorldRecord,
    money,
)

SCHEMA_VERSION = 1


def serialize_world(world: SimulationWorld) -> Dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "current_date": world.current_date,
        "active_sports": sorted(world.active_sports),
        "equipment_market_sales": str(world.equipment_market_sales),
        "sports_investment_total": str(world.sports_investment_total),
        "stadiums": {
            sid: {
                "stadium_id": s.stadium_id,
                "name": s.name,
                "city": s.city,
                "capacity": s.capacity,
                "sports_supported": list(s.sports_supported),
                "transit_line": s.transit_line,
                "transit_station": s.transit_station,
                "map_coordinates": [str(s.map_coordinates[0]), str(s.map_coordinates[1])],
                "opened_date": s.opened_date,
            }
            for sid, s in world.stadiums.items()
        },
        "training_centers": {
            cid: {
                "center_id": c.center_id,
                "name": c.name,
                "city": c.city,
                "focus_sports": list(c.focus_sports),
                "daily_capacity": c.daily_capacity,
                "equipment_grade": c.equipment_grade,
            }
            for cid, c in world.training_centers.items()
        },
        "businesses": {
            bid: {
                "business_id": b.business_id,
                "name": b.name,
                "category": b.category,
                "annual_revenue": str(b.annual_revenue),
                "sponsorship_spend": str(b.sponsorship_spend),
            }
            for bid, b in world.businesses.items()
        },
        "clubs": {
            cid: {
                "club_id": c.club_id,
                "name": c.name,
                "city": c.city,
                "sport": c.sport,
                "founded_date": c.founded_date,
                "stadium_id": c.stadium_id,
                "cash_balance": str(c.cash_balance),
                "ticket_revenue": str(c.ticket_revenue),
                "sponsorship_revenue": str(c.sponsorship_revenue),
                "membership_revenue": str(c.membership_revenue),
                "payroll_expense": str(c.payroll_expense),
                "operating_expense": str(c.operating_expense),
                "npc_founded": c.npc_founded,
                "fan_base": c.fan_base,
                "coach_ids": list(c.coach_ids),
                "team_ids": list(c.team_ids),
            }
            for cid, c in world.clubs.items()
        },
        "teams": {
            tid: {
                "team_id": t.team_id,
                "name": t.name,
                "club_id": t.club_id,
                "sport": t.sport,
                "league_id": t.league_id,
                "is_pro": t.is_pro,
                "roster_ids": list(t.roster_ids),
            }
            for tid, t in world.teams.items()
        },
        "athletes": {
            aid: {
                "athlete_id": a.athlete_id,
                "name": a.name,
                "sport": a.sport,
                "age": a.age,
                "skill": str(a.skill),
                "stamina": str(a.stamina),
                "health": str(a.health),
                "club_id": a.club_id,
                "team_id": a.team_id,
                "is_player": a.is_player,
                "is_blind": a.is_blind,
                "retired": a.retired,
                "training_sessions": a.training_sessions,
                "career_history": list(a.career_history),
                "memories": [
                    {
                        "memory_id": m.memory_id,
                        "character_id": m.character_id,
                        "event_id": m.event_id,
                        "summary_en": m.summary_en,
                        "summary_fa": m.summary_fa,
                        "recorded_date": m.recorded_date,
                    }
                    for m in a.memories
                ],
            }
            for aid, a in world.athletes.items()
        },
        "coaches": {
            cid: {
                "coach_id": c.coach_id,
                "name": c.name,
                "sport": c.sport,
                "club_id": c.club_id,
                "daily_schedule": list(c.daily_schedule),
            }
            for cid, c in world.coaches.items()
        },
        "memberships": {
            mid: {
                "membership_id": m.membership_id,
                "athlete_id": m.athlete_id,
                "club_id": m.club_id,
                "tier": m.tier,
                "monthly_fee": str(m.monthly_fee),
                "active": m.active,
                "joined_date": m.joined_date,
            }
            for mid, m in world.memberships.items()
        },
        "contracts": {
            cid: {
                "contract_id": c.contract_id,
                "athlete_id": c.athlete_id,
                "club_id": c.club_id,
                "team_id": c.team_id,
                "salary": str(c.salary),
                "signing_bonus": str(c.signing_bonus),
                "term_months": c.term_months,
                "start_date": c.start_date,
                "status": c.status,
                "legal_ref": c.legal_ref,
            }
            for cid, c in world.contracts.items()
        },
        "sponsor_deals": {
            did: {
                "deal_id": d.deal_id,
                "sponsor_business_id": d.sponsor_business_id,
                "target_club_id": d.target_club_id,
                "amount": str(d.amount),
                "start_date": d.start_date,
                "duration_months": d.duration_months,
                "active": d.active,
            }
            for did, d in world.sponsor_deals.items()
        },
        "leagues": {
            lid: {
                "league_id": lg.league_id,
                "name": lg.name,
                "sport": lg.sport,
                "season": lg.season,
                "team_ids": list(lg.team_ids),
                "standings": {
                    tid: {
                        "team_id": st.team_id,
                        "team_name": st.team_name,
                        "played": st.played,
                        "won": st.won,
                        "drawn": st.drawn,
                        "lost": st.lost,
                        "goals_for": st.goals_for,
                        "goals_against": st.goals_against,
                        "points": st.points,
                    }
                    for tid, st in lg.standings.items()
                },
            }
            for lid, lg in world.leagues.items()
        },
        "matches": [
            {
                "match_id": m.match_id,
                "league_id": m.league_id,
                "event_id": m.event_id,
                "sport": m.sport,
                "home_team_id": m.home_team_id,
                "away_team_id": m.away_team_id,
                "home_score": m.home_score,
                "away_score": m.away_score,
                "stadium_id": m.stadium_id,
                "date": m.date,
                "attendance": m.attendance,
                "ticket_revenue": str(m.ticket_revenue),
                "is_player_involved": m.is_player_involved,
            }
            for m in world.matches.values()
        ],
        "records": {
            rid: {
                "record_id": r.record_id,
                "sport": r.sport,
                "category": r.category,
                "athlete_id": r.athlete_id,
                "value": str(r.value),
                "unit": r.unit,
                "achieved_date": r.achieved_date,
                "event_id": r.event_id,
            }
            for rid, r in world.records.items()
        },
        "major_events": {
            eid: {
                "event_id": ev.event_id,
                "name": ev.name,
                "event_type": ev.event_type.value,
                "sport_scope": ev.sport_scope,
                "host_city": ev.host_city,
                "stadium_id": ev.stadium_id,
                "start_date": ev.start_date,
                "end_date": ev.end_date,
                "capacity": ev.capacity,
                "ruleset": ev.ruleset,
                "budget": str(ev.budget),
                "ticket_price": str(ev.ticket_price),
                "lodging_rate_per_person": str(ev.lodging_rate_per_person),
                "transit_cost_per_person": str(ev.transit_cost_per_person),
                "participants": list(ev.participants),
                "teams": list(ev.teams),
                "officials": list(ev.officials),
                "staff": list(ev.staff),
                "tickets_sold": ev.tickets_sold,
                "results": [
                    {
                        "entry_id": r.entry_id,
                        "discipline": r.discipline,
                        "participant_id": r.participant_id,
                        "participant_name": r.participant_name,
                        "team_or_nation": r.team_or_nation,
                        "rank": r.rank,
                        "score_display": r.score_display,
                        "medal": r.medal,
                    }
                    for r in ev.results
                ],
                "medal_table": ev.medal_table,
                "economic_report": (
                    {
                        "event_id": ev.economic_report.event_id,
                        "ticket_revenue": str(ev.economic_report.ticket_revenue),
                        "sponsorship_revenue": str(ev.economic_report.sponsorship_revenue),
                        "broadcast_revenue": str(ev.economic_report.broadcast_revenue),
                        "lodging_spend": str(ev.economic_report.lodging_spend),
                        "transit_spend": str(ev.economic_report.transit_spend),
                        "staffing_cost": str(ev.economic_report.staffing_cost),
                        "officiating_cost": str(ev.economic_report.officiating_cost),
                        "venue_cost": str(ev.economic_report.venue_cost),
                    }
                    if ev.economic_report
                    else None
                ),
                "archived": ev.archived,
                "weather_closed": ev.weather_closed,
            }
            for eid, ev in world.major_events.items()
        },
        "event_archive": {
            eid: {
                "event_id": a.event_id,
                "name": a.name,
                "event_type": a.event_type,
                "host_city": a.host_city,
                "start_date": a.start_date,
                "end_date": a.end_date,
                "tickets_sold": a.tickets_sold,
                "participants_count": a.participants_count,
                "net_profit": str(a.net_profit),
                "champion": a.champion,
            }
            for eid, a in world.event_archive.items()
        },
        "event_ledger": {
            eid: {
                "event_id": rec.event_id,
                "event_type": rec.event_type.value,
                "date": rec.date,
                "summary": rec.summary,
                "payload": rec.payload,
            }
            for eid, rec in world.event_ledger.items()
        },
        "news_items": [
            {
                "news_id": n.news_id,
                "news_type": n.news_type.value,
                "source_event_id": n.source_event_id,
                "headline_en": n.headline_en,
                "headline_fa": n.headline_fa,
                "body_en": n.body_en,
                "body_fa": n.body_fa,
                "agency_name": n.agency_name,
                "journalist_name": n.journalist_name,
                "published_date": n.published_date,
                "verified": n.verified,
            }
            for n in world.news_items
        ],
    }


def migrate_v0_to_v1(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Migrate legacy schema_version 0 payload to schema_version 1."""
    data = dict(raw)
    data["schema_version"] = SCHEMA_VERSION
    data.setdefault("active_sports", [])
    data.setdefault("equipment_market_sales", "0.00")
    data.setdefault("sports_investment_total", "0.00")
    data.setdefault("stadiums", {})
    data.setdefault("training_centers", {})
    data.setdefault("businesses", {})
    data.setdefault("clubs", {})
    data.setdefault("teams", {})
    data.setdefault("athletes", {})
    data.setdefault("coaches", {})
    data.setdefault("memberships", {})
    data.setdefault("contracts", {})
    data.setdefault("sponsor_deals", {})
    data.setdefault("leagues", {})
    data.setdefault("matches", [])
    data.setdefault("records", {})
    data.setdefault("major_events", {})
    data.setdefault("event_archive", {})
    data.setdefault("event_ledger", {})
    data.setdefault("news_items", [])
    # Ensure athletes migrated from v0 default to sighted (is_blind=False)
    for ath in data["athletes"].values():
        ath.setdefault("is_blind", False)
        ath.setdefault("memories", [])
        ath.setdefault("career_history", [])
    return data


def deserialize_world(raw: Dict[str, Any]) -> SimulationWorld:
    ver = int(raw.get("schema_version", 0))
    if ver == 0:
        data = migrate_v0_to_v1(raw)
    elif ver == SCHEMA_VERSION:
        data = raw
    else:
        raise ValueError(f"Unsupported schema_version: {ver}")

    world = SimulationWorld(
        schema_version=SCHEMA_VERSION,
        current_date=data.get("current_date", "2026-06-01"),
        active_sports=set(data.get("active_sports", [])),
        equipment_market_sales=money(data.get("equipment_market_sales", "0.00")),
        sports_investment_total=money(data.get("sports_investment_total", "0.00")),
    )

    for sid, s in data.get("stadiums", {}).items():
        coords = s["map_coordinates"]
        world.stadiums[sid] = StadiumSpec(
            stadium_id=s["stadium_id"],
            name=s["name"],
            city=s["city"],
            capacity=int(s["capacity"]),
            sports_supported=list(s["sports_supported"]),
            transit_line=s["transit_line"],
            transit_station=s["transit_station"],
            map_coordinates=(money(coords[0]), money(coords[1])),
            opened_date=s["opened_date"],
        )

    for cid, c in data.get("training_centers", {}).items():
        world.training_centers[cid] = TrainingCenterSpec(**c)

    for bid, b in data.get("businesses", {}).items():
        world.businesses[bid] = SportsBusiness(
            business_id=b["business_id"],
            name=b["name"],
            category=b["category"],
            annual_revenue=money(b["annual_revenue"]),
            sponsorship_spend=money(b["sponsorship_spend"]),
        )

    for cid, c in data.get("clubs", {}).items():
        world.clubs[cid] = ClubState(
            club_id=c["club_id"],
            name=c["name"],
            city=c["city"],
            sport=c["sport"],
            founded_date=c["founded_date"],
            stadium_id=c.get("stadium_id"),
            cash_balance=money(c.get("cash_balance", "0.00")),
            ticket_revenue=money(c.get("ticket_revenue", "0.00")),
            sponsorship_revenue=money(c.get("sponsorship_revenue", "0.00")),
            membership_revenue=money(c.get("membership_revenue", "0.00")),
            payroll_expense=money(c.get("payroll_expense", "0.00")),
            operating_expense=money(c.get("operating_expense", "0.00")),
            npc_founded=bool(c.get("npc_founded", False)),
            fan_base=int(c.get("fan_base", 1000)),
            coach_ids=list(c.get("coach_ids", [])),
            team_ids=list(c.get("team_ids", [])),
        )

    for tid, t in data.get("teams", {}).items():
        world.teams[tid] = TeamState(**t)

    for aid, a in data.get("athletes", {}).items():
        mems = [CharacterMemory(**m) for m in a.get("memories", [])]
        world.athletes[aid] = AthleteState(
            athlete_id=a["athlete_id"],
            name=a["name"],
            sport=a["sport"],
            age=int(a["age"]),
            skill=money(a["skill"]),
            stamina=money(a.get("stamina", "80.00")),
            health=money(a.get("health", "95.00")),
            club_id=a.get("club_id"),
            team_id=a.get("team_id"),
            is_player=bool(a.get("is_player", False)),
            is_blind=bool(a.get("is_blind", False)),
            retired=bool(a.get("retired", False)),
            training_sessions=int(a.get("training_sessions", 0)),
            career_history=list(a.get("career_history", [])),
            memories=mems,
        )

    for cid, c in data.get("coaches", {}).items():
        world.coaches[cid] = CoachState(**c)

    for mid, m in data.get("memberships", {}).items():
        world.memberships[mid] = ClubMembership(
            membership_id=m["membership_id"],
            athlete_id=m["athlete_id"],
            club_id=m["club_id"],
            tier=m["tier"],
            monthly_fee=money(m["monthly_fee"]),
            active=bool(m.get("active", True)),
            joined_date=m.get("joined_date", "2026-01-01"),
        )

    for cid, c in data.get("contracts", {}).items():
        world.contracts[cid] = Contract(
            contract_id=c["contract_id"],
            athlete_id=c["athlete_id"],
            club_id=c["club_id"],
            team_id=c["team_id"],
            salary=money(c["salary"]),
            signing_bonus=money(c["signing_bonus"]),
            term_months=int(c["term_months"]),
            start_date=c["start_date"],
            status=c.get("status", "active"),
            legal_ref=c.get("legal_ref", ""),
        )

    for did, d in data.get("sponsor_deals", {}).items():
        world.sponsor_deals[did] = SponsorDeal(
            deal_id=d["deal_id"],
            sponsor_business_id=d["sponsor_business_id"],
            target_club_id=d["target_club_id"],
            amount=money(d["amount"]),
            start_date=d["start_date"],
            duration_months=int(d["duration_months"]),
            active=bool(d.get("active", True)),
        )

    for lid, lg in data.get("leagues", {}).items():
        standings = {
            tid: LeagueStanding(**st) for tid, st in lg.get("standings", {}).items()
        }
        world.leagues[lid] = LeagueState(
            league_id=lg["league_id"],
            name=lg["name"],
            sport=lg["sport"],
            season=lg["season"],
            team_ids=list(lg.get("team_ids", [])),
            standings=standings,
        )

    # Idempotent match deduplication by match_id AND deterministic fingerprint
    raw_matches = data.get("matches", [])
    if isinstance(raw_matches, dict):
        raw_matches = list(raw_matches.values())
    seen_ids: Set[str] = set()
    seen_fps: Set[Tuple[str, str, str, str, int, int]] = set()
    for m in raw_matches:
        rec = MatchRecord(
            match_id=m["match_id"],
            league_id=m.get("league_id"),
            event_id=m["event_id"],
            sport=m["sport"],
            home_team_id=m["home_team_id"],
            away_team_id=m["away_team_id"],
            home_score=int(m["home_score"]),
            away_score=int(m["away_score"]),
            stadium_id=m["stadium_id"],
            date=m["date"],
            attendance=int(m.get("attendance", 0)),
            ticket_revenue=money(m.get("ticket_revenue", "0.00")),
            is_player_involved=bool(m.get("is_player_involved", False)),
        )
        fp = rec.fingerprint()
        if rec.match_id in seen_ids or fp in seen_fps:
            continue
        seen_ids.add(rec.match_id)
        seen_fps.add(fp)
        world.matches[rec.match_id] = rec

    for rid, r in data.get("records", {}).items():
        world.records[rid] = WorldRecord(
            record_id=r["record_id"],
            sport=r["sport"],
            category=r["category"],
            athlete_id=r["athlete_id"],
            value=money(r["value"]),
            unit=r["unit"],
            achieved_date=r["achieved_date"],
            event_id=r["event_id"],
        )

    for eid, ev in data.get("major_events", {}).items():
        eco = EventEconomicReport(**ev["economic_report"]) if ev.get("economic_report") else None
        results = [EventResultEntry(**r) for r in ev.get("results", [])]
        world.major_events[eid] = MajorEvent(
            event_id=ev["event_id"],
            name=ev["name"],
            event_type=MajorEventType(ev["event_type"]),
            sport_scope=ev["sport_scope"],
            host_city=ev["host_city"],
            stadium_id=ev["stadium_id"],
            start_date=ev["start_date"],
            end_date=ev["end_date"],
            capacity=int(ev["capacity"]),
            ruleset=ev["ruleset"],
            budget=money(ev["budget"]),
            ticket_price=money(ev["ticket_price"]),
            lodging_rate_per_person=money(ev["lodging_rate_per_person"]),
            transit_cost_per_person=money(ev["transit_cost_per_person"]),
            participants=list(ev.get("participants", [])),
            teams=list(ev.get("teams", [])),
            officials=list(ev.get("officials", [])),
            staff=list(ev.get("staff", [])),
            tickets_sold=int(ev.get("tickets_sold", 0)),
            results=results,
            medal_table=dict(ev.get("medal_table", {})),
            economic_report=eco,
            archived=bool(ev.get("archived", False)),
            weather_closed=bool(ev.get("weather_closed", False)),
        )

    for eid, a in data.get("event_archive", {}).items():
        world.event_archive[eid] = EventArchiveEntry(
            event_id=a["event_id"],
            name=a["name"],
            event_type=a["event_type"],
            host_city=a["host_city"],
            start_date=a["start_date"],
            end_date=a["end_date"],
            tickets_sold=int(a["tickets_sold"]),
            participants_count=int(a["participants_count"]),
            net_profit=money(a["net_profit"]),
            champion=a["champion"],
        )

    for eid, rec in data.get("event_ledger", {}).items():
        world.event_ledger[eid] = WorldEventRecord(
            event_id=rec["event_id"],
            event_type=NewsType(rec["event_type"]),
            date=rec["date"],
            summary=rec["summary"],
            payload=dict(rec.get("payload", {})),
        )

    seen_news: Set[Tuple[str, str]] = set()
    for n in data.get("news_items", []):
        key = (n["news_type"], n["source_event_id"])
        if key in seen_news:
            continue
        seen_news.add(key)
        world.news_items.append(
            NewsItem(
                news_id=n["news_id"],
                news_type=NewsType(n["news_type"]),
                source_event_id=n["source_event_id"],
                headline_en=n["headline_en"],
                headline_fa=n["headline_fa"],
                body_en=n["body_en"],
                body_fa=n["body_fa"],
                agency_name=n["agency_name"],
                journalist_name=n["journalist_name"],
                published_date=n["published_date"],
                verified=bool(n.get("verified", True)),
            )
        )

    return world


def save_world_json(world: SimulationWorld, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(serialize_world(world), indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def load_world_json(path: str | Path) -> SimulationWorld:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return deserialize_world(raw)
