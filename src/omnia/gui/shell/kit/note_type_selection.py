"""Which note types a settings dialog has chosen, and which it can still offer — Qt-free.

The settings dialogs used to list EVERY note type in the collection with a checkbox, so choosing
two of forty meant scrolling and hunting. :class:`~omnia.gui.shell.kit.note_type_picker.NoteTypePicker`
replaces that with a search box over the note types NOT yet chosen and a list of only the chosen
ones. Everything it decides — what the search offers, what a typed name resolves to, the order
the list shows, which chosen names the collection no longer has — lives here, so it is tested
headless and the widget stays glue.

Identity is case- and surrounding-space-insensitive (``" vocab"`` and ``"Vocab"`` are the same
note type), the rule the note-maintenance and word-lookup dialogs already used. A chosen name is
kept in the spelling it was given: a dialog that stores settings under a name reads its own
spelling back, never one this class rewrote.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from omnia.core.language.i18n import Text, tr


def _key(name: str) -> str:
    """The identity of a note type name: surrounding space and case do not decide it."""
    return name.strip().casefold()


@dataclass(frozen=True)
class PickerTexts:
    """Every string the picker shows, so a dialog can hand it words of its own.

    The defaults are ``Text`` pairs; whatever is passed in is resolved with ``tr()`` where it is
    shown, so a plain string (already in the dialog's language) works as well as a pair.
    """

    placeholder: str = Text("Search note types…", "Tìm note type…")
    add: str = Text("Add", "Thêm")
    empty: str = Text(
        "Search for a note type above to add it.",
        "Tìm một note type ở ô phía trên để thêm vào.",
    )
    missing_suffix: str = Text(
        " — not in this collection", " — không có trong bộ sưu tập này"
    )
    missing_tip: str = Text(
        "This note type is not in this collection (renamed, deleted, or another device's). "
        "Its settings are kept.",
        "Note type này không có trong bộ sưu tập này (đã đổi tên, đã xóa, hoặc của thiết bị "
        "khác). Cài đặt của nó vẫn được giữ.",
    )
    remove_tip: str = Text("Remove from the list", "Gỡ khỏi danh sách")


class NoteTypeSelection:
    """The chosen note types, and the collection's others that can still be added.

    A chosen name the collection does not have (renamed, deleted, synced from another device)
    stays chosen and is reported by :meth:`is_missing`: its settings are the user's, and a dialog
    that dropped it from the list would drop it from the save too.
    """

    def __init__(self, available: Iterable[str], chosen: Iterable[str]) -> None:
        """Index the collection's note types and the starting choice.

        Args:
            available: The collection's note type names, in the order the dialog lists them.
            chosen: The note types chosen when the dialog opens, in their stored spelling. A
                blank name or a repeat (by identity) is ignored.
        """
        self._available = list(dict.fromkeys(available))
        self._known = {_key(name) for name in self._available}
        # identity -> the spelling it was chosen under (insertion order = order of choosing)
        self._chosen: dict[str, str] = {}
        for name in chosen:
            if name.strip():
                self._chosen.setdefault(_key(name), name)

    def chosen(self) -> list[str]:
        """The chosen note types: the collection's in its order, then the missing ones.

        Collection order rather than order of choosing, so a save lists them exactly as the old
        tick-list did, whatever order they were added in.
        """
        present = [
            self._chosen[_key(name)]
            for name in self._available
            if _key(name) in self._chosen
        ]
        missing = [name for key, name in self._chosen.items() if key not in self._known]
        return present + missing

    def is_chosen(self, name: str) -> bool:
        """Whether ``name`` (in any spelling) is chosen."""
        return _key(name) in self._chosen

    def is_missing(self, name: str) -> bool:
        """Whether ``name`` is not one of the collection's note types."""
        return _key(name) not in self._known

    def addable(self, query: str = "") -> list[str]:
        """The collection's note types not yet chosen whose name contains ``query``.

        Case-insensitive; a blank query offers all of them.
        """
        needle = _key(query)
        return [
            name
            for name in self._available
            if _key(name) not in self._chosen and needle in name.casefold()
        ]

    def resolve(self, text: str) -> str | None:
        """The addable note type ``text`` names, or None when it names none or several.

        An exact name (in any case) wins; otherwise a fragment that matches exactly one addable
        note type picks it, so typing ``"phras"`` and pressing Enter adds "Phrasal Verbs".

        The name of a note type already chosen resolves to nothing, NOT to a longer name it is
        a fragment of: one pick reaches the picker as several signals, and the repeat of
        "Basic" must not add "Basic (and reversed card)".
        """
        if not text.strip() or self.is_chosen(text):
            return None
        matches = self.addable(text)
        exact = [name for name in matches if _key(name) == _key(text)]
        if exact:
            return exact[0]
        return matches[0] if len(matches) == 1 else None

    def add(self, text: str) -> str | None:
        """Choose the note type ``text`` resolves to; return its name, or None if nothing was."""
        name = self.resolve(text)
        if name is not None:
            self._chosen[_key(name)] = name
        return name

    def remove(self, name: str) -> bool:
        """Un-choose ``name`` (in any spelling); return whether it was chosen."""
        return self._chosen.pop(_key(name), None) is not None

    def label(self, name: str, texts: PickerTexts) -> str:
        """The text a list row shows for ``name``: marked when the collection lacks it."""
        return name + tr(texts.missing_suffix) if self.is_missing(name) else name
