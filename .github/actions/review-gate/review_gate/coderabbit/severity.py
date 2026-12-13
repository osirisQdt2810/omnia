"""CodeRabbit's severity labels (:class:`SeverityLabel`): which ones block the merge.

CodeRabbit opens each finding with its labels. The current layout is bold text after a badge
image, ``**<picture><img src=".../major-16.svg" …></picture> Major** · **Functional
Correctness** · **Quick win**``; an older one is italic text after an emoji,
``_⚠️ Potential issue_ | _🟠 Major_``. Critical and Major block; Minor, Trivial, Nitpick and
Info never do (Minor is fixed when convenient, never a merge blocker).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re


class SeverityLabel:
    """Finds a severity label (Critical, Major, Minor, Trivial, Nitpick) in a finding's opening
    lines; Critical and Major block."""

    #: The labels that block a merge.
    BLOCKING = ("Critical", "Major")
    #: The severity right after its badge image (``</picture> Major**``), its emoji
    #: (``_🟠 Major_``) or a ``|`` label separator, or alone in bold (``** Major**``); never a
    #: bold title that merely starts with the word. Not ``\b`` after the word: ``_`` (italic)
    #: is a word character.
    PATTERN = re.compile(
        r"(?:</picture>\s*(Critical|Major|Minor|Trivial|Nitpick)\s*\*\*)"
        r"|(?:(?:🔴|🟠|🟡|🔵|🧹|\|)\s*[_*]*\s*(?:(?:🔴|🟠|🟡|🔵|🧹)\s*)?"
        r"(Critical|Major|Minor|Trivial|Nitpick)(?![a-z]))"
        r"|(?:\*\*\s*(Critical|Major|Minor|Trivial|Nitpick)\s*\*\*)",
        re.IGNORECASE,
    )
    #: Only the opening lines carry the labels; the prose below may say "a major refactor".
    OPENING_LINES = 3

    @classmethod
    def label(cls, text: str) -> str:
        """Return the first severity label in ``text``'s opening lines, capitalised; else empty."""
        opening = [line for line in text.splitlines() if line.strip()]
        for line in opening[: cls.OPENING_LINES]:
            found = cls.PATTERN.search(line)
            if found:
                return next(group for group in found.groups() if group).capitalize()
        return ""

    @classmethod
    def blocking(cls, text: str) -> str:
        """Return ``Critical`` or ``Major`` from ``text``'s opening lines; else empty.

        The other labels are still recognised (so a title that merely starts with "Major" is
        not misread) but they never block.
        """
        label = cls.label(text)
        return label if label in cls.BLOCKING else ""
