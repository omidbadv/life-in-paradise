"""Music performance & composition system (نوازندگی و آهنگسازی) with procedural audio hooks."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .accessibility import (
    AnnouncementBuffer,
    QualityTier,
    SkillProgress,
    clamp,
    localized,
    score_to_quality_tier,
)

# Standard equal-temperament frequencies (Hz) for procedural `sound_gen/` playback
NOTE_FREQUENCIES_HZ: dict[str, float] = {
    "C4": 261.63,
    "D4": 293.66,
    "Eb4": 311.13,
    "E4": 329.63,
    "F4": 349.23,
    "F#4": 369.99,
    "G4": 392.00,
    "Ab4": 415.30,
    "A4": 440.00,
    "Bb4": 466.16,
    "B4": 493.88,
    "C5": 523.25,
    "D5": 587.33,
    "E5": 659.25,
}

SCALE_PATTERNS: dict[str, list[str]] = {
    "major": ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"],
    "minor": ["C4", "D4", "Eb4", "F4", "G4", "Ab4", "Bb4", "C5"],
    "persian_shur": ["D4", "Eb4", "F4", "G4", "A4", "Bb4", "C5", "D5"],
    "persian_mahour": ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"],
    "pentatonic": ["C4", "D4", "E4", "G4", "A4", "C5"],
}


class Instrument(str, Enum):
    """Supported Western and traditional Persian instruments plus vocals."""

    PIANO = "piano"
    GUITAR = "guitar"
    VIOLIN = "violin"
    TAR = "tar"
    SETAR = "setar"
    SANTOOR = "santoor"
    DRUMS = "drums"
    FLUTE = "flute"
    VOCALS = "vocals"

    def label(self, lang: str = "fa") -> str:
        mapping = {
            Instrument.PIANO: ("پیانو", "Piano"),
            Instrument.GUITAR: ("گیتار", "Guitar"),
            Instrument.VIOLIN: ("ویولن", "Violin"),
            Instrument.TAR: ("تار", "Tar"),
            Instrument.SETAR: ("سه‌تار", "Setar"),
            Instrument.SANTOOR: ("سنتور", "Santoor"),
            Instrument.DRUMS: ("درامز", "Drums"),
            Instrument.FLUTE: ("فلوت", "Flute"),
            Instrument.VOCALS: ("آواز", "Vocals"),
        }
        fa, en = mapping[self]
        return localized(fa, en, lang)

    def sound_event_key(self) -> str:
        return f"music.instrument.{self.value}"


@dataclass
class PracticeResult:
    instrument: Instrument
    scale: str
    tempo_bpm: int
    rhythm_accuracy: float
    pitch_accuracy: float
    xp: dict[str, Any]
    sound_event: str
    note_sequence_hz: list[float]


@dataclass
class Composition:
    """Original musical track or album entry."""

    composition_id: str
    title_fa: str
    title_en: str
    instrument: Instrument
    scale: str
    tempo_bpm: int
    chords: list[str]
    note_sequence_hz: list[float]
    sound_event_key: str
    quality_score: float
    quality_tier: QualityTier
    royalties_earned: float = 0.0
    is_album: bool = False

    def describe(self, lang: str = "fa") -> str:
        title = localized(self.title_fa, self.title_en, lang)
        inst = self.instrument.label(lang)
        tier = self.quality_tier.label(lang)
        if lang == "en":
            kind = "Album" if self.is_album else "Track"
            return (
                f"{kind} '{title}' on {inst}, scale {self.scale}, {self.tempo_bpm} BPM, "
                f"quality {self.quality_score:.0f}/100 ({tier})."
            )
        kind = "آلبوم" if self.is_album else "قطعه"
        return (
            f"{kind} «{title}» با ساز {inst}، گام {self.scale}، سرعت {self.tempo_bpm} ضرب در دقیقه، "
            f"کیفیت {self.quality_score:.0f} از ۱۰۰ ({tier})."
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "composition_id": self.composition_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "instrument": self.instrument.value,
            "scale": self.scale,
            "tempo_bpm": self.tempo_bpm,
            "chords": list(self.chords),
            "note_sequence_hz": [round(f, 2) for f in self.note_sequence_hz],
            "sound_event_key": self.sound_event_key,
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "royalties_earned": round(self.royalties_earned, 2),
            "is_album": self.is_album,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Composition":
        return cls(
            composition_id=str(data["composition_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            instrument=Instrument(data["instrument"]),
            scale=str(data.get("scale", "major")),
            tempo_bpm=int(data.get("tempo_bpm", 100)),
            chords=[str(c) for c in data.get("chords", [])],
            note_sequence_hz=[float(f) for f in data.get("note_sequence_hz", [])],
            sound_event_key=str(data.get("sound_event_key", "music.track.default")),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            royalties_earned=float(data.get("royalties_earned", 0.0)),
            is_album=bool(data.get("is_album", False)),
        )


@dataclass
class PerformanceResult:
    venue_type: str
    instrument: Instrument
    audience_size: int
    reaction_score: float
    quality_tier: QualityTier
    ticket_revenue: float
    reputation_gain: float
    sound_event_key: str
    note_sequence_hz: list[float]


class MusicSystem:
    """Manages instruments, practice accuracy, compositions, concerts, busking, and sound hooks."""

    def __init__(
        self,
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> None:
        self.rng = rng or random.Random(44)
        self.announcements = announcements or AnnouncementBuffer()
        self.skill = SkillProgress("music", "موسیقی و نوازندگی", "Music & Performance")
        self.instrument_mastery: dict[str, float] = {inst.value: 10.0 for inst in Instrument}
        self.compositions: list[Composition] = []
        self.reputation: float = 0.0
        self.total_revenue: float = 0.0
        self._comp_counter: int = 0

    def _build_note_sequence(self, scale: str, length: int = 8) -> list[float]:
        pattern = SCALE_PATTERNS.get(scale, SCALE_PATTERNS["major"])
        notes = [pattern[i % len(pattern)] for i in range(length)]
        return [round(NOTE_FREQUENCIES_HZ[n], 2) for n in notes]

    def practice(
        self,
        instrument: Instrument,
        *,
        minutes: int = 30,
        scale: str = "persian_shur",
        tempo_bpm: int = 96,
    ) -> PracticeResult:
        """Run a music practice session and return rhythm/pitch accuracy + frequency sequence."""
        dur = max(5, int(minutes))
        mastery = self.instrument_mastery.get(instrument.value, 10.0)
        tempo_penalty = max(0.0, (tempo_bpm - 130) * 0.25)
        rhythm_acc = clamp(45.0 + mastery * 0.45 + self.skill.level * 0.35 - tempo_penalty + self.rng.uniform(-6.0, 8.0))
        pitch_acc = clamp(42.0 + mastery * 0.48 + self.skill.level * 0.35 + self.rng.uniform(-5.0, 8.0))

        gain = clamp(dur * 0.09, 1.0, 8.0)
        self.instrument_mastery[instrument.value] = clamp(mastery + gain, 0.0, 100.0)
        xp_info = self.skill.add_xp(10.0 + dur * 0.45)

        seq = self._build_note_sequence(scale, length=8)
        event_key = f"{instrument.sound_event_key()}.practice"
        self.announcements.emit(
            f"تمرین {instrument.label('fa')} ({dur} دقیقه)؛ دقت ریتم {rhythm_acc:.0f}% و کوک {pitch_acc:.0f}%.",
            f"Practiced {instrument.label('en')} ({dur} min); rhythm {rhythm_acc:.0f}%, pitch {pitch_acc:.0f}%.",
            politeness="polite",
            category="music",
            metadata={"sound_event_key": event_key, "notes_hz": seq},
        )
        return PracticeResult(
            instrument=instrument,
            scale=scale,
            tempo_bpm=tempo_bpm,
            rhythm_accuracy=round(rhythm_acc, 2),
            pitch_accuracy=round(pitch_acc, 2),
            xp=xp_info,
            sound_event=event_key,
            note_sequence_hz=seq,
        )

    def compose(
        self,
        title_fa: str,
        title_en: str,
        instrument: Instrument,
        *,
        scale: str = "persian_shur",
        tempo_bpm: int = 92,
        chords: list[str] | None = None,
        inspiration_bonus: float = 0.0,
        is_album: bool = False,
    ) -> tuple[Composition, dict[str, Any]]:
        """Compose an original track or album with note frequency data for `sound_gen/`."""
        mastery = self.instrument_mastery.get(instrument.value, 10.0)
        quality = clamp(
            38.0 + mastery * 0.35 + self.skill.level * 0.65 + inspiration_bonus * 0.3 + self.rng.uniform(-5.0, 10.0)
        )
        tier = score_to_quality_tier(quality)
        length = 12 if is_album else 8
        seq = self._build_note_sequence(scale, length=length)
        chord_list = list(chords) if chords else (["Dm", "Gm", "Eb", "A"] if "persian" in scale else ["C", "G", "Am", "F"])
        self._comp_counter += 1
        event_key = f"music.composition.{instrument.value}.{'album' if is_album else 'track'}"
        comp = Composition(
            composition_id=f"comp_{self._comp_counter}",
            title_fa=title_fa,
            title_en=title_en,
            instrument=instrument,
            scale=scale,
            tempo_bpm=int(tempo_bpm),
            chords=chord_list,
            note_sequence_hz=seq,
            sound_event_key=event_key,
            quality_score=quality,
            quality_tier=tier,
            is_album=is_album,
        )
        self.compositions.append(comp)
        xp_info = self.skill.add_xp(36.0 if is_album else 22.0)
        self.announcements.emit(
            f"آهنگ «{title_fa}» ساخته شد. کیفیت: {quality:.0f} از ۱۰۰ ({tier.label('fa')}).",
            f"Composed '{title_en}'. Quality: {quality:.0f}/100 ({tier.label('en')}).",
            politeness="assertive" if tier == QualityTier.MASTERWORK else "polite",
            category="music",
            metadata={"sound_event_key": event_key, "composition_id": comp.composition_id},
        )
        return comp, xp_info

    def perform(
        self,
        instrument: Instrument,
        *,
        venue_type: str = "concert",
        composition_id: str | None = None,
    ) -> PerformanceResult:
        """Perform live via `busking`, `club`, or `concert`."""
        mastery = self.instrument_mastery.get(instrument.value, 10.0)
        comp_bonus = 0.0
        scale = "persian_shur"
        if composition_id:
            comp = self._find_composition(composition_id)
            comp_bonus = comp.quality_score * 0.18
            scale = comp.scale
        reaction = clamp(35.0 + mastery * 0.4 + self.skill.level * 0.55 + comp_bonus + self.rng.uniform(-6.0, 9.0))
        tier = score_to_quality_tier(reaction)

        if venue_type == "busking":
            audience = int(6 + reaction * 0.35 + self.reputation * 0.25)
            revenue = round(audience * (1.8 + reaction * 0.03), 2)
            rep_gain = round(clamp(1.0 + reaction * 0.025, 0.5, 4.0), 2)
        elif venue_type == "club":
            audience = int(20 + reaction * 0.8 + self.reputation * 0.9)
            revenue = round(audience * (4.5 + reaction * 0.05), 2)
            rep_gain = round(clamp(2.5 + reaction * 0.05, 1.0, 9.0), 2)
        else:
            venue_type = "concert"
            audience = int(50 + reaction * 2.2 + self.reputation * 3.5)
            revenue = round(audience * (9.0 + reaction * 0.09), 2)
            rep_gain = round(clamp(5.0 + reaction * 0.09, 2.0, 16.0), 2)

        self.reputation = clamp(self.reputation + rep_gain, 0.0, 100.0)
        self.total_revenue = round(self.total_revenue + revenue, 2)
        self.skill.add_xp(18.0 if venue_type == "busking" else 34.0)

        seq = self._build_note_sequence(scale, length=8)
        event_key = f"{instrument.sound_event_key()}.{venue_type}"
        self.announcements.emit(
            f"اجرای زنده ({venue_type}) با {instrument.label('fa')}؛ واکنش مخاطبان {reaction:.0f}% و درآمد {revenue:.0f}.",
            f"Live {venue_type} on {instrument.label('en')}; audience reaction {reaction:.0f}%, revenue {revenue:.0f}.",
            politeness="assertive" if venue_type == "concert" else "polite",
            category="music",
            metadata={"sound_event_key": event_key, "audience": audience},
        )
        return PerformanceResult(
            venue_type=venue_type,
            instrument=instrument,
            audience_size=audience,
            reaction_score=round(reaction, 2),
            quality_tier=tier,
            ticket_revenue=revenue,
            reputation_gain=rep_gain,
            sound_event_key=event_key,
            note_sequence_hz=seq,
        )

    def _find_composition(self, composition_id: str) -> Composition:
        for c in self.compositions:
            if c.composition_id == composition_id:
                return c
        raise KeyError(f"Composition not found: {composition_id}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill.to_dict(),
            "instrument_mastery": {k: round(v, 2) for k, v in self.instrument_mastery.items()},
            "compositions": [c.to_dict() for c in self.compositions],
            "reputation": round(self.reputation, 2),
            "total_revenue": round(self.total_revenue, 2),
            "comp_counter": self._comp_counter,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> "MusicSystem":
        sys = cls(rng=rng, announcements=announcements)
        if "skill" in data:
            sys.skill = SkillProgress.from_dict(data["skill"])
        if "instrument_mastery" in data:
            sys.instrument_mastery = {str(k): float(v) for k, v in data["instrument_mastery"].items()}
        sys.compositions = [Composition.from_dict(c) for c in data.get("compositions", [])]
        sys.reputation = float(data.get("reputation", 0.0))
        sys.total_revenue = float(data.get("total_revenue", 0.0))
        sys._comp_counter = int(data.get("comp_counter", len(sys.compositions)))
        return sys
