"""Section C: 17 Instruments (buy/own/rent/repair/train/use) & 5 Ensemble Types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .models import LocalizedText, MusicCharacter, d_load, d_str, q_money


@dataclass(frozen=True)
class InstrumentSpec:
    """Catalog specification for one of the 17 instrument types."""

    instrument_type: str
    name: LocalizedText
    family: str
    purchase_price: Decimal
    daily_rental_fee: Decimal
    base_repair_cost: Decimal
    training_skill: str


INSTRUMENT_CATALOG: Dict[str, InstrumentSpec] = {
    "piano": InstrumentSpec("piano", LocalizedText("Piano", "پیانو"), "keyboard", Decimal("3200.00"), Decimal("55.00"), Decimal("140.00"), "instrument_performance"),
    "guitar": InstrumentSpec("guitar", LocalizedText("Guitar", "گیتار"), "plucked", Decimal("650.00"), Decimal("18.00"), Decimal("60.00"), "instrument_performance"),
    "violin": InstrumentSpec("violin", LocalizedText("Violin", "ویولن"), "bowed", Decimal("1100.00"), Decimal("28.00"), Decimal("85.00"), "instrument_performance"),
    "cello": InstrumentSpec("cello", LocalizedText("Cello", "ویولنسل"), "bowed", Decimal("2200.00"), Decimal("42.00"), Decimal("120.00"), "instrument_performance"),
    "tar": InstrumentSpec("tar", LocalizedText("Tar", "تار"), "persian_plucked", Decimal("950.00"), Decimal("22.00"), Decimal("75.00"), "instrument_performance"),
    "setar": InstrumentSpec("setar", LocalizedText("Setar", "سه‌تار"), "persian_plucked", Decimal("520.00"), Decimal("14.00"), Decimal("50.00"), "instrument_performance"),
    "santur": InstrumentSpec("santur", LocalizedText("Santur", "سنتور"), "persian_hammered", Decimal("880.00"), Decimal("20.00"), Decimal("70.00"), "instrument_performance"),
    "kamancheh": InstrumentSpec("kamancheh", LocalizedText("Kamancheh", "کمانچه"), "persian_bowed", Decimal("900.00"), Decimal("21.00"), Decimal("72.00"), "instrument_performance"),
    "tonbak": InstrumentSpec("tonbak", LocalizedText("Tonbak", "تنبک"), "persian_percussion", Decimal("360.00"), Decimal("10.00"), Decimal("40.00"), "rhythm"),
    "daf": InstrumentSpec("daf", LocalizedText("Daf", "دف"), "persian_percussion", Decimal("240.00"), Decimal("8.00"), Decimal("30.00"), "rhythm"),
    "ney": InstrumentSpec("ney", LocalizedText("Ney", "نی"), "persian_wind", Decimal("220.00"), Decimal("7.00"), Decimal("25.00"), "instrument_performance"),
    "flute": InstrumentSpec("flute", LocalizedText("Flute", "فلوت"), "woodwind", Decimal("780.00"), Decimal("19.00"), Decimal("65.00"), "instrument_performance"),
    "clarinet": InstrumentSpec("clarinet", LocalizedText("Clarinet", "کلارینت"), "woodwind", Decimal("840.00"), Decimal("21.00"), Decimal("68.00"), "instrument_performance"),
    "saxophone": InstrumentSpec("saxophone", LocalizedText("Saxophone", "ساکسیفون"), "woodwind", Decimal("1450.00"), Decimal("32.00"), Decimal("95.00"), "instrument_performance"),
    "trumpet": InstrumentSpec("trumpet", LocalizedText("Trumpet", "ترومپت"), "brass", Decimal("980.00"), Decimal("24.00"), Decimal("78.00"), "instrument_performance"),
    "drums": InstrumentSpec("drums", LocalizedText("Drums", "درامز"), "percussion", Decimal("1650.00"), Decimal("38.00"), Decimal("110.00"), "rhythm"),
    "electronic_instruments": InstrumentSpec("electronic_instruments", LocalizedText("Electronic Instruments", "سازهای الکترونیک"), "electronic", Decimal("1350.00"), Decimal("34.00"), Decimal("100.00"), "electronic_music"),
}


ENSEMBLE_TYPES: Dict[str, LocalizedText] = {
    "orchestra": LocalizedText("Orchestra", "ارکستر"),
    "folk_local_band": LocalizedText("Folk / Local Band", "گروه محلی و فولک"),
    "pop_band": LocalizedText("Pop Band", "گروه پاپ"),
    "classical_ensemble": LocalizedText("Classical Ensemble", "آنسامبل کلاسیک"),
    "jazz_band": LocalizedText("Jazz Band", "گروه جاز"),
}


@dataclass
class OwnedInstrument:
    """An owned or rented instrument instance with condition and usage tracking."""

    instance_id: str
    instrument_type: str
    owner_id: str
    is_rented: bool = False
    rental_days: int = 0
    condition: int = 100
    times_used: int = 0
    total_spent: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        if self.instrument_type not in INSTRUMENT_CATALOG:
            raise KeyError(f"Unknown instrument_type: {self.instrument_type}")
        self.condition = max(0, min(100, int(self.condition)))
        self.total_spent = q_money(self.total_spent)

    @property
    def spec(self) -> InstrumentSpec:
        return INSTRUMENT_CATALOG[self.instrument_type]

    def repair_cost(self) -> Decimal:
        missing = 100 - self.condition
        if missing <= 0:
            return Decimal("0.00")
        factor = Decimal(missing) / Decimal("100")
        return q_money(self.spec.base_repair_cost * (Decimal("0.40") + factor))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "instrument_type": self.instrument_type,
            "owner_id": self.owner_id,
            "is_rented": self.is_rented,
            "rental_days": self.rental_days,
            "condition": self.condition,
            "times_used": self.times_used,
            "total_spent": d_str(self.total_spent),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OwnedInstrument":
        return cls(
            instance_id=str(data["instance_id"]),
            instrument_type=str(data["instrument_type"]),
            owner_id=str(data["owner_id"]),
            is_rented=bool(data.get("is_rented", False)),
            rental_days=int(data.get("rental_days", 0)),
            condition=int(data.get("condition", 100)),
            times_used=int(data.get("times_used", 0)),
            total_spent=d_load(data.get("total_spent", "0.00")),
        )


@dataclass
class Band:
    """A musical ensemble of one of the 5 supported ensemble types."""

    band_id: str
    name: str
    ensemble_type: str
    leader_id: str
    member_roles: Dict[str, str] = field(default_factory=dict)
    cohesion: int = 30
    rehearsals_completed: int = 0
    fame: int = 5

    def __post_init__(self) -> None:
        if self.ensemble_type not in ENSEMBLE_TYPES:
            raise KeyError(f"Unknown ensemble_type: {self.ensemble_type}")
        self.cohesion = max(0, min(100, int(self.cohesion)))
        self.fame = max(0, min(1000, int(self.fame)))
        if self.leader_id not in self.member_roles:
            self.member_roles[self.leader_id] = "leader"

    def add_member(self, character_id: str, role: str = "musician") -> None:
        self.member_roles[character_id] = role
        self.cohesion = max(10, self.cohesion - 2)

    def rehearse(self, intensity: int = 10) -> int:
        self.rehearsals_completed += 1
        self.cohesion = min(100, self.cohesion + max(1, intensity))
        return self.cohesion

    def to_dict(self) -> Dict[str, Any]:
        return {
            "band_id": self.band_id,
            "name": self.name,
            "ensemble_type": self.ensemble_type,
            "leader_id": self.leader_id,
            "member_roles": dict(self.member_roles),
            "cohesion": self.cohesion,
            "rehearsals_completed": self.rehearsals_completed,
            "fame": self.fame,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Band":
        return cls(
            band_id=str(data["band_id"]),
            name=str(data["name"]),
            ensemble_type=str(data["ensemble_type"]),
            leader_id=str(data["leader_id"]),
            member_roles={str(k): str(v) for k, v in data.get("member_roles", {}).items()},
            cohesion=int(data.get("cohesion", 30)),
            rehearsals_completed=int(data.get("rehearsals_completed", 0)),
            fame=int(data.get("fame", 5)),
        )


@dataclass
class InstrumentBandRegistry:
    """Manages instrument ownership, rentals, repairs, usage, and bands."""

    instruments: Dict[str, OwnedInstrument] = field(default_factory=dict)
    bands: Dict[str, Band] = field(default_factory=dict)

    def buy_instrument(self, character: MusicCharacter, instrument_type: str) -> OwnedInstrument:
        spec = INSTRUMENT_CATALOG[instrument_type]
        character.debit(spec.purchase_price)
        inst_id = f"inst_{instrument_type}_{len(self.instruments) + 1}"
        item = OwnedInstrument(
            instance_id=inst_id,
            instrument_type=instrument_type,
            owner_id=character.character_id,
            is_rented=False,
            total_spent=spec.purchase_price,
        )
        self.instruments[inst_id] = item
        character.owned_instruments.append(inst_id)
        return item

    def rent_instrument(
        self, character: MusicCharacter, instrument_type: str, days: int = 7
    ) -> OwnedInstrument:
        if days <= 0:
            raise ValueError("Rental days must be positive.")
        spec = INSTRUMENT_CATALOG[instrument_type]
        fee = q_money(spec.daily_rental_fee * Decimal(days))
        character.debit(fee)
        inst_id = f"rent_{instrument_type}_{len(self.instruments) + 1}"
        item = OwnedInstrument(
            instance_id=inst_id,
            instrument_type=instrument_type,
            owner_id=character.character_id,
            is_rented=True,
            rental_days=days,
            total_spent=fee,
        )
        self.instruments[inst_id] = item
        character.rented_instruments.append(inst_id)
        return item

    def return_rental(self, character: MusicCharacter, instance_id: str) -> bool:
        item = self.instruments.get(instance_id)
        if not item or not item.is_rented or item.owner_id != character.character_id:
            return False
        if instance_id in character.rented_instruments:
            character.rented_instruments.remove(instance_id)
        self.instruments.pop(instance_id, None)
        return True

    def use_instrument(
        self, character: MusicCharacter, instance_id: str, wear: int = 5
    ) -> Tuple[int, int]:
        """Use an instrument for playing/performance; degrades condition and tracks count."""
        item = self.instruments[instance_id]
        if item.condition <= 0:
            raise ValueError(f"Instrument {instance_id} is broken and must be repaired.")
        item.times_used += 1
        item.condition = max(0, item.condition - max(1, wear))
        new_skill = character.train_skill(item.spec.training_skill, 2)
        return item.condition, new_skill

    def train_with_instrument(
        self, character: MusicCharacter, instance_id: str, intensity: int = 4
    ) -> Tuple[int, int]:
        """Practice/train with an owned or rented instrument."""
        item = self.instruments[instance_id]
        if item.condition < 10:
            raise ValueError("Instrument condition too low for training; repair first.")
        item.times_used += 1
        item.condition = max(0, item.condition - 2)
        new_skill = character.train_skill(item.spec.training_skill, max(1, intensity))
        return item.condition, new_skill

    def repair_instrument(
        self, character: MusicCharacter, instance_id: str
    ) -> Decimal:
        """Repair an instrument back to condition=100 using Decimal fee."""
        item = self.instruments[instance_id]
        cost = item.repair_cost()
        if cost > Decimal("0.00"):
            character.debit(cost)
            item.total_spent = q_money(item.total_spent + cost)
        item.condition = 100
        return cost

    def form_band(
        self,
        leader: MusicCharacter,
        name: str,
        ensemble_type: str,
        leader_role: str = "lead",
    ) -> Band:
        band_id = f"band_{len(self.bands) + 1}"
        band = Band(
            band_id=band_id,
            name=name,
            ensemble_type=ensemble_type,
            leader_id=leader.character_id,
            member_roles={leader.character_id: leader_role},
        )
        self.bands[band_id] = band
        if band_id not in leader.band_ids:
            leader.band_ids.append(band_id)
        return band

    def join_band(
        self, character: MusicCharacter, band_id: str, role: str = "musician"
    ) -> Band:
        band = self.bands[band_id]
        band.add_member(character.character_id, role)
        if band_id not in character.band_ids:
            character.band_ids.append(band_id)
        return band

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instruments": {k: v.to_dict() for k, v in self.instruments.items()},
            "bands": {k: v.to_dict() for k, v in self.bands.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstrumentBandRegistry":
        return cls(
            instruments={
                k: OwnedInstrument.from_dict(v)
                for k, v in data.get("instruments", {}).items()
            },
            bands={k: Band.from_dict(v) for k, v in data.get("bands", {}).items()},
        )
