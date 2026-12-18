"""A conversation written on one note: its question, its answer, the follow-ups it lists.

:class:`FollowUpsSource` owns a note in no thread whose FollowUps field lists questions: its
own question and answer are the first step, each listed question a step after it, with no model
answer yet.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence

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


class FollowUpsSource(ConversationSource):
    """The note on screen, then the follow-ups it lists (see the module docstring)."""

    def owns(self, note: ThreadNote) -> bool:
        return bool(note.follow_ups)

    def conversation(
        self, current: ThreadNote, notes: Sequence[ThreadNote]
    ) -> Conversation:
        first = Step(
            questions=(current.question,) if current.question else (),
            answers=(
                (Answer(current.answer, current.note_id),) if current.answer else ()
            ),
            note_ids=(current.note_id,),
            key_phrases=current.key_phrases,
            mock=current.mock,
        )
        listed = ListedFollowUps((current.question,))
        return Conversation((first, *listed.after((current,))))
