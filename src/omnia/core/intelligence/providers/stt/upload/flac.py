"""16-bit mono PCM as FLAC, lossless, in pure Python (:class:`FlacEncoder`).

A spoken take is uploaded to a speech model as it was recorded, and speech compresses: FLAC
keeps every sample and sends about half the bytes of a WAV file, which matters on a slow link
(every Whisper server, omnia-infer, OpenAI and Groq decode it). The encoder uses only what the
format calls *fixed* predictors (orders 0-4) with one Rice parameter per block, the simplest
subset every decoder reads; a block that would not get smaller is stored verbatim.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import struct
from collections.abc import Sequence
from itertools import pairwise

#: Samples per frame (FLAC's own default block size).
BLOCK = 4096
#: The bits of one sample: 16-bit PCM only.
BITS = 16
#: A frame header's sample-rate code for the rates it can name; any other rate is read from
#: the stream's STREAMINFO (code 0).
_RATE_CODES = {
    8000: 4,
    16000: 5,
    22050: 6,
    24000: 7,
    32000: 8,
    44100: 9,
    48000: 10,
    96000: 11,
}
#: The largest Rice parameter a 4-bit field holds (15 is the escape code, never written).
_MAX_RICE = 14
#: The highest fixed predictor order the format defines.
_MAX_ORDER = 4


def _crc8_table() -> tuple[int, ...]:
    table = []
    for byte in range(256):
        crc = byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
        table.append(crc)
    return tuple(table)


def _crc16_table() -> tuple[int, ...]:
    table = []
    for byte in range(256):
        crc = byte << 8
        for _ in range(8):
            crc = (
                ((crc << 1) ^ 0x8005) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
            )
        table.append(crc)
    return tuple(table)


_CRC8 = _crc8_table()
_CRC16 = _crc16_table()


def crc8(data: bytes) -> int:
    """FLAC's frame-header CRC-8 (polynomial x^8 + x^2 + x + 1, initial 0)."""
    crc = 0
    for byte in data:
        crc = _CRC8[crc ^ byte]
    return crc


def crc16(data: bytes) -> int:
    """FLAC's frame CRC-16 (polynomial x^16 + x^15 + x^2 + 1, initial 0)."""
    crc = 0
    table = _CRC16
    for byte in data:
        crc = ((crc << 8) & 0xFFFF) ^ table[(crc >> 8) ^ byte]
    return crc


