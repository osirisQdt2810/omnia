"""A minimal FLAC reader for the tests: the subset :class:`FlacEncoder` writes (fixed and
verbatim subframes, Rice partitions, mono 16-bit), each CRC checked."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.upload.flac import crc8, crc16


class _BitReader:
    def __init__(self, data: bytes, start: int) -> None:
        self.data, self.pos = data, start * 8

    def read(self, width: int) -> int:
        value = 0
        for _ in range(width):
            byte = self.data[self.pos >> 3]
            value = (value << 1) | ((byte >> (7 - (self.pos & 7))) & 1)
            self.pos += 1
        return value

    def signed(self, width: int) -> int:
        value = self.read(width)
        return value - (1 << width) if value & (1 << (width - 1)) else value

    def unary(self) -> int:
        count = 0
        while self.read(1) == 0:
            count += 1
        return count

    def align(self) -> int:
        self.pos = (self.pos + 7) & ~7
        return self.pos >> 3


def read_flac(data: bytes) -> tuple[int, int, list[int]]:
    """``(sample rate, total samples, samples)`` of a stream the encoder wrote."""
    assert data[:4] == b"fLaC"
    assert data[4] == 0x80 and int.from_bytes(data[5:8], "big") == 34
    info = int.from_bytes(data[18:26], "big")
    rate, channels, bits, total = (
        info >> 44,
        (info >> 41) & 7,
        (info >> 36) & 31,
        info & ((1 << 36) - 1),
    )
    assert (channels, bits) == (0, 15)
    pos, samples = 42, []
    while pos < len(data):
        start = pos
        reader = _BitReader(data, pos)
        assert reader.read(16) == 0xFFF8
        size_code, _rate_code = reader.read(4), reader.read(4)
        assert reader.read(8) == 0b00001000
        first = reader.read(8)
        extra = (
            0
            if first < 0x80
            else (2 if first >= 0xF0 else 1 if first >= 0xE0 else 0) + 1
        )
        reader.read(8 * extra)
        size = 4096 if size_code == 0b1100 else reader.read(16) + 1
        header_end = reader.pos >> 3
        assert reader.read(8) == crc8(data[start:header_end])
        assert reader.read(1) == 0
        kind = reader.read(6)
        assert reader.read(1) == 0
        block: list[int] = []
        if kind == 0b000001:
            block = [reader.signed(16) for _ in range(size)]
        else:
            order = kind & 0b111
            assert kind >> 3 == 0b001
            block = [reader.signed(16) for _ in range(order)]
            assert reader.read(2) == 0 and reader.read(4) == 0
            rice = reader.read(4)
            residual = []
            for _ in range(size - order):
                folded = (reader.unary() << rice) | reader.read(rice)
                residual.append(folded >> 1 if not folded & 1 else -((folded + 1) >> 1))
            coefficients = _PREDICTORS[order]
            for value in residual:
                block.append(
                    value + sum(c * block[-1 - i] for i, c in enumerate(coefficients))
                )
        end = reader.align()
        assert int.from_bytes(data[end : end + 2], "big") == crc16(data[start:end])
        pos = end + 2
        samples.extend(block)
    assert len(samples) == total
    return rate, total, samples


#: The fixed predictors: each order's coefficients on the samples before, newest first.
_PREDICTORS = {0: (), 1: (1,), 2: (2, -1), 3: (3, -3, 1), 4: (4, -6, 4, -1)}
