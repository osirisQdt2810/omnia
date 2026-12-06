"""Tests for ``PngEncoder``: a valid PNG of exactly the given pixels, the same bytes every time.

Decoded here with the stdlib alone (the file is unfiltered, so its scanlines are the pixels
behind a zero byte), which is also proof that nothing beyond ``zlib`` is needed to read it.
"""

from __future__ import annotations

import struct
import zlib

import pytest

from scripts.dev.guide_shots.image import PNG_SIGNATURE, PngEncoder, PngHeader


def _chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    """``(type, data)`` of every chunk, checking each CRC on the way."""
    found, at = [], len(PNG_SIGNATURE)
    while at < len(data):
        (length,) = struct.unpack(">I", data[at : at + 4])
        kind, body = data[at + 4 : at + 8], data[at + 8 : at + 8 + length]
        (crc,) = struct.unpack(">I", data[at + 8 + length : at + 12 + length])
        assert crc == zlib.crc32(kind + body) & 0xFFFFFFFF, kind
        found.append((kind, body))
        at += 12 + length
    return found


def _pixels(width: int, height: int) -> bytes:
    return bytes(
        (x * 7 + y * 13 + c) % 256
        for y in range(height)
        for x in range(width)
        for c in range(3)
    )


class TestTheFile:
    def test_it_is_a_png_of_the_given_size(self):
        data = PngEncoder().encode(5, 3, _pixels(5, 3))

        assert data.startswith(PNG_SIGNATURE)
        assert PngHeader.read(data) == PngHeader(5, 3)
        assert [kind for kind, _ in _chunks(data)] == [b"IHDR", b"IDAT", b"IEND"]

    def test_the_header_says_8_bit_rgb_without_interlace(self):
        header = _chunks(PngEncoder().encode(2, 2, _pixels(2, 2)))[0][1]

        assert struct.unpack(">IIBBBBB", header) == (2, 2, 8, 2, 0, 0, 0)

    def test_the_rows_are_the_pixels_unfiltered(self):
        pixels = _pixels(4, 3)
        idat = _chunks(PngEncoder().encode(4, 3, pixels))[1][1]
        rows = zlib.decompress(idat)

        assert rows == b"".join(
            b"\x00" + pixels[y * 12 : y * 12 + 12] for y in range(3)
        )

    def test_a_padded_row_stride_is_skipped(self):
        width, height, stride = 3, 2, 12  # 9 bytes of pixels, 3 of padding per row
        padded = b"".join(
            _pixels(3, 2)[y * 9 : y * 9 + 9] + b"\xee" * 3 for y in range(height)
        )
        idat = _chunks(PngEncoder().encode(width, height, padded, stride))[1][1]

        assert b"\xee" not in zlib.decompress(idat)

    def test_the_same_pixels_give_the_same_bytes(self):
        pixels = _pixels(40, 30)

        assert PngEncoder().encode(40, 30, pixels) == PngEncoder().encode(
            40, 30, pixels
        )


class TestWhatItRefuses:
    def test_an_empty_image(self):
        with pytest.raises(ValueError, match="cannot encode"):
            PngEncoder().encode(0, 3, b"")

    def test_fewer_bytes_than_the_size(self):
        with pytest.raises(ValueError, match="fewer pixels"):
            PngEncoder().encode(4, 4, _pixels(4, 3))

    def test_a_stride_shorter_than_a_row(self):
        with pytest.raises(ValueError, match="cannot encode"):
            PngEncoder().encode(4, 1, _pixels(4, 1), stride=6)
