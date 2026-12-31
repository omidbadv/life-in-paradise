"""Clean adapters for urban_planning_zoning/, construction_industry/, and banking ledger."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .models import LedgerEntry, ZERO, decimal_to_str, quantize_money, utc_now_iso


@dataclass(frozen=True)
class ZoningParcelRef:
    """Adapter record referencing a parcel in urban_planning_zoning/."""

    parcel_id: str
    zoning_code: str
    city: str
    district: str
    land_area_sqm: Decimal
    max_far: Decimal = Decimal("2.00")
    allowed_uses: tuple[str, ...] = ("residential",)

    def __post_init__(self) -> None:
        object.__setattr__(self, "land_area_sqm", quantize_money(self.land_area_sqm))
        object.__setattr__(self, "max_far", quantize_money(self.max_far))

    def to_dict(self) -> dict[str, Any]:
        return {
            "parcel_id": self.parcel_id,
            "zoning_code": self.zoning_code,
            "city": self.city,
            "district": self.district,
            "land_area_sqm": decimal_to_str(self.land_area_sqm),
            "max_far": decimal_to_str(self.max_far),
            "allowed_uses": list(self.allowed_uses),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ZoningParcelRef":
        return cls(
            parcel_id=str(data["parcel_id"]),
            zoning_code=str(data["zoning_code"]),
            city=str(data["city"]),
            district=str(data["district"]),
            land_area_sqm=quantize_money(data["land_area_sqm"]),
            max_far=quantize_money(data.get("max_far", "2.00")),
            allowed_uses=tuple(data.get("allowed_uses", ["residential"])),
        )


@dataclass(frozen=True)
class ConstructionDeedRef:
    """Adapter record referencing deeds and occupancy certificates from construction_industry/."""

    deed_id: str
    property_id: str
    parcel_id: str
    owner_id: str
    occupancy_certificate_id: str | None = None
    occupancy_status: str = "pending"
    issued_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "deed_id": self.deed_id,
            "property_id": self.property_id,
            "parcel_id": self.parcel_id,
            "owner_id": self.owner_id,
            "occupancy_certificate_id": self.occupancy_certificate_id,
            "occupancy_status": self.occupancy_status,
            "issued_at": self.issued_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConstructionDeedRef":
        return cls(
            deed_id=str(data["deed_id"]),
            property_id=str(data["property_id"]),
            parcel_id=str(data["parcel_id"]),
            owner_id=str(data["owner_id"]),
            occupancy_certificate_id=data.get("occupancy_certificate_id"),
            occupancy_status=str(data.get("occupancy_status", "pending")),
            issued_at=str(data.get("issued_at", utc_now_iso())),
        )


class ZoningAdapter:
    """Lightweight adapter storing parcel references compatible with urban_planning_zoning/."""

    def __init__(self) -> None:
        self.parcels: dict[str, ZoningParcelRef] = {}

    def register_parcel(self, parcel: ZoningParcelRef) -> None:
        self.parcels[parcel.parcel_id] = parcel

    def get_parcel(self, parcel_id: str) -> ZoningParcelRef | None:
        return self.parcels.get(parcel_id)

    def validate_zoning_compatibility(self, parcel_id: str, property_use: str) -> bool:
        parcel = self.parcels.get(parcel_id)
        if parcel is None:
            return True
        if "mixed" in parcel.allowed_uses or property_use == "mixed_use":
            return True
        return property_use in parcel.allowed_uses

    def to_dict(self) -> dict[str, Any]:
        return {"parcels": {k: v.to_dict() for k, v in self.parcels.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ZoningAdapter":
        adapter = cls()
        for pid, raw in data.get("parcels", {}).items():
            adapter.parcels[pid] = ZoningParcelRef.from_dict(raw)
        return adapter


class ConstructionAdapter:
    """Lightweight adapter tracking building deeds and occupancy certificates."""

    def __init__(self) -> None:
        self.deeds: dict[str, ConstructionDeedRef] = {}
        self.property_to_deed: dict[str, str] = {}

    def record_deed(self, deed: ConstructionDeedRef) -> None:
        self.deeds[deed.deed_id] = deed
        self.property_to_deed[deed.property_id] = deed.deed_id

    def transfer_deed(self, property_id: str, new_owner_id: str, new_deed_id: str) -> ConstructionDeedRef | None:
        old_id = self.property_to_deed.get(property_id)
        if old_id is None:
            return None
        old_deed = self.deeds[old_id]
        updated = ConstructionDeedRef(
            deed_id=new_deed_id,
            property_id=old_deed.property_id,
            parcel_id=old_deed.parcel_id,
            owner_id=new_owner_id,
            occupancy_certificate_id=old_deed.occupancy_certificate_id,
            occupancy_status=old_deed.occupancy_status,
            issued_at=utc_now_iso(),
        )
        self.record_deed(updated)
        return updated

    def get_deed_for_property(self, property_id: str) -> ConstructionDeedRef | None:
        deed_id = self.property_to_deed.get(property_id)
        return self.deeds.get(deed_id) if deed_id else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "deeds": {k: v.to_dict() for k, v in self.deeds.items()},
            "property_to_deed": dict(self.property_to_deed),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConstructionAdapter":
        adapter = cls()
        for did, raw in data.get("deeds", {}).items():
            adapter.deeds[did] = ConstructionDeedRef.from_dict(raw)
        adapter.property_to_deed = dict(data.get("property_to_deed", {}))
        return adapter


class BankingLedgerAdapter:
    """Pure-Decimal double-entry banking ledger adapter for market settlements and loans."""

    def __init__(self) -> None:
        self.balances: dict[str, Decimal] = {}
        self.entries: list[LedgerEntry] = []
        self._seq: int = 0

    def ensure_account(self, account_id: str, opening_balance: Decimal | int | str = ZERO) -> Decimal:
        if account_id not in self.balances:
            self.balances[account_id] = quantize_money(opening_balance)
        return self.balances[account_id]

    def set_balance(self, account_id: str, amount: Decimal | int | str) -> None:
        self.balances[account_id] = quantize_money(amount)

    def get_balance(self, account_id: str) -> Decimal:
        return self.balances.get(account_id, ZERO)

    def transfer(
        self,
        from_account: str,
        to_account: str,
        amount: Decimal | int | str,
        category: str,
        reference_id: str,
        description: str,
        allow_overdraft: bool = False,
        metadata: dict[str, Any] | None = None,
    ) -> LedgerEntry:
        amt = quantize_money(amount)
        if amt <= ZERO:
            raise ValueError(f"Transfer amount must be positive, got {amt}")
        self.ensure_account(from_account)
        self.ensure_account(to_account)
        if not allow_overdraft and self.balances[from_account] < amt:
            raise ValueError(
                f"Insufficient balance in {from_account}: have {self.balances[from_account]}, need {amt}"
            )
        self.balances[from_account] = quantize_money(self.balances[from_account] - amt)
        self.balances[to_account] = quantize_money(self.balances[to_account] + amt)
        self._seq += 1
        entry = LedgerEntry(
            entry_id=f"LED-{self._seq:06d}",
            timestamp=utc_now_iso(),
            category=category,
            amount=amt,
            debit_account=from_account,
            credit_account=to_account,
            reference_id=reference_id,
            description=description,
            metadata=metadata or {},
        )
        self.entries.append(entry)
        return entry

    def to_dict(self) -> dict[str, Any]:
        return {
            "balances": {k: decimal_to_str(v) for k, v in self.balances.items()},
            "entries": [e.to_dict() for e in self.entries],
            "seq": self._seq,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BankingLedgerAdapter":
        adapter = cls()
        adapter.balances = {k: quantize_money(v) for k, v in data.get("balances", {}).items()}
        adapter.entries = [LedgerEntry.from_dict(e) for e in data.get("entries", [])]
        adapter._seq = int(data.get("seq", len(adapter.entries)))
        return adapter
