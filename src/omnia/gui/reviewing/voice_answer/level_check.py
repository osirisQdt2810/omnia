"""The microphone level check under Voice Answer's Microphone picker: does it send sound?

A small window that opens the microphone picked on screen (unsaved; ``""`` is the system
default), shows its level as it arrives and says what it found
(:class:`~omnia.core.intelligence.speech.listening.InputCheck`): no sound at all (only digital
silence: a Bluetooth headset another device holds), sound but very quiet, or sound (ADR-117).
It listens until it is closed, and closing it lets the microphone go.

Only loaded inside Anki (or with the test stubs).
"""

from __future__ import annotations

from typing import Any

from aqt.qt import (  # type: ignore[attr-defined]
    QDialog,
    QDialogButtonBox,
    QLabel,
    QProgressBar,
    QVBoxLayout,
)

from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.intelligence.speech.listening import FrameLevels, InputCheck
from omnia.core.intelligence.speech.listening.runtime import QUIET, SILENT, SOUND
from omnia.core.language.i18n import t
from omnia.gui.shell.kit.widgets import localize_buttons

#: The meter's range, in dBFS: a quiet room near the bottom, a shout near the top.
METER_FLOOR_DB = -80.0


#: The dialog's narrowest width (px): a verdict such as "Sound arrives (loudest −34 dB)" fits.
MIN_WIDTH = 420


class LevelCheckDialog(QDialog):
    """Listens to one microphone and says whether it sends sound.

    Args:
        microphone: Its name (``""``: the system default).
        parent: The settings window.
    """

    def __init__(self, microphone: str, parent: Any = None) -> None:
        super().__init__(parent)
        self._mic = LiveMicInput(device=lambda: microphone)
        self._check = InputCheck()
        self._levels: Any = None
        self.setWindowTitle(t("Microphone level", "Mức âm của micro"))
        # Wide enough for the longest verdict on two lines; it grows with a longer one.
        self.setMinimumWidth(MIN_WIDTH)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self._name = QLabel(microphone or t("System default", "Mặc định của hệ thống"))
        layout.addWidget(self._name)
        self._meter = QProgressBar()
        self._meter.setRange(0, 100)
        self._meter.setTextVisible(False)
        layout.addWidget(self._meter)
        self._verdict = QLabel(t("Say something…", "Hãy nói gì đó…"))
        self._verdict.setWordWrap(True)
        self._verdict.setMinimumHeight(self._verdict.fontMetrics().lineSpacing() * 3)
        layout.addWidget(self._verdict)
        buttons = localize_buttons(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.finished.connect(lambda _result: self._mic.stop())
        self._open()

    def _open(self) -> None:
        try:
            pcm = self._mic.start(self._chunk, self._stopped)
        # Boundary: no device or no permission is a line in the window, not a crash.
        except Exception as exc:
            self._verdict.setText(
                t(
                    "Could not open the microphone: {error}",
                    "Không mở được micro: {error}",
                    error=exc,
                )
            )
            return
        self._name.setText(self._mic.device_name or self._name.text())
        self._levels = FrameLevels(pcm)

    def _stopped(self, why: str) -> None:
        self._verdict.setText(
            t(
                "The microphone stopped: {why}",
                "Micro đã dừng: {why}",
                why=why,
            )
        )

    def _chunk(self, data: bytes) -> None:
        if self._levels is None:
            return
        for level in self._levels.feed(data):
            self._check.feed(level, self._levels.frame_ms)
        level = self._check.level_db
        self._meter.setValue(
            round(100 * max(0.0, min(1.0, 1 - level / METER_FLOOR_DB)))
        )
        self._verdict.setText(self.verdict_text(self._check, self._mic.device_name))

    @staticmethod
    def verdict_text(check: InputCheck, name: str) -> str:
        """What the check found, in one or two sentences."""
        verdict = check.verdict
        if verdict == SILENT:
            return t(
                "{microphone} sends no sound to this computer (only digital silence). Check "
                "its input meter in your system's sound settings; a Bluetooth headset: "
                "disconnect it from your phone, or turn off multipoint.",
                "{microphone} không gửi âm thanh nào tới máy tính này (chỉ có im lặng số). "
                "Hãy xem thanh mức âm đầu vào trong cài đặt âm thanh của hệ thống; tai nghe "
                "Bluetooth: ngắt kết nối khỏi điện thoại, hoặc tắt multipoint.",
                microphone=name or t("The microphone", "Micro"),
            )
        peak = f"{check.peak_db:.0f}"
        if verdict == QUIET:
            return t(
                "Sound arrives, but very quietly (loudest {peak} dB). Raise its input level "
                "in your system's sound settings.",
                "Có âm thanh nhưng rất nhỏ (to nhất {peak} dB). Hãy tăng mức âm đầu vào "
                "trong cài đặt âm thanh của hệ thống.",
                peak=peak,
            )
        if verdict == SOUND:
            return t(
                "Sound arrives (loudest {peak} dB).",
                "Có âm thanh (to nhất {peak} dB).",
                peak=peak,
            )
        return t("Say something…", "Hãy nói gì đó…")
