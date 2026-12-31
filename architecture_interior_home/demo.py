"""Section I: Complete playable home simulation state, delta save/load, and scripted demo."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional
import json

from .appliances import ApplianceManager, ApplianceType
from .architecture import ArchitecturalStyle, BuildingPlan, create_sample_home
from .complexes import ComplexUnit, ResidentialComplex
from .core import (
    SCHEMA_VERSION,
    CharacterProfile,
    RealEstateHook,
    UrbanZoningHook,
    apply_delta,
    compute_delta,
    deserialize_state_json,
    money,
    serialize_state_json,
)
from .home_life import HomeLifeManager
from .interior_design import InteriorDesignManager
from .maintenance import MaintenanceManager
from .spatial_audio import SpatialNavigator


@dataclass
class HomeSimulationState:
    """Unified simulation state tying together Sections A–H with delta JSON save/load."""

    character: CharacterProfile
    building: BuildingPlan
    interior: InteriorDesignManager
    appliances: ApplianceManager
    home_life: HomeLifeManager
    complex_hoa: ResidentialComplex
    maintenance: MaintenanceManager
    real_estate_hook: RealEstateHook
    zoning_hook: UrbanZoningHook
    current_room_id: str = "living_room"
    day: int = 1
    unit_id: str = "UNIT-101"

    def navigator(self) -> SpatialNavigator:
        return SpatialNavigator(self.building, start_room_id=self.current_room_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "day": self.day,
            "unit_id": self.unit_id,
            "current_room_id": self.current_room_id,
            "character": self.character.to_dict(),
            "building": self.building.to_dict(),
            "interior": self.interior.to_dict(),
            "appliances": self.appliances.to_dict(),
            "home_life": self.home_life.to_dict(),
            "complex_hoa": self.complex_hoa.to_dict(),
            "maintenance": self.maintenance.to_dict(),
            "real_estate_hook": self.real_estate_hook.to_dict(),
            "zoning_hook": self.zoning_hook.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HomeSimulationState":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: expected {SCHEMA_VERSION}, got {version!r}."
            )
        return cls(
            character=CharacterProfile.from_dict(data["character"]),
            building=BuildingPlan.from_dict(data["building"]),
            interior=InteriorDesignManager.from_dict(data["interior"]),
            appliances=ApplianceManager.from_dict(data["appliances"]),
            home_life=HomeLifeManager.from_dict(data["home_life"]),
            complex_hoa=ResidentialComplex.from_dict(data["complex_hoa"]),
            maintenance=MaintenanceManager.from_dict(data["maintenance"]),
            real_estate_hook=RealEstateHook.from_dict(data["real_estate_hook"]),
            zoning_hook=UrbanZoningHook.from_dict(data["zoning_hook"]),
            current_room_id=data.get("current_room_id", "living_room"),
            day=int(data.get("day", 1)),
            unit_id=data.get("unit_id", "UNIT-101"),
        )

    def to_json(self, indent: int = 2) -> str:
        return serialize_state_json(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, raw_json: str) -> "HomeSimulationState":
        return cls.from_dict(deserialize_state_json(raw_json))

    def diff_from(self, previous_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON dict from a previous serialized snapshot."""
        return compute_delta(previous_dict, self.to_dict())

    @classmethod
    def restore_with_delta(cls, base_dict: Dict[str, Any], delta: Dict[str, Any]) -> "HomeSimulationState":
        """Apply delta onto base snapshot dict and rehydrate state."""
        merged = apply_delta(base_dict, delta)
        return cls.from_dict(merged)

    def save_json_file(self, path: str | Path) -> Path:
        p = Path(path)
        p.write_text(self.to_json(), encoding="utf-8")
        return p

    @classmethod
    def load_json_file(cls, path: str | Path) -> "HomeSimulationState":
        p = Path(path)
        return cls.from_json(p.read_text(encoding="utf-8"))


def create_sample_home_simulation(
    lang: str = "en",
    is_blind: bool = False,
    style: ArchitecturalStyle = ArchitecturalStyle.MODERN,
) -> HomeSimulationState:
    """Instantiate a complete playable sample home simulation (sighted by default)."""
    character = CharacterProfile(
        character_id="player_01",
        name_en="Omid",
        name_fa="امید",
        is_blind=is_blind,
        preferred_lang=lang,
        wallet_balance=money("25000.00"),
    )
    building = create_sample_home(
        property_id="PROP-PARADISE-101",
        zoning_zone_id="ZONE-MU1",
        style=style,
    )
    interior = InteriorDesignManager()
    appliances = ApplianceManager()
    home_life = HomeLifeManager()
    complex_hoa = ResidentialComplex(
        complex_id="CX-PARADISE-01",
        name_en="Paradise Gardens Complex",
        name_fa="مجتمع باغ‌های پردیس",
        building_manager="Mr. Karimi",
        monthly_hoa_fee=money("145.00"),
    )
    complex_hoa.add_unit(ComplexUnit("UNIT-101", "101", 1, character.name_en, money("145.00"), "P1"))
    complex_hoa.add_unit(ComplexUnit("UNIT-102", "102", 1, "Neda Shirazi", money("145.00"), "P2"))
    complex_hoa.post_notice(
        "Quarterly Elevator Check",
        "سرویس دوره‌ای آسانسور",
        "Elevator A inspection scheduled for day 5 at 10:00.",
        "بازرسی آسانسور A در روز ۵ ساعت ۱۰ انجام می‌شود.",
        day=1,
    )

    maintenance = MaintenanceManager()
    real_estate_hook = RealEstateHook(
        property_id="PROP-PARADISE-101",
        base_value=money("320000.00"),
        quality_score=74.0,
    )
    zoning_hook = UrbanZoningHook(
        zone_id="ZONE-MU1",
        zone_code="MU-1",
        max_floors=6,
        mixed_use_allowed=True,
        accessibility_mandate=True,
    )

    # Seed baseline furniture & appliances
    interior.buy_furniture("FURN-SOFA-MOD", building.rooms["living_room"], color="warm_beige", instance_id="furn_seed_sofa")
    interior.buy_furniture("FURN-BED-QUEEN", building.rooms["bedroom"], color="linen_gray", instance_id="furn_seed_bed")
    appliances.install(ApplianceType.REFRIGERATOR, building.rooms["kitchen"], appliance_id="app_seed_fridge")
    appliances.install(ApplianceType.STOVE_OVEN, building.rooms["kitchen"], appliance_id="app_seed_stove")
    appliances.install(ApplianceType.COOLING, building.rooms["living_room"], appliance_id="app_seed_ac")
    appliances.install(ApplianceType.SECURITY_SYSTEM, building.rooms["living_room"], appliance_id="app_seed_sec")

    return HomeSimulationState(
        character=character,
        building=building,
        interior=interior,
        appliances=appliances,
        home_life=home_life,
        complex_hoa=complex_hoa,
        maintenance=maintenance,
        real_estate_hook=real_estate_hook,
        zoning_hook=zoning_hook,
        current_room_id="living_room",
        day=1,
        unit_id="UNIT-101",
    )


