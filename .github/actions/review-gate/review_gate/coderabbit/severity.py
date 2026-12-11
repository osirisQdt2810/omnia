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
    """Finds a blocking severity label (Critical, Major) in a finding's opening lines."""

    #: The severity right after its badge image (``</picture> Major**``), its emoji
    #: (``_🟠 Major_``) or a ``|`` label separator, or alone in bold (``** Major**``); never a
    #: bold title that merely starts with the word. Not ``\b`` after the word: ``_`` (italic)
    #: is a word character.
    PATTERN = re.compile(
        r"(?:</picture>\s*(Critical|Major|Minor)\s*\*\*)"
        r"|(?:(?:🔴|🟠|🟡|\|)\s*[_*]*\s*(Critical|Major|Minor)(?![a-z]))"
        r"|(?:\*\*\s*(Critical|Major|Minor)\s*\*\*)",
        re.IGNORECASE,
    )
    #: Only the opening lines carry the labels; the prose below may say "a major refactor".
    OPENING_LINES = 3

    @classmethod
    def blocking(cls, text: str) -> str:
        """Return ``Critical`` or ``Major`` from ``text``'s opening lines; else empty.

        ``Minor`` is still recognised (so a title that merely starts with "Major" is not
        misread) but it never blocks.
        """
        opening = [line for line in text.splitlines() if line.strip()]
        for line in opening[: cls.OPENING_LINES]:
            found = cls.PATTERN.search(line)
            if found:
                label = next(group for group in found.groups() if group).capitalize()
                return "" if label == "Minor" else label
        return ""
