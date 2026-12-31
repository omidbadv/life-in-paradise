"""Section A: Property Database & Registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .models import decimal_to_str, quantize_money, utc_now_iso
from .property_types import PropertyType, get_property_type_spec


@dataclass
class OwnershipRecord:
    """Historical ownership log record for a property."""

    owner_id: str
    acquired_at: str
    acquisition_price: Decimal
    deed_id: str
    transfer_reason: str = "sale"

    def __post_init__(self) -> None:
        self.acquisition_price = quantize_money(self.acquisition_price)

    def to_dict(self) -> dict[str, Any]:
        return {
            "owner_id": self.owner_id,
            "acquired_at": self.acquired_at,
            "acquisition_price": decimal_to_str(self.acquisition_price),
            "deed_id": self.deed_id,
            "transfer_reason": self.transfer_reason,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "OwnershipRecord":
        return cls(
            owner_id=str(data["owner_id"]),
            acquired_at=str(data["acquired_at"]),
            acquisition_price=quantize_money(data["acquisition_price"]),
            deed_id=str(data["deed_id"]),
            transfer_reason=str(data.get("transfer_reason", "sale")),
        )


@dataclass
class PropertyTransactionRef:
    """Lightweight transaction history item stored directly on a Property."""

    tx_id: str
    tx_type: str
    timestamp: str
    from_party: str
    to_party: str
    amount: Decimal
    tax_and_fees: Decimal = Decimal("0.00")
    notes: str = ""

    def __post_init__(self) -> None:
        self.amount = quantize_money(self.amount)
        self.tax_and_fees = quantize_money(self.tax_and_fees)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "tx_type": self.tx_type,
            "timestamp": self.timestamp,
            "from_party": self.from_party,
            "to_party": self.to_party,
            "amount": decimal_to_str(self.amount),
            "tax_and_fees": decimal_to_str(self.tax_and_fees),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PropertyTransactionRef":
        return cls(
            tx_id=str(data["tx_id"]),
            tx_type=str(data["tx_type"]),
            timestamp=str(data["timestamp"]),
            from_party=str(data["from_party"]),
            to_party=str(data["to_party"]),
            amount=quantize_money(data["amount"]),
            tax_and_fees=quantize_money(data.get("tax_and_fees", "0.00")),
            notes=str(data.get("notes", "")),
        )


@dataclass
class PropertyRecord:
    """Complete property entity in the real estate database."""

    property_id: str
    title: str
    parcel_id: str
    owner_id: str
    property_type: PropertyType
    zoning: str
    land_area_sqm: Decimal
    built_area_sqm: Decimal
    floors: int
    unit_count: int
    building_age_years: int
    amenities: list[str]
    maintenance_state: str  # excellent, good, fair, poor, critical
    city: str
    district: str
    address: str
    appraised_value: Decimal
    sale_price: Decimal
    monthly_rent: Decimal
    building_quality: Decimal = Decimal("1.00")
    listed_for_sale: bool = False
    listed_for_rent: bool = False
    deed_id: str | None = None
    occupancy_certificate_id: str | None = None
    pledged_loan_id: str | None = None
    location_metadata: dict[str, Any] = field(default_factory=dict)
    transaction_history: list[PropertyTransactionRef] = field(default_factory=list)
    ownership_history: list[OwnershipRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.property_type, str):
            self.property_type = PropertyType(self.property_type)
        self.land_area_sqm = quantize_money(self.land_area_sqm)
        self.built_area_sqm = quantize_money(self.built_area_sqm)
        self.appraised_value = quantize_money(self.appraised_value)
        self.sale_price = quantize_money(self.sale_price)
        self.monthly_rent = quantize_money(self.monthly_rent)
        self.building_quality = quantize_money(self.building_quality)
        if not self.ownership_history:
            self.ownership_history.append(
                OwnershipRecord(
                    owner_id=self.owner_id,
                    acquired_at=utc_now_iso(),
                    acquisition_price=self.appraised_value,
                    deed_id=self.deed_id or f"DEED-INIT-{self.property_id}",
                    transfer_reason="initial_registration",
                )
            )

    @property
    def effective_area_sqm(self) -> Decimal:
        return self.built_area_sqm if self.built_area_sqm > Decimal("0.00") else self.land_area_sqm

    @property
    def spec(self):
        return get_property_type_spec(self.property_type)

    def transfer_ownership(
        self,
        new_owner_id: str,
        price: Decimal,
        new_deed_id: str,
        tx_id: str,
        tax_and_fees: Decimal = Decimal("0.00"),
        reason: str = "sale",
        notes: str = "",
    ) -> None:
        previous_owner = self.owner_id
        self.owner_id = new_owner_id
        self.deed_id = new_deed_id
        self.listed_for_sale = False
        now = utc_now_iso()
        self.ownership_history.append(
            OwnershipRecord(
                owner_id=new_owner_id,
                acquired_at=now,
                acquisition_price=quantize_money(price),
                deed_id=new_deed_id,
                transfer_reason=reason,
            )
        )
        self.transaction_history.append(
            PropertyTransactionRef(
                tx_id=tx_id,
                tx_type=reason,
                timestamp=now,
                from_party=previous_owner,
                to_party=new_owner_id,
                amount=quantize_money(price),
                tax_and_fees=quantize_money(tax_and_fees),
                notes=notes,
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "property_id": self.property_id,
            "title": self.title,
            "parcel_id": self.parcel_id,
            "owner_id": self.owner_id,
            "property_type": self.property_type.value,
            "zoning": self.zoning,
            "land_area_sqm": decimal_to_str(self.land_area_sqm),
            "built_area_sqm": decimal_to_str(self.built_area_sqm),
            "floors": self.floors,
            "unit_count": self.unit_count,
            "building_age_years": self.building_age_years,
            "amenities": list(self.amenities),
            "maintenance_state": self.maintenance_state,
            "city": self.city,
            "district": self.district,
            "address": self.address,
            "appraised_value": decimal_to_str(self.appraised_value),
            "sale_price": decimal_to_str(self.sale_price),
            "monthly_rent": decimal_to_str(self.monthly_rent),
            "building_quality": decimal_to_str(self.building_quality),
            "listed_for_sale": self.listed_for_sale,
            "listed_for_rent": self.listed_for_rent,
            "deed_id": self.deed_id,
            "occupancy_certificate_id": self.occupancy_certificate_id,
            "pledged_loan_id": self.pledged_loan_id,
            "location_metadata": dict(self.location_metadata),
            "transaction_history": [tx.to_dict() for tx in self.transaction_history],
            "ownership_history": [rec.to_dict() for rec in self.ownership_history],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PropertyRecord":
        return cls(
            property_id=str(data["property_id"]),
            title=str(data["title"]),
            parcel_id=str(data["parcel_id"]),
            owner_id=str(data["owner_id"]),
            property_type=PropertyType(str(data["property_type"])),
            zoning=str(data["zoning"]),
            land_area_sqm=quantize_money(data["land_area_sqm"]),
            built_area_sqm=quantize_money(data["built_area_sqm"]),
            floors=int(data["floors"]),
            unit_count=int(data["unit_count"]),
            building_age_years=int(data["building_age_years"]),
            amenities=list(data.get("amenities", [])),
            maintenance_state=str(data.get("maintenance_state", "good")),
            city=str(data["city"]),
            district=str(data["district"]),
            address=str(data.get("address", "")),
            appraised_value=quantize_money(data["appraised_value"]),
            sale_price=quantize_money(data["sale_price"]),
            monthly_rent=quantize_money(data["monthly_rent"]),
            building_quality=quantize_money(data.get("building_quality", "1.00")),
            listed_for_sale=bool(data.get("listed_for_sale", False)),
            listed_for_rent=bool(data.get("listed_for_rent", False)),
            deed_id=data.get("deed_id"),
            occupancy_certificate_id=data.get("occupancy_certificate_id"),
            pledged_loan_id=data.get("pledged_loan_id"),
            location_metadata=dict(data.get("location_metadata", {})),
            transaction_history=[
                PropertyTransactionRef.from_dict(x) for x in data.get("transaction_history", [])
            ],
            ownership_history=[
                OwnershipRecord.from_dict(x) for x in data.get("ownership_history", [])
            ],
        )


class PropertyRegistry:
    """In-memory and JSON-serializable property database."""

    def __init__(self) -> None:
        self.properties: dict[str, PropertyRecord] = {}

    def add(self, prop: PropertyRecord) -> PropertyRecord:
        if prop.property_id in self.properties:
            raise ValueError(f"Duplicate property_id: {prop.property_id}")
        self.properties[prop.property_id] = prop
        return prop

    def get(self, property_id: str) -> PropertyRecord | None:
        return self.properties.get(property_id)

    def require(self, property_id: str) -> PropertyRecord:
        prop = self.properties.get(property_id)
        if prop is None:
            raise KeyError(f"Property not found: {property_id}")
        return prop

    def list_all(self) -> list[PropertyRecord]:
        return list(self.properties.values())

    def by_owner(self, owner_id: str) -> list[PropertyRecord]:
        return [p for p in self.properties.values() if p.owner_id == owner_id]

    def search(
        self,
        *,
        city: str | None = None,
        district: str | None = None,
        zoning: str | None = None,
        property_type: PropertyType | str | None = None,
        min_price: Decimal | int | str | None = None,
        max_price: Decimal | int | str | None = None,
        min_area: Decimal | int | str | None = None,
        max_area: Decimal | int | str | None = None,
        only_for_sale: bool = False,
        only_for_rent: bool = False,
    ) -> list[PropertyRecord]:
        results: list[PropertyRecord] = []
        ptype_val = PropertyType(property_type) if isinstance(property_type, str) else property_type
        min_p = quantize_money(min_price) if min_price is not None else None
        max_p = quantize_money(max_price) if max_price is not None else None
        min_a = quantize_money(min_area) if min_area is not None else None
        max_a = quantize_money(max_area) if max_area is not None else None

        for prop in self.properties.values():
            if city and prop.city.lower() != city.lower():
                continue
            if district and prop.district.lower() != district.lower():
                continue
            if zoning and prop.zoning.lower() != zoning.lower():
                continue
            if ptype_val is not None and prop.property_type != ptype_val:
                continue
            if only_for_sale and not prop.listed_for_sale:
                continue
            if only_for_rent and not prop.listed_for_rent:
                continue
            if min_p is not None and prop.sale_price < min_p:
                continue
            if max_p is not None and prop.sale_price > max_p:
                continue
            area = prop.effective_area_sqm
            if min_a is not None and area < min_a:
                continue
            if max_a is not None and area > max_a:
                continue
            results.append(prop)
        return results

    def to_dict(self) -> dict[str, Any]:
        return {"properties": {k: v.to_dict() for k, v in self.properties.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PropertyRegistry":
        reg = cls()
        for pid, raw in data.get("properties", {}).items():
            reg.properties[pid] = PropertyRecord.from_dict(raw)
        return reg
