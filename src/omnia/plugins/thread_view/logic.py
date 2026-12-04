"""Pure logic of Conversation View (no Anki imports — unit-testable).

A deck of interview *threads* spreads one conversation over many notes, linked by tags (each
prefix is a setting):

* ``thread::<id>`` — the thread the note belongs to;
* ``thread-step::<n>`` — the turn: the interviewer's n-th question (``3`` or ``03``);
* ``thread-part::<n>`` — the part of the answer this note holds (a long answer is split).

Only a note with a step AND a part tag is conversation CONTENT. A note in the thread without a
part tag is a practice variant (a "say the whole answer" card, a "pick the better answer" card):
it is never listed, but its card still shows the button, and the conversation is shown around
the turn it practises.

:class:`ThreadSpec` reads a note's tags and fields; :class:`Conversation` groups the content
notes into turns, in order; :meth:`Conversation.payload` marks the current turn and what stays
hidden on this side of this card, as the JSON the reviewer panel draws. Every word the panel
shows is resolved here (:data:`LABELS`, ``tr``): the reviewer script only places it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.i18n import Text, tr
from omnia.core.lang.text import strip_markup
from omnia.core.reviewer.corner import normalize_corner

QUESTION = "question"
ANSWER = "answer"
SIDES = (QUESTION, ANSWER)

#: The button's corner unless the learner moves it: Grading Status' label starts top right.
DEFAULT_POSITION = "top_left"

DEFAULT_THREAD_PREFIX = "thread::"
DEFAULT_STEP_PREFIX = "thread-step::"
DEFAULT_PART_PREFIX = "thread-part::"
DEFAULT_QUESTION_FIELD = "Prompt"
DEFAULT_ANSWER_FIELD = "Answer"
DEFAULT_FALLBACK_FIELD = "Back"

#: The words the button and the panel show, resolved into Omnia's language when a card is drawn.
LABELS = {
    "open": Text("Show the conversation", "Xem cuộc hội thoại"),
    "title": Text("Conversation", "Cuộc hội thoại"),
    "close": Text("Close", "Đóng"),
    "loading": Text("Loading…", "Đang tải…"),
    "error": Text("Could not load the conversation.", "Không tải được cuộc hội thoại."),
    "empty": Text(
        "Nothing to show yet: no note in this thread has both a step and a part tag.",
        "Chưa có gì để hiện: chưa note nào trong cuộc hội thoại này có cả tag lượt "
        "lẫn tag phần.",
    ),
    "interviewer": Text("Interviewer:", "Người phỏng vấn:"),
    "you": Text("You:", "Bạn:"),
    "show_rest": Text("Show the rest", "Xem phần còn lại"),
    "hide_rest": Text("Hide the rest", "Ẩn phần còn lại"),
}
_TURN = Text("Turn {step}", "Lượt {step}")
#: Load replies that are not a conversation (shown in the panel in place of one).
NOTE_GONE = Text("This note no longer exists.", "Note này không còn nữa.")
NOT_IN_THREAD = Text(
    "This note is no longer in a thread.",
    "Note này không còn thuộc cuộc hội thoại nào.",
)


def _number(value: str) -> Optional[int]:
    """``value`` as a non-negative turn or part number (``"03"`` is 3), else None."""
    return int(value) if value.isascii() and value.isdigit() else None


@dataclass(frozen=True)
class ThreadNote:
    """One note as Conversation View sees it.

    Attributes:
        note_id: The note.
        threads: The ids of every thread tag it carries, as written.
        step: Its turn number, or None without a (numeric) step tag.
        part: Its part number, or None without a (numeric) part tag: a practice variant.
        question: The question field as plain text.
        answer: The answer field as plain text, else the fallback field's.
    """

    note_id: int
    threads: tuple[str, ...]
    step: Optional[int]
    part: Optional[int]
    question: str = ""
    answer: str = ""

    @property
    def thread(self) -> Optional[str]:
        """The thread the note's button opens: its first thread tag, or None."""
        return self.threads[0] if self.threads else None

    def in_thread(self, thread: str) -> bool:
        """Carries ``thread``'s tag; compared without case, as Anki compares tags."""
        wanted = thread.casefold()
        return any(own.casefold() == wanted for own in self.threads)

    @property
    def is_content(self) -> bool:
        """Listed in the conversation: it has both a turn and a part."""
        return self.step is not None and self.part is not None


