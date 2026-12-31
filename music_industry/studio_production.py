"""Section D: Recording Studios, Fictional Labels, Track/Album Production & Royalties."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .models import LocalizedText, MusicCharacter, d_load, d_str, q_money


ROOM_TYPES: Dict[str, LocalizedText] = {
    "recording_studio": LocalizedText("Recording Studio", "استودیو ضبط"),
    "rehearsal_room": LocalizedText("Rehearsal Room", "اتاق تمرین"),
    "mixing_room": LocalizedText("Mixing Room", "اتاق میکس"),
    "mastering_room": LocalizedText("Mastering Room", "اتاق مسترینگ"),
}


@dataclass
class StudioRoom:
    """A bookable room inside a music studio facility."""

    room_id: str
    name: LocalizedText
    room_type: str
    hourly_rate: Decimal
    equipment: List[str] = field(default_factory=list)
    quality_bonus: int = 10

    def __post_init__(self) -> None:
        if self.room_type not in ROOM_TYPES:
            raise KeyError(f"Unknown room_type: {self.room_type}")
        self.hourly_rate = q_money(self.hourly_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "room_id": self.room_id,
            "name": self.name.to_dict(),
            "room_type": self.room_type,
            "hourly_rate": d_str(self.hourly_rate),
            "equipment": list(self.equipment),
            "quality_bonus": self.quality_bonus,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudioRoom":
        return cls(
            room_id=str(data["room_id"]),
            name=LocalizedText.from_dict(data["name"]),
            room_type=str(data["room_type"]),
            hourly_rate=d_load(data["hourly_rate"]),
            equipment=[str(e) for e in data.get("equipment", [])],
            quality_bonus=int(data.get("quality_bonus", 10)),
        )


@dataclass
class StudioBooking:
    """Reservation record for a studio room."""

    booking_id: str
    room_id: str
    character_id: str
    hours: int
    total_fee: Decimal
    crew_fee: Decimal = field(default_factory=lambda: Decimal("0.00"))
    purpose: str = "recording"

    def __post_init__(self) -> None:
        self.total_fee = q_money(self.total_fee)
        self.crew_fee = q_money(self.crew_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "room_id": self.room_id,
            "character_id": self.character_id,
            "hours": self.hours,
            "total_fee": d_str(self.total_fee),
            "crew_fee": d_str(self.crew_fee),
            "purpose": self.purpose,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudioBooking":
        return cls(
            booking_id=str(data["booking_id"]),
            room_id=str(data["room_id"]),
            character_id=str(data["character_id"]),
            hours=int(data["hours"]),
            total_fee=d_load(data["total_fee"]),
            crew_fee=d_load(data.get("crew_fee", "0.00")),
            purpose=str(data.get("purpose", "recording")),
        )


@dataclass
class RecordLabel:
    """Strictly fictional record label entity."""

    label_id: str
    name: str
    royalty_rate_artist: Decimal = field(default_factory=lambda: Decimal("0.65"))
    advance_offer: Decimal = field(default_factory=lambda: Decimal("800.00"))
    is_fictional: bool = True

    def __post_init__(self) -> None:
        self.royalty_rate_artist = Decimal(str(self.royalty_rate_artist))
        self.advance_offer = q_money(self.advance_offer)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "label_id": self.label_id,
            "name": self.name,
            "royalty_rate_artist": str(self.royalty_rate_artist),
            "advance_offer": d_str(self.advance_offer),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RecordLabel":
        return cls(
            label_id=str(data["label_id"]),
            name=str(data["name"]),
            royalty_rate_artist=Decimal(str(data.get("royalty_rate_artist", "0.65"))),
            advance_offer=d_load(data.get("advance_offer", "800.00")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class RecordingContract:
    """Recording agreement between an artist and a fictional record label."""

    contract_id: str
    character_id: str
    label_id: str
    stage_name: str
    artist_royalty_rate: Decimal
    advance_paid: Decimal
    track_commitment: int = 1

    def __post_init__(self) -> None:
        self.artist_royalty_rate = Decimal(str(self.artist_royalty_rate))
        self.advance_paid = q_money(self.advance_paid)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "character_id": self.character_id,
            "label_id": self.label_id,
            "stage_name": self.stage_name,
            "artist_royalty_rate": str(self.artist_royalty_rate),
            "advance_paid": d_str(self.advance_paid),
            "track_commitment": self.track_commitment,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RecordingContract":
        return cls(
            contract_id=str(data["contract_id"]),
            character_id=str(data["character_id"]),
            label_id=str(data["label_id"]),
            stage_name=str(data["stage_name"]),
            artist_royalty_rate=Decimal(str(data["artist_royalty_rate"])),
            advance_paid=d_load(data["advance_paid"]),
            track_commitment=int(data.get("track_commitment", 1)),
        )


@dataclass
class CopyrightOwnership:
    """Fictional copyright and ownership split record for an original work."""

    record_id: str
    work_id: str
    title: str
    owner_shares: Dict[str, Decimal]
    license_status: str = "original_fictional"

    def __post_init__(self) -> None:
        self.owner_shares = {k: Decimal(str(v)) for k, v in self.owner_shares.items()}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "work_id": self.work_id,
            "title": self.title,
            "owner_shares": {k: str(v) for k, v in self.owner_shares.items()},
            "license_status": self.license_status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CopyrightOwnership":
        return cls(
            record_id=str(data["record_id"]),
            work_id=str(data["work_id"]),
            title=str(data["title"]),
            owner_shares={k: Decimal(str(v)) for k, v in data.get("owner_shares", {}).items()},
            license_status=str(data.get("license_status", "original_fictional")),
        )


@dataclass
class FictionalTrack:
    """Strictly fictional / original produced music track."""

    track_id: str
    title: str
    artist_id: str
    stage_name: str
    genre: str
    duration_seconds: int
    quality_score: int
    production_cost: Decimal
    streaming_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    sales_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    streams: int = 0
    units_sold: int = 0
    license_type: str = "original_fictional"
    copyright_record_id: Optional[str] = None
    label_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.production_cost = q_money(self.production_cost)
        self.streaming_revenue = q_money(self.streaming_revenue)
        self.sales_revenue = q_money(self.sales_revenue)
        self.quality_score = max(0, min(100, int(self.quality_score)))

    @property
    def total_revenue(self) -> Decimal:
        return q_money(self.streaming_revenue + self.sales_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_id": self.track_id,
            "title": self.title,
            "artist_id": self.artist_id,
            "stage_name": self.stage_name,
            "genre": self.genre,
            "duration_seconds": self.duration_seconds,
            "quality_score": self.quality_score,
            "production_cost": d_str(self.production_cost),
            "streaming_revenue": d_str(self.streaming_revenue),
            "sales_revenue": d_str(self.sales_revenue),
            "streams": self.streams,
            "units_sold": self.units_sold,
            "license_type": self.license_type,
            "copyright_record_id": self.copyright_record_id,
            "label_id": self.label_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalTrack":
        return cls(
            track_id=str(data["track_id"]),
            title=str(data["title"]),
            artist_id=str(data["artist_id"]),
            stage_name=str(data["stage_name"]),
            genre=str(data["genre"]),
            duration_seconds=int(data["duration_seconds"]),
            quality_score=int(data["quality_score"]),
            production_cost=d_load(data["production_cost"]),
            streaming_revenue=d_load(data.get("streaming_revenue", "0.00")),
            sales_revenue=d_load(data.get("sales_revenue", "0.00")),
            streams=int(data.get("streams", 0)),
            units_sold=int(data.get("units_sold", 0)),
            license_type=str(data.get("license_type", "original_fictional")),
            copyright_record_id=data.get("copyright_record_id"),
            label_id=data.get("label_id"),
        )


@dataclass
class FictionalAlbum:
    """Fictional album grouping one or more original tracks."""

    album_id: str
    title: str
    artist_id: str
    stage_name: str
    track_ids: List[str]
    production_cost: Decimal
    sales_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    units_sold: int = 0
    label_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.production_cost = q_money(self.production_cost)
        self.sales_revenue = q_money(self.sales_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "album_id": self.album_id,
            "title": self.title,
            "artist_id": self.artist_id,
            "stage_name": self.stage_name,
            "track_ids": list(self.track_ids),
            "production_cost": d_str(self.production_cost),
            "sales_revenue": d_str(self.sales_revenue),
            "units_sold": self.units_sold,
            "label_id": self.label_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalAlbum":
        return cls(
            album_id=str(data["album_id"]),
            title=str(data["title"]),
            artist_id=str(data["artist_id"]),
            stage_name=str(data["stage_name"]),
            track_ids=[str(t) for t in data.get("track_ids", [])],
            production_cost=d_load(data["production_cost"]),
            sales_revenue=d_load(data.get("sales_revenue", "0.00")),
            units_sold=int(data.get("units_sold", 0)),
            label_id=data.get("label_id"),
        )


def _default_rooms() -> Dict[str, StudioRoom]:
    return {
        "room_rec_a": StudioRoom(
            "room_rec_a",
            LocalizedText("Studio A Recording Room", "اتاق ضبط استودیو الف"),
            "recording_studio",
            Decimal("95.00"),
            ["condenser_mic_array", "analog_preamp", "acoustic_booth"],
            quality_bonus=15,
        ),
        "room_reh_1": StudioRoom(
            "room_reh_1",
            LocalizedText("Rehearsal Loft 1", "اتاق تمرین ۱"),
            "rehearsal_room",
            Decimal("45.00"),
            ["pa_system", "drum_riser", "amp_stack"],
            quality_bonus=6,
        ),
        "room_mix_1": StudioRoom(
            "room_mix_1",
            LocalizedText("Mixing Suite 1", "اتاق میکس ۱"),
            "mixing_room",
            Decimal("80.00"),
            ["mixing_console", "reference_monitors", "patch_bay"],
            quality_bonus=12,
        ),
        "room_mast_1": StudioRoom(
            "room_mast_1",
            LocalizedText("Mastering Vault", "اتاق مسترینگ"),
            "mastering_room",
            Decimal("110.00"),
            ["mastering_chain", "precision_eq", "loudness_meter"],
            quality_bonus=16,
        ),
    }


def _default_labels() -> Dict[str, RecordLabel]:
    return {
        "label_horizon_echo": RecordLabel(
            "label_horizon_echo",
            "Horizon Echo Records (Fictional)",
            royalty_rate_artist=Decimal("0.65"),
            advance_offer=Decimal("750.00"),
            is_fictional=True,
        ),
        "label_saffron_wave": RecordLabel(
            "label_saffron_wave",
            "Saffron Wave Audio (Fictional)",
            royalty_rate_artist=Decimal("0.70"),
            advance_offer=Decimal("600.00"),
            is_fictional=True,
        ),
    }


@dataclass
class StudioProductionSystem:
    """Manages studio rooms, bookings, contracts, fictional tracks/albums, and royalties."""

    rooms: Dict[str, StudioRoom] = field(default_factory=_default_rooms)
    labels: Dict[str, RecordLabel] = field(default_factory=_default_labels)
    bookings: Dict[str, StudioBooking] = field(default_factory=dict)
    contracts: Dict[str, RecordingContract] = field(default_factory=dict)
    tracks: Dict[str, FictionalTrack] = field(default_factory=dict)
    albums: Dict[str, FictionalAlbum] = field(default_factory=dict)
    ownership_records: Dict[str, CopyrightOwnership] = field(default_factory=dict)
    total_studio_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.total_studio_revenue = q_money(self.total_studio_revenue)

    def book_room(
        self,
        character: MusicCharacter,
        room_id: str,
        hours: int,
        crew_fee: Decimal = Decimal("0.00"),
        purpose: str = "recording",
    ) -> StudioBooking:
        if hours <= 0:
            raise ValueError("Booking hours must be positive.")
        room = self.rooms[room_id]
        room_cost = q_money(room.hourly_rate * Decimal(hours))
        crew = q_money(crew_fee)
        total = q_money(room_cost + crew)
        character.debit(total)
        self.total_studio_revenue = q_money(self.total_studio_revenue + room_cost)
        booking_id = f"bkg_{len(self.bookings) + 1}"
        booking = StudioBooking(
            booking_id=booking_id,
            room_id=room_id,
            character_id=character.character_id,
            hours=hours,
            total_fee=total,
            crew_fee=crew,
            purpose=purpose,
        )
        self.bookings[booking_id] = booking
        return booking

    def register_stage_name(self, character: MusicCharacter, stage_name: str) -> str:
        clean = stage_name.strip()
        if not clean:
            raise ValueError("Stage name cannot be empty.")
        character.stage_name = clean
        return clean

    def sign_contract(
        self,
        character: MusicCharacter,
        label_id: str,
        stage_name: Optional[str] = None,
        track_commitment: int = 1,
    ) -> RecordingContract:
        label = self.labels[label_id]
        chosen_stage = stage_name or character.stage_name or character.name
        character.stage_name = chosen_stage
        character.credit(label.advance_offer)
        contract_id = f"ctr_{len(self.contracts) + 1}"
        contract = RecordingContract(
            contract_id=contract_id,
            character_id=character.character_id,
            label_id=label.label_id,
            stage_name=chosen_stage,
            artist_royalty_rate=label.royalty_rate_artist,
            advance_paid=label.advance_offer,
            track_commitment=track_commitment,
        )
        self.contracts[contract_id] = contract
        return contract

    def produce_track(
        self,
        character: MusicCharacter,
        title: str,
        genre: str,
        duration_seconds: int = 210,
        booking_id: Optional[str] = None,
        crew_fee: Decimal = Decimal("120.00"),
        label_id: Optional[str] = None,
    ) -> FictionalTrack:
        """Produce a strictly fictional original track with ownership record."""
        crew = q_money(crew_fee)
        booking_cost = Decimal("0.00")
        room_bonus = 0
        if booking_id and booking_id in self.bookings:
            bkg = self.bookings[booking_id]
            booking_cost = bkg.total_fee
            room_bonus = self.rooms[bkg.room_id].quality_bonus
        else:
            character.debit(crew)
        if booking_id and crew > Decimal("0.00"):
            character.debit(crew)

        prod_cost = q_money(booking_cost + crew)
        base_skill = max(
            character.get_skill("instrument_performance"),
            character.get_skill("vocal_performance"),
            character.get_skill("composition"),
        )
        quality = min(100, 35 + base_skill // 2 + character.get_skill("music_theory") // 6 + room_bonus)
        stage_name = character.stage_name or character.name
        track_id = f"trk_{len(self.tracks) + 1}"
        record_id = f"cpy_{track_id}"
        artist_share = Decimal("1.00") if not label_id else self.labels[label_id].royalty_rate_artist
        owner_shares: Dict[str, Decimal] = {character.character_id: artist_share}
        if label_id:
            owner_shares[label_id] = Decimal("1.00") - artist_share

        copyright_rec = CopyrightOwnership(
            record_id=record_id,
            work_id=track_id,
            title=title,
            owner_shares=owner_shares,
            license_status="original_fictional",
        )
        self.ownership_records[record_id] = copyright_rec

        track = FictionalTrack(
            track_id=track_id,
            title=title,
            artist_id=character.character_id,
            stage_name=stage_name,
            genre=genre,
            duration_seconds=duration_seconds,
            quality_score=quality,
            production_cost=prod_cost,
            license_type="original_fictional",
            copyright_record_id=record_id,
            label_id=label_id,
        )
        self.tracks[track_id] = track
        character.fame = min(1000, character.fame + max(2, quality // 15))
        return track

    def create_album(
        self,
        character: MusicCharacter,
        title: str,
        track_ids: List[str],
        packaging_fee: Decimal = Decimal("150.00"),
        label_id: Optional[str] = None,
    ) -> FictionalAlbum:
        if not track_ids:
            raise ValueError("An album must include at least one track.")
        pkg = q_money(packaging_fee)
        character.debit(pkg)
        total_cost = q_money(
            sum((self.tracks[tid].production_cost for tid in track_ids), Decimal("0.00")) + pkg
        )
        album_id = f"alb_{len(self.albums) + 1}"
        album = FictionalAlbum(
            album_id=album_id,
            title=title,
            artist_id=character.character_id,
            stage_name=character.stage_name or character.name,
            track_ids=list(track_ids),
            production_cost=total_cost,
            label_id=label_id,
        )
        self.albums[album_id] = album
        character.fame = min(1000, character.fame + 5)
        return album

    def record_streaming_and_sales(
        self,
        character: MusicCharacter,
        track_id: str,
        streams: int,
        units_sold: int,
        rate_per_stream: Decimal = Decimal("0.005"),
        price_per_unit: Decimal = Decimal("1.99"),
    ) -> Decimal:
        """Calculate Decimal streaming + sales revenue and pay artist royalty share."""
        track = self.tracks[track_id]
        stream_rev = q_money(Decimal(streams) * Decimal(str(rate_per_stream)))
        sale_rev = q_money(Decimal(units_sold) * Decimal(str(price_per_unit)))
        gross = q_money(stream_rev + sale_rev)
        artist_rate = Decimal("1.00")
        if track.copyright_record_id and track.copyright_record_id in self.ownership_records:
            rec = self.ownership_records[track.copyright_record_id]
            artist_rate = rec.owner_shares.get(character.character_id, Decimal("1.00"))
        artist_royalty = q_money(gross * artist_rate)
        track.streams += streams
        track.units_sold += units_sold
        track.streaming_revenue = q_money(track.streaming_revenue + stream_rev)
        track.sales_revenue = q_money(track.sales_revenue + sale_rev)
        character.credit(artist_royalty)
        return artist_royalty

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rooms": {k: v.to_dict() for k, v in self.rooms.items()},
            "labels": {k: v.to_dict() for k, v in self.labels.items()},
            "bookings": {k: v.to_dict() for k, v in self.bookings.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "tracks": {k: v.to_dict() for k, v in self.tracks.items()},
            "albums": {k: v.to_dict() for k, v in self.albums.items()},
            "ownership_records": {k: v.to_dict() for k, v in self.ownership_records.items()},
            "total_studio_revenue": d_str(self.total_studio_revenue),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudioProductionSystem":
        return cls(
            rooms={k: StudioRoom.from_dict(v) for k, v in data.get("rooms", _default_rooms()).items()},
            labels={k: RecordLabel.from_dict(v) for k, v in data.get("labels", _default_labels()).items()},
            bookings={k: StudioBooking.from_dict(v) for k, v in data.get("bookings", {}).items()},
            contracts={k: RecordingContract.from_dict(v) for k, v in data.get("contracts", {}).items()},
            tracks={k: FictionalTrack.from_dict(v) for k, v in data.get("tracks", {}).items()},
            albums={k: FictionalAlbum.from_dict(v) for k, v in data.get("albums", {}).items()},
            ownership_records={
                k: CopyrightOwnership.from_dict(v)
                for k, v in data.get("ownership_records", {}).items()
            },
            total_studio_revenue=d_load(data.get("total_studio_revenue", "0.00")),
        )
