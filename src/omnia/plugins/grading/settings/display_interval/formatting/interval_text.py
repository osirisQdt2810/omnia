"""Pure interval-formatting logic (no Anki imports — unit-testable).

Mirrors the reference ``_fmt_ivl``'s compact units: ``<Nm`` for sub-10-minute, ``Nm`` for
10+ minutes, ``Nh`` for hours, ``Nd`` for days — extended (beyond the reference, which stops
at days) with ``Nmo`` / ``N.Ny`` for the long intervals Anki itself shows.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES

_MINUTE = 60
_HOUR = 3600
_DAY = 86_400
_MONTH = _DAY * 30
_YEAR = _DAY * 365


def format_interval(seconds: int) -> str:
    """Format an interval in seconds as a compact human string (e.g. ``"<5m"``, ``"3d"``)."""
    if seconds <= 0:
        return "0"
    if seconds < _HOUR:
        minutes = max(1, round(seconds / _MINUTE))
        return f"<{minutes}m" if minutes < 10 else f"{minutes}m"
    if seconds < _DAY:
        return f"{max(1, round(seconds / _HOUR))}h"
    if seconds < _MONTH:
        return f"{max(1, round(seconds / _DAY))}d"
    if seconds < _YEAR:
        return f"{round(seconds / _MONTH)}mo"
    return f"{seconds / _YEAR:.1f}y"


def interval_label(seconds: int) -> str:
    """The grading bar's label for an interval: ``"interval: 12d"``.

    One place for the words, so the settings page's preview says exactly what the reviewer
    does.
    """
    return f"interval: {format_interval(seconds)}"


def button_interval(
    pressed: int, final: int, shown_seconds: int, real_seconds: int
) -> Optional[str]:
    """What an answer button's time should read when the graders change what it does.

    ``"→ Hard 12d"`` when pressing it grades the card at another ease (Overdue Guard lowering
    a late Good); ``"1mo → 12d"`` when it keeps its ease but the card will wait another
    interval than Anki printed (the cap on a late Hard). None leaves Anki's own text.

    Args:
        pressed: The button's ease.
        final: The ease the card is graded at when it is pressed.
        shown_seconds: The interval Anki prints on the button (for ``pressed``).
        real_seconds: The interval the card will really wait after ``final``.
    """
    if final != pressed:
        grade = EASE_NAMES.get(final, str(final))
        # Anki's button names and an interval: no words of Omnia's own to translate.
        return f"→ {grade} {format_interval(real_seconds)}"  # i18n: keep
    if real_seconds != shown_seconds:
        return f"{format_interval(shown_seconds)} → {format_interval(real_seconds)}"
    return None
