"""Game-tailored procedural sound presets for driving, jobs/UI, and weather."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Union

from .synth import (
    DEFAULT_SAMPLE_RATE,
    apply_envelope,
    chirp_wave,
    concat_tracks,
    lowpass_filter,
    mix_tracks,
    normalize_samples,
    sawtooth_wave,
    silence,
    sine_wave,
    square_wave,
    white_noise,
    write_wav_file,
)

PresetFn = Callable[[int], List[float]]


def preset_car_engine_loop(sample_rate: int = DEFAULT_SAMPLE_RATE, rpm: float = 2200.0) -> List[float]:
    dur = 1.2
    base_hz = 42.0 + (rpm / 6200.0) * 110.0
    n = int(dur * sample_rate)
    out: List[float] = []
    for i in range(n):
        t = i / sample_rate
        lfo = 1.0 + 0.04 * math.sin(2.0 * math.pi * 6.0 * t)
        f = base_hz * lfo
        val = (
            0.50 * math.sin(2.0 * math.pi * f * t)
            + 0.25 * math.sin(2.0 * math.pi * f * 2.0 * t)
            + 0.12 * math.sin(2.0 * math.pi * f * 3.0 * t)
        )
        out.append(val)
    return normalize_samples(lowpass_filter(out, alpha=0.22))


def preset_motorcycle_rev(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    up = chirp_wave(75.0, 260.0, 0.55, amplitude=0.55, sample_rate=sample_rate)
    down = chirp_wave(260.0, 95.0, 0.45, amplitude=0.45, sample_rate=sample_rate)
    grit = lowpass_filter(white_noise(1.0, amplitude=0.18, sample_rate=sample_rate, seed=11), alpha=0.25)
    return apply_envelope(mix_tracks(concat_tracks(up, down), grit), sample_rate, 0.02, 0.08)


def preset_bicycle_bell(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    ring1 = mix_tracks(
        sine_wave(1980.0, 0.22, 0.55, sample_rate),
        sine_wave(3960.0, 0.22, 0.25, sample_rate),
    )
    ring1 = apply_envelope(ring1, sample_rate, 0.003, 0.14)
    ring2 = apply_envelope(
        mix_tracks(
            sine_wave(2020.0, 0.30, 0.55, sample_rate),
            sine_wave(4040.0, 0.30, 0.25, sample_rate),
        ),
        sample_rate,
        0.003,
        0.22,
    )
    return normalize_samples(concat_tracks(ring1, silence(0.06, sample_rate), ring2))


def preset_bicycle_pedaling(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    tick = apply_envelope(
        lowpass_filter(white_noise(0.025, 0.45, sample_rate, seed=21), alpha=0.35),
        sample_rate,
        0.002,
        0.015,
    )
    gap = silence(0.14, sample_rate)
    return normalize_samples(concat_tracks(tick, gap, tick, gap, tick, gap, tick))


def preset_car_horn(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    tone = mix_tracks(
        sawtooth_wave(415.0, 0.45, 0.35, sample_rate),
        sawtooth_wave(494.0, 0.45, 0.35, sample_rate),
    )
    return apply_envelope(lowpass_filter(tone, alpha=0.28), sample_rate, 0.015, 0.05)


def preset_brake_screech(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    screech = mix_tracks(
        chirp_wave(2100.0, 1750.0, 0.45, 0.32, sample_rate),
        lowpass_filter(white_noise(0.45, 0.22, sample_rate, seed=31), alpha=0.3),
    )
    return apply_envelope(screech, sample_rate, 0.02, 0.12)


def preset_turn_signal_click(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    on_click = apply_envelope(square_wave(820.0, 0.03, 0.4, sample_rate), sample_rate, 0.002, 0.018)
    off_click = apply_envelope(square_wave(610.0, 0.03, 0.35, sample_rate), sample_rate, 0.002, 0.018)
    return normalize_samples(concat_tracks(on_click, silence(0.32, sample_rate), off_click))


def preset_gear_shift(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    clunk = apply_envelope(
        lowpass_filter(white_noise(0.09, 0.55, sample_rate, seed=41), alpha=0.18),
        sample_rate,
        0.004,
        0.05,
    )
    return normalize_samples(concat_tracks(clunk, silence(0.05, sample_rate), clunk))


def preset_cash_register(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    c1 = apply_envelope(sine_wave(1046.5, 0.10, 0.5, sample_rate), sample_rate, 0.004, 0.05)
    c2 = apply_envelope(sine_wave(1568.0, 0.35, 0.55, sample_rate), sample_rate, 0.004, 0.24)
    return normalize_samples(concat_tracks(c1, c2))


def preset_notification_chime(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    n1 = apply_envelope(sine_wave(587.3, 0.14, 0.45, sample_rate), sample_rate, 0.008, 0.08)
    n2 = apply_envelope(sine_wave(880.0, 0.22, 0.5, sample_rate), sample_rate, 0.008, 0.14)
    return normalize_samples(concat_tracks(n1, silence(0.03, sample_rate), n2))


def preset_siren_alert(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    up = chirp_wave(620.0, 1280.0, 0.45, 0.45, sample_rate)
    down = chirp_wave(1280.0, 620.0, 0.45, 0.45, sample_rate)
    return apply_envelope(concat_tracks(up, down), sample_rate, 0.02, 0.05)


def preset_typing_click(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    tap = apply_envelope(
        lowpass_filter(white_noise(0.02, 0.5, sample_rate, seed=51), alpha=0.5),
        sample_rate,
        0.001,
        0.012,
    )
    return normalize_samples(concat_tracks(tap, silence(0.07, sample_rate), tap, silence(0.06, sample_rate), tap))


def preset_success_tone(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    a = apply_envelope(sine_wave(523.25, 0.12, 0.45, sample_rate), sample_rate, 0.006, 0.06)
    b = apply_envelope(sine_wave(659.25, 0.12, 0.45, sample_rate), sample_rate, 0.006, 0.06)
    c = apply_envelope(sine_wave(783.99, 0.28, 0.5, sample_rate), sample_rate, 0.006, 0.18)
    return normalize_samples(concat_tracks(a, b, c))


def preset_error_tone(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    a = apply_envelope(square_wave(240.0, 0.16, 0.35, sample_rate), sample_rate, 0.006, 0.06)
    b = apply_envelope(square_wave(180.0, 0.24, 0.35, sample_rate), sample_rate, 0.006, 0.12)
    return normalize_samples(lowpass_filter(concat_tracks(a, silence(0.04, sample_rate), b), alpha=0.35))


def preset_shift_bell(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    bell = mix_tracks(
        sine_wave(740.0, 0.55, 0.5, sample_rate),
        sine_wave(1480.0, 0.55, 0.25, sample_rate),
        sine_wave(2220.0, 0.55, 0.12, sample_rate),
    )
    return apply_envelope(bell, sample_rate, 0.005, 0.42)


def preset_rain_loop(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    raw = white_noise(1.5, 0.5, sample_rate, seed=61)
    return normalize_samples(lowpass_filter(raw, alpha=0.18), target_peak=0.65)


def preset_wind_gust(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    raw = lowpass_filter(white_noise(1.5, 0.55, sample_rate, seed=71), alpha=0.06)
    n = len(raw)
    modulated = [raw[i] * (0.35 + 0.65 * math.sin(math.pi * i / max(1, n - 1))) for i in range(n)]
    return normalize_samples(modulated, target_peak=0.72)


def preset_thunder_rumble(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    raw = lowpass_filter(white_noise(1.8, 0.8, sample_rate, seed=81), alpha=0.03)
    return apply_envelope(normalize_samples(raw, target_peak=0.85), sample_rate, 0.06, 0.85)


def preset_footsteps(sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    step = apply_envelope(
        lowpass_filter(white_noise(0.08, 0.55, sample_rate, seed=91), alpha=0.16),
        sample_rate,
        0.005,
        0.05,
    )
    return normalize_samples(
        concat_tracks(step, silence(0.32, sample_rate), step, silence(0.32, sample_rate), step)
    )


PRESETS: Dict[str, Tuple[str, PresetFn]] = {
    "car_engine_loop": ("driving", preset_car_engine_loop),
    "motorcycle_rev": ("driving", preset_motorcycle_rev),
    "bicycle_bell": ("driving", preset_bicycle_bell),
    "bicycle_pedaling": ("driving", preset_bicycle_pedaling),
    "car_horn": ("driving", preset_car_horn),
    "brake_screech": ("driving", preset_brake_screech),
    "turn_signal_click": ("driving", preset_turn_signal_click),
    "gear_shift": ("driving", preset_gear_shift),
    "cash_register": ("job_ui", preset_cash_register),
    "notification_chime": ("job_ui", preset_notification_chime),
    "siren_alert": ("job_ui", preset_siren_alert),
    "typing_click": ("job_ui", preset_typing_click),
    "success_tone": ("job_ui", preset_success_tone),
    "error_tone": ("job_ui", preset_error_tone),
    "shift_bell": ("job_ui", preset_shift_bell),
    "rain_loop": ("weather", preset_rain_loop),
    "wind_gust": ("weather", preset_wind_gust),
    "thunder_rumble": ("weather", preset_thunder_rumble),
    "footsteps": ("weather", preset_footsteps),
}


def generate_preset_wav(
    preset_name: str,
    output_dir: Union[str, Path],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = 1,
) -> Path:
    if preset_name not in PRESETS:
        raise KeyError(f"Unknown sound preset: {preset_name!r}")
    _, fn = PRESETS[preset_name]
    samples = fn(sample_rate)
    out_path = Path(output_dir) / f"{preset_name}.wav"
    return write_wav_file(out_path, samples, sample_rate=sample_rate, channels=channels)


def generate_all_presets(
    output_dir: Union[str, Path],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = 1,
    write_manifest: bool = True,
) -> Dict[str, dict]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest: Dict[str, dict] = {}
    for name, (category, _) in PRESETS.items():
        wav_path = generate_preset_wav(name, out, sample_rate=sample_rate, channels=channels)
        manifest[name] = {
            "category": category,
            "file": wav_path.name,
            "sample_rate": sample_rate,
            "channels": channels,
        }
    if write_manifest:
        (out / "sound_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return manifest
