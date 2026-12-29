"""Core simulation engine for Paradise nationwide utilities & telecom infrastructure (1,000 regions)."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .i18n import UtilityAlert, make_alert
from .models import (
    SCHEMA_VERSION,
    UTILITY_LABELS,
    BuildingMeter,
    DistributionLink,
    DistrictState,
    FacilityType,
    IncidentSeverity,
    IncidentTicket,
    MaintenanceCrew,
    ServiceStatus,
    TicketStatus,
    UtilityFacility,
    UtilityType,
)
from .topology import build_default_topology

TARIFFS = {
    "power_kwh": 0.14,
    "water_m3": 0.85,
    "gas_m3": 0.45,
    "telecom_gb": 1.20,
}


class InfrastructureSystem:
    """Simulates power, water, gas, and telecom across all 500 provinces and 500 states."""

    def __init__(
        self,
        *,
        seed: int = 42,
        districts: Optional[List[DistrictState]] = None,
        facilities: Optional[List[UtilityFacility]] = None,
        links: Optional[List[DistributionLink]] = None,
        crews: Optional[List[MaintenanceCrew]] = None,
    ) -> None:
        self.schema_version = SCHEMA_VERSION
        self.seed = seed
        self._rng = random.Random(seed)
        self.tick_count = 0
        self._ticket_counter = 0

        if districts is None or facilities is None or links is None or crews is None:
            d_list, f_list, l_list, c_list = build_default_topology(seed=seed)
        else:
            d_list, f_list, l_list, c_list = districts, facilities, links, crews

        self.districts: Dict[str, DistrictState] = {d.district_id: d for d in d_list}
        self.facilities: Dict[str, UtilityFacility] = {f.facility_id: f for f in f_list}
        self.links: Dict[str, DistributionLink] = {lk.link_id: lk for lk in l_list}
        self.crews: Dict[str, MaintenanceCrew] = {c.crew_id: c for c in c_list}
        self.meters: Dict[str, BuildingMeter] = {}
        self.tickets: Dict[str, IncidentTicket] = {}
        self.alerts: List[UtilityAlert] = []

        # O(1) lookup indexes for fast 1,000-region simulation ticks
        self._districts_by_region: Dict[str, DistrictState] = {}
        self._facs_by_district: Dict[str, List[UtilityFacility]] = {}
        self._links_by_district: Dict[str, List[DistributionLink]] = {}
        self._crews_by_region_util: Dict[tuple[str, UtilityType], MaintenanceCrew] = {}
        self._rebuild_indexes()

    def _rebuild_indexes(self) -> None:
        self._districts_by_region = {d.province_id: d for d in self.districts.values()}
        self._facs_by_district = {}
        self._links_by_district = {}
        self._crews_by_region_util = {}
        for f in self.facilities.values():
            self._facs_by_district.setdefault(f.district_id, []).append(f)
        for lk in self.links.values():
            self._links_by_district.setdefault(lk.district_id, []).append(lk)
        for c in self.crews.values():
            self._crews_by_region_util[(c.province_id, c.specialty)] = c

    # --- Accessible Alerts (aria-live) ---
    def _emit(
        self,
        event_key: str,
        utility: str,
        text_fa: str,
        text_en: str,
        *,
        aria_live: str = "polite",
        sound_key: str = "infra_notify",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> UtilityAlert:
        alert = make_alert(
            event_key,
            utility,
            text_fa,
            text_en,
            aria_live="assertive" if aria_live == "assertive" else "polite",
            sound_key=sound_key,
            metadata=metadata,
        )
        self.alerts.append(alert)
        return alert

    def pop_alerts(self, lang: str = "fa") -> List[Dict[str, Any]]:
        payloads = [a.to_aria_payload(lang) for a in self.alerts]
        self.alerts.clear()
        return payloads

    # --- Building / Household Meters & Billing ---
    def register_meter(self, meter_id: str, building_name: str, city_id: str, district_id: str) -> BuildingMeter:
        if district_id not in self.districts:
            raise ValueError(f"Unknown district_id: {district_id}")
        meter = BuildingMeter(
            meter_id=meter_id,
            building_name=building_name,
            city_id=city_id,
            district_id=district_id,
        )
        self.meters[meter_id] = meter
        return meter

    def pay_bill(self, meter_id: str, amount: float) -> float:
        meter = self.meters[meter_id]
        meter.balance_due = max(0.0, round(meter.balance_due - max(0.0, amount), 2))
        return meter.balance_due

    # --- Fast 1,000-Region Simulation Tick Loop ---
    def tick(
        self,
        *,
        hour: int = 12,
        season: str = "spring",
        temperature_c: float = 20.0,
        weather_alert: Optional[str] = None,
        region_ids: Optional[Set[str] | List[str]] = None,
        region_kind: Optional[str] = None,
        climate_zone: Optional[str] = None,
        drought_level: float = 0.0,
    ) -> Dict[str, Any]:
        """Advance nationwide utility simulation across all 1,000 regions in milliseconds."""
        self.tick_count += 1
        hr = int(hour) % 24
        s_lower = season.lower()
        alert_l = weather_alert.lower() if weather_alert else ""
        region_filter: Optional[Set[str]] = set(region_ids) if region_ids is not None else None

        is_evening_peak = 17 <= hr <= 22
        is_morning_peak = 7 <= hr <= 9
        power_time_mult = 1.32 if is_evening_peak else (1.15 if is_morning_peak else 0.90)
        telecom_time_mult = 1.45 if is_evening_peak else (1.20 if 9 <= hr <= 17 else 0.70)

        global_ac_spike = 1.38 if temperature_c >= 35.0 or alert_l == "heatwave" else (
            1.18 if temperature_c >= 29.0 else 1.0
        )
        global_heat_spike = 1.65 if temperature_c <= -2.0 or alert_l in {"cold_snap", "blizzard"} else (
            1.30 if s_lower == "winter" or temperature_c <= 8.0 else 1.0
        )

        resolved_ids = self._advance_repairs()
        outage_districts: List[str] = []

        for dist in self.districts.values():
            matches_weather = True
            if region_filter is not None and dist.province_id not in region_filter:
                matches_weather = False
            if region_kind is not None and dist.region_kind != region_kind:
                matches_weather = False
            if climate_zone is not None and dist.climate_zone != climate_zone:
                matches_weather = False

            ac_spike = global_ac_spike if matches_weather else 1.0
            heating_spike = global_heat_spike if matches_weather else (1.25 if s_lower == "winter" else 1.0)
            local_alert = alert_l if matches_weather else ""

            dist.power_demand_mw = round(dist.population * 0.00055 * power_time_mult * ac_spike, 2)
            dist.water_demand_m3h = round(dist.population * 0.0018 * (1.22 if ac_spike > 1.15 else 1.0), 2)
            dist.gas_demand_m3h = round(dist.population * 0.0012 * heating_spike, 2)

            dist_facs = self._facs_by_district.get(dist.district_id, ())
            dist_links = self._links_by_district.get(dist.district_id, ())

            available_pwr = 0.0
            backup_gen: Optional[UtilityFacility] = None
            wtr_pump_ok = False
            gas_cap = 0.0
            cell: Optional[UtilityFacility] = None

            for f in dist_facs:
                u = f.utility
                if u == UtilityType.POWER:
                    if f.facility_type == FacilityType.BACKUP_GENERATOR:
                        backup_gen = f
                    elif f.status not in (ServiceStatus.OUTAGE, ServiceStatus.SHUTOFF_SAFETY):
                        available_pwr += f.capacity * (f.health / 100.0)
                elif u == UtilityType.WATER:
                    if f.status != ServiceStatus.OUTAGE:
                        wtr_pump_ok = True
                elif u == UtilityType.GAS:
                    if f.status != ServiceStatus.OUTAGE:
                        gas_cap += f.capacity * (f.health / 100.0)
                elif u == UtilityType.TELECOM:
                    cell = f

            pwr_line_ok = True
            wtr_pipe_ok = True
            gas_leak = False
            gas_shutoff = False
            tel_backhaul_ok = True
            for lk in dist_links:
                u = lk.utility
                if u == UtilityType.POWER and lk.status == ServiceStatus.OUTAGE:
                    pwr_line_ok = False
                elif u == UtilityType.WATER and (lk.status == ServiceStatus.OUTAGE or lk.leak_detected):
                    wtr_pipe_ok = False
                elif u == UtilityType.GAS:
                    if lk.leak_detected:
                        gas_leak = True
                    if lk.status == ServiceStatus.SHUTOFF_SAFETY:
                        gas_shutoff = True
                elif u == UtilityType.TELECOM and lk.status == ServiceStatus.OUTAGE:
                    tel_backhaul_ok = False

            if not pwr_line_ok:
                available_pwr = 0.0

            if available_pwr < dist.power_demand_mw * 0.5 and backup_gen is not None and backup_gen.health > 20.0:
                backup_gen.current_output = round(backup_gen.capacity * (backup_gen.health / 100.0), 2)
                available_pwr += backup_gen.current_output
                dist.backup_generator_active = True
            else:
                if backup_gen is not None:
                    backup_gen.current_output = 0.0
                dist.backup_generator_active = False

            dist.power_supply_mw = round(available_pwr, 2)
            if available_pwr <= 0.0:
                dist.power_status = ServiceStatus.OUTAGE
                outage_districts.append(dist.district_id)
            elif available_pwr < dist.power_demand_mw * 0.85:
                dist.power_status = ServiceStatus.BROWNOUT
            elif available_pwr < dist.power_demand_mw:
                dist.power_status = ServiceStatus.DEGRADED
            else:
                dist.power_status = ServiceStatus.OPERATIONAL

            eff_drought = drought_level if matches_weather else 0.0
            pressure = 96.0 - max(0.0, min(1.0, eff_drought)) * 38.0
            if not wtr_pipe_ok:
                pressure -= 40.0
            if not wtr_pump_ok or dist.power_status == ServiceStatus.OUTAGE:
                pressure -= 35.0
            dist.water_pressure_pct = round(max(0.0, min(100.0, pressure)), 1)
            dist.water_quality_pct = round(max(30.0, 96.0 - eff_drought * 20.0 - (0.0 if wtr_pipe_ok else 22.0)), 1)
            if dist.water_pressure_pct < 20.0:
                dist.water_status = ServiceStatus.OUTAGE
            elif dist.water_pressure_pct < 60.0:
                dist.water_status = ServiceStatus.DEGRADED
            else:
                dist.water_status = ServiceStatus.OPERATIONAL

            if gas_leak or gas_shutoff:
                dist.gas_status = ServiceStatus.SHUTOFF_SAFETY
                dist.gas_pressure_pct = 0.0
            else:
                ratio = gas_cap / max(1.0, dist.gas_demand_m3h)
                dist.gas_pressure_pct = round(max(10.0, min(100.0, ratio * 85.0)), 1)
                if dist.gas_pressure_pct < 25.0:
                    dist.gas_status = ServiceStatus.OUTAGE
                elif dist.gas_pressure_pct < 65.0:
                    dist.gas_status = ServiceStatus.DEGRADED
                else:
                    dist.gas_status = ServiceStatus.OPERATIONAL

            base_sig = cell.quality_index if (cell and cell.status != ServiceStatus.OUTAGE) else 0.0
            weather_loss = 18.0 if local_alert in {"storm", "blizzard", "sandstorm"} else 0.0
            pwr_loss = 25.0 if dist.power_status == ServiceStatus.OUTAGE else 0.0
            congestion = min(98.0, 14.0 * telecom_time_mult + (35.0 if local_alert else 0.0))
            dist.telecom_congestion_pct = round(congestion, 1)
            dist.telecom_signal_pct = round(
                max(0.0, min(100.0, (base_sig if tel_backhaul_ok else 15.0) - weather_loss - pwr_loss)), 1
            )
            dist.voice_ok = dist.telecom_signal_pct >= 20.0
            dist.sms_ok = dist.telecom_signal_pct >= 12.0
            dist.data_ok = dist.telecom_signal_pct >= 35.0 and dist.telecom_congestion_pct < 92.0
            if not dist.voice_ok and not dist.sms_ok:
                dist.telecom_status = ServiceStatus.OUTAGE
            elif not dist.data_ok or dist.telecom_signal_pct < 60.0:
                dist.telecom_status = ServiceStatus.DEGRADED
            else:
                dist.telecom_status = ServiceStatus.OPERATIONAL

        self._update_meters(heating_spike=global_heat_spike, ac_spike=global_ac_spike)

        return {
            "tick": self.tick_count,
            "hour": hr,
            "season": season,
            "temperature_c": temperature_c,
            "weather_alert": weather_alert,
            "resolved_tickets": resolved_ids,
            "outage_districts": outage_districts,
            "total_regions": len(self.districts),
        }

    def _update_meters(self, *, heating_spike: float, ac_spike: float) -> None:
        for meter in self.meters.values():
            dist = self.districts[meter.district_id]
            d_pwr = round(1.8 * ac_spike, 2) if dist.power_status != ServiceStatus.OUTAGE else 0.0
            d_wtr = round(0.45, 2) if dist.water_status != ServiceStatus.OUTAGE else 0.0
            d_gas = round(0.95 * heating_spike, 2) if dist.gas_status not in (
                ServiceStatus.OUTAGE,
                ServiceStatus.SHUTOFF_SAFETY,
            ) else 0.0
            d_tel = round(0.25, 2) if dist.data_ok else 0.0

            meter.power_kwh += d_pwr
            meter.water_m3 += d_wtr
            meter.gas_m3 += d_gas
            meter.telecom_gb += d_tel
            meter.balance_due = round(
                meter.balance_due
                + d_pwr * TARIFFS["power_kwh"]
                + d_wtr * TARIFFS["water_m3"]
                + d_gas * TARIFFS["gas_m3"]
                + d_tel * TARIFFS["telecom_gb"],
                2,
            )

    # --- Incident Triggering, Gas Safety Shutoffs & Repair Workflow ---
    def trigger_incident(
        self,
        utility: UtilityType,
        district_id: str,
        *,
        severity: IncidentSeverity = IncidentSeverity.HIGH,
        reason_fa: str = "اختلال در شبکه زیرساخت",
        reason_en: str = "Utility network disruption",
        is_gas_leak: bool = False,
        is_water_leak: bool = False,
        repair_ticks: int = 2,
    ) -> IncidentTicket:
        dist = self.districts[district_id]
        target_link = next(
            (lk for lk in self._links_by_district.get(district_id, ()) if lk.utility == utility),
            None,
        )
        target_id = target_link.link_id if target_link else district_id

        if target_link is not None:
            if is_gas_leak and utility == UtilityType.GAS:
                target_link.leak_detected = True
                target_link.status = ServiceStatus.SHUTOFF_SAFETY
                target_link.health = min(target_link.health, 35.0)
                dist.gas_status = ServiceStatus.SHUTOFF_SAFETY
                dist.gas_pressure_pct = 0.0
            elif is_water_leak and utility == UtilityType.WATER:
                target_link.leak_detected = True
                target_link.status = ServiceStatus.DEGRADED
                target_link.health = min(target_link.health, 50.0)
                dist.water_status = ServiceStatus.DEGRADED
            else:
                target_link.status = ServiceStatus.OUTAGE
                target_link.health = min(target_link.health, 20.0)
                dist.set_status(utility, ServiceStatus.OUTAGE)

        self._ticket_counter += 1
        ticket = IncidentTicket(
            ticket_id=f"TKT-{self._ticket_counter:04d}",
            utility=utility,
            severity=severity,
            city_id=dist.city_id,
            district_id=district_id,
            target_id=target_id,
            description_fa=reason_fa,
            description_en=reason_en,
            remaining_repair_ticks=max(1, int(repair_ticks)),
            created_tick=self.tick_count,
        )
        self.tickets[ticket.ticket_id] = ticket

        u_fa = UTILITY_LABELS[utility]["fa"]
        u_en = UTILITY_LABELS[utility]["en"]
        sound_key = "infra_gas_alarm" if is_gas_leak else f"infra_{utility.value}_outage"
        self._emit(
            "infra_incident_opened",
            utility.value,
            f"هشدار فوری {u_fa} در {dist.city_name_fa}: {reason_fa} (تیکت {ticket.ticket_id}).",
            f"Urgent {u_en} alert in {dist.city_name_en}: {reason_en} (ticket {ticket.ticket_id}).",
            aria_live="assertive",
            sound_key=sound_key,
            metadata={"ticket_id": ticket.ticket_id, "district_id": district_id, "gas_leak": is_gas_leak},
        )
        return ticket

    def dispatch_crew(self, ticket_id: str, crew_id: Optional[str] = None) -> MaintenanceCrew:
        ticket = self.tickets[ticket_id]
        if ticket.status == TicketStatus.RESOLVED:
            raise ValueError(f"Ticket {ticket_id} is already resolved")

        if crew_id is not None:
            crew = self.crews[crew_id]
        else:
            dist = self.districts[ticket.district_id]
            local = self._crews_by_region_util.get((dist.province_id, ticket.utility))
            if local is not None and local.available:
                crew = local
            else:
                candidates = [
                    c for c in self.crews.values() if c.available and c.specialty == ticket.utility
                ]
                if not candidates:
                    raise ValueError(f"No available maintenance crew for {ticket.utility.value}")
                crew = candidates[0]

        crew.available = False
        crew.current_ticket_id = ticket_id
        ticket.assigned_crew_id = crew.crew_id
        ticket.status = TicketStatus.REPAIRING
        self._emit(
            "infra_crew_dispatched",
            ticket.utility.value,
            f"«{crew.name_fa}» برای رفع تیکت {ticket_id} اعزام شد.",
            f"{crew.name_en} dispatched to resolve ticket {ticket_id}.",
            aria_live="polite",
            sound_key="infra_dispatch",
            metadata={"ticket_id": ticket_id, "crew_id": crew.crew_id},
        )
        return crew

    def _advance_repairs(self) -> List[str]:
        resolved: List[str] = []
        for ticket in self.tickets.values():
            if ticket.status != TicketStatus.REPAIRING:
                continue
            ticket.remaining_repair_ticks -= 1
            if ticket.remaining_repair_ticks <= 0:
                ticket.status = TicketStatus.RESOLVED
                ticket.resolved_tick = self.tick_count
                link = self.links.get(ticket.target_id)
                if link is not None:
                    link.status = ServiceStatus.OPERATIONAL
                    link.leak_detected = False
                    link.health = 100.0
                if ticket.assigned_crew_id and ticket.assigned_crew_id in self.crews:
                    crew = self.crews[ticket.assigned_crew_id]
                    crew.available = True
                    crew.current_ticket_id = None
                dist = self.districts.get(ticket.district_id)
                if dist is not None:
                    dist.set_status(ticket.utility, ServiceStatus.OPERATIONAL)
                u_fa = UTILITY_LABELS[ticket.utility]["fa"]
                u_en = UTILITY_LABELS[ticket.utility]["en"]
                self._emit(
                    "infra_incident_resolved",
                    ticket.utility.value,
                    f"سرویس {u_fa} در تیکت {ticket.ticket_id} با موفقیت بازیابی شد.",
                    f"{u_en} service restored for ticket {ticket.ticket_id}.",
                    aria_live="polite",
                    sound_key="infra_restored",
                    metadata={"ticket_id": ticket.ticket_id, "district_id": ticket.district_id},
                )
                resolved.append(ticket.ticket_id)
        return resolved

    # --- Status, Telecom Signal & National Rollup Queries ---
    def get_district_status(self, district_id: str) -> Dict[str, Any]:
        return self.districts[district_id].to_dict()

    def get_region_status(self, region_id: str) -> Dict[str, Any]:
        return self._districts_by_region[region_id].to_dict()

    def get_city_status(self, city_id: str) -> List[Dict[str, Any]]:
        return [d.to_dict() for d in self.districts.values() if d.city_id == city_id]

    def query_telecom_coverage(self, district_id: str) -> Dict[str, Any]:
        dist = self.districts[district_id]
        return {
            "district_id": dist.district_id,
            "region_id": dist.province_id,
            "city_id": dist.city_id,
            "status": dist.telecom_status.value,
            "signal_pct": dist.telecom_signal_pct,
            "congestion_pct": dist.telecom_congestion_pct,
            "voice_ok": dist.voice_ok,
            "sms_ok": dist.sms_ok,
            "data_ok": dist.data_ok,
        }

    def get_national_summary(self) -> Dict[str, Any]:
        """Fast nationwide rollup across all 500 provinces and 500 states."""
        provinces = 0
        states = 0
        corridors: Set[str] = set()
        total_pwr_demand = 0.0
        total_pwr_supply = 0.0
        total_sig = 0.0
        outages = {u.value: 0 for u in UtilityType}
        backup_active = 0

        for d in self.districts.values():
            if d.region_kind == "state":
                states += 1
            else:
                provinces += 1
            corridors.add(d.corridor_id)
            total_pwr_demand += d.power_demand_mw
            total_pwr_supply += d.power_supply_mw
            total_sig += d.telecom_signal_pct
            if d.backup_generator_active:
                backup_active += 1
            for u in UtilityType:
                if d.status_for(u) in (ServiceStatus.OUTAGE, ServiceStatus.SHUTOFF_SAFETY):
                    outages[u.value] += 1

        total = len(self.districts) or 1
        return {
            "total_provinces": provinces,
            "total_states": states,
            "total_regions": len(self.districts),
            "total_corridors": len(corridors),
            "total_facilities": len(self.facilities),
            "total_links": len(self.links),
            "total_crews": len(self.crews),
            "total_power_demand_mw": round(total_pwr_demand, 2),
            "total_power_supply_mw": round(total_pwr_supply, 2),
            "avg_telecom_signal_pct": round(total_sig / total, 2),
            "active_backup_generators": backup_active,
            "outage_counts": outages,
            "open_tickets": sum(1 for t in self.tickets.values() if t.status != TicketStatus.RESOLVED),
        }

    # --- Fast Compact Serialization (schema_version = 1) ---
    def to_dict(self) -> Dict[str, Any]:
        link_overrides: Dict[str, Dict[str, Any]] = {}
        for lid, lk in self.links.items():
            if lk.status != ServiceStatus.OPERATIONAL or lk.leak_detected or lk.health != 100.0:
                link_overrides[lid] = {
                    "status": lk.status.value,
                    "leak_detected": lk.leak_detected,
                    "health": lk.health,
                }
        crew_overrides: Dict[str, Dict[str, Any]] = {}
        for cid, c in self.crews.items():
            if not c.available or c.current_ticket_id is not None:
                crew_overrides[cid] = {
                    "available": c.available,
                    "current_ticket_id": c.current_ticket_id,
                }
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "rng_state": list(self._rng.getstate()[1]),
            "tick_count": self.tick_count,
            "ticket_counter": self._ticket_counter,
            "link_overrides": link_overrides,
            "crew_overrides": crew_overrides,
            "meters": [m.to_dict() for m in self.meters.values()],
            "tickets": [t.to_dict() for t in self.tickets.values()],
            "alerts": [a.to_dict() for a in self.alerts],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InfrastructureSystem":
        if int(data.get("schema_version", 0)) != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {data.get('schema_version')}")
        sys = cls(seed=int(data.get("seed", 42)))
        sys.tick_count = int(data.get("tick_count", 0))
        sys._ticket_counter = int(data.get("ticket_counter", 0))
        for lid, ov in data.get("link_overrides", {}).items():
            if lid in sys.links:
                lk = sys.links[lid]
                lk.status = ServiceStatus(ov.get("status", lk.status.value))
                lk.leak_detected = bool(ov.get("leak_detected", lk.leak_detected))
                lk.health = float(ov.get("health", lk.health))
        for cid, ov in data.get("crew_overrides", {}).items():
            if cid in sys.crews:
                c = sys.crews[cid]
                c.available = bool(ov.get("available", c.available))
                c.current_ticket_id = ov.get("current_ticket_id")
        sys.meters = {m["meter_id"]: BuildingMeter.from_dict(m) for m in data.get("meters", [])}
        sys.tickets = {t["ticket_id"]: IncidentTicket.from_dict(t) for t in data.get("tickets", [])}
        sys.alerts = [UtilityAlert.from_dict(a) for a in data.get("alerts", [])]
        if "rng_state" in data:
            sys._rng.setstate((3, tuple(data["rng_state"]), None))
        return sys

    def save_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: str | Path) -> "InfrastructureSystem":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
