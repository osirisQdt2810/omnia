"""A conversation written as a chain of notes in one thread: :class:`ThreadNotesSource`.

The main path: a main question and each deeper question after it are answered notes tagged
``thread::<id>`` and ``thread-step::<n>``, in step order (a long answer may also be split into
``thread-part::<n>`` notes of one step). Every step is listed in order, then, at the end, what
their FollowUps list that no note of the thread asks: the questions still without a model
answer.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.conversation_view.bar import (
    HiringBar,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.listed import (
    ListedFollowUps,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.source import (
    ConversationSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    Answer,
    Conversation,
    Step,
)


class ThreadNotesSource(ConversationSource):
    """The steps of the card's thread, in step order (see the module docstring)."""

    def owns(self, note: ThreadNote) -> bool:
        return note.thread is not None

    def thread(self, note: ThreadNote) -> Optional[str]:
        return note.thread

    def conversation(
        self, current: ThreadNote, notes: Sequence[ThreadNote]
    ) -> Conversation:
        """The thread's steps, numerically ordered (``2`` before ``10``, ``03`` is 3).

        A note of another thread, or without a step tag, is left out. In a step whose notes
        carry part tags, only those are listed, by part; ties keep note-id order.
        """
        thread = current.thread
        if thread is None:
            return Conversation()
        by_step: dict[int, list[ThreadNote]] = {}
        for note in notes:
            if note.step is not None and note.in_thread(thread):
                by_step.setdefault(note.step, []).append(note)
        numbered = [(n, self._content(by_step[n])) for n in sorted(by_step)]
        groups = [group for _number, group in numbered]
        steps = [self._step(number, group) for number, group in numbered]
        listed = ListedFollowUps(n.question for group in groups for n in group)
        steps.extend(listed.after(n for group in groups for n in group))
        return Conversation(tuple(steps))

    @staticmethod
    def _content(group: list[ThreadNote]) -> list[ThreadNote]:
        """The notes a step lists: its parted ones by part, else all of them."""
        parted = [n for n in group if n.part is not None]
        if parted:
            return sorted(parted, key=lambda n: (n.part, n.note_id))
        return sorted(group, key=lambda n: n.note_id)

    @staticmethod
    def _step(number: int, notes: list[ThreadNote]) -> Step:
        answers: dict[str, Answer] = {}
        for note in notes:
            for text in note.paragraphs:
                if text not in answers:
                    answers[text] = Answer(text, note.note_id, note.part or 0)
        return Step(
            questions=tuple(dict.fromkeys(n.question for n in notes if n.question)),
            answers=tuple(answers.values()),
            note_ids=tuple(n.note_id for n in notes),
            key_phrases=tuple(dict.fromkeys(p for n in notes for p in n.key_phrases)),
            tag=number,
            mock=any(n.mock for n in notes),
            bar=HiringBar.strongest(n.bar for n in notes),
        )
