"""Section F: Water Quality, fictional pollutant monitoring, protection zones & restoration."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .schema import AccessibleMessage, HUNDRED, LocalizedText, ZERO, clamp_decimal, dec_str, to_decimal


@dataclass
class FictionalPollutantIncident:
    """Strictly fictional in-world water pollutant event."""

    incident_id: str
    region_id: str
    pollutant_name: str  # strictly fictional game substance name
    severity: int  # 1-5
    wastewater_load_pct: Decimal
    remediated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "region_id": self.region_id,
            "pollutant_name": self.pollutant_name,
            "severity": self.severity,
            "wastewater_load_pct": dec_str(self.wastewater_load_pct, "0.1"),
            "remediated": self.remediated,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalPollutantIncident":
        return cls(
            incident_id=str(data["incident_id"]),
            region_id=str(data["region_id"]),
            pollutant_name=str(data["pollutant_name"]),
            severity=int(data["severity"]),
            wastewater_load_pct=to_decimal(data["wastewater_load_pct"], "0.1"),
            remediated=bool(data.get("remediated", False)),
        )


@dataclass
class WaterQualityMonitor:
    """Regional water quality index (0-100), protection zones & watershed restoration."""

    region_quality_index: Dict[str, Decimal] = field(default_factory=dict)
    protection_zones: List[str] = field(default_factory=list)
    restoration_programs: List[str] = field(default_factory=list)
    incidents: List[FictionalPollutantIncident] = field(default_factory=list)
    remediation_budget_spent: Decimal = ZERO

    def record_pollutant(
        self,
        incident_id: str,
        region_id: str,
        pollutant_name: str,
        severity: int,
        wastewater_load_pct: Decimal = Decimal("10.0"),
    ) -> FictionalPollutantIncident:
        incident = FictionalPollutantIncident(
            incident_id=incident_id,
            region_id=region_id,
            pollutant_name=pollutant_name,
            severity=max(1, min(5, severity)),
            wastewater_load_pct=to_decimal(wastewater_load_pct, "0.1"),
        )
        self.incidents.append(incident)
        current = self.region_quality_index.get(region_id, Decimal("85.0"))
        penalty = Decimal(str(incident.severity)) * Decimal("6.5") + incident.wastewater_load_pct * Decimal("0.2")
        self.region_quality_index[region_id] = clamp_decimal(
            to_decimal(current - penalty, "0.1"), ZERO, HUNDRED
        )
        return incident

    def remediate_incident(self, incident_id: str, cost: Decimal) -> Decimal:
        for incident in self.incidents:
            if incident.incident_id == incident_id and not incident.remediated:
                incident.remediated = True
                spend = to_decimal(cost, "0.01")
                self.remediation_budget_spent = to_decimal(self.remediation_budget_spent + spend, "0.01")
                current = self.region_quality_index.get(incident.region_id, Decimal("70.0"))
                recovery = Decimal(str(incident.severity)) * Decimal("5.5")
                self.region_quality_index[incident.region_id] = clamp_decimal(
                    to_decimal(current + recovery, "0.1"), ZERO, HUNDRED
                )
                return self.region_quality_index[incident.region_id]
        raise KeyError(f"Unremediated incident not found: {incident_id!r}")

    def apply_drought_concentration(self, region_id: str, drought_severity: int) -> None:
        if drought_severity <= 0:
            return
        current = self.region_quality_index.get(region_id, Decimal("85.0"))
        drop = Decimal(str(drought_severity)) * Decimal("1.2")
        self.region_quality_index[region_id] = clamp_decimal(
            to_decimal(current - drop, "0.1"), ZERO, HUNDRED
        )

    def run_restoration_program(self, region_id: str, program_name: str, boost: Decimal = Decimal("4.5")) -> Decimal:
        if program_name not in self.restoration_programs:
            self.restoration_programs.append(program_name)
        current = self.region_quality_index.get(region_id, Decimal("80.0"))
        updated = clamp_decimal(to_decimal(current + boost, "0.1"), ZERO, HUNDRED)
        self.region_quality_index[region_id] = updated
        return updated

    def quality_report(self, day: int) -> AccessibleMessage:
        summary_en = ", ".join(f"{r}: {q}/100" for r, q in sorted(self.region_quality_index.items()))
        summary_fa = "، ".join(f"{r}: {q} از ۱۰۰" for r, q in sorted(self.region_quality_index.items()))
        low_quality = any(q < Decimal("60.0") for q in self.region_quality_index.values())
        return AccessibleMessage(
            message_id=f"wq-report-d{day}",
            text=LocalizedText(
                en=f"Water quality report day {day}: {summary_en}. Protected zones: {len(self.protection_zones)}.",
                fa=f"گزارش کیفیت آب روز {day}: {summary_fa}. مناطق حفاظت‌شده: {len(self.protection_zones)}.",
            ),
            aria_live="assertive" if low_quality else "polite",
            category="water_quality",
            day=day,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region_quality_index": {k: dec_str(v, "0.1") for k, v in self.region_quality_index.items()},
            "protection_zones": list(self.protection_zones),
            "restoration_programs": list(self.restoration_programs),
            "incidents": [i.to_dict() for i in self.incidents],
            "remediation_budget_spent": dec_str(self.remediation_budget_spent, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WaterQualityMonitor":
        return cls(
            region_quality_index={
                k: to_decimal(v, "0.1") for k, v in data.get("region_quality_index", {}).items()
            },
            protection_zones=list(data.get("protection_zones", [])),
            restoration_programs=list(data.get("restoration_programs", [])),
            incidents=[FictionalPollutantIncident.from_dict(i) for i in data.get("incidents", [])],
            remediation_budget_spent=to_decimal(data.get("remediation_budget_spent", "0"), "0.01"),
        )


def create_default_water_quality() -> WaterQualityMonitor:
    return WaterQualityMonitor(
        region_quality_index={
            "marj_basin": Decimal("84.0"),
            "sarv_highlands": Decimal("92.5"),
            "neel_coast": Decimal("87.0"),
        },
        protection_zones=[
            "Marj Whisper Riparian Buffer",
            "Sarv Mirror Lake Sanctuary",
            "Neel Saltmarsh Wetland Zone",
        ],
        restoration_programs=["Reed-Bed Bio-Filtration Initiative"],
    )