@dataclass(frozen=True)
class ThreadSpec:
    """The tag prefixes and field names a collection's threads are written with."""

    thread_prefix: str = DEFAULT_THREAD_PREFIX
    step_prefix: str = DEFAULT_STEP_PREFIX
    part_prefix: str = DEFAULT_PART_PREFIX
    question_field: str = DEFAULT_QUESTION_FIELD
    answer_field: str = DEFAULT_ANSWER_FIELD
    fallback_field: str = DEFAULT_FALLBACK_FIELD

    @classmethod
    def from_settings(cls, settings: Any) -> ThreadSpec:
        """The spec ``settings`` (a ``ThreadViewSettings``) describes.

        A blank value reads as its default rather than as "match everything": an empty thread
        prefix would make every tag of every note a thread.
        """

        def read(name: str, default: str) -> str:
            value = getattr(settings, name, default)
            return (
                value.strip() if isinstance(value, str) and value.strip() else default
            )

        return cls(
            thread_prefix=read("thread_prefix", DEFAULT_THREAD_PREFIX),
            step_prefix=read("step_prefix", DEFAULT_STEP_PREFIX),
            part_prefix=read("part_prefix", DEFAULT_PART_PREFIX),
            question_field=read("question_field", DEFAULT_QUESTION_FIELD),
            answer_field=read("answer_field", DEFAULT_ANSWER_FIELD),
            fallback_field=read("fallback_field", DEFAULT_FALLBACK_FIELD),
        )

    def thread_of(self, tags: Iterable[str]) -> Optional[str]:
        """The id of the first thread tag in ``tags``, or None: does the card get a button."""
        return next(iter(self._values(tags, self.thread_prefix)), None)

    def read(
        self, note_id: int, tags: Iterable[str], fields: Mapping[str, str]
    ) -> ThreadNote:
        """``note_id`` with its ``tags`` and stored ``fields`` (markup included)."""
        tags = tuple(tags)
        answer = strip_markup(fields.get(self.answer_field, ""))
        if not answer:
            answer = strip_markup(fields.get(self.fallback_field, ""))
        return ThreadNote(
            note_id=note_id,
            threads=self._values(tags, self.thread_prefix),
            step=self._first_number(tags, self.step_prefix),
            part=self._first_number(tags, self.part_prefix),
            question=strip_markup(fields.get(self.question_field, "")),
            answer=answer,
        )

    def search(self, thread: str) -> str:
        """The Anki search for the notes tagged with ``thread``.

        A SUPERSET, trimmed by :meth:`ThreadNote.in_thread`: ``tag:`` also matches child tags
        (``thread::a::b``), and ``_``/``*`` in an id are wildcards there. Only the two characters
        that would end the quoted term early are escaped; escaping more is how a search breaks,
        since Anki refuses an escape it does not recognise.
        """
        tag = (self.thread_prefix + thread).replace("\\", "\\\\").replace('"', '\\"')
        return f'"tag:{tag}"'

    def _values(self, tags: Iterable[str], prefix: str) -> tuple[str, ...]:
        """The values of the tags whose most specific prefix is ``prefix``, in tag order."""
        return tuple(
            value
            for tag in tags
            if self._prefix_of(tag) == prefix and (value := tag[len(prefix) :])
        )

    def _first_number(self, tags: tuple[str, ...], prefix: str) -> Optional[int]:
        numbers = (_number(value) for value in self._values(tags, prefix))
        return next((n for n in numbers if n is not None), None)

    def _prefix_of(self, tag: str) -> Optional[str]:
        """Which prefix ``tag`` carries; the longest wins, so ``thread::`` and a step prefix
        ``thread::step::`` can coexist. Without case, as Anki compares tags."""
        folded = tag.casefold()
        matches = [
            prefix
            for prefix in (self.thread_prefix, self.step_prefix, self.part_prefix)
            if folded.startswith(prefix.casefold())
        ]
        return max(matches, key=len) if matches else None


@dataclass(frozen=True)
class Part:
    """One part of a turn's answer: the answer text of one content note."""

    number: int
    text: str
    note_id: int


