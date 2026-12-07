"""Things that look private, taken out of a question before anything reads it.

A learner may paste an error that holds an API key, or a line with their e-mail address. None
of it helps answer a question about Omnia, and none of it may reach a model or a log. Removed:
key-shaped strings (``sk-…``, ``AIza…``, ``Bearer …``, GitHub and Hugging Face tokens), e-mail
addresses, and long runs of digits (a phone or card number). The reply then says that
something was removed.

Pure: stdlib only.
"""

from __future__ import annotations

import re

#: What a removed piece reads as, to the model and in the thread.
REMOVED = "[removed]"

_PRIVATE = tuple(
    re.compile(pattern)
    for pattern in (
        r"\bsk-[A-Za-z0-9_\-]{16,}",
        r"\bAIza[0-9A-Za-z_\-]{20,}",
        r"\bBearer\s+[A-Za-z0-9._\-~+/=]{10,}",
        r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}",
        r"\bhf_[A-Za-z0-9]{20,}",
        r"\bxox[abpr]-[A-Za-z0-9\-]{10,}",
        r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
        r"(?<!\w)\+?\d(?:[ \-.]?\d){8,}(?!\w)",
    )
)


class QuestionRedactor:
    """Removes what looks private from a question (see the module docstring)."""

    def redact(self, text: str) -> tuple[str, bool]:
        """``text`` with every private-looking piece replaced, and whether any was."""
        redacted = text
        for pattern in _PRIVATE:
            redacted = pattern.sub(REMOVED, redacted)
        return redacted, redacted != text
