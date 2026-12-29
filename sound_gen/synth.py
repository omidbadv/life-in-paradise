"""Pure-Python 16-bit PCM procedural synthesizer (wave, struct, math, random)."""

from __future__ import annotations

import io
import math
import random
import struct
import wave
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple, Union

DEFAULT_SAMPLE_RATE = 22050
MAX_INT16 = 32767


def _clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return low if value < low else (high if value > high else value)


def normalize_samples(samples: Sequence[float], target_peak: float = 0.88) -> List[float]:
    """Safely normalize samples to prevent clipping while preserving silence."""
    if not samples:
        return []
    peak = max(abs(s) for s in samples)
    if peak <= 1e-9:
        return [0.0 for _ in samples]
    gain = min(target_peak, 0.99) / peak
    return [_clamp(s * gain, -0.99, 0.99) for s in samples]


def apply_envelope(
    samples: List[float],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    attack_s: float = 0.01,
    release_s: float = 0.04,
) -> List[float]:
    n = len(samples)
    if n == 0:
        return samples
    attack_n = min(n, max(1, int(attack_s * sample_rate)))
    release_n = min(n, max(1, int(release_s * sample_rate)))
    out = list(samples)
    for i in range(attack_n):
        out[i] *= i / attack_n
    for i in range(release_n):
        out[n - 1 - i] *= i / release_n
    return out


def mix_tracks(*tracks: Sequence[float]) -> List[float]:
    if not tracks:
        return []
    max_len = max(len(t) for t in tracks)
    mixed = [0.0] * max_len
    for tr in tracks:
        for i, v in enumerate(tr):
            mixed[i] += v
    return normalize_samples(mixed)


def concat_tracks(*tracks: Sequence[float]) -> List[float]:
    out: List[float] = []
    for tr in tracks:
        out.extend(tr)
    return out


def silence(duration_s: float, sample_rate: int = DEFAULT_SAMPLE_RATE) -> List[float]:
    return [0.0] * max(0, int(duration_s * sample_rate))


def sine_wave(
    freq_hz: float,
    duration_s: float,
    amplitude: float = 0.5,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> List[float]:
    n = max(1, int(duration_s * sample_rate))
    omega = 2.0 * math.pi * freq_hz / sample_rate
    return [amplitude * math.sin(omega * i) for i in range(n)]


def sawtooth_wave(
    freq_hz: float,
    duration_s: float,
    amplitude: float = 0.4,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> List[float]:
    n = max(1, int(duration_s * sample_rate))
    period = max(1.0, sample_rate / max(1.0, freq_hz))
    return [amplitude * (2.0 * ((i % period) / period) - 1.0) for i in range(n)]


def square_wave(
    freq_hz: float,
    duration_s: float,
    amplitude: float = 0.35,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> List[float]:
    n = max(1, int(duration_s * sample_rate))
    omega = 2.0 * math.pi * freq_hz / sample_rate
    return [amplitude if math.sin(omega * i) >= 0.0 else -amplitude for i in range(n)]


def chirp_wave(
    start_hz: float,
    end_hz: float,
    duration_s: float,
    amplitude: float = 0.5,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> List[float]:
    n = max(1, int(duration_s * sample_rate))
    out: List[float] = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = start_hz + (end_hz - start_hz) * t
        phase += 2.0 * math.pi * freq / sample_rate
        out.append(amplitude * math.sin(phase))
    return out


def white_noise(
    duration_s: float,
    amplitude: float = 0.4,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    seed: Optional[int] = 42,
) -> List[float]:
    rng = random.Random(seed)
    n = max(1, int(duration_s * sample_rate))
    return [amplitude * rng.uniform(-1.0, 1.0) for _ in range(n)]


def lowpass_filter(samples: Sequence[float], alpha: float = 0.15) -> List[float]:
    """Single-pole RC low-pass filter (0 < alpha <= 1)."""
    if not samples:
        return []
    a = max(0.01, min(1.0, alpha))
    out = [samples[0]]
    prev = samples[0]
    for s in samples[1:]:
        prev = prev + a * (s - prev)
        out.append(prev)
    return out


def samples_to_pcm_bytes(
    samples: Sequence[float],
    channels: int = 1,
    stereo_pan: float = 0.0,
) -> bytes:
    """Convert normalized float samples (-1..1) to 16-bit little-endian PCM bytes."""
    norm = normalize_samples(samples)
    if channels == 1:
        ints = [int(_clamp(s, -1.0, 1.0) * MAX_INT16) for s in norm]
        return struct.pack(f"<{len(ints)}h", *ints)
    if channels == 2:
        pan = _clamp(stereo_pan, -1.0, 1.0)
        left_gain = math.cos((pan + 1.0) * math.pi / 4.0)
        right_gain = math.sin((pan + 1.0) * math.pi / 4.0)
        interleaved: List[int] = []
        for s in norm:
            interleaved.append(int(_clamp(s * left_gain, -1.0, 1.0) * MAX_INT16))
            interleaved.append(int(_clamp(s * right_gain, -1.0, 1.0) * MAX_INT16))
        return struct.pack(f"<{len(interleaved)}h", *interleaved)
    raise ValueError("channels must be 1 (mono) or 2 (stereo)")


def samples_to_wav_bytes(
    samples: Sequence[float],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = 1,
    stereo_pan: float = 0.0,
) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples_to_pcm_bytes(samples, channels=channels, stereo_pan=stereo_pan))
    return buf.getvalue()


def write_wav_file(
    path: Union[str, Path],
    samples: Sequence[float],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = 1,
    stereo_pan: float = 0.0,
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(
        samples_to_wav_bytes(
            samples,
            sample_rate=sample_rate,
            channels=channels,
            stereo_pan=stereo_pan,
        )
    )
    return target


def validate_wav_file(path: Union[str, Path]) -> Tuple[bool, dict]:
    """Verify a WAV file has valid headers, non-empty frames, and zero clipping."""
    target = Path(path)
    with wave.open(str(target), "rb") as wf:
        nchannels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    if nframes <= 0 or sampwidth != 2 or framerate <= 0 or nchannels not in (1, 2):
        return False, {"frames": nframes, "sample_rate": framerate, "channels": nchannels}

    total_ints = len(raw) // 2
    values = struct.unpack(f"<{total_ints}h", raw)
    peak = max(abs(v) for v in values) if values else 0
    clipped = peak >= MAX_INT16
    return (not clipped), {
        "channels": nchannels,
        "sample_rate": framerate,
        "frames": nframes,
        "duration_s": round(nframes / framerate, 3),
        "peak_int16": peak,
        "clipped": clipped,
    }
