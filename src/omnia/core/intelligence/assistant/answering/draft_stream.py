"""What of a streaming answer may be shown yet: its first characters held, a sentinel never.

The first :attr:`DraftStream.HOLD_CHARS` characters of a stream are held back, so a refusal
sentinel (``OUT_OF_SCOPE``, ``NO_ANSWER``: at most 12) never flashes on screen, and a reasoning
model's ``<think>`` scratchpad is never shown (ADR-047, ADR-050). A short answer that is plainly
not a sentinel (it has a blank line) need not wait for the whole hold.

The agent's draft starts again at each tool call (ADR-070): text a model wrote before asking for
a tool was it thinking aloud, not the answer; :meth:`DraftStream.reset` forgets it.

Pure: stdlib only.
"""

from __future__ import annotations

from typing import ClassVar

from omnia.core.intelligence.assistant.answering.prompting import ReplyParser


class DraftStream:
    """Turns a stream's pieces into the text that may be shown (see the module docstring).

    Args:
        parser: Reads the visible text and the sentinels.
    """

    #: Characters held back at the start of a stream (a sentinel is at most 12).
    HOLD_CHARS: ClassVar[int] = 16

    def __init__(self, parser: ReplyParser) -> None:
        self._parser = parser
        self._raw = ""
        self._shown = 0

    @property
    def raw(self) -> str:
        """Everything the model wrote since the last reset."""
        return self._raw

    def feed(self, piece: str) -> str:
        """Take the next piece; returns what may be shown now that was not before (``""``)."""
        self._raw += piece
        visible = self._parser.visible(self._raw)
        if len(visible) < self.HOLD_CHARS and "\n\n" not in visible:
            return ""
        if self._parser.sentinel_of(visible) or self._parser.may_be_sentinel(
            visible[: self.HOLD_CHARS]
        ):
            return ""
        if len(visible) <= self._shown:
            return ""
        new, self._shown = visible[self._shown :], len(visible)
        return new

    def reset(self) -> None:
        """Forget what was written (the model went on to call a tool)."""
        self._raw = ""
        self._shown = 0
