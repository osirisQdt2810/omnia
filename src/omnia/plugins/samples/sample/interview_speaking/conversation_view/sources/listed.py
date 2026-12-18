"""Questions a FollowUps field lists that no note answers: :class:`ListedFollowUps`.

Both sources use it. A follow-up is normally its own answered note in the thread (it is then a
step of its own); one a note only LISTS becomes a step without a model answer, after the
answered ones, once, however many notes list it. Two questions are the same when they
read the same without case, spacing or the punctuation at their end.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    Step,
)

_SPACE = re.compile(r"\s+")
_END = " ?!.…:;,"


class ListedFollowUps:
    """Turns listed follow-ups into steps, skipping every question already asked.

    Args:
        asked: The questions the conversation's notes already ask.
    """

    def __init__(self, asked: Iterable[str]) -> None:
        self._seen = {self.key(question) for question in asked}

    @staticmethod
    def key(question: str) -> str:
        """``question`` as compared: case, spacing and closing punctuation dropped."""
        return _SPACE.sub(" ", question).strip().strip(_END).casefold()

    def after(self, notes: Iterable[ThreadNote]) -> list[Step]:
        """The steps for what ``notes`` list that nothing asked yet, in their order."""
        found = []
        for note in notes:
            for question in note.follow_ups:
                key = self.key(question)
                if key and key not in self._seen:
                    self._seen.add(key)
                    found.append(Step(questions=(question,)))
        return found
