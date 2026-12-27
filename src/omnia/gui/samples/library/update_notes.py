"""What an update brings, said briefly before the learner presses Update (:class:`UpdateNotes`).

The entries of the sample's changelog newer than the installed version, and one fixed line on
what an update keeps. Shown in the sample's pane (:meth:`UpdateNotes.payload`), in the Update
confirmation (:meth:`UpdateNotes.lines`) and, as its newest bullet, on the sample's row of the
Samples pane (:attr:`UpdateNotes.headline`).

Pure: no ``aqt`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, t, tr
from omnia.plugins.samples.library.catalog import SampleChange

#: What every update keeps: said wherever its changes are.
REASSURANCE = Text(
    "Update replaces the card templates and styling. Your notes, cards, review history and "
    "your field/model choices stay; missing fields are added; Undo in Anki's Edit menu takes "
    "it back.",
    "Cập nhật thay card template và giao diện. Note, thẻ, lịch sử ôn và các lựa chọn "
    "field/model của bạn được giữ; field còn thiếu được thêm vào; Undo trong menu Edit của "
    "Anki hoàn tác lại.",
)

#: Said in the pane when the update changes the note type's fields or card types (the
#: confirmation's plan says it).
FULL_SYNC = Text(
    "This update changes the note type's fields or card types, so your next AnkiWeb sync asks "
    "for a one-way (full) sync once.",
    "Bản cập nhật này thay đổi field hoặc loại thẻ của note type, nên lần đồng bộ AnkiWeb tới "
    "sẽ hỏi đồng bộ một chiều (toàn bộ) một lần.",
)


@dataclass(frozen=True)
class UpdateNotes:
    """The changes since the installed version, newest first, and what the update keeps.

    Attributes:
        changes: The changelog entries newer than the installed version, newest first.
        adds_structure: Whether the update adds, renames or removes a field, or adds a card
            type.
    """

    #: The entries listed in full, in the pane and in the confirmation, which must keep its
    #: buttons on a small screen; older ones are counted on one line.
    SHOWN = 3

    changes: tuple[SampleChange, ...]
    adds_structure: bool = False

    @property
    def headline(self) -> str:
        """The newest change's first bullet, as one line (``""`` when there is none)."""
        if not self.changes:
            return ""
        newest = self.changes[0]
        return t(
            "New in {version}: {note}",
            "Mới ở {version}: {note}",
            version=newest.version,
            note=newest.notes[0],
        )

    @property
    def _older(self) -> str:
        """The line that counts the entries left out (``""`` when none is)."""
        hidden = len(self.changes) - self.SHOWN
        if hidden <= 0:
            return ""
        return t(
            "…and {count} earlier update(s).",
            "…và {count} bản cập nhật trước đó.",
            count=hidden,
        )

    def payload(self) -> dict[str, Any]:
        """What the pane's "What's new" block draws.

        Returns:
            ``{"title", "entries": [{"version", "notes"}], "more", "reassure": [lines]}``;
            ``more`` counts the entries left out (``""`` when none is).
        """
        return {
            "title": t("What's new", "Có gì mới"),
            "entries": [
                {
                    "version": t(
                        "Version {version}", "Phiên bản {version}", version=c.version
                    ),
                    "notes": [tr(note) for note in c.notes],
                }
                for c in self.changes[: self.SHOWN]
            ],
            "more": self._older,
            "reassure": [tr(REASSURANCE)]
            + ([tr(FULL_SYNC)] if self.adds_structure else []),
        }

    def lines(self) -> list[str]:
        """The confirmation's opening lines: the newest changes, then what the update keeps.

        The full-sync line is left to the install plan, which states it itself.
        """
        lines = [t("What's new:", "Có gì mới:")] if self.changes else []
        for change in self.changes[: self.SHOWN]:
            lines.append(change.version)
            lines.extend(f"• {tr(note)}" for note in change.notes)
        return [*lines, *filter(None, [self._older]), tr(REASSURANCE)]
