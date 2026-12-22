"""Procedural, nonverbal character voice synthesis for DSFGDL.

Creates short WAV clips from message length and punctuation. No words are
spoken and no external TTS service or dependency is used.
"""
from __future__ import annotations

import base64
import io
import math
import struct
import wave
from typing import Any

SAMPLE_RATE = 22050
MAX_TEXT_LENGTH = 1000
PROFILES = {
    "designer": {
        "base_hz": 310.0,
        "harmonics": (1.0, 0.48, 0.24, 0.10),
        "formants": (1.0, 0.72, 0.34),
        "syllables": ("ba", "mi", "ya", "la", "da"),
    },
    "critic": {
        "base_hz": 185.0,
        "harmonics": (1.0, 0.30, 0.48, 0.20),
        "formants": (0.48, 1.0, 0.66),
        "syllables": ("du", "no", "hm", "ga", "bo"),
    },
}


def _syllable_count(text: str) -> int:
    words = [word for word in text.split() if any(ch.isalnum() for ch in word)]
    if not words:
        return 1
    count = 0
    for word in words:
        letters = [ch.lower() for ch in word if ch.isalpha()]
        vowels = sum(ch in "aeiouyаеёиоуыэюя" for ch in letters)
        count += max(1, min(5, vowels or (len(letters) + 2) // 4))
    return max(1, min(90, count))


def synthesize_voice(character: str, text: str, volume: float = 0.55) -> dict[str, Any]:
    """Return base64 WAV data for a short gibberish-style character voice."""
    if character not in PROFILES:
        raise ValueError("character must be 'designer' or 'critic'.")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string.")
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"text must be at most {MAX_TEXT_LENGTH} characters.")
    if isinstance(volume, bool) or not isinstance(volume, (int, float)) or not 0 <= volume <= 1:
        raise ValueError("volume must be between 0 and 1.")

    profile = PROFILES[character]
    count = _syllable_count(text)
    syllable_seconds = 0.105
    gap_seconds = 0.018
    samples_per = int(SAMPLE_RATE * syllable_seconds)
    gap_samples = int(SAMPLE_RATE * gap_seconds)
    total_samples = count * samples_per + max(0, count - 1) * gap_samples
    pcm = bytearray()

    for index in range(count):
        pitch_step = (index % 4) - 1.5
        fundamental = profile["base_hz"] * (2 ** (pitch_step / 18))
        for sample_index in range(samples_per):
            t = sample_index / SAMPLE_RATE
            phase = sample_index / max(1, samples_per - 1)
            attack = min(1.0, phase * 12)
            release = min(1.0, (1.0 - phase) * 9)
            envelope = max(0.0, min(attack, release))
            wobble = 1.0 + 0.025 * math.sin(2 * math.pi * 5.2 * t)
            value = 0.0
            for harmonic, weight in enumerate(profile["harmonics"], start=1):
                formant = profile["formants"][(harmonic - 1) % len(profile["formants"])]
                value += weight * formant * math.sin(
                    2 * math.pi * fundamental * harmonic * wobble * t
                )
            value = value / 1.9 * envelope * float(volume) * 0.72
            pcm.extend(struct.pack("<h", int(max(-1.0, min(1.0, value)) * 32767)))
        if index < count - 1:
            pcm.extend(b"\x00\x00" * gap_samples)

    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(bytes(pcm))

    return {
        "character": character,
        "audio_base64": base64.b64encode(output.getvalue()).decode("ascii"),
        "mime": "audio/wav",
        "sample_rate": SAMPLE_RATE,
        "duration_ms": round(total_samples * 1000 / SAMPLE_RATE),
        "syllables": count,
    }
