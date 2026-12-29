"""Unit tests for sound_gen pure-Python procedural audio generator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from sound_gen import (
    DEFAULT_SAMPLE_RATE,
    PRESETS,
    generate_all_presets,
    generate_preset_wav,
    normalize_samples,
    samples_to_wav_bytes,
    sine_wave,
    validate_wav_file,
    write_wav_file,
)


class TestSoundGen:
    def test_normalize_prevents_clipping(self) -> None:
        loud = [2.5, -3.0, 1.0, 0.0]
        norm = normalize_samples(loud, target_peak=0.88)
        assert max(abs(x) for x in norm) <= 0.89
        assert normalize_samples([0.0, 0.0]) == [0.0, 0.0]

    def test_stereo_wav_generation_and_validation(self, tmp_path: Path) -> None:
        samples = sine_wave(440.0, duration_s=0.3, amplitude=0.6)
        raw = samples_to_wav_bytes(samples, sample_rate=DEFAULT_SAMPLE_RATE, channels=2, stereo_pan=0.25)
        assert raw[:4] == b"RIFF"

        wav_path = write_wav_file(tmp_path / "stereo_test.wav", samples, channels=2, stereo_pan=-0.2)
        ok, info = validate_wav_file(wav_path)
        assert ok is True
        assert info["channels"] == 2
        assert info["frames"] > 0
        assert info["clipped"] is False

    def test_all_presets_generate_valid_non_clipping_wavs(self, tmp_path: Path) -> None:
        manifest = generate_all_presets(tmp_path, sample_rate=DEFAULT_SAMPLE_RATE, channels=1, write_manifest=True)
        assert set(manifest.keys()) == set(PRESETS.keys())

        manifest_file = tmp_path / "sound_manifest.json"
        assert manifest_file.exists()
        loaded_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        assert len(loaded_manifest) == len(PRESETS)

        for name, meta in loaded_manifest.items():
            wav_path = tmp_path / meta["file"]
            assert wav_path.exists(), f"Missing wav for preset {name}"
            ok, info = validate_wav_file(wav_path)
            assert ok is True, f"Preset {name} failed validation: {info}"
            assert info["frames"] > 0
            assert info["sample_rate"] == DEFAULT_SAMPLE_RATE
            assert info["clipped"] is False

    def test_unknown_preset_raises(self, tmp_path: Path) -> None:
        with pytest.raises(KeyError):
            generate_preset_wav("laser_cat_explosion", tmp_path)
