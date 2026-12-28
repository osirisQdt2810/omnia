"""How long a clip plays, read from its headers: WAV, MP3 with a constant and a variable bit rate and
a tag, and nothing for what cannot be read."""

from __future__ import annotations

import wave

import pytest

from omnia.core.intelligence.speech.audio.clip_length import clip_ms


def _frame(bits: int) -> bytes:
    """One MPEG 2 Layer III frame at 24 kHz (24 ms): ``bits`` is its bit rate's index."""
    kbps = {4: 32, 8: 64}[bits]
    size = 72 * kbps * 1000 // 24000
    return bytes([0xFF, 0xF3, bits << 4 | 1 << 2, 0]) + b"\0" * (size - 4)


def test_a_wav(tmp_path):
    path = tmp_path / "a.wav"
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(16000)
        clip.writeframes(b"\0\0" * 4000)

    assert clip_ms(path) == 250


def test_an_mp3_of_any_bit_rate_after_its_tag(tmp_path):
    path = tmp_path / "a.mp3"
    tag = b"ID3\x04\0\0" + bytes([0, 0, 1, 2]) + b"\xff" * 130
    path.write_bytes(tag + _frame(4) * 25 + _frame(8) * 25)

    assert clip_ms(path) == 1200


@pytest.mark.parametrize(
    ("name", "data"),
    [("a.mp3", b"no sound"), ("a.wav", b"no sound"), ("a.ogg", b"OggS")],
)
def test_what_cannot_be_read_has_no_length(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)

    assert clip_ms(path) is None
    assert clip_ms(tmp_path / "missing.mp3") is None