@dataclass(frozen=True)
class Turn:
    """One question of the interviewer and the parts of the answer, in order.

    Attributes:
        step: The turn number.
        questions: The question, once — several notes of a turn share it. More than one only
            when the notes disagree.
        parts: The answer parts, by part number.
    """

    step: int
    questions: tuple[str, ...]
    parts: tuple[Part, ...]


@dataclass(frozen=True)
class Conversation:
    """A thread's turns, in order."""

    turns: tuple[Turn, ...]

    @classmethod
    def of(cls, thread: str, notes: Iterable[ThreadNote]) -> Conversation:
        """Group the content notes of ``thread`` among ``notes`` into turns.

        Numerically ordered (``2`` before ``10``, ``03`` is 3); ties keep note-id order. A note
        without a step or a part tag, or of another thread, is left out.
        """
        content = sorted(
            (n for n in notes if n.is_content and n.in_thread(thread)),
            key=lambda n: (n.step, n.part, n.note_id),
        )
        by_step: dict[int, list[ThreadNote]] = {}
        for note in content:
            by_step.setdefault(note.step or 0, []).append(note)
        return cls(
            tuple(
                Turn(
                    step=step,
                    questions=tuple(
                        dict.fromkeys(n.question for n in group if n.question)
                    ),
                    parts=tuple(
                        Part(n.part or 0, n.answer, n.note_id)
                        for n in group
                        if n.answer
                    ),
                )
                for step, group in by_step.items()
            )
        )

    def payload(
        self, current: ThreadNote, side: str, *, show_later: bool
    ) -> dict[str, Any]:
        """The JSON the panel draws for ``current``'s card on ``side``.

        What is hidden behind "Show the rest" follows the card's place in the conversation:

        * earlier turns, and earlier parts of the current turn, are always shown;
        * the current note's answer — its part, or the whole turn for a practice variant — is
          hidden on the QUESTION side and shown on the ANSWER side;
        * later parts and later turns are hidden unless ``show_later``.

        A card without a step tag practises the whole thread: every question is shown and every
        answer counts as its own.
        """
        on_question = side != ANSWER
        turns = []
        for turn in self.turns:
            later = current.step is not None and turn.step > current.step
            is_current = turn.step == current.step
            turns.append(
                {
                    "step": turn.step,
                    "title": tr(_TURN.format(step=turn.step)),
                    "current": is_current,
                    "hidden": later and not show_later,
                    "questions": list(turn.questions),
                    "parts": [
                        {
                            "text": part.text,
                            "hidden": self._hides(
                                current, turn, part, on_question, show_later
                            ),
                        }
                        for part in turn.parts
                    ],
                }
            )
        return {"ok": True, "turns": turns}

    @staticmethod
    def _hides(
        current: ThreadNote, turn: Turn, part: Part, on_question: bool, show_later: bool
    ) -> bool:
        """Whether ``part`` of ``turn`` waits behind the toggle for ``current``'s card."""
        if current.step is not None and turn.step < current.step:
            return False
        if current.step is not None and turn.step > current.step:
            return not show_later
        # The current turn — or, for a card without a step, every turn.
        if current.step is None or current.part is None or part.number == current.part:
            return on_question
        if part.number < current.part:
            return False
        return not show_later


def button_payload(note_id: int, side: str, position: Any) -> dict[str, Any]:
    """What the reviewer script needs to draw the button of ``note_id``'s card on ``side``.

    The labels ride along, so the panel can say "Loading…" before the conversation arrives.
    """
    return {
        "note_id": int(note_id),
        "side": side if side in SIDES else QUESTION,
        "position": normalize_corner(position, DEFAULT_POSITION),
        "labels": {key: tr(label) for key, label in LABELS.items()},
    }


@dataclass(frozen=True)
class LoadRequest:
    """A ``omnia:thread_view:load:<note id>:<side>`` message, validated."""

    note_id: int
    side: str

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Optional[LoadRequest]:
        """The request in ``data`` (the web injector's ``{"args": [...]}``), or None.

        A side the page did not send, or sent wrong, reads as the question side: it hides more.
        """
        args = data.get("args")
        if not isinstance(args, list) or not args or not isinstance(args[0], str):
            return None
        note_id = _number(args[0])
        if note_id is None:
            return None
        side = args[1] if len(args) > 1 and args[1] in SIDES else QUESTION
        return cls(note_id, side)
