"""The defaults a guide quotes, with the learner's own value beside one they have changed.

A guide that quotes a setting's default names the setting in a hidden marker right after it:
``(21 days by default)<!-- setting: word_mastery.unlock_stability_days -->`` in English,
``(mặc định 21 ngày)<!-- setting: … -->`` in Vietnamese. The in-app guide reader asks
:class:`GuideDefaults` to add the learner's value after each marker whose setting they changed:
``(21 days by default) (yours: 14 days)``, ``(mặc định 21 ngày) (của bạn: 14 ngày)``. The note
is in the language of the default it follows, so a page shown in English for want of a
translation stays English.

The value is written the way the default is: its number scaled as the guide shows the default
(``85%`` for ``0.85``, ``60 s`` for ``60000`` ms: the shown number over the stored default, a
power of ten), with as many decimals as the default shows (more only when the value needs them),
and the default's unit word after it. A value it cannot write so (not a number, a scale that is
not a power of ten, a default the marker's text does not show as a number) gets no note: a
wrong note is worse than none. The Assistant's index and GitHub read the page without it.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

#: A hidden note naming a setting: ``<!-- setting: component.field -->``.
MARKER = re.compile(r"<!--\s*setting:\s*([a-z0-9_]+)\.([a-z0-9_]+)\s*-->")

_NUMBER = r"(?P<number>\d+(?:\.\d+)?)(?:(?P<gap> ?)(?P<unit>[^\s\d()]+))?"
#: The default a marker follows, in each language the guides are written in, and what the
#: learner's value is introduced with there. The word follows the PAGE's language, not the
#: interface's, so it is not a ``Text`` read through ``tr()``: a page shown in English for want
#: of a translation stays English. A new guide language adds its own row here.
_SHOWN = (
    (re.compile(_NUMBER + r"\s+by default\)$"), "yours"),
    (re.compile(r"mặc định\s+" + _NUMBER + r"\)$"), "của bạn"),
)
#: How many more decimals than the default shows a value may need before it gets no note.
_EXTRA_DECIMALS = 2

#: ``(component, field)`` → ``(default, current)``, or None when the setting cannot be read.
SettingValues = Callable[[str, str], Optional[tuple[Any, Any]]]


@dataclass(frozen=True)
class SettingMarker:
    """One marker on a page: the setting it names, and where it ends in the page's text.

    Attributes:
        component: The component's id (``word_mastery``).
        field: The field of its config model (``unlock_stability_days``).
        before: The marker's line up to the marker (``… (21 days by default)``).
        end: Where the marker ends in the page's text.
    """

    component: str
    field: str
    before: str
    end: int


class GuideDefaults:
    """Adds the learner's own value after each default a guide quotes that they changed.

    Args:
        values: Reads a setting's default and its current value (see :data:`SettingValues`).
    """

    def __init__(self, values: SettingValues) -> None:
        self._values = values

    @staticmethod
    def markers(text: str) -> list[SettingMarker]:
        """Every setting marker in ``text``, in order."""
        found = []
        for match in MARKER.finditer(text):
            start = text.rfind("\n", 0, match.start()) + 1
            found.append(
                SettingMarker(
                    component=match.group(1),
                    field=match.group(2),
                    before=text[start : match.start()],
                    end=match.end(),
                )
            )
        return found

    def annotate(self, text: str) -> str:
        """``text`` with ``(yours: …)`` after each marker whose setting differs from its default."""
        parts: list[str] = []
        at = 0
        for marker in self.markers(text):
            read = self._values(marker.component, marker.field)
            note = GuideDefaults.note(marker.before, *read) if read is not None else ""
            if note:
                parts.append(text[at : marker.end])
                parts.append(" " + note)
                at = marker.end
        parts.append(text[at:])
        return "".join(parts)

    @staticmethod
    def note(before: str, default: Any, current: Any) -> str:
        """The note for ``current`` after the default ``before`` ends with; "" for none.

        Args:
            before: The text up to the marker, ending with the default as the guide shows it.
            default: The setting's default in its config model.
            current: The learner's value of it.
        """
        if not (_is_number(default) and _is_number(current)):
            return ""
        if math.isclose(current, default, rel_tol=1e-9, abs_tol=1e-12):
            return ""
        for pattern, yours in _SHOWN:
            match = pattern.search(before)
            if match is not None:
                written = _written(match, default, current)
                return f"({yours}: {written})" if written else ""
        return ""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _written(match: re.Match[str], default: float, current: float) -> str:
    """``current`` written as the default in ``match`` is, or "" when it cannot be."""
    shown = match.group("number")
    scale = _scale(float(shown), default)
    if scale is None:
        return ""
    value = current * scale
    decimals = len(shown.partition(".")[2])
    for places in range(decimals, decimals + _EXTRA_DECIMALS + 1):
        number = f"{value:.{places}f}"
        if math.isclose(float(number), value, rel_tol=1e-9, abs_tol=1e-9):
            break
    else:
        return ""
    if number == shown:
        return ""
    unit = match.group("unit") or ""
    if number == "1" and len(unit) > 1 and unit.isalpha() and unit.endswith("s"):
        unit = unit[:-1]  # 1 day, not 1 days
    return number + (match.group("gap") or "") + unit if unit else number


def _scale(shown: float, default: float) -> Optional[float]:
    """What the guide multiplies the stored default by to show it: a power of ten, or None."""
    if default == 0:
        return 1.0 if shown == 0 else None
    ratio = shown / default
    if ratio <= 0:
        return None
    power = round(math.log10(ratio))
    scale = 10.0**power
    return scale if math.isclose(ratio, scale, rel_tol=1e-9) else None
