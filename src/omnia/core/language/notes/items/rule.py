"""How a target's items, or an item's answer part, are read from a field (:class:`ExtractionRule`).

Pure: no ``aqt``/``anki`` imports. Stored in a Level-2 target as ``{mode, pattern, code}``:

* ``auto`` (the default): Omnia's own reading (:mod:`.splitting.auto`, :mod:`.answer_part.auto`);
* ``regex``: a regular expression over the field's text: every match is an item, or the first
  match is the answer part (its first group when it has one);
* ``python``: a class the learner wrote, kept on this computer only (``code`` names its file in
  ``user_files``, :mod:`.custom_rules`): another computer reads the field as ``auto``.

Anything unreadable reads as ``auto`` (ADR-010, ADR-024).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

AUTO = "auto"
REGEX = "regex"
PYTHON = "python"
MODES = (AUTO, REGEX, PYTHON)


@dataclass(frozen=True)
class ExtractionRule:
    """One way of reading a field (see the module docstring).

    Attributes:
        mode: :data:`AUTO`, :data:`REGEX` or :data:`PYTHON`.
        pattern: The regular expression of a ``regex`` rule.
        code: The file of a ``python`` rule's class, on this computer (a slug).
    """

    mode: str = AUTO
    pattern: str = ""
    code: str = ""

    @classmethod
    def of(cls, stored: Any) -> ExtractionRule:
        """Read a stored rule leniently: a rule missing what its mode needs reads as auto."""
        if not isinstance(stored, Mapping):
            return cls()
        mode = stored.get("mode")
        pattern = stored.get("pattern")
        code = stored.get("code")
        pattern = pattern if isinstance(pattern, str) else ""
        code = code.strip() if isinstance(code, str) else ""
        if mode == REGEX and pattern:
            return cls(REGEX, pattern=pattern)
        if mode == PYTHON and code:
            return cls(PYTHON, code=code)
        return cls()

    @property
    def is_custom(self) -> bool:
        """Not Omnia's own reading."""
        return self.mode != AUTO

    def stored(self) -> dict[str, str]:
        """The rule as a stored table."""
        if self.mode == REGEX:
            return {"mode": REGEX, "pattern": self.pattern}
        if self.mode == PYTHON:
            return {"mode": PYTHON, "code": self.code}
        return {"mode": AUTO}
