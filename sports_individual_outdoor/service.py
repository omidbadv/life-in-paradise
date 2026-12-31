"""Unified orchestrator combining Sections A–G with full lifecycle & delta JSON state."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import (
    DefaultAthleteDevAdapter,
    DefaultInfrastructureAdapter,
    DefaultTourismAdapter,
    DefaultWeatherTimeAdapter,
)
from .core import (
    ActivityLifecycleRecord,
    BilingualText,
    CharacterProfile,
    LedgerEntry,
    LiveAnnouncement,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    ensure_schema_version,
    fmt_money,
    money,
)
from .environment_ops import EnvironmentOpsModule
from .equestrian import EquestrianModule
from .individual_sports import IndividualSportsModule
from .motorsports import MotorsportsModule
from .mountain_nature import MountainNatureModule
from .recreation import RecreationModule
from .water_sports import WaterSportsModule


@dataclass
class SportsIndividualOutdoorSystem:
    """Top-level simulation engine for Package 04: sports_individual_outdoor/."""

    individual: IndividualSportsModule = field(default_factory=IndividualSportsModule)
    water: WaterSportsModule = field(default_factory=WaterSportsModule)
    mountain: MountainNatureModule = field(default_factory=MountainNatureModule)
    equestrian: EquestrianModule = field(default_factory=EquestrianModule)
    motorsports: MotorsportsModule = field(default_factory=MotorsportsModule)
    recreation: RecreationModule = field(default_factory=RecreationModule)
    env_ops: EnvironmentOpsModule = field(default_factory=EnvironmentOpsModule)
    infrastructure: DefaultInfrastructureAdapter = field(default_factory=DefaultInfrastructureAdapter)
    athlete_dev: DefaultAthleteDevAdapter = field(default_factory=DefaultAthleteDevAdapter)
    weather_time: DefaultWeatherTimeAdapter = field(default_factory=DefaultWeatherTimeAdapter)
    tourism: DefaultTourismAdapter = field(default_factory=DefaultTourismAdapter)

    characters: Dict[str, CharacterProfile] = field(default_factory=dict)
    ledger: List[LedgerEntry] = field(default_factory=list)
    lifecycle_records: Dict[str, ActivityLifecycleRecord] = field(default_factory=dict)

    def register_character(self, profile: CharacterProfile) -> CharacterProfile:
        self.characters[profile.character_id] = profile
        return profile

    def _record_ledger(
        self,
        character_id: str,
        category: str,
        description: BilingualText,
        amount: Decimal,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> LedgerEntry:
        entry = LedgerEntry(
            entry_id=f"tx_{len(self.ledger) + 1:05d}",
            character_id=character_id,
            category=category,
            description=description,
            amount=amount,
            metadata=metadata or {},
        )
        self.ledger.append(entry)
        return entry

    def run_full_lifecycle(
        self,
        character_id: str,
        category: str,
        activity_id: str,
        *,
        rent_equipment: bool = True,
        hour: Optional[int] = None,
        group_size: int = 1,
        coach_or_guide_id: Optional[str] = None,
        horse_id: Optional[str] = None,
        apply_tourism_bundle: bool = True,
        family_activity: bool = False,
        tickets_sold: int = 100,
    ) -> ActivityLifecycleRecord:
        """Execute full 5-stage lifecycle: register -> equip -> participate -> log -> bill."""
        char = self.characters[character_id]
        run_hour = self.weather_time.get_current_hour() if hour is None else hour
        season = self.weather_time.get_current_season()

        venue_id = ""
        region_id = "paradise_central"
        equipment_needed: List[str] = []
        tourism_bundle_id: Optional[str] = None
        gross_charge = Decimal("0.00")
        prize_payout = Decimal("0.00")
        perf: Dict[str, Any] = {}
        label = BilingualText(activity_id, activity_id)

        if category == "individual":
            disc = self.individual.get_discipline(activity_id)
            venue_id = disc.venue_id
            region_id = self.env_ops.get_policy(venue_id).region_id
            equipment_needed = list(disc.equipment)
            label = disc.name
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, 1, run_hour, char.age, char.stamina, weather)
            res = self.individual.simulate_match(
                activity_id, character_id, char.skills.get(disc.skill_link, 55), char.stamina
            )
            gross_charge = disc.entry_fee + (disc.equipment_rental_fee if rent_equipment else money("0.00"))
            prize_payout = money(res["prize_awarded"])
            perf = {"booking_id": booking.booking_id, **res}
            self.athlete_dev.award_skill_xp(character_id, disc.skill_link, int(res["xp_earned"]))
            self.athlete_dev.record_match_result(character_id, activity_id, bool(res["won"]))

        elif category == "water":
            act = self.water.get_activity(activity_id)
            center = self.water.centers[act.center_id]
            venue_id = center.center_id
            region_id = center.region_id
            tourism_bundle_id = center.tourism_bundle_id if apply_tourism_bundle else None
            equipment_needed = list(act.equipment)
            label = act.name
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, group_size, run_hour, char.age, char.stamina, weather)
            res = self.water.run_session(
                activity_id, character_id, char.skills.get("aquatic", 60), rent_equipment, coach_or_guide_id, hours=1
            )
            gross_charge = money(res["cost"])
            perf = {"booking_id": booking.booking_id, **res}
            self.athlete_dev.award_skill_xp(character_id, "aquatic", int(res["xp_earned"]))

        elif category == "mountain":
            act = self.mountain.get_activity(activity_id)
            center = self.mountain.centers[act.center_id]
            venue_id = center.center_id
            region_id = center.region_id
            tourism_bundle_id = center.tourism_bundle_id if apply_tourism_bundle else None
            equipment_needed = list(act.equipment)
            label = act.name
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, group_size, run_hour, char.age, char.stamina, weather)
            res = self.mountain.run_expedition(
                activity_id, character_id, season, rent_equipment, coach_or_guide_id, group_size
            )
            gross_charge = money(res["cost"])
            perf = {"booking_id": booking.booking_id, **res}
            self.athlete_dev.award_skill_xp(character_id, "outdoor_endurance", 20)

        elif category == "equestrian":
            chosen_horse = horse_id or "horse_sahra"
            center_id = "golden_valley_stables"
            center = self.equestrian.centers[center_id]
            venue_id = center.center_id
            region_id = center.region_id
            tourism_bundle_id = center.tourism_bundle_id if apply_tourism_bundle else None
            equipment_needed = list(self.equestrian.riding_gear_catalog.keys())
            label = BilingualText(f"Equestrian ({activity_id})", f"سوارکاری ({activity_id})")
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, 1, run_hour, char.age, char.stamina, weather)
            res = self.equestrian.run_riding_session(
                chosen_horse, character_id, session_type=activity_id, center_id=center_id,
                instructor_id=coach_or_guide_id, rent_gear=rent_equipment,
            )
            gross_charge = money(res["cost"])
            prize_payout = money(res["prize_awarded"])
            perf = {"booking_id": booking.booking_id, **res}
            self.athlete_dev.award_skill_xp(character_id, "equestrian", 22)

        elif category == "motorsport":
            event = self.motorsports.events[activity_id]
            track = self.motorsports.tracks[event.track_id]
            venue_id = track.track_id
            region_id = track.region_id
            equipment_needed = ["racing_helmet", "fire_suit_game", "telemetry_tag"]
            label = event.title
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, 1, run_hour, char.age, char.stamina, weather)
            res = self.motorsports.run_race(
                activity_id, character_id, char.skills.get("racing", 68), tickets_sold=tickets_sold
            )
            gross_charge = event.entry_fee
            prize_payout = money(res["prize_awarded"])
            perf = {"booking_id": booking.booking_id, **res}
            self.athlete_dev.award_skill_xp(character_id, "racing", 24)

        elif category == "recreation":
            act = self.recreation.get_activity(activity_id)
            venue_id = act.venue_id
            region_id = self.env_ops.get_policy(venue_id).region_id
            equipment_needed = list(act.equipment)
            label = act.name
            weather = self.weather_time.get_weather(region_id)
            booking = self.env_ops.create_booking(venue_id, character_id, group_size, run_hour, char.age, char.stamina, weather)
            res = self.recreation.run_outing(
                activity_id, character_id, group_size=group_size, rent_equipment=rent_equipment, family_activity=family_activity
            )
            gross_charge = money(res["cost"])
            perf = {"booking_id": booking.booking_id, **res}

        else:
            raise ValueError(f"Unsupported activity category: {category}")

        discount = Decimal("0.00")
        if tourism_bundle_id:
            rate = self.tourism.get_bundle_discount(tourism_bundle_id)
            discount = money(gross_charge * rate)
        net_charge = money(max(Decimal("0.00"), gross_charge - discount))

        # Apply wallet billing and payouts
        if net_charge > Decimal("0.00"):
            char.debit(net_charge)
            self._record_ledger(
                character_id, category,
                BilingualText(f"Charge: {label.en}", f"هزینه: {label.fa}"),
                net_charge,
                {"activity_id": activity_id, "discount": fmt_money(discount), "bundle": tourism_bundle_id},
            )
        if prize_payout > Decimal("0.00"):
            char.credit(prize_payout)
            self._record_ledger(
                character_id, category,
                BilingualText(f"Prize payout: {label.en}", f"جایزه: {label.fa}"),
                -prize_payout,
                {"activity_id": activity_id},
            )

        self.infrastructure.register_usage(venue_id, group_size)
        if tourism_bundle_id:
            self.tourism.register_tourist_activity(
                tourism_bundle_id, activity_id, region_id, group_size, net_charge
            )

        rented = [e for e in equipment_needed if e not in char.owned_gear] if rent_equipment else []
        announcements = [
            LiveAnnouncement(
                BilingualText(
                    f"Completed {label.en}: billed {fmt_money(net_charge)}, prize {fmt_money(prize_payout)}.",
                    f"پایان {label.fa}: مبلغ {fmt_money(net_charge)}، جایزه {fmt_money(prize_payout)}.",
                ),
                politeness="polite",
            )
        ]

        record_id = f"lc_{len(self.lifecycle_records) + 1:04d}"
        rec = ActivityLifecycleRecord(
            record_id=record_id,
            category=category,
            activity_id=activity_id,
            character_id=character_id,
            venue_id=venue_id,
            stage="billed",
            equipment_ready=equipment_needed,
            rented_equipment=rented,
            performance_log=perf,
            total_billed=net_charge,
            prize_awarded=prize_payout,
            tourism_bundle_id=tourism_bundle_id,
            region_id=region_id,
            announcements=announcements,
        )
        self.lifecycle_records[record_id] = rec
        return rec

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "individual": self.individual.to_dict(),
            "water": self.water.to_dict(),
            "mountain": self.mountain.to_dict(),
            "equestrian": self.equestrian.to_dict(),
            "motorsports": self.motorsports.to_dict(),
            "recreation": self.recreation.to_dict(),
            "env_ops": self.env_ops.to_dict(),
            "infrastructure": self.infrastructure.to_dict(),
            "athlete_dev": self.athlete_dev.to_dict(),
            "weather_time": self.weather_time.to_dict(),
            "tourism": self.tourism.to_dict(),
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "ledger": [e.to_dict() for e in self.ledger],
            "lifecycle_records": {k: v.to_dict() for k, v in self.lifecycle_records.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SportsIndividualOutdoorSystem":
        ensure_schema_version(data)
        return cls(
            individual=IndividualSportsModule.from_dict(data.get("individual", {})),
            water=WaterSportsModule.from_dict(data.get("water", {})),
            mountain=MountainNatureModule.from_dict(data.get("mountain", {})),
            equestrian=EquestrianModule.from_dict(data.get("equestrian", {})),
            motorsports=MotorsportsModule.from_dict(data.get("motorsports", {})),
            recreation=RecreationModule.from_dict(data.get("recreation", {})),
            env_ops=EnvironmentOpsModule.from_dict(data.get("env_ops", {})),
            infrastructure=DefaultInfrastructureAdapter.from_dict(data.get("infrastructure", {})),
            athlete_dev=DefaultAthleteDevAdapter.from_dict(data.get("athlete_dev", {})),
            weather_time=DefaultWeatherTimeAdapter.from_dict(data.get("weather_time", {})),
            tourism=DefaultTourismAdapter.from_dict(data.get("tourism", {})),
            characters={k: CharacterProfile.from_dict(v) for k, v in data.get("characters", {}).items()},
            ledger=[LedgerEntry.from_dict(e) for e in data.get("ledger", [])],
            lifecycle_records={
                k: ActivityLifecycleRecord.from_dict(v)
                for k, v in data.get("lifecycle_records", {}).items()
            },
        )

    def save_delta_from(self, baseline_state: Mapping[str, Any]) -> Dict[str, Any]:
        """Produce a schema-versioned delta JSON patch from a baseline snapshot."""
        return {
            "schema_version": SCHEMA_VERSION,
            "delta": compute_delta(baseline_state, self.to_dict()),
        }

    @classmethod
    def load_from_delta(
        cls, baseline_state: Mapping[str, Any], delta_envelope: Mapping[str, Any]
    ) -> "SportsIndividualOutdoorSystem":
        ensure_schema_version(baseline_state)
        ensure_schema_version(delta_envelope)
        merged = apply_delta(baseline_state, delta_envelope.get("delta", {}))
        return cls.from_dict(merged)
