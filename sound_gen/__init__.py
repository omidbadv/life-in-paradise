"""Public API for pure-Python procedural sound generation."""

from .presets import PRESETS, generate_all_presets, generate_preset_wav
from .synth import (
    DEFAULT_SAMPLE_RATE,
    apply_envelope,
    chirp_wave,
    concat_tracks,
    lowpass_filter,
    mix_tracks,
    normalize_samples,
    samples_to_pcm_bytes,
    samples_to_wav_bytes,
    sawtooth_wave,
    silence,
    sine_wave,
    square_wave,
    validate_wav_file,
    white_noise,
    write_wav_file,
)

__all__ = [
    "DEFAULT_SAMPLE_RATE",
    "PRESETS",
    "apply_envelope",
    "chirp_wave",
    "concat_tracks",
    "generate_all_presets",
    "generate_preset_wav",
    "lowpass_filter",
    "mix_tracks",
    "normalize_samples",
    "samples_to_pcm_bytes",
    "samples_to_wav_bytes",
    "sawtooth_wave",
    "silence",
    "sine_wave",
    "square_wave",
    "validate_wav_file",
    "white_noise",
    "write_wav_file",
]
