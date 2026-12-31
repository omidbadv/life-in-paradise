"""Section B: Smart Electricity Grid.

Models generation nodes, transmission lines, substations, distribution networks, consumption zones,
line capacity limits, transmission losses (%), base load, peak demand, generation-demand balance,
spinning reserve, regional faults/outages, rolling blackouts (aria-live="assertive"), repair workflow,
grid expansion, and connecting new cities.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .i18n import format_aria_announcement
from .types_and_decimal import (
    clamp_decimal,
    dec_str,
    q_energy,
    q_money,
    q_ratio,
    to_decimal,
)


@dataclass
class GridNode:
    node_id: str
    name: str
    node_type: str  # generation, substation, distribution, consumption_zone, city_interconnect
    city_name: str
    capacity_mw: Decimal
    is_online: bool = True
    fault_reason: Optional[str] = None
    priority: int = 2  # 1=critical (hospital/transit), 2=standard, 3=sheddable

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "node_type": self.node_type,
            "city_name": self.city_name,
            "capacity_mw": dec_str(self.capacity_mw),
            "is_online": self.is_online,
            "fault_reason": self.fault_reason,
            "priority": self.priority,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GridNode":
        return cls(
            node_id=str(data["node_id"]),
            name=str(data["name"]),
            node_type=str(data["node_type"]),
            city_name=str(data["city_name"]),
            capacity_mw=q_energy(data["capacity_mw"]),
            is_online=bool(data.get("is_online", True)),
            fault_reason=data.get("fault_reason"),
            priority=int(data.get("priority", 2)),
        )


@dataclass
class TransmissionLine:
    line_id: str
    from_node_id: str
    to_node_id: str
    capacity_mw: Decimal
    loss_percent: Decimal = Decimal("4.5000")  # % loss during transmission
    is_online: bool = True
    current_flow_mw: Decimal = Decimal("0.000")
    fault_reason: Optional[str] = None

    @property
    def loss_ratio(self) -> Decimal:
        return q_ratio(clamp_decimal(self.loss_percent, Decimal("0"), Decimal("40")) / Decimal("100"))

    def delivered_mw(self, sent_mw: Decimal) -> Decimal:
        if not self.is_online:
            return Decimal("0.000")
        capped = min(q_energy(sent_mw), self.capacity_mw)
        self.current_flow_mw = capped
        return q_energy(capped * (Decimal("1") - self.loss_ratio))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "line_id": self.line_id,
            "from_node_id": self.from_node_id,
            "to_node_id": self.to_node_id,
            "capacity_mw": dec_str(self.capacity_mw),
            "loss_percent": dec_str(self.loss_percent),
            "is_online": self.is_online,
            "current_flow_mw": dec_str(self.current_flow_mw),
            "fault_reason": self.fault_reason,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransmissionLine":
        return cls(
            line_id=str(data["line_id"]),
            from_node_id=str(data["from_node_id"]),
            to_node_id=str(data["to_node_id"]),
            capacity_mw=q_energy(data["capacity_mw"]),
            loss_percent=q_ratio(data.get("loss_percent", "4.5000")),
            is_online=bool(data.get("is_online", True)),
            current_flow_mw=q_energy(data.get("current_flow_mw", "0")),
            fault_reason=data.get("fault_reason"),
        )


@dataclass
class GridBalanceReport:
    gross_generation_mw: Decimal
    transmission_loss_mw: Decimal
    net_available_mw: Decimal
    storage_discharge_mw: Decimal
    demand_mw: Decimal
    base_load_mw: Decimal
    peak_demand_mw: Decimal
    spinning_reserve_mw: Decimal
    balance_mw: Decimal
    rolling_blackout_active: bool
    blackout_zones: List[str]
    announcements: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gross_generation_mw": dec_str(self.gross_generation_mw),
            "transmission_loss_mw": dec_str(self.transmission_loss_mw),
            "net_available_mw": dec_str(self.net_available_mw),
            "storage_discharge_mw": dec_str(self.storage_discharge_mw),
            "demand_mw": dec_str(self.demand_mw),
            "base_load_mw": dec_str(self.base_load_mw),
            "peak_demand_mw": dec_str(self.peak_demand_mw),
            "spinning_reserve_mw": dec_str(self.spinning_reserve_mw),
            "balance_mw": dec_str(self.balance_mw),
            "rolling_blackout_active": self.rolling_blackout_active,
            "blackout_zones": list(self.blackout_zones),
            "announcements": list(self.announcements),
        }


class ElectricityGrid:
    """Smart electricity network managing topology, losses, faults, blackouts, and city links."""

    def __init__(
        self,
        grid_id: str,
        name: str,
        default_loss_percent: Any = "4.5000",
        spinning_reserve_ratio: Any = "0.1000",
    ) -> None:
        self.grid_id = grid_id
        self.name = name
        self.default_loss_percent = q_ratio(default_loss_percent)
        self.spinning_reserve_ratio = q_ratio(spinning_reserve_ratio)
        self.nodes: Dict[str, GridNode] = {}
        self.lines: Dict[str, TransmissionLine] = {}
        self.connected_cities: List[str] = []
        self.active_blackout_zones: List[str] = []
        self.repair_history: List[Dict[str, str]] = []
        self.peak_demand_record_mw: Decimal = Decimal("0.000")
        self.expansion_capex_total: Decimal = Decimal("0.00")

    def add_node(self, node: GridNode) -> None:
        self.nodes[node.node_id] = node
        if node.city_name not in self.connected_cities:
            self.connected_cities.append(node.city_name)

    def add_line(self, line: TransmissionLine) -> None:
        if line.from_node_id not in self.nodes or line.to_node_id not in self.nodes:
            raise KeyError("Both endpoint nodes must exist in the grid before adding a line")
        self.lines[line.line_id] = line

    def total_transmission_capacity_mw(self) -> Decimal:
        total = sum(
            (line.capacity_mw for line in self.lines.values() if line.is_online),
            Decimal("0.000"),
        )
        return q_energy(total)

    def weighted_loss_percent(self) -> Decimal:
        online_lines = [line for line in self.lines.values() if line.is_online]
        if not online_lines:
            return self.default_loss_percent
        total_cap = sum((line.capacity_mw for line in online_lines), Decimal("0"))
        if total_cap <= Decimal("0"):
            return self.default_loss_percent
        weighted = sum(
            (line.capacity_mw * line.loss_percent for line in online_lines),
            Decimal("0"),
        )
        return q_ratio(weighted / total_cap)

    def trigger_fault(
        self,
        target_id: str,
        reason: str = "equipment_fault",
        locale: str = "en",
    ) -> Dict[str, str]:
        """Take a node or transmission line offline and emit an assertive aria-live alert."""
        if target_id in self.nodes:
            self.nodes[target_id].is_online = False
            self.nodes[target_id].fault_reason = reason
            target_label = self.nodes[target_id].name
        elif target_id in self.lines:
            self.lines[target_id].is_online = False
            self.lines[target_id].current_flow_mw = Decimal("0.000")
            self.lines[target_id].fault_reason = reason
            target_label = target_id
        else:
            raise KeyError(f"Unknown grid target: {target_id}")
        return format_aria_announcement(
            "grid_fault",
            locale=locale,
            politeness="assertive",
            target=target_label,
        )

    def repair(self, target_id: str, locale: str = "en") -> Dict[str, Any]:
        """Restore a faulted node or transmission line and return Decimal repair cost + announcement."""
        if target_id in self.nodes:
            node = self.nodes[target_id]
            node.is_online = True
            node.fault_reason = None
            cost = q_money(node.capacity_mw * Decimal("450.00"))
            label = node.name
        elif target_id in self.lines:
            line = self.lines[target_id]
            line.is_online = True
            line.fault_reason = None
            cost = q_money(line.capacity_mw * Decimal("320.00"))
            label = target_id
        else:
            raise KeyError(f"Unknown grid target: {target_id}")

        self.repair_history.append({"target_id": target_id, "cost": dec_str(cost)})
        announcement = format_aria_announcement(
            "repair_complete",
            locale=locale,
            politeness="polite",
            target=label,
        )
        return {"cost": cost, "announcement": announcement}

    def expand_line(self, line_id: str, add_mw: Any) -> Decimal:
        """Upgrade line capacity and return Decimal capex."""
        line = self.lines[line_id]
        inc = q_energy(add_mw)
        if inc <= Decimal("0"):
            raise ValueError("add_mw must be positive")
        capex = q_money(inc * Decimal("220000.00"))
        line.capacity_mw = q_energy(line.capacity_mw + inc)
        self.expansion_capex_total = q_money(self.expansion_capex_total + capex)
        return capex

    def connect_new_city(
        self,
        city_name: str,
        interconnect_from_node_id: str,
        demand_capacity_mw: Any,
        loss_percent: Any = "5.0000",
    ) -> Dict[str, Any]:
        """Create a city interconnect substation and transmission line to link a new city."""
        if interconnect_from_node_id not in self.nodes:
            raise KeyError(f"Source node not found: {interconnect_from_node_id}")
        slug = city_name.lower().replace(" ", "_")
        node_id = f"node_city_{slug}"
        line_id = f"line_to_{slug}"
        cap = q_energy(demand_capacity_mw)
        self.add_node(
            GridNode(
                node_id=node_id,
                name=f"{city_name} Interconnect Substation",
                node_type="city_interconnect",
                city_name=city_name,
                capacity_mw=cap,
                priority=2,
            )
        )
        self.add_line(
            TransmissionLine(
                line_id=line_id,
                from_node_id=interconnect_from_node_id,
                to_node_id=node_id,
                capacity_mw=cap,
                loss_percent=q_ratio(loss_percent),
            )
        )
        capex = q_money(cap * Decimal("350000.00"))
        self.expansion_capex_total = q_money(self.expansion_capex_total + capex)
        return {
            "city_name": city_name,
            "node_id": node_id,
            "line_id": line_id,
            "capex": capex,
        }

    def evaluate_balance(
        self,
        gross_generation_mw: Any,
        demand_mw: Any,
        base_load_mw: Any = "0",
        storage_discharge_mw: Any = "0",
        locale: str = "en",
    ) -> GridBalanceReport:
        """Balance generation + storage against demand considering transmission limits and losses."""
        gross = q_energy(gross_generation_mw)
        demand = q_energy(demand_mw)
        base_load = q_energy(base_load_mw)
        storage_mw = q_energy(storage_discharge_mw)

        if demand > self.peak_demand_record_mw:
            self.peak_demand_record_mw = demand

        tx_cap = self.total_transmission_capacity_mw()
        effective_tx = min(gross, tx_cap) if tx_cap > Decimal("0") else gross
        loss_pct = self.weighted_loss_percent()
        loss_mw = q_energy(effective_tx * (loss_pct / Decimal("100")))
        net_available = q_energy(effective_tx - loss_mw + storage_mw)
        balance = q_energy(net_available - demand)
        spinning_reserve = q_energy(max(Decimal("0.000"), balance))

        announcements: List[Dict[str, str]] = []
        blackout_zones: List[str] = []
        rolling_blackout = False

        if balance < Decimal("0.000"):
            rolling_blackout = True
            deficit = abs(balance)
            # Shed lower-priority online consumption zones first (priority 3 -> 2 -> 1)
            candidate_zones = sorted(
                (
                    n
                    for n in self.nodes.values()
                    if n.node_type == "consumption_zone" and n.is_online
                ),
                key=lambda n: (-n.priority, n.name),
            )
            shed_acc = Decimal("0.000")
            for z in candidate_zones:
                blackout_zones.append(z.name)
                shed_acc += z.capacity_mw
                if shed_acc >= deficit:
                    break
            if not blackout_zones:
                blackout_zones.append("unspecified_zone")
            announcements.append(
                format_aria_announcement(
                    "rolling_blackout",
                    locale=locale,
                    politeness="assertive",
                    zones=", ".join(blackout_zones),
                    deficit=dec_str(q_energy(deficit)),
                )
            )
        else:
            announcements.append(
                format_aria_announcement(
                    "grid_stable",
                    locale=locale,
                    politeness="polite",
                )
            )

        self.active_blackout_zones = blackout_zones
        return GridBalanceReport(
            gross_generation_mw=gross,
            transmission_loss_mw=loss_mw,
            net_available_mw=net_available,
            storage_discharge_mw=storage_mw,
            demand_mw=demand,
            base_load_mw=base_load,
            peak_demand_mw=self.peak_demand_record_mw,
            spinning_reserve_mw=spinning_reserve,
            balance_mw=balance,
            rolling_blackout_active=rolling_blackout,
            blackout_zones=blackout_zones,
            announcements=announcements,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grid_id": self.grid_id,
            "name": self.name,
            "default_loss_percent": dec_str(self.default_loss_percent),
            "spinning_reserve_ratio": dec_str(self.spinning_reserve_ratio),
            "nodes": {k: v.to_dict() for k, v in self.nodes.items()},
            "lines": {k: v.to_dict() for k, v in self.lines.items()},
            "connected_cities": list(self.connected_cities),
            "active_blackout_zones": list(self.active_blackout_zones),
            "repair_history": list(self.repair_history),
            "peak_demand_record_mw": dec_str(self.peak_demand_record_mw),
            "expansion_capex_total": dec_str(self.expansion_capex_total),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ElectricityGrid":
        grid = cls(
            grid_id=str(data["grid_id"]),
            name=str(data["name"]),
            default_loss_percent=data.get("default_loss_percent", "4.5000"),
            spinning_reserve_ratio=data.get("spinning_reserve_ratio", "0.1000"),
        )
        grid.nodes = {k: GridNode.from_dict(v) for k, v in data.get("nodes", {}).items()}
        grid.lines = {k: TransmissionLine.from_dict(v) for k, v in data.get("lines", {}).items()}
        grid.connected_cities = list(data.get("connected_cities", []))
        grid.active_blackout_zones = list(data.get("active_blackout_zones", []))
        grid.repair_history = list(data.get("repair_history", []))
        grid.peak_demand_record_mw = q_energy(data.get("peak_demand_record_mw", "0"))
        grid.expansion_capex_total = q_money(data.get("expansion_capex_total", "0"))
        return grid
