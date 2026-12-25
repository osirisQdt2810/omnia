"""The size budget every guide picture keeps (:class:`ImageBudget`).

Guide pictures ship inside the ``.ankiaddon``, and every reader downloads them, so each one has
a ceiling: 100 KB and 960 px wide (the guide pane is about 700 px wide; anything wider is
scaled down there anyway), and all of them together stay under 15 MB. The harness checks each
picture as it writes it, and the suite checks every published one, so a re-shot that grew past
the budget fails in CI rather than in the package.

Reads only the PNG header (stdlib ``struct``): no image library is needed to know a size.
"""

from __future__ import annotations

import struct
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

#: The eight bytes every PNG file starts with.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class PngHeader:
    """A PNG's pixel size, read from its ``IHDR`` chunk."""

    width: int
    height: int

    @classmethod
    def read(cls, data: bytes) -> PngHeader:
        """The size of the PNG ``data`` starts with.

        Raises:
            ValueError: ``data`` is not a PNG.
        """
        # Signature (8), then the IHDR chunk: length (4), type (4), width (4), height (4).
        if (
            len(data) < 24
            or not data.startswith(PNG_SIGNATURE)
            or data[12:16] != b"IHDR"
        ):
            raise ValueError("not a PNG file")
        width, height = struct.unpack(">II", data[16:24])
        return cls(width, height)


@dataclass(frozen=True)
class ImageBudget:
    """The ceilings, and the check against them.

    Attributes:
        max_bytes: The largest one picture may be.
        max_width: The widest one picture may be, in pixels.
        max_total: The most all published pictures may weigh together.
    """

    max_bytes: int = 100_000
    max_width: int = 960
    max_total: int = 15_000_000

    def problems(self, name: str, data: bytes) -> list[str]:
        """What is wrong with picture ``name`` (empty when it is within the budget)."""
        try:
            header = PngHeader.read(data)
        except ValueError:
            return [f"{name}: not a PNG"]
        found = []
        if len(data) > self.max_bytes:
            found.append(f"{name}: {len(data):,} bytes, over {self.max_bytes:,}")
        if header.width > self.max_width:
            found.append(f"{name}: {header.width} px wide, over {self.max_width}")
        return found

    def check_files(self, files: Iterable[Path]) -> list[str]:
        """Every problem of ``files``, each picture's and their total's."""
        found: list[str] = []
        total = 0
        for path in files:
            data = path.read_bytes()
            total += len(data)
            found += self.problems(path.as_posix(), data)
        if total > self.max_total:
            found.append(f"all pictures: {total:,} bytes, over {self.max_total:,}")
        return found
