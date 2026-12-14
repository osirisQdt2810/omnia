"""The gate's four severities (:class:`Severity`), most severe first.

A ``str`` enum, so a severity equals its name (``Severity.MAJOR == "Major"``) and every place
that stores or prints severities as text keeps working. Each source maps its own labels onto
it (:meth:`Severity.from_label`): CodeRabbit's words, Cubic's P-levels, a model's free words.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum


class Severity(str, Enum):
    """Critical and Major block the merge; Minor and Trivial go to the Tech debt issue."""

    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"
    TRIVIAL = "Trivial"

    def __str__(self) -> str:
        return self.value

    @property
    def blocking(self) -> bool:
        """Whether a finding of this severity blocks the merge."""
        return self in (Severity.CRITICAL, Severity.MAJOR)

    @classmethod
    def from_label(
        cls, label: object, words: Mapping[str, str] | None = None
    ) -> Severity | None:
        """The severity ``label`` names, through a source's ``words`` (lower-case label ->
        severity name) and the four names themselves; ``None`` when it names none."""
        if not isinstance(label, str):
            return None
        key = label.strip().strip("*_").lower()
        name = (words or {}).get(key) or key.capitalize()
        try:
            return cls(name)
        except ValueError:
            return None


#: The four names, most severe first.
NAMES = tuple(severity.value for severity in Severity)
#: The default label words: the four names, lower case.
WORDS: Mapping[str, str] = {name.lower(): name for name in NAMES}
