"""The lines a model finding flagged (:class:`FlaggedLines`), and whether a later diff changed them.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

Item = dict[str, Any]


@dataclass(frozen=True)
class FlaggedLines:
    """Lines ``first``..``last`` of ``path`` in the commit whose review raised the finding."""

    path: str
    first: int
    last: int

    #: Lines either side of the flagged range that count as its hunk.
    MARGIN = 2
    HUNK = re.compile(r"^@@ -(?P<start>\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")

    def touched_by(self, files: Sequence[Item]) -> bool | None:
        """Whether a compare's ``files`` (from the finding's commit to the head) changed the
        flagged lines: ``True`` when they did (or removed or renamed the file), ``False``
        when they did not, ``None`` when it cannot tell (the file's patch is missing, as for
        a very large diff)."""
        for item in files:
            if self.path not in (item.get("filename"), item.get("previous_filename")):
                continue
            if item.get("status") == "removed" or item.get("filename") != self.path:
                return True
            patch = item.get("patch")
            if patch is None:
                return None
            return self._patch_touches(patch)
        return False

    def _patch_touches(self, patch: str) -> bool:
        """Whether the unified ``patch`` removes, rewrites or inserts a line within the
        flagged range (and its margin); a finding with no line counts any change."""
        if self.last <= 0:
            return True
        low, high = self.first - self.MARGIN, self.last + self.MARGIN
        old = 0
        for line in patch.splitlines():
            hunk = self.HUNK.match(line)
            if hunk:
                old = int(hunk["start"]) or 1
            elif line.startswith("-"):
                if low <= old <= high:
                    return True
                old += 1
            elif line.startswith("+"):
                # Inserted between old lines ``old - 1`` and ``old``.
                if low <= old <= high + 1:
                    return True
            elif not line.startswith("\\"):
                old += 1
        return False
