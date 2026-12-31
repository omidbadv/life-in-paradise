"""Section D: Full Event Management System.

Handles host selection, venue, dates, participant & team registration, ruleset,
officiating, ticket sales (Decimal), lodging booking (Decimal), transit planning
(Decimal), capacity enforcement, staff management, result recording, medal
table, Decimal economic report, and event archiving.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from .models import (
    EventArchiveEntry,
    EventEconomicReport,
    EventResultEntry,
    MajorEvent,
    MajorEventType,
    NewsType,
    SimulationWorld,
    ZERO,
    money,
)


class EventCapacityError(ValueError):
    """Raised when ticket sales exceed stadium/event capacity."""


class EventManager:
    """Orchestrates lifecycle and exact Decimal economics for major events."""

    def create_event(
        self,
        world: SimulationWorld,
        event_id: str,
        name: str,
        event_type: MajorEventType,
        sport_scope: str,
        host_city: str,
        stadium_id: str,
        start_date: str,
        end_date: str,
        capacity: int,
        ruleset: str,
        budget: Decimal,
        ticket_price: Decimal,
        lodging_rate_per_person: Decimal,
        transit_cost_per_person: Decimal,
    ) -> MajorEvent:
        ev = MajorEvent(
            event_id=event_id,
            name=name,
            event_type=event_type,
            sport_scope=sport_scope,
            host_city=host_city,
            stadium_id=stadium_id,
            start_date=start_date,
            end_date=end_date,
            capacity=capacity,
            ruleset=ruleset,
            budget=money(budget),
            ticket_price=money(ticket_price),
            lodging_rate_per_person=money(lodging_rate_per_person),
            transit_cost_per_person=money(transit_cost_per_person),
        )
        world.major_events[event_id] = ev
        return ev

    def select_host(self, world: SimulationWorld, event_id: str, host_city: str, stadium_id: str) -> None:
        ev = world.major_events[event_id]
        ev.host_city = host_city
        ev.stadium_id = stadium_id
        if stadium_id in world.stadiums:
            ev.capacity = min(ev.capacity, world.stadiums[stadium_id].capacity) if ev.capacity else world.stadiums[stadium_id].capacity

    def register_participant(self, world: SimulationWorld, event_id: str, athlete_id: str) -> None:
        ev = world.major_events[event_id]
        if athlete_id not in ev.participants:
            ev.participants.append(athlete_id)

    def register_team(self, world: SimulationWorld, event_id: str, team_id: str) -> None:
        ev = world.major_events[event_id]
        if team_id not in ev.teams:
            ev.teams.append(team_id)

    def assign_officials(self, world: SimulationWorld, event_id: str, officials: List[str]) -> None:
        ev = world.major_events[event_id]
        for off in officials:
            if off not in ev.officials:
                ev.officials.append(off)

    def assign_staff(self, world: SimulationWorld, event_id: str, staff: List[str]) -> None:
        ev = world.major_events[event_id]
        for member in staff:
            if member not in ev.staff:
                ev.staff.append(member)

    def sell_tickets(self, world: SimulationWorld, event_id: str, quantity: int) -> Decimal:
        ev = world.major_events[event_id]
        if quantity < 0:
            raise ValueError("Ticket quantity cannot be negative.")
        if ev.tickets_sold + quantity > ev.capacity:
            raise EventCapacityError(
                f"Cannot sell {quantity} tickets for {ev.name}: sold {ev.tickets_sold}, capacity {ev.capacity}."
            )
        ev.tickets_sold += quantity
        return money(ev.ticket_price * Decimal(quantity))

    def record_result(
        self,
        world: SimulationWorld,
        event_id: str,
        discipline: str,
        participant_id: str,
        participant_name: str,
        team_or_nation: str,
        rank: int,
        score_display: str,
        medal: Optional[str] = None,
    ) -> EventResultEntry:
        ev = world.major_events[event_id]
        entry = EventResultEntry(
            entry_id=f"RES-{event_id}-{len(ev.results) + 1:03d}",
            discipline=discipline,
            participant_id=participant_id,
            participant_name=participant_name,
            team_or_nation=team_or_nation,
            rank=rank,
            score_display=score_display,
            medal=medal,
        )
        ev.results.append(entry)
        if medal in {"gold", "silver", "bronze"}:
            row = ev.medal_table.setdefault(team_or_nation, {"gold": 0, "silver": 0, "bronze": 0})
            row[medal] += 1
        if rank == 1 and medal == "gold":
            world.record_event(
                event_id=f"EVT-CHMP-{event_id}-{discipline.replace(' ', '_')}",
                event_type=NewsType.CHAMPIONSHIP,
                summary=f"{participant_name} ({team_or_nation}) won gold in {discipline} at {ev.name}",
                payload={"event_id": event_id, "winner": participant_name, "discipline": discipline},
            )
        return entry

    def trigger_weather_closure(self, world: SimulationWorld, event_id: str, reason: str) -> None:
        ev = world.major_events[event_id]
        ev.weather_closed = True
        world.record_event(
            event_id=f"EVT-WTH-{event_id}",
            event_type=NewsType.EVENT_WEATHER_CLOSURE,
            summary=f"{ev.name} paused due to weather: {reason}",
            payload={"event_id": event_id, "reason": reason},
        )

    def generate_economic_report(
        self,
        world: SimulationWorld,
        event_id: str,
        sponsorship_revenue: Decimal = ZERO,
        broadcast_revenue: Decimal = ZERO,
        nights: int = 3,
        venue_cost: Optional[Decimal] = None,
    ) -> EventEconomicReport:
        ev = world.major_events[event_id]
        ticket_rev = money(ev.ticket_price * Decimal(ev.tickets_sold))
        headcount = len(ev.participants) + len(ev.staff) + len(ev.officials)
        lodging = money(ev.lodging_rate_per_person * Decimal(headcount) * Decimal(nights))
        transit = money(ev.transit_cost_per_person * Decimal(headcount))
        staffing = money(Decimal("180.00") * Decimal(len(ev.staff)) * Decimal(nights))
        officiating = money(Decimal("260.00") * Decimal(len(ev.officials)) * Decimal(nights))
        v_cost = money(venue_cost if venue_cost is not None else ev.budget * Decimal("0.20"))

        report = EventEconomicReport(
            event_id=event_id,
            ticket_revenue=ticket_rev,
            sponsorship_revenue=money(sponsorship_revenue),
            broadcast_revenue=money(broadcast_revenue),
            lodging_spend=lodging,
            transit_spend=transit,
            staffing_cost=staffing,
            officiating_cost=officiating,
            venue_cost=v_cost,
        )
        ev.economic_report = report
        return report

    def archive_event(self, world: SimulationWorld, event_id: str) -> EventArchiveEntry:
        ev = world.major_events[event_id]
        if ev.economic_report is None:
            self.generate_economic_report(world, event_id)
        champ = "TBD"
        for res in ev.results:
            if res.rank == 1:
                champ = f"{res.participant_name} ({res.team_or_nation})"
                break
        archive = EventArchiveEntry(
            event_id=ev.event_id,
            name=ev.name,
            event_type=ev.event_type.value,
            host_city=ev.host_city,
            start_date=ev.start_date,
            end_date=ev.end_date,
            tickets_sold=ev.tickets_sold,
            participants_count=len(ev.participants),
            net_profit=ev.economic_report.net_profit if ev.economic_report else ZERO,
            champion=champ,
        )
        ev.archived = True
        world.event_archive[event_id] = archive
        return archive

    def get_sorted_medal_table(self, world: SimulationWorld, event_id: str) -> List[Dict[str, object]]:
        ev = world.major_events[event_id]
        rows = [
            {"team_or_nation": nation, **counts}
            for nation, counts in ev.medal_table.items()
        ]
        rows.sort(key=lambda r: (-int(r["gold"]), -int(r["silver"]), -int(r["bronze"]), str(r["team_or_nation"])))
        return rows
