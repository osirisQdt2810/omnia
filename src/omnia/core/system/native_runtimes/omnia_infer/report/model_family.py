"""Models of one family, shown as one card of the Native runtimes model list (pure).

omnia-infer 0.7.3 names each model's ``family`` and its ``size_label`` within it: "Qwen3
Instruct" holds ``1.7B`` and ``4B``, "Whisper" holds ``tiny`` … ``large-v3-turbo``. Rather than
a run of near-identical cards, the page draws a family as ONE card with a size control; picking
a size swaps the card's details (weights, licence, state, chips, actions) for that variant's own
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.library_row.LibraryRow` payload.

A model from a server older than 0.7.3 has no family (the client reads it as ``""``): it is a
family of its own, so the page draws it exactly as before (no size control).

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from omnia.core.system.native_runtimes.omnia_infer.report.library_row import LibraryRow


@dataclass(frozen=True)
class ModelFamily:
    """One card: the rows of one family, smallest first.

    Args:
        name: The family as the server names it; ``""`` for a model with none.
        rows: Its models' rows, ordered by size (weights), smallest first.
    """

    name: str
    rows: tuple[LibraryRow, ...]

    @classmethod
    def group(cls, rows: Iterable[LibraryRow]) -> list[ModelFamily]:
        """``rows`` as families, in the order each family first appears; a row with no
        family is a family of its own."""
        found: dict[str, list[LibraryRow]] = {}
        for row in rows:
            found.setdefault(cls._key_of(row), []).append(row)
        return [
            cls(
                members[0].model.family,
                tuple(sorted(members, key=lambda row: row.model.size_mib)),
            )
            for members in found.values()
        ]

    @staticmethod
    def _key_of(row: LibraryRow) -> str:
        family = row.model.family
        return f"family:{family}" if family else f"model:{row.model.id}"

    # --- reading ----------------------------------------------------------------------------
    @property
    def key(self) -> str:
        """What the page remembers a picked size by: the family, or the lone model's id."""
        return self._key_of(self.rows[0])

    def default(self) -> LibraryRow:
        """The size a card opens on: a prepared one (the one in use first), else the
        recommended one, else the smallest."""
        prepared = [row for row in self.rows if row.prepared]
        if prepared:
            return next((row for row in prepared if row.in_use), prepared[0])
        return next((row for row in self.rows if row.recommended), self.rows[0])

    def title(self) -> str:
        """The card's name: the family's when it has sizes to pick, else the model's own."""
        if len(self.rows) > 1 and self.name:
            return self.name
        model = self.rows[0].model
        return str(model.name or model.id)

    def size_label(self, row: LibraryRow) -> str:
        """``row``'s size as its button says it (its name when the server gave none)."""
        return str(row.model.size_label or row.model.name or row.model.id)

    # --- the payload ------------------------------------------------------------------------
    def payload(self, pick_percent: int = -1) -> dict[str, Any]:
        """The card: its title, each size with its row's full payload, and the size it opens
        on. A card of one model has one variant and no size control."""
        return {
            "key": self.key,
            "title": self.title(),
            "variants": [
                {
                    "id": row.model.id,
                    "size_label": self.size_label(row) if len(self.rows) > 1 else "",
                    "row": row.payload(pick_percent),
                }
                for row in self.rows
            ],
            "default": self.default().model.id,
        }
