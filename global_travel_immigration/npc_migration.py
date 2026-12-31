"""Section D: Autonomous NPC Migration & Demographic/Market Impact Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .models import dec_str, to_decimal


@dataclass
class AutonomousNPC:
    npc_id: str
    full_name: str
    origin_country_id: str
    origin_city_id: str
    current_country_id: str
    current_city_id: str
    archetype: str  # "worker", "student", "household"
    family_size: int = 1
    funds: Decimal = field(default_factory=lambda: Decimal("3000.00"))
    relocation_cost_estimate: Decimal = field(default_factory=lambda: Decimal("850.00"))
    incentive_threshold: float = 0.08
    network_contacts: List[str] = field(default_factory=list)
    migrated: bool = False
    migration_count: int = 0
    last_move_day: int = 0
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.funds = to_decimal(self.funds)
        self.relocation_cost_estimate = to_decimal(self.relocation_cost_estimate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "full_name": self.full_name,
            "origin_country_id": self.origin_country_id,
            "origin_city_id": self.origin_city_id,
            "current_country_id": self.current_country_id,
            "current_city_id": self.current_city_id,
            "archetype": self.archetype,
            "family_size": self.family_size,
            "funds": dec_str(self.funds),
            "relocation_cost_estimate": dec_str(self.relocation_cost_estimate),
            "incentive_threshold": self.incentive_threshold,
            "network_contacts": list(self.network_contacts),
            "migrated": self.migrated,
            "migration_count": self.migration_count,
            "last_move_day": self.last_move_day,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AutonomousNPC":
        return cls(
            npc_id=str(data["npc_id"]),
            full_name=str(data["full_name"]),
            origin_country_id=str(data["origin_country_id"]),
            origin_city_id=str(data["origin_city_id"]),
            current_country_id=str(data["current_country_id"]),
            current_city_id=str(data["current_city_id"]),
            archetype=str(data["archetype"]),
            family_size=int(data.get("family_size", 1)),
            funds=to_decimal(data.get("funds", "3000.00")),
            relocation_cost_estimate=to_decimal(data.get("relocation_cost_estimate", "850.00")),
            incentive_threshold=float(data.get("incentive_threshold", 0.08)),
            network_contacts=list(data.get("network_contacts", [])),
            migrated=bool(data.get("migrated", False)),
            migration_count=int(data.get("migration_count", 0)),
            last_move_day=int(data.get("last_move_day", 0)),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class MigrationImpact:
    city_id: str
    population_delta: int = 0
    housing_demand_delta: int = 0
    labor_supply_delta: int = 0
    rent_pressure_delta: Decimal = field(default_factory=lambda: Decimal("0.00"))
    relocation_spend: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.rent_pressure_delta = to_decimal(self.rent_pressure_delta)
        self.relocation_spend = to_decimal(self.relocation_spend)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_id": self.city_id,
            "population_delta": self.population_delta,
            "housing_demand_delta": self.housing_demand_delta,
            "labor_supply_delta": self.labor_supply_delta,
            "rent_pressure_delta": dec_str(self.rent_pressure_delta),
            "relocation_spend": dec_str(self.relocation_spend),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MigrationImpact":
        return cls(
            city_id=str(data["city_id"]),
            population_delta=int(data.get("population_delta", 0)),
            housing_demand_delta=int(data.get("housing_demand_delta", 0)),
            labor_supply_delta=int(data.get("labor_supply_delta", 0)),
            rent_pressure_delta=to_decimal(data.get("rent_pressure_delta", "0.00")),
            relocation_spend=to_decimal(data.get("relocation_spend", "0.00")),
        )


class NPCMigrationSystem:
    """Autonomous NPC migration decision engine and market impact updater."""

    def __init__(
        self,
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> None:
        self.world = world
        self.diplomacy = diplomacy
        self.npcs: Dict[str, AutonomousNPC] = {}
        self.impacts: Dict[str, MigrationImpact] = {}
        self.flow_log: List[Dict[str, Any]] = []
        self.network_edges: Dict[str, List[str]] = {}

    def register_npc(self, npc: AutonomousNPC) -> None:
        self.npcs[npc.npc_id] = npc

    def seed_default_cohorts(self) -> None:
        cohorts = [
            AutonomousNPC("npc_w1", "Darius K.", "AUR", "aur_sol", "AUR", "aur_sol", "worker", 1, Decimal("2600.00"), Decimal("650.00"), 0.05),
            AutonomousNPC("npc_s1", "Mina R.", "PRS", "prs_mehr", "PRS", "prs_mehr", "student", 1, Decimal("2200.00"), Decimal("550.00"), 0.04),
            AutonomousNPC("npc_h1", "Soren & Elena Family", "AUR", "aur_sol", "AUR", "aur_sol", "household", 4, Decimal("6500.00"), Decimal("1400.00"), 0.06),
            AutonomousNPC("npc_w2", "Nadia T.", "NRD", "nrd_fjord", "NRD", "nrd_fjord", "worker", 1, Decimal("3200.00"), Decimal("700.00"), 0.03),
            AutonomousNPC("npc_s2", "Kian P.", "AUR", "aur_sol", "AUR", "aur_sol", "student", 1, Decimal("2100.00"), Decimal("500.00"), 0.05),
        ]
        for npc in cohorts:
            self.register_npc(npc)

    def _compute_score(self, npc: AutonomousNPC, dest_city_id: str) -> float:
        orig = self.world.get_city(npc.current_city_id)
        dest = self.world.get_city(dest_city_id)
        if dest.city_id == orig.city_id:
            return -1.0
        econ_gap = dest.economic_index - orig.economic_index
        job_pull = (dest.job_openings - orig.job_openings) / 500.0
        edu_pull = (dest.university_slots - orig.university_slots) / 300.0
        ease = self.diplomacy.travel_ease_modifier(orig.country_id, dest.country_id)
        network_pull = 0.04 * len([c for c in npc.network_contacts if c in self.npcs])
        family_drag = 0.02 * max(0, npc.family_size - 1)
        if npc.archetype == "student":
            return econ_gap * 0.4 + edu_pull * 0.9 + ease * 0.5 + network_pull - family_drag
        if npc.archetype == "household":
            return econ_gap * 0.7 + job_pull * 0.5 + edu_pull * 0.4 + ease * 0.4 + network_pull - family_drag * 0.6
        return econ_gap * 0.6 + job_pull * 0.9 + ease * 0.5 + network_pull - family_drag

    def _apply_city_deltas(
        self,
        orig_city_id: str,
        dest_city_id: str,
        npc: AutonomousNPC,
        relocation_cost: Decimal,
    ) -> None:
        orig = self.world.get_city(orig_city_id)
        dest = self.world.get_city(dest_city_id)
        pop = npc.family_size
        housing_units = 1 if npc.archetype in ("household", "student") else 1
        labor = npc.family_size if npc.archetype == "worker" else (2 if npc.archetype == "household" else 0)

        orig.population = max(0, orig.population - pop)
        orig.housing_demand = max(0, orig.housing_demand - housing_units)
        orig.labor_supply = max(0, orig.labor_supply - labor)

        dest.population += pop
        dest.housing_demand += housing_units
        dest.labor_supply += labor
        rent_step = to_decimal(Decimal("2.50") * Decimal(housing_units))
        dest.avg_monthly_rent = to_decimal(dest.avg_monthly_rent + rent_step)

        for cid, sign in ((orig_city_id, -1), (dest_city_id, 1)):
            imp = self.impacts.setdefault(cid, MigrationImpact(city_id=cid))
            imp.population_delta += sign * pop
            imp.housing_demand_delta += sign * housing_units
            imp.labor_supply_delta += sign * labor
            if sign > 0:
                imp.rent_pressure_delta = to_decimal(imp.rent_pressure_delta + rent_step)
                imp.relocation_spend = to_decimal(imp.relocation_spend + relocation_cost)

    def step_migration(self, day: int, allow_return: bool = True) -> Dict[str, Any]:
        moved = 0
        returned = 0
        all_cities = [
            city.city_id
            for country in self.world.countries.values()
            for city in country.cities.values()
        ]
        for npc in self.npcs.values():
            if allow_return and npc.migrated and (day - npc.last_move_day) >= 180:
                orig_city = self.world.get_city(npc.origin_city_id)
                curr_city = self.world.get_city(npc.current_city_id)
                if orig_city.economic_index >= curr_city.economic_index - 0.05:
                    cost = to_decimal(npc.relocation_cost_estimate * Decimal("0.80"))
                    if npc.funds >= cost:
                        npc.funds = to_decimal(npc.funds - cost)
                        prev = npc.current_city_id
                        self._apply_city_deltas(prev, npc.origin_city_id, npc, cost)
                        npc.current_country_id = npc.origin_country_id
                        npc.current_city_id = npc.origin_city_id
                        npc.migrated = False
                        npc.last_move_day = day
                        returned += 1
                        self.flow_log.append({
                            "day": day, "npc_id": npc.npc_id, "type": "return",
                            "from_city": prev, "to_city": npc.origin_city_id, "cost": dec_str(cost),
                        })
                        continue

            best_city = None
            best_score = npc.incentive_threshold
            for cid in all_cities:
                score = self._compute_score(npc, cid)
                if score > best_score:
                    best_score = score
                    best_city = cid

            if best_city is not None and npc.funds >= npc.relocation_cost_estimate:
                cost = npc.relocation_cost_estimate
                prev = npc.current_city_id
                dest = self.world.get_city(best_city)
                npc.funds = to_decimal(npc.funds - cost)
                self._apply_city_deltas(prev, best_city, npc, cost)
                npc.current_city_id = best_city
                npc.current_country_id = dest.country_id
                npc.migrated = True
                npc.migration_count += 1
                npc.last_move_day = day
                moved += 1
                self.network_edges.setdefault(best_city, []).append(npc.npc_id)
                peers = [p for p in self.network_edges[best_city] if p != npc.npc_id]
                for peer in peers:
                    if peer not in npc.network_contacts:
                        npc.network_contacts.append(peer)
                self.flow_log.append({
                    "day": day, "npc_id": npc.npc_id, "type": npc.archetype,
                    "from_city": prev, "to_city": best_city, "cost": dec_str(cost),
                })

        return {
            "day": day,
            "moved": moved,
            "returned": returned,
            "impacts": {k: v.to_dict() for k, v in self.impacts.items()},
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npcs": {k: v.to_dict() for k, v in self.npcs.items()},
            "impacts": {k: v.to_dict() for k, v in self.impacts.items()},
            "flow_log": list(self.flow_log),
            "network_edges": {k: list(v) for k, v in self.network_edges.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> "NPCMigrationSystem":
        sys = cls(world, diplomacy)
        sys.npcs = {k: AutonomousNPC.from_dict(v) for k, v in data.get("npcs", {}).items()}
        sys.impacts = {k: MigrationImpact.from_dict(v) for k, v in data.get("impacts", {}).items()}
        sys.flow_log = list(data.get("flow_log", []))
        sys.network_edges = {k: list(v) for k, v in data.get("network_edges", {}).items()}
        return sys
