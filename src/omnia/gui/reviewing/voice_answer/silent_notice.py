""" "<microphone> sends no sound to this computer": the notice with its one-click way out.

When a hands-free listen finds the microphone sends only exact digital silence (ADR-117), the
take stops and this small window says so, instead of a silent fall-back to press-to-stop: a
button that switches Voice Answer's Microphone to another one (the computer's built-in one
first), and one that opens the guide's steps (the system's input meter; a Bluetooth headset
held by a phone, multipoint, Speak-to-Chat). Not modal: the review goes on behind it, and one
notice at a time.

Only loaded inside Anki (or with the test stubs).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from aqt.qt import QMessageBox  # type: ignore[attr-defined]

from omnia.core.language.i18n import t


class SilentMicrophoneNotice:
    """Shows the notice, once at a time.

    Args:
        parent: The window it belongs to (Anki's main window).
    """

    def __init__(self, parent: Any = None) -> None:
        self._parent = parent
        self._box: Optional[Any] = None

    def show(
        self,
        device: str,
        instead: str,
        *,
        use: Callable[[str], None],
        guide: Callable[[], None],
    ) -> None:
        """Say ``device`` sends no sound; offer ``instead`` (``""``: no other) and the guide."""
        if self._box is not None and self._box.isVisible():
            return
        name = device or t("The microphone", "Micro")
        box = QMessageBox(self._parent)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(t("No sound from the microphone", "Micro không có âm thanh"))
        box.setText(
            t(
                "{microphone} sends no sound to this computer.",
                "{microphone} không gửi âm thanh nào tới máy tính này.",
                microphone=name,
            )
        )
        box.setInformativeText(
            t(
                "Check its input meter in your system's sound settings. A Bluetooth headset: "
                "disconnect it from your phone, or turn off multipoint and Speak-to-Chat.",
                "Hãy xem thanh mức âm đầu vào của nó trong cài đặt âm thanh của hệ thống. Tai "
                "nghe Bluetooth: ngắt kết nối nó khỏi điện thoại, hoặc tắt multipoint và "
                "Speak-to-Chat.",
            )
        )
        role = QMessageBox.ButtonRole
        switch = (
            box.addButton(
                t("Use {microphone}", "Dùng {microphone}", microphone=instead),
                role.AcceptRole,
            )
            if instead
            else None
        )
        how = box.addButton(t("How to fix", "Cách khắc phục"), role.HelpRole)
        box.addButton(t("Close", "Đóng"), role.RejectRole)

        def clicked(button: Any) -> None:
            if switch is not None and button is switch:
                use(instead)
            elif button is how:
                guide()

        box.buttonClicked.connect(clicked)
        self._box = box
        box.open()
