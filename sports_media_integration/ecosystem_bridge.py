"""Section F: World Integration Bridge — All 12 Cross-Domain Links.

Links:
  1.  Clubs -> jobs
  2.  Athletes -> characters (is_blind=False default)
  3.  Training -> health
  4.  Matches -> calendar
  5.  Stadiums -> map
  6.  Stadiums -> transit
  7.  Clubs -> banking (Decimal)
  8.  Contracts -> legal (Decimal)
  9.  Media -> news engine
  10. Events -> tourism (Decimal)
  11. Equipment -> goods market (Decimal)
  12. Sports investment -> global economy (Decimal)
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List

from .models import SimulationWorld, ZERO, money


@dataclass
class WorldIntegrationSnapshot:
    clubs_to_jobs: List[Dict[str, Any]]
    athletes_to_characters: List[Dict[str, Any]]
    training_to_health: List[Dict[str, Any]]
    matches_to_calendar: List[Dict[str, Any]]
    stadiums_to_map: List[Dict[str, Any]]
    stadiums_to_transit: List[Dict[str, Any]]
    clubs_to_banking: List[Dict[str, Any]]
    contracts_to_legal: List[Dict[str, Any]]
    media_to_news_engine: Dict[str, Any]
    events_to_tourism: List[Dict[str, Any]]
    equipment_to_goods_market: Dict[str, Any]
    sports_investment_to_global_economy: Dict[str, Any]

    def link_count(self) -> int:
        return 12


class WorldEcosystemBridge:
    """Projects the integrated sports world into all 12 broader life-sim domains."""

    def build_snapshot(self, world: SimulationWorld, news_engine_ready: bool = True) -> WorldIntegrationSnapshot:
        clubs_jobs = [
            {
                "club_id": c.club_id,
                "club_name": c.name,
                "open_roles": ["athlete", "head_coach", "physio", "ticket_ops"],
            }
            for c in world.clubs.values()
        ]
        athletes_chars = [
            {
                "athlete_id": a.athlete_id,
                "character_name": a.name,
                "is_player": a.is_player,
                "is_blind": a.is_blind,
                "retired": a.retired,
            }
            for a in world.athletes.values()
        ]
        training_health = [
            {
                "athlete_id": a.athlete_id,
                "sessions": a.training_sessions,
                "health": str(a.health),
                "stamina": str(a.stamina),
            }
            for a in world.athletes.values()
        ]
        matches_calendar = [
            {
                "match_id": m.match_id,
                "date": m.date,
                "sport": m.sport,
                "stadium_id": m.stadium_id,
                "title": f"{m.home_team_id} vs {m.away_team_id}",
            }
            for m in world.matches.values()
        ]
        stadiums_map = [
            {
                "stadium_id": s.stadium_id,
                "name": s.name,
                "city": s.city,
                "lat": str(s.map_coordinates[0]),
                "lon": str(s.map_coordinates[1]),
            }
            for s in world.stadiums.values()
        ]
        stadiums_transit = [
            {
                "stadium_id": s.stadium_id,
                "line": s.transit_line,
                "station": s.transit_station,
            }
            for s in world.stadiums.values()
        ]
        clubs_banking = [
            {
                "club_id": c.club_id,
                "cash_balance": str(c.cash_balance),
                "total_revenue": str(c.total_revenue),
                "total_expense": str(c.total_expense),
                "net_profit": str(c.net_profit),
            }
            for c in world.clubs.values()
        ]
        contracts_legal = [
            {
                "contract_id": ctr.contract_id,
                "legal_ref": ctr.legal_ref or f"LEG-{ctr.contract_id}",
                "athlete_id": ctr.athlete_id,
                "club_id": ctr.club_id,
                "salary": str(ctr.salary),
                "signing_bonus": str(ctr.signing_bonus),
                "status": ctr.status,
            }
            for ctr in world.contracts.values()
        ]
        media_news = {
            "news_engine_connected": news_engine_ready,
            "verified_news_count": len(world.news_items),
            "ledger_events_count": len(world.event_ledger),
            "all_verified": all(n.verified for n in world.news_items),
        }
        events_tourism = [
            {
                "event_id": ev.event_id,
                "host_city": ev.host_city,
                "estimated_visitors": ev.tickets_sold + len(ev.participants),
                "lodging_impact": str(
                    ev.economic_report.lodging_spend if ev.economic_report else ZERO
                ),
                "transit_impact": str(
                    ev.economic_report.transit_spend if ev.economic_report else ZERO
                ),
            }
            for ev in world.major_events.values()
        ]
        biz_equipment_rev = sum(
            (b.annual_revenue for b in world.businesses.values() if b.category in {"equipment", "apparel"}),
            ZERO,
        )
        equipment_market = {
            "direct_equipment_sales": str(world.equipment_market_sales),
            "goods_sector_revenue": str(money(biz_equipment_rev)),
        }
        total_sponsor = sum((d.amount for d in world.sponsor_deals.values() if d.active), ZERO)
        global_econ = {
            "sports_investment_total": str(world.sports_investment_total),
            "active_sponsorship_volume": str(money(total_sponsor)),
            "business_count": len(world.businesses),
        }

        return WorldIntegrationSnapshot(
            clubs_to_jobs=clubs_jobs,
            athletes_to_characters=athletes_chars,
            training_to_health=training_health,
            matches_to_calendar=matches_calendar,
            stadiums_to_map=stadiums_map,
            stadiums_to_transit=stadiums_transit,
            clubs_to_banking=clubs_banking,
            contracts_to_legal=contracts_legal,
            media_to_news_engine=media_news,
            events_to_tourism=events_tourism,
            equipment_to_goods_market=equipment_market,
            sports_investment_to_global_economy=global_econ,
        )
