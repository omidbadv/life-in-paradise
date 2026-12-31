"""Section C: Major Sports Events Catalog — All 13 Fictional Event Types."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List

from .models import MajorEvent, MajorEventType, SimulationWorld


def seed_all_13_major_events(world: SimulationWorld) -> List[MajorEvent]:
    """Seed one strictly fictional in-world event for each of the 13 types."""
    specs = [
        ("MEV-01", "Veridian City Multi-Sport Games", MajorEventType.CITY_MULTI_SPORT_GAMES, "multi_sport", "Veridian Bay", "STD-001", "2026-07-01", "2026-07-07", 40000, "Veridian Charter v2", "450000.00", "35.00", "110.00", "18.00"),
        ("MEV-02", "Paradise National Olympiad", MajorEventType.NATIONAL_OLYMPIAD, "multi_sport", "Veridian Bay", "STD-001", "2026-08-01", "2026-08-16", 48000, "Olympiad Code 2026", "1800000.00", "75.00", "160.00", "25.00"),
        ("MEV-03", "Solstice National Championships", MajorEventType.NATIONAL_CHAMPIONSHIPS, "football", "Veridian Bay", "STD-001", "2026-09-10", "2026-09-20", 42000, "National Cup Rules", "520000.00", "40.00", "120.00", "20.00"),
        ("MEV-04", "Azure Meridian International Cup", MajorEventType.INTERNATIONAL_CUP, "football", "Veridian Bay", "STD-001", "2026-10-05", "2026-10-18", 48000, "International Cup Rules v4", "1250000.00", "85.00", "175.00", "30.00"),
        ("MEV-05", "Grand Athletics Championships", MajorEventType.ATHLETICS_CHAMPIONSHIPS, "athletics", "Veridian Bay", "STD-001", "2026-07-20", "2026-07-26", 35000, "Track & Field Code", "380000.00", "30.00", "105.00", "15.00"),
        ("MEV-06", "Harbor Mass Public Sports Festival", MajorEventType.PUBLIC_SPORTS_FESTIVAL, "community", "Coral Haven", "STD-002", "2026-06-15", "2026-06-18", 16000, "Open Festival Rules", "140000.00", "12.00", "80.00", "10.00"),
        ("MEV-07", "Amberwood Equestrian Championships", MajorEventType.EQUESTRIAN_CHAMPIONSHIPS, "equestrian", "Cedar Valley", "STD-004", "2026-09-01", "2026-09-05", 9500, "Equestrian Federation Code", "290000.00", "45.00", "130.00", "22.00"),
        ("MEV-08", "Coral Tide Water Sports Championships", MajorEventType.WATER_SPORTS_CHAMPIONSHIPS, "swimming", "Coral Haven", "STD-002", "2026-08-22", "2026-08-28", 16000, "Aquatics Code v3", "360000.00", "38.00", "115.00", "18.00"),
        ("MEV-09", "Crestline Grand Cycling Tour", MajorEventType.CYCLING_TOUR, "cycling", "Northcrest", "STD-003", "2026-07-10", "2026-07-17", 12500, "Stage Tour Regulations", "410000.00", "28.00", "125.00", "35.00"),
        ("MEV-10", "Northcrest Winter Sports Festival", MajorEventType.WINTER_SPORTS_FESTIVAL, "winter_sports", "Northcrest", "STD-003", "2026-12-05", "2026-12-12", 12500, "Winter Festival Code", "340000.00", "36.00", "140.00", "28.00"),
        ("MEV-11", "Paradise Inter-University Games", MajorEventType.UNIVERSITY_GAMES, "multi_sport", "Cedar Valley", "STD-004", "2026-10-22", "2026-10-28", 9500, "Collegiate Rules v2", "210000.00", "18.00", "90.00", "14.00"),
        ("MEV-12", "Rising Stars Youth Games", MajorEventType.YOUTH_GAMES, "multi_sport", "Coral Haven", "STD-002", "2026-11-02", "2026-11-08", 15000, "Youth Development Charter", "195000.00", "15.00", "85.00", "12.00"),
        ("MEV-13", "Continental International Club Championship", MajorEventType.INTERNATIONAL_CLUB_CHAMPIONSHIP, "football", "Veridian Bay", "STD-001", "2026-11-18", "2026-11-29", 48000, "Club Championship Code", "1450000.00", "95.00", "185.00", "32.00"),
    ]
    created: List[MajorEvent] = []
    for (
        eid, name, etype, scope, city, sid, start, end, cap, rules, budget, tprice, lrate, trate
    ) in specs:
        ev = MajorEvent(
            event_id=eid,
            name=name,
            event_type=etype,
            sport_scope=scope,
            host_city=city,
            stadium_id=sid,
            start_date=start,
            end_date=end,
            capacity=cap,
            ruleset=rules,
            budget=Decimal(budget),
            ticket_price=Decimal(tprice),
            lodging_rate_per_person=Decimal(lrate),
            transit_cost_per_person=Decimal(trate),
        )
        world.major_events[eid] = ev
        created.append(ev)
    return created


def list_event_types() -> Dict[str, str]:
    return {t.name: t.value for t in MajorEventType}
