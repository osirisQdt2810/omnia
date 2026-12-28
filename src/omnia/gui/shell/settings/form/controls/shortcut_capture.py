"""Record a keyboard shortcut by pressing it — the Qt half of the settings page's shortcut control.

The page cannot record a shortcut itself. Qt matches a shortcut through its own key mapping, per
platform and per keyboard layout: on macOS ``Ctrl`` is ⌘ and ``Meta`` is Control, and a shifted
punctuation key arrives as the character it produces. A browser key event knows none of that.
So the page asks for this native dialog, whose ``QKeySequenceEdit`` records exactly what Qt
will match, and the value is stored the way shortcuts have always been stored: Qt's portable
text (``"Ctrl+Shift+R"``), ``""`` for none (ADR-042).

Only loaded inside Anki (or with the test stubs).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QDialog,
    QDialogButtonBox,
    QKeySequence,
    QKeySequenceEdit,
    QLabel,
    QVBoxLayout,
)

from omnia.core.language.i18n import ShortcutLabel, t
from omnia.core.system.anki_compat import shortcut_already_taken
from omnia.gui.shell.kit.widgets import hint_label, localize_buttons

#: The keys the dialog answers instead of recording, alone and unmodified.
_CANCEL = "Esc"
_CLEAR = ("Backspace", "Del")


@dataclass(frozen=True)
class CapturedShortcut:
    """A shortcut the learner recorded, as the page needs it.

    Attributes:
        value: Qt's portable text, the stored format; ``""`` leaves it unbound.
        display: How this platform writes it (⇧⌘R on macOS, Ctrl+Shift+R elsewhere).
        taken_by: The menu actions already bound to it. A warning, never a refusal: the
            learner may be about to move the other one.
    """

    value: str
    display: str
    taken_by: tuple[str, ...] = ()

    def payload(self) -> dict[str, Any]:
        """The JSON the page's ``setShortcut`` takes."""
        return {
            "value": self.value,
            "display": self.display,
            "takenBy": list(self.taken_by),
        }


def recorded_value(portable: str) -> Optional[str]:
    """What one recorded key combination means here: the shortcut, ``""`` to clear, ``None`` to cancel.

    ``QKeySequenceEdit`` records Esc and Backspace like any other key, so the dialog gives them
    their usual meaning when pressed alone: Esc cancels, Backspace or Delete clears. Neither is a
    shortcut anyone binds in the reviewer.
    """
    if portable == _CANCEL:
        return None
    if portable in _CLEAR:
        return ""
    return portable


def describe_shortcut(value: str) -> str:
    """``value`` (portable text) as this platform writes it; ``""`` for none.

    The one rule every label that names a key follows (:class:`~omnia.core.language.i18n.ShortcutLabel`),
    so the settings page and the reviewer's own words never write one key two ways.
    """
    return ShortcutLabel().native(value) if value else ""


class _KeyEdit(QKeySequenceEdit):  # type: ignore[misc]
    """Qt's recorder, which takes Tab too: Tab would move to the next button instead."""

    def focusNextPrevChild(self, _forward: bool) -> bool:  # noqa: N802 (Qt's name)
        return False


class ShortcutCaptureDialog(QDialog):
    """A small modal that records one key combination.

    Press the keys and they show at once; press again to replace them. Esc cancels, Backspace
    clears, Clear leaves the setting unbound. A combination another menu action already holds
    is named under it, and can still be kept.
    """

    def __init__(
        self,
        current: str,
        label: str = "",
        parent: Any = None,
        *,
        taken: Callable[[str], list[str]] = shortcut_already_taken,
    ) -> None:
        super().__init__(parent)
        self._current = current
        self._value = current
        self._taken = taken
        self._holders: tuple[str, ...] = ()
        self.setWindowTitle(t("Record a shortcut", "Ghi phím tắt"))
        layout = QVBoxLayout(self)
        prompt = (
            t(
                "Press the keys for “{name}”.",
                "Nhấn tổ hợp phím cho “{name}”.",
                name=label,
            )
            if label
            else t("Press the keys.", "Nhấn tổ hợp phím.")
        )
        layout.addWidget(QLabel(prompt))
        formats = QKeySequence.SequenceFormat
        self._edit = _KeyEdit(QKeySequence.fromString(current, formats.PortableText))
        # One chord: a sequence ("Ctrl+K, X") cannot be pressed in the reviewer as one
        # shortcut. Qt before 6.5 has no limit; `_recorded` keeps the first chord there.
        if hasattr(self._edit, "setMaximumSequenceLength"):
            self._edit.setMaximumSequenceLength(1)
        # Tab ends a recording by itself since Qt 6.5; here it is a key like any other.
        if hasattr(self._edit, "setFinishingKeyCombinations"):
            self._edit.setFinishingKeyCombinations([])
        self._edit.keySequenceChanged.connect(self._recorded)
        layout.addWidget(self._edit)
        layout.addWidget(
            hint_label(
                self,
                t(
                    "Esc cancels · Backspace clears",
                    "Esc để hủy · Backspace để bỏ gán",
                ),
            )
        )
        self._warning = QLabel("")
        self._warning.setWordWrap(True)
        self._warning.hide()
        layout.addWidget(self._warning)
        buttons = localize_buttons(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok
                | QDialogButtonBox.StandardButton.Cancel
            )
        )
        clear = buttons.addButton(
            t("Clear", "Bỏ gán"), QDialogButtonBox.ButtonRole.ResetRole
        )
        clear.clicked.connect(self._clear)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._edit.setFocus()

    def captured(self) -> CapturedShortcut:
        """What was recorded, ready for the page (read it after ``exec()`` accepted)."""
        return CapturedShortcut(
            self._value, describe_shortcut(self._value), self._holders
        )

    def _recorded(self, sequence: Any) -> None:
        if sequence.count() > 1:
            sequence = QKeySequence(sequence[0])
        value = recorded_value(
            sequence.toString(QKeySequence.SequenceFormat.PortableText)
        )
        if value is None:
            self.reject()
            return
        if not value and not sequence.isEmpty():
            self._edit.clear()  # emits again, with an empty sequence
            return
        self._show(value)

    def _clear(self) -> None:
        self._edit.clear()
        self._show("")

    def _show(self, value: str) -> None:
        """Hold ``value`` and say whether another menu action already has it."""
        self._value = value
        # The combination this field already had is held by its own action; that is no clash.
        self._holders = (
            tuple(self._taken(value)) if value and value != self._current else ()
        )
        self._warning.setText(
            t(
                "Already used by {holders}. You can still keep it.",
                "Đã được dùng cho {holders}. Bạn vẫn có thể giữ nó.",
                holders=", ".join(self._holders),
            )
        )
        self._warning.setVisible(bool(self._holders))