class _Bits:
    """An MSB-first bit writer, flushed to bytes as it goes so the integer stays small."""

    def __init__(self) -> None:
        self._out = bytearray()
        self._acc = 0
        self._count = 0

    def write(self, value: int, width: int) -> None:
        self._acc = (self._acc << width) | value
        self._count += width
        if self._count >= 256:
            self._flush()

    def _flush(self) -> None:
        rest = self._count & 7
        whole = self._count - rest
        if whole:
            self._out += (self._acc >> rest).to_bytes(whole // 8, "big")
            self._acc &= (1 << rest) - 1
            self._count = rest

    def to_bytes(self) -> bytes:
        """What was written, zero-padded to a whole byte."""
        pad = -self._count & 7
        if pad:
            self.write(0, pad)
        self._flush()
        return bytes(self._out)


class FlacEncoder:
    """Encodes 16-bit mono samples at ``sample_rate`` as a FLAC stream.

    Args:
        sample_rate: The samples' rate in Hz (1 to 655350).
    """

    def __init__(self, sample_rate: int) -> None:
        if not 0 < sample_rate < 1 << 20:
            raise ValueError(f"FLAC cannot hold a sample rate of {sample_rate} Hz")
        self.sample_rate = sample_rate

    def encode(self, samples: Sequence[int]) -> bytes:
        """``samples`` (each within -32768..32767) as the bytes of a ``.flac`` file."""
        out = bytearray(b"fLaC")
        out += self._stream_info(len(samples))
        for number, start in enumerate(range(0, len(samples), BLOCK)):
            out += self._frame(number, list(samples[start : start + BLOCK]))
        return bytes(out)

    def _stream_info(self, total: int) -> bytes:
        """The one metadata block: STREAMINFO, marked last (no MD5: all zeros, "unknown")."""
        body = struct.pack(">HH", BLOCK, BLOCK) + b"\x00" * 6
        packed = (
            (self.sample_rate << 44)
            | (0 << 41)
            | ((BITS - 1) << 36)
            | (total & ((1 << 36) - 1))
        )
        body += packed.to_bytes(8, "big") + b"\x00" * 16
        return bytes([0x80 | 0]) + len(body).to_bytes(3, "big") + body

    def _frame(self, number: int, block: list[int]) -> bytes:
        header = self._frame_header(number, len(block))
        bits = _Bits()
        self._subframe(bits, block)
        frame = header + bits.to_bytes()
        return frame + crc16(frame).to_bytes(2, "big")

    def _frame_header(self, number: int, size: int) -> bytes:
        size_code = 0b1100 if size == BLOCK else 0b0111
        rate_code = _RATE_CODES.get(self.sample_rate, 0)
        # Sync, fixed block size; then size and rate codes; mono; 16 bits per sample.
        head = bytearray(
            [0xFF, 0xF8, (size_code << 4) | rate_code, (0b0000 << 4) | (0b100 << 1)]
        )
        head += _utf8_number(number)
        if size_code == 0b0111:
            head += (size - 1).to_bytes(2, "big")
        return bytes(head) + bytes([crc8(bytes(head))])

    @staticmethod
    def _subframe(bits: _Bits, block: list[int]) -> None:
        """The block's best fixed-predictor subframe, or a verbatim one when that is smaller."""
        order, residual = _best_order(block)
        rice, cost = _best_rice(residual)
        # Header bits, warm-up samples and the residual's two fields, then the codes.
        fixed_bits = 8 + order * BITS + 6 + 4 + cost
        if len(block) <= order or fixed_bits >= 8 + BITS * len(block):
            bits.write(0b00000010, 8)  # VERBATIM
            for sample in block:
                bits.write(sample & 0xFFFF, BITS)
            return
        bits.write((0b001000 | order) << 1, 8)  # FIXED, this order, no wasted bits
        for sample in block[:order]:
            bits.write(sample & 0xFFFF, BITS)
        bits.write(0b00, 2)  # Rice coding with 4-bit parameters
        bits.write(0, 4)  # partition order 0: one partition
        bits.write(rice, 4)
        write = bits.write
        mask = (1 << rice) - 1
        for value in residual:
            folded = value << 1 if value >= 0 else ((-value) << 1) - 1
            write((1 << rice) | (folded & mask), (folded >> rice) + 1 + rice)


def _utf8_number(number: int) -> bytes:
    """A frame number in FLAC's UTF-8-like coding (up to 36 bits)."""
    if number < 0x80:
        return bytes([number])
    if number < 0x800:
        return bytes([0xC0 | (number >> 6), 0x80 | (number & 0x3F)])
    if number < 0x10000:
        return bytes(
            [
                0xE0 | (number >> 12),
                0x80 | ((number >> 6) & 0x3F),
                0x80 | (number & 0x3F),
            ]
        )
    if number < 0x200000:
        return bytes(
            [
                0xF0 | (number >> 18),
                0x80 | ((number >> 12) & 0x3F),
                0x80 | ((number >> 6) & 0x3F),
                0x80 | (number & 0x3F),
            ]
        )
    raise ValueError("a take this long is not uploaded as FLAC")


def _best_order(block: list[int]) -> tuple[int, list[int]]:
    """The fixed predictor order (0-4) whose residual is smallest, and that residual.

    The residual of order ``n`` is the block's ``n``-th difference, from its ``n``-th sample on.
    """
    best_order, best = 0, block
    best_sum = sum(map(abs, block))
    current = block
    for order in range(1, min(_MAX_ORDER, len(block) - 1) + 1):
        current = [b - a for a, b in pairwise(current)]
        total = sum(map(abs, current))
        if total < best_sum:
            best_order, best, best_sum = order, current, total
    return best_order, best


def _best_rice(residual: list[int]) -> tuple[int, int]:
    """The Rice parameter that codes ``residual`` in the fewest bits, and those bits."""
    if not residual:
        return 0, 0
    folded = [v << 1 if v >= 0 else ((-v) << 1) - 1 for v in residual]
    mean = sum(folded) / len(folded)
    guess = max(0, min(_MAX_RICE, int(mean).bit_length() - 1))
    best_rice, best_cost = guess, -1
    for rice in range(max(0, guess - 1), min(_MAX_RICE, guess + 1) + 1):
        cost = sum(value >> rice for value in folded) + len(folded) * (rice + 1)
        if best_cost < 0 or cost < best_cost:
            best_rice, best_cost = rice, cost
    return best_rice, best_cost
