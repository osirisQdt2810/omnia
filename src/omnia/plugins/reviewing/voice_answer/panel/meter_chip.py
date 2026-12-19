"""The live level meter in the 🎤's "Listening…" chip (pure).

A listen that never starts gives no reason by itself. Every reading of the listen
(:class:`~omnia.core.intelligence.speech.listening.MeterReading`, five a second) redraws the
chip: its label gains a five-dot meter that fills as the sound nears the level speech starts at
(``Listening… ●●●○○``), and its tip says why it has not started: no sound at all from the
microphone, too quiet, loud enough but not voice-like (Robust), or a voice heard (ADR-117).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening import MeterReading
from omnia.core.language.i18n import t

#: How many dots the meter has; the last lights at the start level.
DOTS = 5
_ON, _OFF = "●", "○"


class MeterChip:
    """Draws a listen's reading as the chip's label and tip."""

    @staticmethod
    def dots(reading: MeterReading) -> str:
        """The meter: one dot per fifth of the way from the room's floor to the start level."""
        if reading.silent:
            return _OFF * DOTS
        span = max(1.0, reading.start_db - reading.floor_db)
        share = (reading.level_db - reading.floor_db) / span
        lit = max(0, min(DOTS, int(share * DOTS + 0.5)))
        return _ON * lit + _OFF * (DOTS - lit)

    def label(self, reading: MeterReading) -> str:
        """The chip's label: ``Listening… ●●●○○``."""
        return f"{t('Listening…', 'Đang nghe…')} {self.dots(reading)}"

    @staticmethod
    def why(reading: MeterReading) -> str:
        """One line: what it hears, and why the answer has not started."""
        if reading.silent:
            return t(
                "No sound comes from the microphone.",
                "Micro không gửi âm thanh nào tới.",
            )
        levels = t(
            "Level {level} dB; speech starts at {start} dB (room {floor} dB).",
            "Mức {level} dB; giọng nói bắt đầu từ {start} dB (phòng {floor} dB).",
            level=f"{reading.level_db:.0f}",
            start=f"{reading.start_db:.0f}",
            floor=f"{reading.floor_db:.0f}",
        )
        if reading.voiced:
            verdict = t("A voice is heard.", "Đã nghe thấy giọng nói.")
        elif reading.level_db >= reading.start_db:
            verdict = t(
                "Loud enough, but not voice-like: lower Voice strictness.",
                "Đủ to nhưng chưa giống giọng nói: hãy giảm Độ khắt khe với giọng nói.",
            )
        else:
            verdict = t(
                "Too quiet to start: speak up, move closer, or raise Sensitivity.",
                "Quá nhỏ để bắt đầu: nói to hơn, lại gần hơn hoặc tăng Độ nhạy.",
            )
        return f"{levels} {verdict}"
