"""Data models and enums for Paradise nationwide infrastructure_system (1,000 regions)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional

SCHEMA_VERSION = 1


class UtilityType(str, Enum):
    """Four nationwide essential utility networks."""

    POWER = "power"
    WATER = "water"
    GAS = "gas"
    TELECOM = "telecom"


class FacilityType(str, Enum):
    """Facilities across power, water, gas, and telecom networks."""

    POWER_HYDRO = "power_hydro"
    POWER_SOLAR = "power_solar"
    POWER_GAS = "power_gas"
    POWER_WIND = "power_wind"
    POWER_NUCLEAR = "power_nuclear"
    SUBSTATION = "substation"
    BACKUP_GENERATOR = "backup_generator"
    WATER_RESERVOIR = "water_reservoir"
    WATER_TREATMENT = "water_treatment"
    PUMPING_STATION = "pumping_station"
    GAS_STORAGE = "gas_storage"
    GAS_PRESSURE_STATION = "gas_pressure_station"
    TELECOM_EXCHANGE = "telecom_exchange"
    CELL_TOWER = "cell_tower"
    FIBER_HUB = "fiber_hub"


class ServiceStatus(str, Enum):
    """Operational status of a utility facility or district service."""

    OPERATIONAL = "operational"
    DEGRADED = "degraded"
    BROWNOUT = "brownout"
    OUTAGE = "outage"
    SHUTOFF_SAFETY = "shutoff_safety"
    MAINTENANCE = "maintenance"


class IncidentSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, Enum):
    OPEN = "open"
    DISPATCHED = "dispatched"
    REPAIRING = "repairing"
    RESOLVED = "resolved"


UTILITY_UNITS: Dict[UtilityType, str] = {
    UtilityType.POWER: "MW",
    UtilityType.WATER: "m3/h",
    UtilityType.GAS: "m3/h",
    UtilityType.TELECOM: "Mbps",
}

UTILITY_LABELS: Dict[UtilityType, Dict[str, str]] = {
    UtilityType.POWER: {"fa": "برق", "en": "Electricity"},
    UtilityType.WATER: {"fa": "آب", "en": "Water"},
    UtilityType.GAS: {"fa": "گاز", "en": "Natural Gas"},
    UtilityType.TELECOM: {"fa": "تلفن و مخابرات", "en": "Telephone & Telecom"},
}


@dataclass
class UtilityFacility:
    """Generation, treatment, storage, pumping, or switching facility."""

    facility_id: str
    name_fa: str
    name_en: str
    utility: UtilityType
    facility_type: FacilityType
    province_id: str  # region_id: province_001..province_500 or state_001..state_500
    city_id: str
    district_id: str
    capacity: float
    current_output: float
    health: float = 100.0
    status: ServiceStatus = ServiceStatus.OPERATIONAL
    quality_index: float = 95.0
    pressure_or_voltage: float = 100.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "facility_id": self.facility_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "utility": self.utility.value,
            "facility_type": self.facility_type.value,
            "province_id": self.province_id,
            "city_id": self.city_id,
            "district_id": self.district_id,
            "capacity": round(self.capacity, 2),
            "current_output": round(self.current_output, 2),
            "health": round(self.health, 2),
            "status": self.status.value,
            "quality_index": round(self.quality_index, 2),
            "pressure_or_voltage": round(self.pressure_or_voltage, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UtilityFacility":
        return cls(
            facility_id=str(data["facility_id"]),
            name_fa=str(data["name_fa"]),
            name_en=str(data["name_en"]),
            utility=UtilityType(data["utility"]),
            facility_type=FacilityType(data["facility_type"]),
            province_id=str(data["province_id"]),
            city_id=str(data["city_id"]),
            district_id=str(data["district_id"]),
            capacity=float(data["capacity"]),
            current_output=float(data["current_output"]),
            health=float(data.get("health", 100.0)),
            status=ServiceStatus(data.get("status", ServiceStatus.OPERATIONAL.value)),
            quality_index=float(data.get("quality_index", 95.0)),
            pressure_or_voltage=float(data.get("pressure_or_voltage", 100.0)),
        )


@dataclass
class DistributionLink:
    """Transmission line, water pipe, gas pipeline, or fiber/copper backhaul."""

    link_id: str
    utility: UtilityType
    link_kind: str
    source_id: str
    province_id: str
    city_id: str
    district_id: str
    capacity: float
    health: float = 100.0
    status: ServiceStatus = ServiceStatus.OPERATIONAL
    leak_detected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "link_id": self.link_id,
            "utility": self.utility.value,
            "link_kind": self.link_kind,
            "source_id": self.source_id,
            "province_id": self.province_id,
            "city_id": self.city_id,
            "district_id": self.district_id,
            "capacity": round(self.capacity, 2),
            "health": round(self.health, 2),
            "status": self.status.value,
            "leak_detected": self.leak_detected,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DistributionLink":
        return cls(
            link_id=str(data["link_id"]),
            utility=UtilityType(data["utility"]),
            link_kind=str(data["link_kind"]),
            source_id=str(data["source_id"]),
            province_id=str(data["province_id"]),
            city_id=str(data["city_id"]),
            district_id=str(data["district_id"]),
            capacity=float(data["capacity"]),
            health=float(data.get("health", 100.0)),
            status=ServiceStatus(data.get("status", ServiceStatus.OPERATIONAL.value)),
            leak_detected=bool(data.get("leak_detected", False)),
        )


@dataclass
class DistrictState:
    """Aggregated utility delivery metrics per province or state distribution zone."""

    province_id: str  # region_id: province_001..province_500 or state_001..state_500
    province_name_fa: str
    province_name_en: str
    city_id: str
    city_name_fa: str
    city_name_en: str
    district_id: str
    climate_zone: str
    population: int
    region_kind: str = "province"  # "province" or "state"
    corridor_id: str = "corridor_01"
    power_status: ServiceStatus = ServiceStatus.OPERATIONAL
    water_status: ServiceStatus = ServiceStatus.OPERATIONAL
    gas_status: ServiceStatus = ServiceStatus.OPERATIONAL
    telecom_status: ServiceStatus = ServiceStatus.OPERATIONAL
    backup_generator_active: bool = False
    power_demand_mw: float = 40.0
    power_supply_mw: float = 55.0
    water_demand_m3h: float = 120.0
    water_pressure_pct: float = 95.0
    water_quality_pct: float = 96.0
    gas_demand_m3h: float = 80.0
    gas_pressure_pct: float = 95.0
    telecom_signal_pct: float = 92.0
    telecom_congestion_pct: float = 15.0
    voice_ok: bool = True
    sms_ok: bool = True
    data_ok: bool = True

    @property
    def region_id(self) -> str:
        return self.province_id

    def status_for(self, utility: UtilityType) -> ServiceStatus:
        return getattr(self, f"{utility.value}_status")

    def set_status(self, utility: UtilityType, status: ServiceStatus) -> None:
        setattr(self, f"{utility.value}_status", status)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "province_name_fa": self.province_name_fa,
            "province_name_en": self.province_name_en,
            "city_id": self.city_id,
            "city_name_fa": self.city_name_fa,
            "city_name_en": self.city_name_en,
            "district_id": self.district_id,
            "climate_zone": self.climate_zone,
            "population": self.population,
            "region_kind": self.region_kind,
            "corridor_id": self.corridor_id,
            "power_status": self.power_status.value,
            "water_status": self.water_status.value,
            "gas_status": self.gas_status.value,
            "telecom_status": self.telecom_status.value,
            "backup_generator_active": self.backup_generator_active,
            "power_demand_mw": round(self.power_demand_mw, 2),
            "power_supply_mw": round(self.power_supply_mw, 2),
            "water_demand_m3h": round(self.water_demand_m3h, 2),
            "water_pressure_pct": round(self.water_pressure_pct, 2),
            "water_quality_pct": round(self.water_quality_pct, 2),
            "gas_demand_m3h": round(self.gas_demand_m3h, 2),
            "gas_pressure_pct": round(self.gas_pressure_pct, 2),
            "telecom_signal_pct": round(self.telecom_signal_pct, 2),
            "telecom_congestion_pct": round(self.telecom_congestion_pct, 2),
            "voice_ok": self.voice_ok,
            "sms_ok": self.sms_ok,
            "data_ok": self.data_ok,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DistrictState":
        pid = str(data["province_id"])
        r_kind = str(data.get("region_kind", "state" if pid.startswith("state_") else "province"))
        return cls(
            province_id=pid,
            province_name_fa=str(data["province_name_fa"]),
            province_name_en=str(data["province_name_en"]),
            city_id=str(data["city_id"]),
            city_name_fa=str(data["city_name_fa"]),
            city_name_en=str(data["city_name_en"]),
            district_id=str(data["district_id"]),
            climate_zone=str(data["climate_zone"]),
            population=int(data["population"]),
            region_kind=r_kind,
            corridor_id=str(data.get("corridor_id", "corridor_01")),
            power_status=ServiceStatus(data.get("power_status", ServiceStatus.OPERATIONAL.value)),
            water_status=ServiceStatus(data.get("water_status", ServiceStatus.OPERATIONAL.value)),
            gas_status=ServiceStatus(data.get("gas_status", ServiceStatus.OPERATIONAL.value)),
            telecom_status=ServiceStatus(data.get("telecom_status", ServiceStatus.OPERATIONAL.value)),
            backup_generator_active=bool(data.get("backup_generator_active", False)),
            power_demand_mw=float(data.get("power_demand_mw", 40.0)),
            power_supply_mw=float(data.get("power_supply_mw", 55.0)),
            water_demand_m3h=float(data.get("water_demand_m3h", 120.0)),
            water_pressure_pct=float(data.get("water_pressure_pct", 95.0)),
            water_quality_pct=float(data.get("water_quality_pct", 96.0)),
            gas_demand_m3h=float(data.get("gas_demand_m3h", 80.0)),
            gas_pressure_pct=float(data.get("gas_pressure_pct", 95.0)),
            telecom_signal_pct=float(data.get("telecom_signal_pct", 92.0)),
            telecom_congestion_pct=float(data.get("telecom_congestion_pct", 15.0)),
            voice_ok=bool(data.get("voice_ok", True)),
            sms_ok=bool(data.get("sms_ok", True)),
            data_ok=bool(data.get("data_ok", True)),
        )


@dataclass
class BuildingMeter:
    """Customer consumption meter and billing ledger per building/household."""

    meter_id: str
    building_name: str
    city_id: str
    district_id: str
    power_kwh: float = 0.0
    water_m3: float = 0.0
    gas_m3: float = 0.0
    telecom_gb: float = 0.0
    balance_due: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "meter_id": self.meter_id,
            "building_name": self.building_name,
            "city_id": self.city_id,
            "district_id": self.district_id,
            "power_kwh": round(self.power_kwh, 2),
            "water_m3": round(self.water_m3, 2),
            "gas_m3": round(self.gas_m3, 2),
            "telecom_gb": round(self.telecom_gb, 2),
            "balance_due": round(self.balance_due, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BuildingMeter":
        return cls(
            meter_id=str(data["meter_id"]),
            building_name=str(data["building_name"]),
            city_id=str(data["city_id"]),
            district_id=str(data["district_id"]),
            power_kwh=float(data.get("power_kwh", 0.0)),
            water_m3=float(data.get("water_m3", 0.0)),
            gas_m3=float(data.get("gas_m3", 0.0)),
            telecom_gb=float(data.get("telecom_gb", 0.0)),
            balance_due=float(data.get("balance_due", 0.0)),
        )


@dataclass
class IncidentTicket:
    """Outage/leak incident ticket tracked through dispatch and repair."""

    ticket_id: str
    utility: UtilityType
    severity: IncidentSeverity
    city_id: str
    district_id: str
    target_id: str
    description_fa: str
    description_en: str
    status: TicketStatus = TicketStatus.OPEN
    assigned_crew_id: Optional[str] = None
    remaining_repair_ticks: int = 2
    created_tick: int = 0
    resolved_tick: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "utility": self.utility.value,
            "severity": self.severity.value,
            "city_id": self.city_id,
            "district_id": self.district_id,
            "target_id": self.target_id,
            "description_fa": self.description_fa,
            "description_en": self.description_en,
            "status": self.status.value,
            "assigned_crew_id": self.assigned_crew_id,
            "remaining_repair_ticks": self.remaining_repair_ticks,
            "created_tick": self.created_tick,
            "resolved_tick": self.resolved_tick,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IncidentTicket":
        return cls(
            ticket_id=str(data["ticket_id"]),
            utility=UtilityType(data["utility"]),
            severity=IncidentSeverity(data["severity"]),
            city_id=str(data["city_id"]),
            district_id=str(data["district_id"]),
            target_id=str(data["target_id"]),
            description_fa=str(data["description_fa"]),
            description_en=str(data["description_en"]),
            status=TicketStatus(data.get("status", TicketStatus.OPEN.value)),
            assigned_crew_id=data.get("assigned_crew_id"),
            remaining_repair_ticks=int(data.get("remaining_repair_ticks", 2)),
            created_tick=int(data.get("created_tick", 0)),
            resolved_tick=data.get("resolved_tick"),
        )


@dataclass
class MaintenanceCrew:
    """Field engineering crew dispatched to repair utility incidents."""

    crew_id: str
    name_fa: str
    name_en: str
    specialty: UtilityType
    province_id: str
    available: bool = True
    current_ticket_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "crew_id": self.crew_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "specialty": self.specialty.value,
            "province_id": self.province_id,
            "available": self.available,
            "current_ticket_id": self.current_ticket_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceCrew":
        return cls(
            crew_id=str(data["crew_id"]),
            name_fa=str(data["name_fa"]),
            name_en=str(data["name_en"]),
            specialty=UtilityType(data["specialty"]),
            province_id=str(data["province_id"]),
            available=bool(data.get("available", True)),
            current_ticket_id=data.get("current_ticket_id"),
        )
