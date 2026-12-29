"""Unified nationwide simulation runtime for ``omidbadv/life-in-paradise``.

Connects ``country_map`` with time/weather, jobs market, driving/transit, audio
event bus, screen-reader accessibility announcements, and full JSON save/load
persistence (``schema_version = 1``).
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Union

from country_map import (
    CountryMap,
    CountryRouter,
    Facility,
    FacilityType,
    RoutePlan,
    TransportMode,
    generate_country_map,
    nearest_facility_from_node,
)

from .accessibility import AccessibilityAnnouncer
from .adapters import (
    AudioEvent,
    AudioEventBus,
    DrivingTransitAdapter,
    JobListing,
    JobsMarketAdapter,
    TimeWeatherAdapter,
    TripReport,
)


RUNTIME_SCHEMA_VERSION = 1


@dataclass
class ActiveJobShift:
    """State of the player's currently active job shift."""

    job_id: str
    province_id: str
    settlement_id: str
    title_fa: str
    title_en: str
    hourly_wage: float
    shift_hours: int
    started_at_minutes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "province_id": self.province_id,
            "settlement_id": self.settlement_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "hourly_wage": round(self.hourly_wage, 2),
            "shift_hours": self.shift_hours,
            "started_at_minutes": self.started_at_minutes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ActiveJobShift":
        return cls(
            job_id=str(data["job_id"]),
            province_id=str(data["province_id"]),
            settlement_id=str(data["settlement_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            hourly_wage=float(data["hourly_wage"]),
            shift_hours=int(data["shift_hours"]),
            started_at_minutes=int(data["started_at_minutes"]),
        )


class CountrySimulationEngine:
    """Unified orchestrator activating all Paradise game systems nationwide."""

    def __init__(
        self,
        seed: int = 42,
        country_map: Optional[CountryMap] = None,
        starting_node: str = "city_paradise",
        weather_time_adapter: Optional[TimeWeatherAdapter] = None,
        jobs_adapter: Optional[JobsMarketAdapter] = None,
        driving_adapter: Optional[DrivingTransitAdapter] = None,
        audio_bus: Optional[AudioEventBus] = None,
    ) -> None:
        self.seed = seed
        self.schema_version = RUNTIME_SCHEMA_VERSION
        self.country_map = country_map or generate_country_map(seed=seed)
        self.router = CountryRouter(self.country_map)

        self.weather_time = weather_time_adapter or TimeWeatherAdapter(self.country_map, seed=seed)
        self.jobs = jobs_adapter or JobsMarketAdapter(self.country_map)
        self.driving = driving_adapter or DrivingTransitAdapter(self.country_map)
        self.audio_bus = audio_bus or AudioEventBus()
        self.announcer = AccessibilityAnnouncer()

        if not self.country_map.has_node(starting_node):
            starting_node = next(iter(self.country_map.settlements.keys()))
        self.current_node_id: str = starting_node
        self.balance: float = 250.0
        self.total_distance_traveled_km: float = 0.0
        self.trips_completed: int = 0
        self.active_shift: Optional[ActiveJobShift] = None
        self.closed_segments: Set[str] = set()
        self.activated_systems: List[str] = [
            "country_map",
            "routing",
            "weather_time",
            "jobs_market",
            "driving_transit",
            "audio_bus",
            "accessibility",
        ]

        node = self.country_map.get_node(self.current_node_id)
        prov = self.country_map.get_province(node.province_id)
        self.announcer.emit(
            tick=self.weather_time.tick,
            category="system_init",
            text_fa=f"تمام سیستم‌های کشور بهشت فعال شدند. موقعیت فعلی: {node.name.fa}، {prov.name.fa}.",
            text_en=f"All Paradise nationwide systems are active. Current location: {node.name.en}, {prov.name.en}.",
            priority="polite",
            sound_key="sfx_system_notice",
        )

    # ------------------------------------------------------------------
    # Clean plug-in hooks for integrating repo-native packages
    # ------------------------------------------------------------------

    def register_weather_time_adapter(self, adapter: TimeWeatherAdapter) -> None:
        self.weather_time = adapter

    def register_jobs_adapter(self, adapter: JobsMarketAdapter) -> None:
        self.jobs = adapter

    def register_driving_adapter(self, adapter: DrivingTransitAdapter) -> None:
        self.driving = adapter

    def register_audio_listener(self, listener: Callable[[AudioEvent], None]) -> None:
        self.audio_bus.subscribe(listener)

    # ------------------------------------------------------------------
    # Time & Weather Orchestration
    # ------------------------------------------------------------------

    def advance_time(self, minutes: int) -> Dict[str, Any]:
        """Advance nationwide clock and emit weather transition/alert events."""
        changes = self.weather_time.advance(minutes)
        changed_summary: List[Dict[str, Any]] = []

        for pid, old_w, new_w in changes:
            prov = self.country_map.get_province(pid)
            changed_summary.append(
                {
                    "province_id": pid,
                    "old_condition": old_w.condition,
                    "new_condition": new_w.condition,
                    "temperature_c": new_w.temperature_c,
                }
            )
            ev_type = "weather_alert" if new_w.alert else "weather_change"
            ev = self.audio_bus.publish(
                tick=self.weather_time.tick,
                event_type=ev_type,
                province_id=pid,
                payload={
                    "old": old_w.condition,
                    "new": new_w.condition,
                    "temperature_c": new_w.temperature_c,
                },
            )
            if pid == self.current_province_id:
                alert_fa = f" {new_w.alert.fa}" if new_w.alert else ""
                alert_en = f" {new_w.alert.en}" if new_w.alert else ""
                self.announcer.emit(
                    tick=self.weather_time.tick,
                    category=ev_type,
                    text_fa=f"تغییر آب‌وهوا در {prov.name.fa}: {new_w.condition_label.fa} ({new_w.temperature_c:.1f} درجه).{alert_fa}",
                    text_en=f"Weather update in {prov.name.en}: {new_w.condition_label.en} ({new_w.temperature_c:.1f} C).{alert_en}",
                    priority="assertive" if new_w.alert else "polite",
                    sound_key=ev.sound_key,
                )

        return {
            "tick": self.weather_time.tick,
            "time_fa": self.weather_time.formatted_time("fa"),
            "time_en": self.weather_time.formatted_time("en"),
            "weather_changes": changed_summary,
        }

    # ------------------------------------------------------------------
    # Location, Navigation & Nationwide Trips
    # ------------------------------------------------------------------

    @property
    def current_province_id(self) -> str:
        return self.country_map.get_node(self.current_node_id).province_id

    def plan_trip(
        self,
        destination_node_id: str,
        modes: Optional[Iterable[TransportMode]] = None,
        optimize: str = "time",
    ) -> Optional[RoutePlan]:
        """Plan a weather- and rush-hour-aware route from the current location."""
        return self.router.find_route(
            origin_node=self.current_node_id,
            destination_node=destination_node_id,
            modes=modes,
            optimize=optimize,
            speed_multiplier_fn=lambda seg, mode: self.driving.speed_multiplier(
                seg, mode, self.weather_time
            ),
            closed_segments=self.closed_segments,
        )

    def move_player(
        self,
        destination_node_id: str,
        modes: Optional[Iterable[TransportMode]] = None,
        optimize: str = "time",
    ) -> Optional[TripReport]:
        """Execute a nationwide trip, update player state, advance clock, and emit cues."""
        plan = self.plan_trip(destination_node_id, modes=modes, optimize=optimize)
        if plan is None:
            self.announcer.emit(
                tick=self.weather_time.tick,
                category="trip_error",
                text_fa="مسیر معتبری به مقصد انتخاب‌شده پیدا نشد.",
                text_en="No valid route found to the selected destination.",
                priority="assertive",
                sound_key="sfx_system_notice",
            )
            return None

        old_prov = self.current_province_id
        trip_start_ev = self.audio_bus.publish(
            tick=self.weather_time.tick,
            event_type="trip_start",
            province_id=old_prov,
            payload={"from": self.current_node_id, "to": destination_node_id},
        )
        _ = trip_start_ev

        report = self.driving.execute_trip(plan, self.weather_time)
        travel_minutes = max(1, int(round(report.effective_minutes)))
        self.advance_time(travel_minutes)

        self.current_node_id = destination_node_id
        self.total_distance_traveled_km = round(self.total_distance_traveled_km + plan.total_distance_km, 2)
        self.trips_completed += 1
        self.balance = round(self.balance - plan.total_cost, 2)

        new_node = self.country_map.get_node(destination_node_id)
        new_prov_id = new_node.province_id
        new_prov = self.country_map.get_province(new_prov_id)

        if any(
            m in (TransportMode.METROBUS, TransportMode.METRO, TransportMode.RAIL, TransportMode.INTERCITY_BUS, TransportMode.FERRY, TransportMode.AIR)
            for m in plan.modes_used
        ):
            self.audio_bus.publish(
                tick=self.weather_time.tick,
                event_type="transit_arrival",
                province_id=new_prov_id,
                payload={"destination": destination_node_id},
            )

        if new_prov_id != old_prov:
            reg_ev = self.audio_bus.publish(
                tick=self.weather_time.tick,
                event_type="region_enter",
                province_id=new_prov_id,
                payload={"from_province": old_prov, "to_province": new_prov_id},
            )
            self.announcer.emit(
                tick=self.weather_time.tick,
                category="region_enter",
                text_fa=f"وارد {new_prov.name.fa} شدید.",
                text_en=f"Entered {new_prov.name.en}.",
                priority="polite",
                sound_key=reg_ev.sound_key,
            )

        done_ev = self.audio_bus.publish(
            tick=self.weather_time.tick,
            event_type="trip_complete",
            province_id=new_prov_id,
            payload={"distance_km": plan.total_distance_km, "minutes": travel_minutes},
        )
        self.announcer.emit(
            tick=self.weather_time.tick,
            category="trip_complete",
            text_fa=(
                f"به {new_node.name.fa} رسیدید. مسافت {plan.total_distance_km:.1f} کیلومتر، "
                f"مدت سفر {travel_minutes} دقیقه."
            ),
            text_en=(
                f"Arrived at {new_node.name.en}. Distance {plan.total_distance_km:.1f} km, "
                f"duration {travel_minutes} min."
            ),
            priority="polite",
            sound_key=done_ev.sound_key,
        )
        return report

    # ------------------------------------------------------------------
    # Nationwide Job Market & Shifts
    # ------------------------------------------------------------------

    def get_regional_jobs(
        self,
        province_id: Optional[str] = None,
        settlement_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[JobListing]:
        return self.jobs.list_jobs(
            self.weather_time,
            province_id=province_id,
            settlement_id=settlement_id,
            category=category,
        )

    def start_job_shift(self, job_id: str) -> ActiveJobShift:
        if self.active_shift is not None:
            raise RuntimeError("A job shift is already active.")
        matches = [j for j in self.get_regional_jobs() if j.job_id == job_id]
        if not matches:
            raise KeyError(f"Unknown job_id: {job_id}")
        job = matches[0]
        self.active_shift = ActiveJobShift(
            job_id=job.job_id,
            province_id=job.province_id,
            settlement_id=job.settlement_id,
            title_fa=job.title.fa,
            title_en=job.title.en,
            hourly_wage=job.effective_hourly_wage,
            shift_hours=job.shift_hours,
            started_at_minutes=self.weather_time.total_minutes,
        )
        ev = self.audio_bus.publish(
            tick=self.weather_time.tick,
            event_type="job_shift_start",
            province_id=job.province_id,
            payload={"job_id": job.job_id, "hourly_wage": job.effective_hourly_wage},
        )
        self.announcer.emit(
            tick=self.weather_time.tick,
            category="job_shift_start",
            text_fa=f"شیفت کاری {job.title.fa} آغاز شد (دستمزد ساعتی {job.effective_hourly_wage:.2f}).",
            text_en=f"Started shift: {job.title.en} (hourly wage {job.effective_hourly_wage:.2f}).",
            priority="polite",
            sound_key=ev.sound_key,
        )
        return self.active_shift

    def end_job_shift(self) -> Dict[str, Any]:
        if self.active_shift is None:
            raise RuntimeError("No active job shift to end.")
        shift = self.active_shift
        self.advance_time(shift.shift_hours * 60)
        earnings = round(shift.hourly_wage * shift.shift_hours, 2)
        self.balance = round(self.balance + earnings, 2)
        self.active_shift = None

        ev = self.audio_bus.publish(
            tick=self.weather_time.tick,
            event_type="job_shift_end",
            province_id=shift.province_id,
            payload={"job_id": shift.job_id, "earnings": earnings},
        )
        self.announcer.emit(
            tick=self.weather_time.tick,
            category="job_shift_end",
            text_fa=f"شیفت {shift.title_fa} پایان یافت. درآمد: {earnings:.2f}. موجودی: {self.balance:.2f}.",
            text_en=f"Shift {shift.title_en} ended. Earned: {earnings:.2f}. Balance: {self.balance:.2f}.",
            priority="polite",
            sound_key=ev.sound_key,
        )
        return {
            "job_id": shift.job_id,
            "earnings": earnings,
            "new_balance": self.balance,
            "hours_worked": shift.shift_hours,
        }

    # ------------------------------------------------------------------
    # Spatial & Accessible Snapshot Queries
    # ------------------------------------------------------------------

    def get_nearby_facilities(
        self,
        facility_type: Optional[FacilityType] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        results = nearest_facility_from_node(
            self.country_map,
            self.current_node_id,
            facility_type=facility_type,
            limit=limit,
        )
        return [
            {
                "facility_id": fac.facility_id,
                "facility_type": fac.facility_type.value,
                "name_fa": fac.name.fa,
                "name_en": fac.name.en,
                "distance_km": dist,
            }
            for fac, dist in results
        ]

    def get_accessible_snapshot(self, lang: str = "fa") -> Dict[str, Any]:
        """Return complete screen-reader-friendly snapshot and ``aria-live`` queue."""
        node = self.country_map.get_node(self.current_node_id)
        prov = self.country_map.get_province(node.province_id)
        weather = self.weather_time.get_weather(prov.province_id)
        is_fa = lang.lower().startswith("fa")

        if is_fa:
            summary_text = (
                f"وضعیت کشور بهشت: {self.weather_time.formatted_time('fa')}. "
                f"موقعیت: {node.name.fa} در {prov.name.fa}. "
                f"آب‌وهوا: {weather.condition_label.fa} با دمای {weather.temperature_c:.1f} درجه. "
                f"موجودی: {self.balance:.2f}. مسافت طی‌شده: {self.total_distance_traveled_km:.1f} کیلومتر."
            )
            if weather.alert:
                summary_text += f" {weather.alert.fa}"
        else:
            summary_text = (
                f"Paradise status: {self.weather_time.formatted_time('en')}. "
                f"Location: {node.name.en} in {prov.name.en}. "
                f"Weather: {weather.condition_label.en} at {weather.temperature_c:.1f} C. "
                f"Balance: {self.balance:.2f}. Distance traveled: {self.total_distance_traveled_km:.1f} km."
            )
            if weather.alert:
                summary_text += f" {weather.alert.en}"

        return {
            "schema_version": self.schema_version,
            "lang": "fa" if is_fa else "en",
            "summary_text": summary_text,
            "time": self.weather_time.formatted_time(lang),
            "location": {
                "node_id": node.node_id,
                "name": node.name.get(lang),
                "province_id": prov.province_id,
                "province_name": prov.name.get(lang),
                "climate_zone": prov.climate_zone.value,
            },
            "weather": weather.to_dict(),
            "balance": self.balance,
            "trips_completed": self.trips_completed,
            "total_distance_traveled_km": self.total_distance_traveled_km,
            "active_shift": self.active_shift.to_dict() if self.active_shift else None,
            "activated_systems": list(self.activated_systems),
            "aria_live_announcements": self.announcer.render_aria_live_payload(lang, drain=False),
            "province_count": len(self.country_map.provinces),
            "settlement_count": len(self.country_map.settlements),
        }

    # ------------------------------------------------------------------
    # JSON Save / Load Persistence (schema_version = 1)
    # ------------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "current_node_id": self.current_node_id,
            "balance": round(self.balance, 2),
            "total_distance_traveled_km": round(self.total_distance_traveled_km, 2),
            "trips_completed": self.trips_completed,
            "active_shift": self.active_shift.to_dict() if self.active_shift else None,
            "closed_segments": sorted(self.closed_segments),
            "activated_systems": list(self.activated_systems),
            "weather_time": self.weather_time.to_dict(),
            "audio_bus": self.audio_bus.to_dict(),
            "announcer": self.announcer.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CountrySimulationEngine":
        schema_ver = int(data.get("schema_version", 0))
        if schema_ver != RUNTIME_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported runtime schema_version={schema_ver}; expected {RUNTIME_SCHEMA_VERSION}"
            )
        seed = int(data.get("seed", 42))
        country_map = generate_country_map(seed=seed)
        weather_adapter = TimeWeatherAdapter.from_dict(country_map, data.get("weather_time", {}))
        audio_bus = AudioEventBus.from_dict(data.get("audio_bus", {}))

        engine = cls(
            seed=seed,
            country_map=country_map,
            starting_node=str(data.get("current_node_id", "city_paradise")),
            weather_time_adapter=weather_adapter,
            audio_bus=audio_bus,
        )
        engine.balance = float(data.get("balance", 250.0))
        engine.total_distance_traveled_km = float(data.get("total_distance_traveled_km", 0.0))
        engine.trips_completed = int(data.get("trips_completed", 0))
        shift_raw = data.get("active_shift")
        engine.active_shift = ActiveJobShift.from_dict(shift_raw) if shift_raw else None
        engine.closed_segments = set(data.get("closed_segments", []))
        engine.activated_systems = list(data.get("activated_systems", engine.activated_systems))
        if "announcer" in data:
            engine.announcer = AccessibilityAnnouncer.from_dict(data["announcer"])
        return engine

    def save_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: Union[str, Path]) -> "CountrySimulationEngine":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(payload)
