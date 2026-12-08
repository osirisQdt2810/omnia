"""Models of one family, shown as one card of the Native runtimes model list (pure).

omnia-infer 0.7.3 names each model's ``family`` and its ``size_label`` within it: "Qwen3
Instruct" holds ``1.7B`` and ``4B``, "Whisper" holds ``tiny`` … ``large-v3-turbo``. Rather than
a run of near-identical cards, the page draws a family as ONE card with a size control.

A runtime is its ENGINE's (omnia-infer 0.7.5), shared by every size on it in a mode: Prepare,
Update, Retry, Cancel and Remove act on the FAMILY, once per mode (:meth:`ModelFamily.runtime`),
and the size control only swaps the weights' details (size, downloaded or what a pick fetches).
The server names no engine (D6), but sizes on one engine always report the same runtime state
and size for a mode; a mode where the sizes differ is on different engines (a ``[backends]``
choice), so its actions stay with each size (:meth:`ModelFamily.size_runtime`).

A model from a server older than 0.7.3 has no family (the client reads it as ``""``): it is a
family of its own, so the page draws it exactly as before (no size control).

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.system.native_runtimes.omnia_infer.report.library_row import (
    MODES,
    LibraryRow,
)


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
        """The size a card opens on: the one in use, else a prepared one with its weights
        downloaded, else a prepared one, else one with its weights downloaded, else the
        recommended one, else the smallest."""
        for wanted in (
            lambda row: row.in_use,
            lambda row: row.prepared and row.weights == "present",
            lambda row: row.prepared,
            lambda row: row.weights == "present",
            lambda row: row.recommended,
        ):
            found = next((row for row in self.rows if wanted(row)), None)
            if found is not None:
                return found
        return self.rows[0]

    # --- the runtime ------------------------------------------------------------------------
    def shared_modes(self) -> tuple[str, ...]:
        """The modes every size shares one runtime in: each size with a chip there reports
        the same runtime state and size (see the module docstring)."""
        return tuple(
            mode
            for mode in MODES
            if len(
                {
                    (state.env, state.env_mib)
                    for row in self.rows
                    for chip, state in row.chips()
                    if chip == mode
                }
            )
            <= 1
        )

    def runtime(self) -> Optional[LibraryRow]:
        """The family's runtime in its shared modes, read through the size that can run
        the most of them (the default first); every size's Prepare and Remove jobs count.
        None when no size has a chip in a shared mode."""
        modes = self.shared_modes()
        default = self.default()
        candidates = [default] + [row for row in self.rows if row is not default]
        base = max(candidates, key=lambda row: self._runnable(row, modes))
        if not any(m in modes for m, _ in base.chips()):
            return None
        return dataclasses.replace(
            base,
            modes=modes,
            family_ids=frozenset(row.model.id for row in self.rows),
            in_use=any(row.in_use for row in self.rows),
            pending=any(row.pending for row in self.rows),
        )

    def size_runtime(self, row: LibraryRow) -> Optional[LibraryRow]:
        """``row``'s own runtime in the modes its sizes do NOT share, or None (the usual
        case: every mode is the family's)."""
        modes = tuple(m for m in MODES if m not in self.shared_modes())
        if not any(m in modes for m, _ in row.chips()):
            return None
        return dataclasses.replace(row, modes=modes)

    @staticmethod
    def _runnable(row: LibraryRow, modes: tuple[str, ...]) -> int:
        return sum(
            1
            for mode, state in row.chips()
            if mode in modes and state.availability == "available"
        )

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
        """The card: its title, the family's runtime (state, job and actions per shared
        mode), each size with its own details (and its own runtime in a mode the sizes do
        not share), and the size it opens on. A card of one model has no size control.
        """
        runtime = self.runtime()
        variants = []
        for row in self.rows:
            own = self.size_runtime(row)
            variants.append(
                {
                    "id": row.model.id,
                    "size_label": self.size_label(row) if len(self.rows) > 1 else "",
                    "row": row.size_payload(pick_percent),
                    "runtime": own.runtime_payload() if own is not None else None,
                }
            )
        return {
            "key": self.key,
            "title": self.title(),
            "runtime": runtime.runtime_payload() if runtime is not None else None,
            "variants": variants,
            "default": self.default().model.id,
        }
