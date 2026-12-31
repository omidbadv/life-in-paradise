"""Section D: Fictional Water Resources (rivers, lakes, reservoirs, dams, springs, aquifers)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .schema import AccessibleMessage, HUNDRED, LocalizedText, ZERO, clamp_decimal, dec_str, to_decimal

WATER_BODY_TYPES = (
    "river",
    "lake",
    "natural_reservoir",
    "dam",
    "spring",
    "aquifer",
)


@dataclass
class WaterBody:
    """Single fictional water resource measured in megaliters (ML)."""

    body_id: str
    name: LocalizedText
    body_type: str
    region_id: str
    capacity_ml: Decimal
    current_level_ml: Decimal
    base_inflow_ml_day: Decimal
    base_outflow_ml_day: Decimal
    recharge_rate: Decimal = Decimal("0.15")  # fraction of rain-fed inflow entering aquifer
    urban_draw_ml_day: Decimal = ZERO
    agri_draw_ml_day: Decimal = ZERO
    industrial_draw_ml_day: Decimal = ZERO

    def __post_init__(self) -> None:
        if self.body_type not in WATER_BODY_TYPES:
            raise ValueError(f"Unsupported water body type: {self.body_type!r}")

    @property
    def fill_pct(self) -> Decimal:
        if self.capacity_ml <= ZERO:
            return ZERO
        return to_decimal((self.current_level_ml / self.capacity_ml) * HUNDRED, "0.1")

    @property
    def total_consumption_ml_day(self) -> Decimal:
        return to_decimal(self.urban_draw_ml_day + self.agri_draw_ml_day + self.industrial_draw_ml_day, "0.01")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "body_id": self.body_id,
            "name": self.name.to_dict(),
            "body_type": self.body_type,
            "region_id": self.region_id,
            "capacity_ml": dec_str(self.capacity_ml, "0.01"),
            "current_level_ml": dec_str(self.current_level_ml, "0.01"),
            "base_inflow_ml_day": dec_str(self.base_inflow_ml_day, "0.01"),
            "base_outflow_ml_day": dec_str(self.base_outflow_ml_day, "0.01"),
            "recharge_rate": dec_str(self.recharge_rate, "0.01"),
            "urban_draw_ml_day": dec_str(self.urban_draw_ml_day, "0.01"),
            "agri_draw_ml_day": dec_str(self.agri_draw_ml_day, "0.01"),
            "industrial_draw_ml_day": dec_str(self.industrial_draw_ml_day, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WaterBody":
        return cls(
            body_id=str(data["body_id"]),
            name=LocalizedText.from_dict(data["name"]),
            body_type=str(data["body_type"]),
            region_id=str(data["region_id"]),
            capacity_ml=to_decimal(data["capacity_ml"], "0.01"),
            current_level_ml=to_decimal(data["current_level_ml"], "0.01"),
            base_inflow_ml_day=to_decimal(data["base_inflow_ml_day"], "0.01"),
            base_outflow_ml_day=to_decimal(data["base_outflow_ml_day"], "0.01"),
            recharge_rate=to_decimal(data.get("recharge_rate", "0.15"), "0.01"),
            urban_draw_ml_day=to_decimal(data.get("urban_draw_ml_day", "0"), "0.01"),
            agri_draw_ml_day=to_decimal(data.get("agri_draw_ml_day", "0"), "0.01"),
            industrial_draw_ml_day=to_decimal(data.get("industrial_draw_ml_day", "0"), "0.01"),
        )


@dataclass
class WaterResourceNetwork:
    """Regional collection of fictional water bodies with daily balance tracking."""

    bodies: Dict[str, WaterBody] = field(default_factory=dict)
    last_balance_ml: Decimal = ZERO
    last_aquifer_recharge_ml: Decimal = ZERO

    def step_day(
        self,
        *,
        rainfall_by_region: Dict[str, Decimal],
        drought_severity_by_region: Dict[str, int],
        demand_multiplier_by_region: Dict[str, Decimal],
    ) -> Dict[str, Decimal]:
        total_inflow = ZERO
        total_outflow = ZERO
        total_recharge = ZERO

        for body in self.bodies.values():
            rain_mm = rainfall_by_region.get(body.region_id, ZERO)
            drought_sev = drought_severity_by_region.get(body.region_id, 0)
            demand_mult = demand_multiplier_by_region.get(body.region_id, Decimal("1.00"))

            drought_inflow_factor = max(
                Decimal("0.20"), Decimal("1.00") - Decimal(str(drought_sev)) * Decimal("0.16")
            )
            rain_bonus = rain_mm * Decimal("2.4")
            if body.body_type == "aquifer":
                recharge = to_decimal((body.base_inflow_ml_day * drought_inflow_factor) + rain_bonus * body.recharge_rate, "0.01")
                inflow = recharge
                total_recharge += recharge
            elif body.body_type == "spring":
                inflow = to_decimal(body.base_inflow_ml_day * drought_inflow_factor + rain_bonus * Decimal("0.20"), "0.01")
            else:
                inflow = to_decimal(body.base_inflow_ml_day * drought_inflow_factor + rain_bonus, "0.01")

            evap_loss = Decimal(str(drought_sev)) * Decimal("18.0") if body.body_type in ("river", "lake", "dam", "natural_reservoir") else Decimal(str(drought_sev)) * Decimal("2.0")
            consumption = to_decimal(
                (body.urban_draw_ml_day + body.agri_draw_ml_day + body.industrial_draw_ml_day) * demand_mult,
                "0.01",
            )
            outflow = to_decimal(body.base_outflow_ml_day + consumption + evap_loss, "0.01")

            new_level = clamp_decimal(
                to_decimal(body.current_level_ml + inflow - outflow, "0.01"),
                ZERO,
                body.capacity_ml,
            )
            body.current_level_ml = new_level
            total_inflow += inflow
            total_outflow += outflow

        self.last_balance_ml = to_decimal(total_inflow - total_outflow, "0.01")
        self.last_aquifer_recharge_ml = to_decimal(total_recharge, "0.01")
        return {
            "total_inflow_ml": to_decimal(total_inflow, "0.01"),
            "total_outflow_ml": to_decimal(total_outflow, "0.01"),
            "balance_ml": self.last_balance_ml,
            "aquifer_recharge_ml": self.last_aquifer_recharge_ml,
        }

    def overall_fill_pct(self) -> Decimal:
        total_cap = sum((b.capacity_ml for b in self.bodies.values()), ZERO)
        if total_cap <= ZERO:
            return ZERO
        total_cur = sum((b.current_level_ml for b in self.bodies.values()), ZERO)
        return to_decimal((total_cur / total_cap) * HUNDRED, "0.1")

    def supply_demand_balance(self) -> Dict[str, Decimal]:
        total_cap = sum((b.capacity_ml for b in self.bodies.values()), ZERO)
        total_cur = sum((b.current_level_ml for b in self.bodies.values()), ZERO)
        urban = sum((b.urban_draw_ml_day for b in self.bodies.values()), ZERO)
        agri = sum((b.agri_draw_ml_day for b in self.bodies.values()), ZERO)
        ind = sum((b.industrial_draw_ml_day for b in self.bodies.values()), ZERO)
        return {
            "total_capacity_ml": to_decimal(total_cap, "0.01"),
            "total_level_ml": to_decimal(total_cur, "0.01"),
            "fill_pct": self.overall_fill_pct(),
            "urban_consumption_ml_day": to_decimal(urban, "0.01"),
            "agri_consumption_ml_day": to_decimal(agri, "0.01"),
            "industrial_consumption_ml_day": to_decimal(ind, "0.01"),
            "total_consumption_ml_day": to_decimal(urban + agri + ind, "0.01"),
            "last_balance_ml": self.last_balance_ml,
            "last_aquifer_recharge_ml": self.last_aquifer_recharge_ml,
        }

    def status_message(self, day: int) -> AccessibleMessage:
        bal = self.supply_demand_balance()
        fill = bal["fill_pct"]
        aria = "assertive" if fill < Decimal("45.0") else "polite"
        en = (
            f"Water resources day {day}: total storage {bal['total_level_ml']}/{bal['total_capacity_ml']} ML "
            f"({fill}% full), daily net balance {bal['last_balance_ml']} ML, aquifer recharge {bal['last_aquifer_recharge_ml']} ML."
        )
        fa = (
            f"وضعیت منابع آب روز {day}: ذخیره کل {bal['total_level_ml']} از {bal['total_capacity_ml']} مگالیتر "
            f"({fill} درصد پر)، تراز خالص روزانه {bal['last_balance_ml']} مگالیتر، تغذیه آبخوان {bal['last_aquifer_recharge_ml']} مگالیتر."
        )
        return AccessibleMessage(
            message_id=f"water-status-d{day}",
            text=LocalizedText(en=en, fa=fa),
            aria_live=aria,
            category="water_resources",
            day=day,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bodies": {bid: b.to_dict() for bid, b in self.bodies.items()},
            "last_balance_ml": dec_str(self.last_balance_ml, "0.01"),
            "last_aquifer_recharge_ml": dec_str(self.last_aquifer_recharge_ml, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WaterResourceNetwork":
        return cls(
            bodies={bid: WaterBody.from_dict(b) for bid, b in data.get("bodies", {}).items()},
            last_balance_ml=to_decimal(data.get("last_balance_ml", "0"), "0.01"),
            last_aquifer_recharge_ml=to_decimal(data.get("last_aquifer_recharge_ml", "0"), "0.01"),
        )


def create_default_water_resources() -> WaterResourceNetwork:
    """Create strictly fictional water bodies for Life in Paradise."""
    bodies = [
        WaterBody(
            body_id="zayandeh_marj_river",
            name=LocalizedText(en="Marj Whisper River", fa="رودخانه زمزمه مرج"),
            body_type="river",
            region_id="marj_basin",
            capacity_ml=Decimal("4000.00"),
            current_level_ml=Decimal("2950.00"),
            base_inflow_ml_day=Decimal("180.00"),
            base_outflow_ml_day=Decimal("70.00"),
            urban_draw_ml_day=Decimal("55.00"),
            agri_draw_ml_day=Decimal("50.00"),
            industrial_draw_ml_day=Decimal("15.00"),
        ),
        WaterBody(
            body_id="sarv_mirror_lake",
            name=LocalizedText(en="Sarv Mirror Lake", fa="دریاچه آینه سرو"),
            body_type="lake",
            region_id="sarv_highlands",
            capacity_ml=Decimal("6000.00"),
            current_level_ml=Decimal("4600.00"),
            base_inflow_ml_day=Decimal("160.00"),
            base_outflow_ml_day=Decimal("65.00"),
            urban_draw_ml_day=Decimal("35.00"),
            agri_draw_ml_day=Decimal("25.00"),
            industrial_draw_ml_day=Decimal("12.00"),
        ),
        WaterBody(
            body_id="aftab_nat_reservoir",
            name=LocalizedText(en="Aftab Natural Reservoir", fa="آبگیر طبیعی آفتاب"),
            body_type="natural_reservoir",
            region_id="marj_basin",
            capacity_ml=Decimal("2500.00"),
            current_level_ml=Decimal("1800.00"),
            base_inflow_ml_day=Decimal("90.00"),
            base_outflow_ml_day=Decimal("35.00"),
            urban_draw_ml_day=Decimal("20.00"),
            agri_draw_ml_day=Decimal("25.00"),
            industrial_draw_ml_day=Decimal("8.00"),
        ),
        WaterBody(
            body_id="golestan_dam",
            name=LocalizedText(en="Kavir-Edge Management Dam", fa="سد مدیریتی حاشیه‌کویر"),
            body_type="dam",
            region_id="marj_basin",
            capacity_ml=Decimal("5000.00"),
            current_level_ml=Decimal("3400.00"),
            base_inflow_ml_day=Decimal("140.00"),
            base_outflow_ml_day=Decimal("60.00"),
            urban_draw_ml_day=Decimal("60.00"),
            agri_draw_ml_day=Decimal("45.00"),
            industrial_draw_ml_day=Decimal("20.00"),
        ),
        WaterBody(
            body_id="neel_crystal_spring",
            name=LocalizedText(en="Neel Crystal Spring", fa="چشمه بلورین نیل"),
            body_type="spring",
            region_id="neel_coast",
            capacity_ml=Decimal("800.00"),
            current_level_ml=Decimal("620.00"),
            base_inflow_ml_day=Decimal("40.00"),
            base_outflow_ml_day=Decimal("15.00"),
            urban_draw_ml_day=Decimal("12.00"),
            agri_draw_ml_day=Decimal("6.00"),
            industrial_draw_ml_day=Decimal("4.00"),
        ),
        WaterBody(
            body_id="marj_deep_aquifer",
            name=LocalizedText(en="Marj Deep Aquifer", fa="آبخوان عمیق مرج"),
            body_type="aquifer",
            region_id="marj_basin",
            capacity_ml=Decimal("9000.00"),
            current_level_ml=Decimal("6200.00"),
            base_inflow_ml_day=Decimal("65.00"),
            base_outflow_ml_day=Decimal("20.00"),
            recharge_rate=Decimal("0.32"),
            urban_draw_ml_day=Decimal("40.00"),
            agri_draw_ml_day=Decimal("55.00"),
            industrial_draw_ml_day=Decimal("18.00"),
        ),
    ]
    return WaterResourceNetwork(bodies={b.body_id: b for b in bodies})
