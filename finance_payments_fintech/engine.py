"""Unified engine combining all 6 sections with schema_version=1 delta JSON save/load."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional

from .adapters import (
    BankingCreditAdapter,
    CentralBankAdapter,
    PayrollAdapter,
    TourismAdapter,
    TransitAdapter,
    UtilityServiceAdapter,
)
from .digital_services import DigitalServicesManager
from .models import (
    CharacterRef,
    SCHEMA_VERSION,
    ValidationError,
    apply_delta,
    compute_delta,
)
from .payment_network import BankNode, MerchantNode, PSPNode, PaymentNetwork
from .security import AuthVerifier, ConcurrencyGuard, NetworkFaultController, RiskEngine
from .terminals_atm import (
    ATMMachine,
    MunicipalEndpoint,
    POSTerminal,
    PaymentInstrument,
    TerminalNetworkManager,
)
from .wallets import WalletManager


class FinancePaymentsEngine:
    """Top-level orchestrator for finance_payments_fintech/."""

    schema_version: int = SCHEMA_VERSION

    def __init__(
        self,
        *,
        central_bank: Optional[CentralBankAdapter] = None,
        banking: Optional[BankingCreditAdapter] = None,
        utilities: Optional[UtilityServiceAdapter] = None,
        transit: Optional[TransitAdapter] = None,
        payroll: Optional[PayrollAdapter] = None,
        tourism: Optional[TourismAdapter] = None,
    ) -> None:
        self.central_bank = central_bank or CentralBankAdapter()
        self.banking = banking or BankingCreditAdapter()
        self.utilities = utilities or UtilityServiceAdapter()
        self.transit = transit or TransitAdapter()
        self.payroll = payroll or PayrollAdapter()
        self.tourism = tourism or TourismAdapter()

        self.auth = AuthVerifier()
        self.risk_engine = RiskEngine()
        self.fault_controller = NetworkFaultController()
        self.concurrency = ConcurrencyGuard()

        self.network = PaymentNetwork(
            banking=self.banking,
            central_bank=self.central_bank,
            fault_controller=self.fault_controller,
            risk_engine=self.risk_engine,
            concurrency=self.concurrency,
        )
        self.terminals = TerminalNetworkManager(
            network=self.network,
            banking=self.banking,
            transit=self.transit,
        )
        self.wallets = WalletManager(
            banking=self.banking,
            central_bank=self.central_bank,
            network=self.network,
        )
        self.services = DigitalServicesManager(
            network=self.network,
            banking=self.banking,
            utilities=self.utilities,
            payroll=self.payroll,
            tourism=self.tourism,
        )
        self.characters: Dict[str, CharacterRef] = {}

    def register_character(self, character: CharacterRef) -> CharacterRef:
        self.characters[character.character_id] = character
        return character

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "central_bank": self.central_bank.to_dict(),
            "banking": self.banking.to_dict(),
            "utilities": self.utilities.to_dict(),
            "transit": self.transit.to_dict(),
            "payroll": self.payroll.to_dict(),
            "tourism": self.tourism.to_dict(),
            "auth": self.auth.to_dict(),
            "risk_engine": self.risk_engine.to_dict(),
            "fault_controller": self.fault_controller.to_dict(),
            "network": self.network.to_dict(),
            "terminals": self.terminals.to_dict(),
            "wallets": self.wallets.to_dict(),
            "services": self.services.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FinancePaymentsEngine":
        ver = int(data.get("schema_version", 0))
        if ver != SCHEMA_VERSION:
            raise ValidationError(f"Unsupported schema_version {ver}; expected {SCHEMA_VERSION}.")
        cb = CentralBankAdapter.from_dict(data.get("central_bank", {}))
        banking = BankingCreditAdapter.from_dict(data.get("banking", {}))
        utilities = UtilityServiceAdapter.from_dict(data.get("utilities", {}))
        transit = TransitAdapter.from_dict(data.get("transit", {}))
        payroll = PayrollAdapter.from_dict(data.get("payroll", {}))
        tourism = TourismAdapter.from_dict(data.get("tourism", {}))

        engine = cls(
            central_bank=cb,
            banking=banking,
            utilities=utilities,
            transit=transit,
            payroll=payroll,
            tourism=tourism,
        )
        engine.characters = {k: CharacterRef.from_dict(v) for k, v in data.get("characters", {}).items()}
        engine.auth = AuthVerifier.from_dict(data.get("auth", {}))
        engine.risk_engine = RiskEngine.from_dict(data.get("risk_engine", {}))
        engine.fault_controller = NetworkFaultController.from_dict(data.get("fault_controller", {}))
        engine.network = PaymentNetwork.from_dict(
            data.get("network", {}),
            banking=engine.banking,
            central_bank=engine.central_bank,
            fault_controller=engine.fault_controller,
            risk_engine=engine.risk_engine,
            concurrency=engine.concurrency,
        )
        engine.terminals = TerminalNetworkManager.from_dict(
            data.get("terminals", {}),
            network=engine.network,
            banking=engine.banking,
            transit=engine.transit,
        )
        engine.wallets = WalletManager.from_dict(
            data.get("wallets", {}),
            banking=engine.banking,
            central_bank=engine.central_bank,
            network=engine.network,
        )
        engine.services = DigitalServicesManager.from_dict(
            data.get("services", {}),
            network=engine.network,
            banking=engine.banking,
            utilities=engine.utilities,
            payroll=engine.payroll,
            tourism=engine.tourism,
        )
        return engine

    def export_delta(self, base_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(base_snapshot, self.to_dict())

    @classmethod
    def from_delta(cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]) -> "FinancePaymentsEngine":
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)

    def save_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> "FinancePaymentsEngine":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
