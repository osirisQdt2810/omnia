"""Writes a screenshot as the smallest plain PNG the stdlib can make (:class:`PngEncoder`).

Measured on this harness's own pictures, a settings pane or a reviewer screen compresses about
25 % smaller with NO per-row PNG filter and zlib at level 9 than Qt's PNG writer manages with
its adaptive filters: an interface is mostly flat colour and repeated rows, which deflate's
matching finds by itself, and a filter that turns them into differences only hides the repeats.
Writing the file here also makes its bytes depend on the pixels alone, not on the libpng a given
Anki build bundles: the same interface gives the same file on every machine.

A picture of at most 256 colours (a form, a dialog) is written with a palette: the same pixels, a
byte each instead of three, a third to a half smaller.

Pure: stdlib only (``zlib``, ``struct``).
"""

from __future__ import annotations

import struct
import zlib

from scripts.dev.guide_shots.image.budget import PNG_SIGNATURE

#: IHDR: 8 bits per channel, colour type 2 (RGB) or 3 (a palette), deflate, adaptive filtering, no
#: interlace.
_BIT_DEPTH, _RGB, _PALETTE, _DEFLATE, _FILTERING, _NO_INTERLACE = 8, 2, 3, 0, 0, 0
#: The most colours a palette holds.
_COLOURS = 256
#: Each row's filter byte: 0, no filter.
_NO_FILTER = b"\x00"


class PngEncoder:
    """Encodes 24-bit RGB pixels as a PNG file."""

    def encode(self, width: int, height: int, rgb: bytes, stride: int = 0) -> bytes:
        """The PNG of ``height`` rows of ``width`` RGB pixels.

        Args:
            width: Pixels per row.
            height: Rows.
            rgb: The pixels, row after row, three bytes each.
            stride: Bytes from one row's start to the next (a Qt image pads its rows);
                ``0``: exactly ``3 * width``.

        Raises:
            ValueError: A zero size, or fewer bytes than the size needs.
        """
        row = 3 * width
        stride = stride or row
        if width <= 0 or height <= 0 or stride < row:
            raise ValueError(f"cannot encode a {width}x{height} image")
        if len(rgb) < stride * (height - 1) + row:
            raise ValueError("fewer pixels than the image size needs")
        rows = [bytes(rgb[y * stride : y * stride + row]) for y in range(height)]
        palette = self._palette(rows)
        if palette:
            index = {colour: bytes((at,)) for at, colour in enumerate(palette)}
            rows = [b"".join([index[c] for c in self._colours(r)]) for r in rows]
        scanlines = b"".join(_NO_FILTER + line for line in rows)
        packer = zlib.compressobj(9, zlib.DEFLATED, zlib.MAX_WBITS, 9)
        idat = packer.compress(scanlines) + packer.flush()
        header = struct.pack(
            ">IIBBBBB",
            width,
            height,
            _BIT_DEPTH,
            _PALETTE if palette else _RGB,
            _DEFLATE,
            _FILTERING,
            _NO_INTERLACE,
        )
        return (
            PNG_SIGNATURE
            + self._chunk(b"IHDR", header)
            + (self._chunk(b"PLTE", b"".join(palette)) if palette else b"")
            + self._chunk(b"IDAT", idat)
            + self._chunk(b"IEND", b"")
        )

    @staticmethod
    def _colours(row: bytes) -> list[bytes]:
        """The pixels of ``row``, three bytes each."""
        return [row[at : at + 3] for at in range(0, len(row), 3)]

    @classmethod
    def _palette(cls, rows: list[bytes]) -> list[bytes]:
        """The colours of ``rows`` in order, or none: there are too many for a palette."""
        found: set[bytes] = set()
        for row in rows:
            found.update(cls._colours(row))
            if len(found) > _COLOURS:
                return []
        return sorted(found)

    @staticmethod
    def _chunk(kind: bytes, data: bytes) -> bytes:
        """One chunk: length, type, data, and the CRC of type and data."""
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)
