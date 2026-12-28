"""How long a sound file plays (:func:`clip_ms`), read from its own headers: WAV and MP3.

Pure: stdlib only, no decoder. Any other format, or a file that cannot be read, has no length.
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Optional

#: Kilobits a second of a Layer III frame by its index: MPEG 1, then MPEG 2 and 2.5.
_KBPS_1 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
_KBPS_2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
#: Samples a second by its index, by version bits (3: MPEG 1, 2: MPEG 2, 0: MPEG 2.5).
_RATES = {
    3: (44100, 48000, 32000),
    2: (22050, 24000, 16000),
    0: (11025, 12000, 8000),
}


def clip_ms(path: Path) -> Optional[int]:
    """How many milliseconds the sound file ``path`` plays (None: it cannot be told)."""
    try:
        if path.suffix.lower() == ".wav":
            with wave.open(str(path), "rb") as clip:
                return round(clip.getnframes() * 1000 / clip.getframerate())
        if path.suffix.lower() == ".mp3":
            return _mp3_ms(path.read_bytes())
    except (OSError, EOFError, wave.Error, ZeroDivisionError):
        return None
    return None


def _mp3_ms(data: bytes) -> Optional[int]:
    """The frames of ``data`` added up, one by one (a variable bit rate changes at any)."""
    at, seconds = _after_tag(data), 0.0
    while at + 4 <= len(data):
        size, length = _frame(data[at : at + 4])
        if not size:
            at += 1  # not a frame: look for the next one
            continue
        seconds += length
        at += size
    return round(seconds * 1000) or None


def _after_tag(data: bytes) -> int:
    """Where the sound begins, after an ID3v2 tag."""
    if data[:3] != b"ID3" or len(data) < 10:
        return 0
    a, b, c, d = data[6:10]
    return 10 + (a << 21 | b << 14 | c << 7 | d)


def _frame(head: bytes) -> tuple[int, float]:
    """The bytes and the seconds of the Layer III frame ``head`` starts (0: it starts none)."""
    version, layer = head[1] >> 3 & 3, head[1] >> 1 & 3
    bits, rate = head[2] >> 4, head[2] >> 2 & 3
    if head[0] != 0xFF or head[1] < 0xE0 or version == 1 or layer != 1:
        return 0, 0.0
    if bits in (0, 15) or rate == 3:
        return 0, 0.0
    samples = 1152 if version == 3 else 576
    kbps = (_KBPS_1 if version == 3 else _KBPS_2)[bits]
    hertz = _RATES[version][rate]
    size = samples // 8 * kbps * 1000 // hertz + (head[2] >> 1 & 1)
    return size, samples / hertz