def run_scripted_demo(lang: str = "en") -> Dict[str, Any]:
    """Run an end-to-end non-visual scripted demo exercising Sections A through I."""
    sim = create_sample_home_simulation(lang=lang, is_blind=False)
    baseline = sim.to_dict()
    transcript: List[str] = []

    nav = sim.navigator()
    transcript.append(nav.where_am_i(lang).format_cli(lang))

    # 1. Navigate to kitchen & verify distance + acoustics
    ok, move_ann = nav.move_to_room("kitchen")
    assert ok
    sim.current_room_id = nav.current_room_id
    transcript.append(move_ann.format_cli(lang))

    # 2. Buy & move furniture
    rug = sim.interior.buy_furniture("FURN-RUG-PERSIAN", sim.building.rooms["living_room"], color="crimson_navy")
    sim.character.spend(rug.purchase_price)
    sim.interior.move_furniture(rug.instance_id, sim.building.rooms["living_room"], sim.building.rooms["reception"])

    # 3. Install dishwasher appliance
    dw = sim.appliances.install(ApplianceType.DISHWASHER, sim.building.rooms["kitchen"])
    sim.character.spend(dw.price)

    # 4. Stock pantry & cook a meal
    sim.home_life.go_grocery_shopping({"GROC-RICE": 2, "GROC-CHICKEN": 2, "GROC-OIL": 1}, day=sim.day)
    meal = sim.home_life.cook_meal("joojeh_rice")
    assert meal["cooked"]

    # 5. Generate & pay utility bills + HOA fee
    bills = sim.home_life.generate_utility_bills("2026-12", electricity_kwh=Decimal("210.00"))
    for bill in bills:
        sim.character.spend(bill.amount)
        sim.home_life.pay_utility_bill(bill.bill_id, day=sim.day)
    hoa_fee = sim.complex_hoa.pay_hoa_fee(sim.unit_id, "2026-12")
    sim.character.spend(hoa_fee)

    # 6. Invite guest to reception lounge
    guest_evt = sim.home_life.invite_guest("Sara", sim.building.rooms["reception"], day=sim.day)
    sim.character.spend(guest_evt.cost)

    # 7. Simulate breakdown & order technician repair
    stove = sim.appliances.appliances["app_seed_stove"]
    stove.health = 10.0
    sim.maintenance.tick_usage_and_wear(sim.appliances, hours=1500.0, wear_multiplier=1.0)
    rep_req = sim.maintenance.request_technician_repair(stove, "Burner ignition failure", specialty="appliance")
    sim.character.spend(rep_req.total_cost)
    sim.maintenance.complete_repair(rep_req.request_id, stove)

    # 8. Complete kitchen renovation & apply real-estate value lift
    reno = sim.maintenance.plan_renovation(
        "Modern Kitchen Remodel",
        "بازسازی مدرن آشپزخانه",
        target_room_ids=["kitchen"],
        material_cost=money("2200.00"),
        labor_cost=money("1300.00"),
        quality_lift=14.0,
    )
    sim.character.spend(reno.total_cost)
    reno_result = sim.maintenance.complete_renovation(
        reno.renovation_id, sim.building, real_estate_hook=sim.real_estate_hook
    )

    # 9. Compute delta JSON and verify round-trip restore
    delta = sim.diff_from(baseline)
    restored = HomeSimulationState.restore_with_delta(baseline, delta)

    return {
        "transcript": transcript,
        "meal_cooked": meal,
        "bills_paid": len(bills),
        "hoa_paid": str(hoa_fee),
        "repair_total": str(rep_req.total_cost),
        "new_property_value": str(sim.real_estate_hook.base_value),
        "new_quality_score": sim.real_estate_hook.quality_score,
        "renovation_value_lift": str(reno_result["estimated_value_lift"]),
        "remaining_wallet": str(sim.character.wallet_balance),
        "delta_keys": sorted(delta.keys()),
        "restored_room_matches": restored.current_room_id == sim.current_room_id,
        "restored_wallet_matches": restored.character.wallet_balance == sim.character.wallet_balance,
    }
