"""Section E: Urban Water Authority, billing, pipe repairs, shortage & conservation."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .i18n import SHORTAGE_LEVEL_LABELS
from .schema import AccessibleMessage, LocalizedText, ZERO, clamp_decimal, dec_str, to_decimal


@dataclass
class TreatmentPlant:
    plant_id: str
    name: str
    capacity_ml_day: Decimal
    utilization_ml_day: Decimal = ZERO

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plant_id": self.plant_id,
            "name": self.name,
            "capacity_ml_day": dec_str(self.capacity_ml_day, "0.01"),
            "utilization_ml_day": dec_str(self.utilization_ml_day, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TreatmentPlant":
        return cls(
            plant_id=str(data["plant_id"]),
            name=str(data["name"]),
            capacity_ml_day=to_decimal(data["capacity_ml_day"], "0.01"),
            utilization_ml_day=to_decimal(data.get("utilization_ml_day", "0"), "0.01"),
        )


@dataclass
class PipeRepairTicket:
    ticket_id: str
    district: str
    leak_ml_day: Decimal
    repair_cost: Decimal
    status: str = "open"  # "open", "in_progress", "completed"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "district": self.district,
            "leak_ml_day": dec_str(self.leak_ml_day, "0.01"),
            "repair_cost": dec_str(self.repair_cost, "0.01"),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PipeRepairTicket":
        return cls(
            ticket_id=str(data["ticket_id"]),
            district=str(data["district"]),
            leak_ml_day=to_decimal(data["leak_ml_day"], "0.01"),
            repair_cost=to_decimal(data["repair_cost"], "0.01"),
            status=str(data.get("status", "open")),
        )


@dataclass
class UrbanWaterAuthority:
    """Municipal water authority managing networks, tariffs, repairs, and conservation."""

    authority_name: LocalizedText
    watersheds: List[str]
    treatment_plants: List[TreatmentPlant]
    storage_tank_capacity_ml: Decimal
    storage_tank_level_ml: Decimal
    transmission_efficiency_pct: Decimal = Decimal("88.0")
    distribution_loss_pct: Decimal = Decimal("11.0")
    base_tariff_per_m3: Decimal = Decimal("1.45")
    drought_surcharge_per_m3: Decimal = ZERO
    conservation_budget: Decimal = Decimal("50000.00")
    maintenance_spent: Decimal = ZERO
    district_consumption_m3: Dict[str, Decimal] = field(default_factory=dict)
    repair_tickets: List[PipeRepairTicket] = field(default_factory=list)
    active_conservation_policies: List[str] = field(default_factory=list)
    expansion_plans: List[str] = field(default_factory=list)
    shortage_level: str = "normal"  # "normal", "watch", "warning", "emergency"
    billing_revenue_total: Decimal = ZERO

    def effective_tariff_per_m3(self) -> Decimal:
        return to_decimal(self.base_tariff_per_m3 + self.drought_surcharge_per_m3, "0.01")

    def calculate_bill(self, cubic_meters: Decimal) -> Decimal:
        """Calculate Decimal water bill using active tariff + drought surcharge."""
        volume = max(ZERO, to_decimal(cubic_meters, "0.01"))
        return to_decimal(volume * self.effective_tariff_per_m3(), "0.01")

    def record_district_consumption(self, district: str, cubic_meters: Decimal) -> Decimal:
        volume = max(ZERO, to_decimal(cubic_meters, "0.01"))
        prev = self.district_consumption_m3.get(district, ZERO)
        self.district_consumption_m3[district] = to_decimal(prev + volume, "0.01")
        bill = self.calculate_bill(volume)
        self.billing_revenue_total = to_decimal(self.billing_revenue_total + bill, "0.01")
        return bill

    def open_pipe_repair(self, ticket_id: str, district: str, leak_ml_day: Decimal, repair_cost: Decimal) -> PipeRepairTicket:
        ticket = PipeRepairTicket(
            ticket_id=ticket_id,
            district=district,
            leak_ml_day=to_decimal(leak_ml_day, "0.01"),
            repair_cost=to_decimal(repair_cost, "0.01"),
            status="open",
        )
        self.repair_tickets.append(ticket)
        return ticket

    def complete_pipe_repair(self, ticket_id: str) -> PipeRepairTicket:
        for ticket in self.repair_tickets:
            if ticket.ticket_id == ticket_id:
                if ticket.status != "completed":
                    ticket.status = "completed"
                    self.maintenance_spent = to_decimal(self.maintenance_spent + ticket.repair_cost, "0.01")
                    self.conservation_budget = to_decimal(self.conservation_budget - ticket.repair_cost, "0.01")
                    self.distribution_loss_pct = clamp_decimal(
                        to_decimal(self.distribution_loss_pct - Decimal("0.8"), "0.1"),
                        Decimal("2.0"),
                        Decimal("40.0"),
                    )
                return ticket
        raise KeyError(f"Repair ticket not found: {ticket_id!r}")

    def evaluate_shortage_policy(self, fill_pct: Decimal, day: int) -> AccessibleMessage:
        """Update shortage status, conservation policies, and drought surcharge."""
        policies: List[str] = []
        if fill_pct < Decimal("35.0"):
            self.shortage_level = "emergency"
            self.drought_surcharge_per_m3 = Decimal("1.10")
            policies = [
                "emergency_rationing_blocks",
                "outdoor_irrigation_ban",
                "industrial_recycle_mandate",
                "rapid_aquifer_recovery_plan",
            ]
            aria = "assertive"
        elif fill_pct < Decimal("50.0"):
            self.shortage_level = "warning"
            self.drought_surcharge_per_m3 = Decimal("0.65")
            policies = [
                "odd_even_watering_schedule",
                "commercial_carwash_restriction",
                "leak_repair_fast_track",
            ]
            aria = "assertive"
        elif fill_pct < Decimal("65.0"):
            self.shortage_level = "watch"
            self.drought_surcharge_per_m3 = Decimal("0.25")
            policies = ["voluntary_10pct_reduction", "public_conservation_advisory"]
            aria = "polite"
        else:
            self.shortage_level = "normal"
            self.drought_surcharge_per_m3 = ZERO
            policies = ["standard_efficiency_monitoring"]
            aria = "polite"

        self.active_conservation_policies = policies
        label = SHORTAGE_LEVEL_LABELS[self.shortage_level]
        en = (
            f"Urban Water Authority day {day}: status '{label.en}' "
            f"(storage {fill_pct}%, tariff {self.effective_tariff_per_m3()}/m³). "
            f"Policies: {', '.join(policies)}."
        )
        fa = (
            f"سازمان آب شهری روز {day}: وضعیت «{label.fa}» "
            f"(ذخیره {fill_pct} درصد، تعرفه {self.effective_tariff_per_m3()} به ازای هر مترمکعب). "
            f"سیاست‌ها: {', '.join(policies)}."
        )
        return AccessibleMessage(
            message_id=f"urban-shortage-d{day}",
            text=LocalizedText(en=en, fa=fa),
            aria_live=aria,
            category="urban_water_policy",
            day=day,
        )

    def consumption_announcement(self, day: int) -> AccessibleMessage:
        total_m3 = sum(self.district_consumption_m3.values(), ZERO)
        aria = "assertive" if self.shortage_level in ("warning", "emergency") else "polite"
        en = (
            f"Urban water consumption day {day}: {to_decimal(total_m3, '0.01')} m³ billed across "
            f"{len(self.district_consumption_m3)} district(s), tariff {self.effective_tariff_per_m3()}/m³, "
            f"distribution loss {self.distribution_loss_pct}%, status {SHORTAGE_LEVEL_LABELS[self.shortage_level].en}."
        )
        fa = (
            f"اعلام مصرف آب شهری روز {day}: {to_decimal(total_m3, '0.01')} مترمکعب در "
            f"{len(self.district_consumption_m3)} منطقه، تعرفه {self.effective_tariff_per_m3()} به ازای هر مترمکعب، "
            f"هدررفت شبکه {self.distribution_loss_pct} درصد، وضعیت {SHORTAGE_LEVEL_LABELS[self.shortage_level].fa}."
        )
        return AccessibleMessage(
            message_id=f"urban-consumption-d{day}",
            text=LocalizedText(en=en, fa=fa),
            aria_live=aria,
            category="water_consumption",
            day=day,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "authority_name": self.authority_name.to_dict(),
            "watersheds": list(self.watersheds),
            "treatment_plants": [p.to_dict() for p in self.treatment_plants],
            "storage_tank_capacity_ml": dec_str(self.storage_tank_capacity_ml, "0.01"),
            "storage_tank_level_ml": dec_str(self.storage_tank_level_ml, "0.01"),
            "transmission_efficiency_pct": dec_str(self.transmission_efficiency_pct, "0.1"),
            "distribution_loss_pct": dec_str(self.distribution_loss_pct, "0.1"),
            "base_tariff_per_m3": dec_str(self.base_tariff_per_m3, "0.01"),
            "drought_surcharge_per_m3": dec_str(self.drought_surcharge_per_m3, "0.01"),
            "conservation_budget": dec_str(self.conservation_budget, "0.01"),
            "maintenance_spent": dec_str(self.maintenance_spent, "0.01"),
            "district_consumption_m3": {k: dec_str(v, "0.01") for k, v in self.district_consumption_m3.items()},
            "repair_tickets": [t.to_dict() for t in self.repair_tickets],
            "active_conservation_policies": list(self.active_conservation_policies),
            "expansion_plans": list(self.expansion_plans),
            "shortage_level": self.shortage_level,
            "billing_revenue_total": dec_str(self.billing_revenue_total, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UrbanWaterAuthority":
        return cls(
            authority_name=LocalizedText.from_dict(data["authority_name"]),
            watersheds=list(data.get("watersheds", [])),
            treatment_plants=[TreatmentPlant.from_dict(p) for p in data.get("treatment_plants", [])],
            storage_tank_capacity_ml=to_decimal(data["storage_tank_capacity_ml"], "0.01"),
            storage_tank_level_ml=to_decimal(data["storage_tank_level_ml"], "0.01"),
            transmission_efficiency_pct=to_decimal(data.get("transmission_efficiency_pct", "88.0"), "0.1"),
            distribution_loss_pct=to_decimal(data.get("distribution_loss_pct", "11.0"), "0.1"),
            base_tariff_per_m3=to_decimal(data.get("base_tariff_per_m3", "1.45"), "0.01"),
            drought_surcharge_per_m3=to_decimal(data.get("drought_surcharge_per_m3", "0"), "0.01"),
            conservation_budget=to_decimal(data.get("conservation_budget", "50000"), "0.01"),
            maintenance_spent=to_decimal(data.get("maintenance_spent", "0"), "0.01"),
            district_consumption_m3={
                k: to_decimal(v, "0.01") for k, v in data.get("district_consumption_m3", {}).items()
            },
            repair_tickets=[PipeRepairTicket.from_dict(t) for t in data.get("repair_tickets", [])],
            active_conservation_policies=list(data.get("active_conservation_policies", [])),
            expansion_plans=list(data.get("expansion_plans", [])),
            shortage_level=str(data.get("shortage_level", "normal")),
            billing_revenue_total=to_decimal(data.get("billing_revenue_total", "0"), "0.01"),
        )


def create_default_urban_authority() -> UrbanWaterAuthority:
    return UrbanWaterAuthority(
        authority_name=LocalizedText(
            en="Paradise Municipal Water Authority",
            fa="سازمان آب و فاضلاب شهری بهشت",
        ),
        watersheds=["Marj Upper Basin", "Sarv Meltwater Catchment", "Neel Coastal Fringe"],
        treatment_plants=[
            TreatmentPlant("tp_central", "Central Bio-Filter Plant", Decimal("180.00"), Decimal("130.00")),
            TreatmentPlant("tp_north", "Sarv Clearworks Plant", Decimal("95.00"), Decimal("62.00")),
        ],
        storage_tank_capacity_ml=Decimal("320.00"),
        storage_tank_level_ml=Decimal("240.00"),
        district_consumption_m3={
            "Central Plaza": Decimal("4200.00"),
            "Garden Quarter": Decimal("3650.00"),
            "Harbor Ward": Decimal("2890.00"),
        },
        expansion_plans=[
            "Greywater Recycling Loop Phase II",
            "Sarv Highlands Desilting Expansion",
        ],
    )
