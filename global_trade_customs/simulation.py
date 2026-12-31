"""Unified GlobalTradeEngine integrating Sections A through H with delta JSON persistence."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .customs import CustomsAuthority
from .exports import ExportManager
from .fx_market import FXMarket
from .global_dynamics import GlobalTradeDynamics
from .goods_market import GlobalGoodsMarket
from .imports import ImportManager
from .models import (
    CharacterProfile,
    D,
    SCHEMA_VERSION,
    TradeRecord,
    apply_delta,
    compute_delta,
    make_id,
    q_money,
    q_qty,
)
from .structure import ForeignTradeStructure
from .supply_chain import SupplyChainManager, calculate_landed_cost


class GlobalTradeEngine:
    """Top-level coordinator for Global Civilization Master Mission — Package 03."""

    def __init__(
        self,
        external_world: Optional[object] = None,
        external_diplomacy: Optional[object] = None,
        year: int = 2026,
    ) -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.day: int = 1
        self.world = WorldCountriesAdapter(external_world=external_world)
        self.diplomacy = DiplomacyAdapter(external_diplomacy=external_diplomacy)
        self.structure = ForeignTradeStructure(current_year=year)
        self.goods_market = GlobalGoodsMarket()
        self.imports = ImportManager()
        self.exports = ExportManager()
        self.customs = CustomsAuthority()
        self.fx = FXMarket()
        self.dynamics = GlobalTradeDynamics()
        self.supply_chain = SupplyChainManager()
        self.characters: Dict[str, CharacterProfile] = {}
        self.trade_records: List[TradeRecord] = []
        self._rec_counter: int = 0

    def seed_world(self) -> None:
        """Seed all default offices, 18 goods categories, customs checkpoints, FX, FTAs, and characters."""
        self.structure.seed_default_offices()
        self.goods_market.seed_default_catalog()
        self.customs.seed_default_checkpoints()
        self.fx.seed_default_rates()
        self.dynamics.seed_defaults()
        self.diplomacy.set_relation("ARI", "VEL", Decimal("45"))
        self.diplomacy.set_relation("VEL", "SOL", Decimal("20"))
        self.diplomacy.set_relation("ARI", "SOL", Decimal("15"))
        # Characters are sighted by default (is_blind=False)
        self.register_character(CharacterProfile("CHR-001", "Darius Kavian", "ARI", role="importer"))
        self.register_character(CharacterProfile("CHR-002", "Elena Vance", "VEL", role="exporter"))
        self.register_character(CharacterProfile("CHR-003", "Soren Halvorsen", "SOL", role="customs_broker"))

    def register_character(self, profile: CharacterProfile) -> CharacterProfile:
        self.characters[profile.character_id] = profile
        return profile

    def advance_day(self) -> Dict[str, object]:
        """Advance simulation day: reset customs daily counters, tick FX, run NPC trades."""
        self.day += 1
        self.customs.reset_all_daily_counters()
        econ_indices = {cid: self.world.get_economy_index(cid) for cid in self.world.list_countries()}
        curr_map = {cid: self.world.get_currency(cid) for cid in self.world.list_countries()}
        rates = self.fx.tick_rates(self.day, econ_indices, curr_map)
        npc_execs = self.dynamics.run_autonomous_npc_trades(
            day=self.day,
            goods_market=self.goods_market,
            diplomacy=self.diplomacy,
            country_ids=self.world.list_countries(),
        )
        for nt in npc_execs:
            self.structure.record_export(nt.seller_country, nt.buyer_country, self.goods_market.get_good(nt.good_id).category, nt.total_value)
            self.structure.record_import(nt.buyer_country, nt.seller_country, self.goods_market.get_good(nt.good_id).category, nt.total_value)
            self._append_record(
                country_id=nt.buyer_country,
                counterparty_country_id=nt.seller_country,
                direction="npc",
                good_id=nt.good_id,
                quantity=nt.quantity,
                currency=nt.currency,
                base_value=q_money(nt.unit_price * nt.quantity),
                freight_cost=Decimal("0.00"),
                insurance_cost=Decimal("0.00"),
                tariff_amount=q_money(nt.total_value - q_money(nt.unit_price * nt.quantity)),
                customs_fee=Decimal("0.00"),
                total_value=nt.total_value,
                notes=f"Autonomous NPC trade {nt.npc_trade_id}",
            )
        return {
            "day": self.day,
            "rates_updated": len(rates),
            "npc_trades_count": len(npc_execs),
        }

    def _append_record(
        self,
        country_id: str,
        counterparty_country_id: str,
        direction: str,
        good_id: str,
        quantity: Decimal,
        currency: str,
        base_value: Decimal,
        freight_cost: Decimal,
        insurance_cost: Decimal,
        tariff_amount: Decimal,
        customs_fee: Decimal,
        total_value: Decimal,
        notes: str = "",
    ) -> TradeRecord:
        self._rec_counter += 1
        rec = TradeRecord(
            record_id=make_id("TRD", self._rec_counter),
            day=self.day,
            country_id=country_id,
            counterparty_country_id=counterparty_country_id,
            direction=direction,
            good_id=good_id,
            quantity=q_qty(quantity),
            currency=currency,
            base_value=q_money(base_value),
            freight_cost=q_money(freight_cost),
            insurance_cost=q_money(insurance_cost),
            tariff_amount=q_money(tariff_amount),
            customs_fee=q_money(customs_fee),
            total_value=q_money(total_value),
            notes=notes,
        )
        self.trade_records.append(rec)
        return rec

    def run_three_country_cycle(self) -> Dict[str, object]:
        """Execute a complete 3-country trade cycle (VEL -> SOL -> ARI):

        1. Production & exporter registration in VEL (electronics: G-ELC-01)
        2. Foreign contract & export offer to ARI buyer, routed through SOL transit hub
        3. Multi-leg supply chain shipment (factory->exporter, rail->customs, seaport->DC)
        4. Customs inspection, duties/fees, and bonded warehouse handling at ARI
        5. FX conversion (ARD <-> VLR) with anti-arbitrage guard check
        6. Delivery confirmation, inventory update, landed-cost & trade balance update
        """
        good = self.goods_market.get_good("G-ELC-01")  # Producer: VEL, currency: VLR
        qty = q_qty("10")
        origin_country = "VEL"
        transit_country = "SOL"
        dest_country = "ARI"

        # 1. Production / Exporter
        exporter = self.exports.register_exporter("Veloria Precision Exports", origin_country, [good.good_id])
        self.goods_market.adjust_stock(good.good_id, -qty)

        # 2. Export offer, negotiation, contract signing
        unit_offer = q_money(good.market_price or good.base_price)
        contract = self.exports.create_offer(
            exporter_id=exporter.exporter_id,
            destination_country_id=dest_country,
            buyer_company="Ariana Tech Imports",
            good_id=good.good_id,
            category=good.category,
            quantity=qty,
            offered_unit_price=unit_offer,
            currency=good.currency,
            delivery_day=self.day + 6,
        )
        negotiated_unit = q_money(unit_offer * Decimal("0.98"))
        self.exports.negotiate(contract.export_id, negotiated_unit, "2% volume agreement")
        self.exports.sign_contract(contract.export_id)

        # 3. Order registration & Import request in ARI
        base_val_vlr = contract.contract_value
        dest_currency = self.world.get_currency(dest_country)  # ARD
        base_val_ard = self.fx.value_contract_in(base_val_vlr, good.currency, dest_currency)

        reg = self.structure.register_order(
            country_id=dest_country,
            origin_country_id=origin_country,
            destination_country_id=dest_country,
            good_id=good.good_id,
            category=good.category,
            direction="import",
            quantity=qty,
            declared_value=base_val_ard,
            currency=dest_currency,
            day=self.day,
        )
        self.structure.approve_order(reg.reg_id)

        # 4. Multi-leg Supply Chain (VEL factory -> SOL hub -> ARI seaport -> ARI DC)
        freight_mult = self.dynamics.transport_impact
        insurance_cost = q_money(base_val_ard * Decimal("0.015"))
        shipment = self.supply_chain.create_shipment(
            good_id=good.good_id,
            quantity=qty,
            unit_price=q_money(base_val_ard / qty),
            currency=dest_currency,
            insurance_cost=insurance_cost,
        )
        self.supply_chain.add_leg(
            shipment.shipment_id,
            "factory_to_exporter",
            "VEL Factory",
            "VEL Rail Terminal",
            "road",
            1,
            Decimal("60.00"),
            freight_mult,
        )
        self.supply_chain.add_leg(
            shipment.shipment_id,
            "rail_to_customs",
            "VEL Rail Terminal",
            f"{transit_country} Corridor -> ARI Seaport",
            "rail",
            3,
            Decimal("140.00"),
            freight_mult,
        )
        self.supply_chain.add_leg(
            shipment.shipment_id,
            "seaport_to_distribution_center",
            "ARI Seaport",
            "ARI Distribution Center",
            "road",
            1,
            Decimal("45.00"),
            freight_mult,
        )

        # Effective tariff using FTA + diplomacy between VEL and ARI
        tariff_rate = self.dynamics.effective_tariff_rate(good.category, origin_country, dest_country, self.diplomacy)
        imp = self.imports.create_request(
            importer_country_id=dest_country,
            importer_company="Ariana Tech Imports",
            supplier_country_id=origin_country,
            supplier_company=exporter.company_name,
            good_id=good.good_id,
            category=good.category,
            quantity=qty,
            unit_price=q_money(base_val_ard / qty),
            currency=dest_currency,
            order_reg_id=reg.reg_id,
            day=self.day,
            incoterm="CIF",
            freight_cost=shipment.freight_total,
            insurance_cost=insurance_cost,
            tariff_rate=tariff_rate,
        )
        self.imports.approve_order(imp.import_id, self.day)
        self.exports.book_transport(contract.export_id, shipment.shipment_id)
        self.imports.register_shipment(imp.import_id, shipment.shipment_id, self.day)

        # Advance transit legs
        self.supply_chain.advance_leg(shipment.shipment_id)  # leg 0 -> leg 1
        self.supply_chain.advance_leg(shipment.shipment_id)  # leg 1 -> leg 2

        # 5. Export customs (VEL) & Import customs (ARI)
        exp_decl = self.customs.submit_declaration(
            checkpoint_id="CUS-VEL-SEA",
            shipment_id=shipment.shipment_id,
            direction="outbound",
            good_id=good.good_id,
            quantity=qty,
            declared_value=base_val_vlr,
            currency=good.currency,
            commercial_docs=["commercial_invoice", "packing_list", "export_license"],
            duty_rate=Decimal("0.000000"),
            day=self.day,
        )
        self.customs.process_declaration(exp_decl.declaration_id, approve=True, day=self.day)
        self.exports.clear_customs(contract.export_id, exp_decl.declaration_id)
        self.exports.dispatch(contract.export_id, self.day)

        self.imports.mark_arrived(imp.import_id, "CUS-ARI-SEA", self.day)
        imp_decl = self.customs.submit_declaration(
            checkpoint_id="CUS-ARI-SEA",
            shipment_id=shipment.shipment_id,
            direction="inbound",
            good_id=good.good_id,
            quantity=qty,
            declared_value=q_money(base_val_ard + shipment.freight_total + insurance_cost),
            currency=dest_currency,
            commercial_docs=["commercial_invoice", "packing_list", "bill_of_lading"],
            duty_rate=tariff_rate,
            day=self.day,
        )
        # Brief bonded storage & release
        bonded_item = self.customs.store_in_bonded(imp_decl.declaration_id, day=self.day)
        storage_fee = self.customs.release_from_bonded("CUS-ARI-SEA", bonded_item.item_id, release_day=self.day + 1)
        self.customs.process_declaration(imp_decl.declaration_id, approve=True, day=self.day + 1)

        total_customs_fee = q_money(imp_decl.processing_fee + storage_fee)
        self.imports.set_customs_fee(imp.import_id, total_customs_fee)

        # 6. FX Conversion & Anti-Arbitrage Check (ARD -> VLR -> SLD -> ARD)
        cycle_safe, rt_factor = self.fx.check_cycle_arbitrage(["ARD", "VLR", "SLD", "ARD"], test_amount=Decimal("1000.00"))
        fx_settlement = self.fx.convert(base_val_ard, dest_currency, good.currency, apply_spread=True)

        # 7. Final delivery, inventory, payments, trade balances
        self.supply_chain.advance_leg(shipment.shipment_id)
        self.supply_chain.receive_inventory("WH-ARI-DC", good.good_id, qty)
        self.imports.mark_delivered(imp.import_id, self.day + 1)
        self.exports.confirm_delivery(contract.export_id, self.day + 1)
        self.exports.receive_payment(contract.export_id, fx_settlement.output_amount, self.day + 1)
        self.imports.settle_payment(imp.import_id, self.day + 1)
        self.structure.complete_order(reg.reg_id)

        landed = calculate_landed_cost(
            base_value=base_val_ard,
            freight_cost=shipment.freight_total,
            insurance_cost=insurance_cost,
            tariff_amount=imp.tariff_amount,
            customs_fee=total_customs_fee,
            damage_write_down=shipment.damage_write_down,
        )

        # Record bilateral trade stats in both exporter & importer countries (normalized to ARD/GLD values)
        self.structure.record_export(origin_country, dest_country, good.category, base_val_ard)
        self.structure.record_import(dest_country, origin_country, good.category, landed)

        self._append_record(
            country_id=dest_country,
            counterparty_country_id=origin_country,
            direction="import",
            good_id=good.good_id,
            quantity=qty,
            currency=dest_currency,
            base_value=base_val_ard,
            freight_cost=shipment.freight_total,
            insurance_cost=insurance_cost,
            tariff_amount=imp.tariff_amount,
            customs_fee=total_customs_fee,
            total_value=landed,
            notes=f"3-country cycle via {transit_country} ({shipment.shipment_id})",
        )

        return {
            "origin": origin_country,
            "transit": transit_country,
            "destination": dest_country,
            "good_id": good.good_id,
            "quantity": str(qty),
            "export_id": contract.export_id,
            "import_id": imp.import_id,
            "shipment_id": shipment.shipment_id,
            "declaration_id": imp_decl.declaration_id,
            "currency": dest_currency,
            "base_value": str(base_val_ard),
            "freight_cost": str(shipment.freight_total),
            "insurance_cost": str(insurance_cost),
            "tariff_rate": str(tariff_rate),
            "tariff_amount": str(imp.tariff_amount),
            "customs_fee": str(total_customs_fee),
            "landed_cost": str(landed),
            "fx_paid_to_exporter": f"{fx_settlement.output_amount} {good.currency}",
            "anti_arbitrage_safe": cycle_safe,
            "round_trip_factor": str(rt_factor),
            "ari_trade_balance": str(self.structure.ensure_country_stats(dest_country).trade_balance),
            "vel_trade_balance": str(self.structure.ensure_country_stats(origin_country).trade_balance),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "day": self.day,
            "rec_counter": self._rec_counter,
            "world": self.world.to_dict(),
            "diplomacy": self.diplomacy.to_dict(),
            "structure": self.structure.to_dict(),
            "goods_market": self.goods_market.to_dict(),
            "imports": self.imports.to_dict(),
            "exports": self.exports.to_dict(),
            "customs": self.customs.to_dict(),
            "fx": self.fx.to_dict(),
            "dynamics": self.dynamics.to_dict(),
            "supply_chain": self.supply_chain.to_dict(),
            "characters": {k: v.to_dict() for k, v in sorted(self.characters.items())},
            "trade_records": [r.to_dict() for r in self.trade_records],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GlobalTradeEngine":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        engine = cls()
        engine.schema_version = version
        engine.day = int(data.get("day", 1))
        engine._rec_counter = int(data.get("rec_counter", 0))
        engine.world.load_dict(data.get("world", {}))
        engine.diplomacy.load_dict(data.get("diplomacy", {}))
        engine.structure.load_dict(data.get("structure", {}))
        engine.goods_market.load_dict(data.get("goods_market", {}))
        engine.imports.load_dict(data.get("imports", {}))
        engine.exports.load_dict(data.get("exports", {}))
        engine.customs.load_dict(data.get("customs", {}))
        engine.fx.load_dict(data.get("fx", {}))
        engine.dynamics.load_dict(data.get("dynamics", {}))
        engine.supply_chain.load_dict(data.get("supply_chain", {}))
        engine.characters = {
            k: CharacterProfile.from_dict(v) for k, v in data.get("characters", {}).items()
        }
        engine.trade_records = [TradeRecord.from_dict(v) for v in data.get("trade_records", [])]
        return engine

    def export_delta(self, previous_snapshot: Mapping[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON dict between previous_snapshot and current engine state."""
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def from_delta(cls, base_snapshot: Mapping[str, Any], delta: Mapping[str, Any]) -> "GlobalTradeEngine":
        """Reconstruct a GlobalTradeEngine by applying delta onto base_snapshot."""
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, ensure_ascii=False, indent=2)

    @classmethod
    def load_json(cls, path: str) -> "GlobalTradeEngine":
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))
