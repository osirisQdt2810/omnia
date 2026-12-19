"""How a collection writes its interview conversations: :class:`ThreadSpec` and the notes it reads.

A deck of interview *threads* spreads one conversation over many notes, linked by tags (each
prefix is a setting):

* ``thread::<id>`` — the thread the note belongs to (``thread::<main question id>`` for a main
  question and its follow-ups, each its own answered note);
* ``thread-step::<n>`` — the step: the interviewer's n-th question (``3`` or ``03``);
* ``thread-part::<n>`` — the part of the answer this note holds (a long answer split over notes).

A step whose notes carry part tags lists only those (a note of it without one is a practice
variant: a "say the whole answer" card); a step without part tags lists every note of it. A note
may also list the questions that follow it (its FollowUps field, ``a || b``), the key phrases of
its answer (KeyPhrases) and, for a mock interview, its time box (MockCard) and rubric (Back).
Its ``bar::`` tag says the hiring bar its answer meets (:class:`~.bar.HiringBar`).
A long answer written in one note with its Parts (``a || b``) is shown part by part, ①, ②….

The panel asks for a conversation with a ``load`` message, validated here too:
:class:`LoadRequest`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.language.notes.text import strip_markup
from omnia.core.reviewer.side import normalize_side
from omnia.plugins.samples.sample.interview_speaking.conversation_view.bar import (
    HiringBar,
)

DEFAULT_THREAD_PREFIX = "thread::"
DEFAULT_STEP_PREFIX = "thread-step::"
DEFAULT_PART_PREFIX = "thread-part::"
DEFAULT_QUESTION_FIELD = "Prompt"
DEFAULT_ANSWER_FIELD = "Answer"
DEFAULT_FALLBACK_FIELD = "Back"
DEFAULT_FOLLOW_UPS_FIELD = "FollowUps"
DEFAULT_KEY_PHRASES_FIELD = "KeyPhrases"
DEFAULT_MOCK_FIELD = "MockCard"
DEFAULT_RUBRIC_FIELD = "Back"
DEFAULT_PARTS_FIELD = "Parts"
#: How a list field separates its items (``a || b``); without it, one item per line.
ITEM_SEPARATOR = "||"


def _number(value: str) -> Optional[int]:
    """``value`` as a non-negative turn or part number (``"03"`` is 3), else None."""
    return int(value) if value.isascii() and value.isdigit() else None


def items(text: str) -> tuple[str, ...]:
    """A list field's plain text as its items: split at ``||``, else one per line."""
    parts = text.split(ITEM_SEPARATOR) if ITEM_SEPARATOR in text else text.splitlines()
    return tuple(part.strip() for part in parts if part.strip())


def _parts(value: str) -> tuple[str, ...]:
    """A Parts field's parts (only ``||`` splits it: a line break is no new part)."""
    text = strip_markup(value or "", keep_line_breaks=False)
    if ITEM_SEPARATOR not in text:
        return ()
    return tuple(" ".join(p.split()) for p in text.split(ITEM_SEPARATOR) if p.strip())


def _circled(index: int) -> str:
    """Part ``index`` (from 0) as ①…⑳, then ``(21)``."""
    return chr(0x2460 + index) if 0 <= index < 20 else f"({index + 1})"


def _read(source: Any, name: str, default: str) -> str:
    """``source.<name>`` stripped, or ``default`` when it is blank, missing or not text.

    Blank reads as the default rather than as "match everything": an empty thread prefix would
    make every tag of every note a thread.
    """
    value = getattr(source, name, default)
    return value.strip() if isinstance(value, str) and value.strip() else default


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
        follow_ups: The questions its FollowUps field lists, in order.
        key_phrases: The key phrases of its answer.
        mock: It is a mock interview (its mock field is filled).
        rubric: A mock's rubric, one item per point to tick (empty for any other note).
        parts: Its answer's parts, when its Parts field holds two or more.
        bar: The hiring bar its tags give it, or None.
    """

    note_id: int
    threads: tuple[str, ...]
    step: Optional[int]
    part: Optional[int]
    question: str = ""
    answer: str = ""
    follow_ups: tuple[str, ...] = ()
    key_phrases: tuple[str, ...] = ()
    mock: bool = False
    rubric: tuple[str, ...] = ()
    parts: tuple[str, ...] = ()
    bar: Optional[HiringBar] = None

    @property
    def paragraphs(self) -> tuple[str, ...]:
        """Its answer as the panel lists it: part by part (① …) when it has parts, else whole."""
        if len(self.parts) >= 2:
            return tuple(f"{_circled(k)} {text}" for k, text in enumerate(self.parts))
        return (self.answer,) if self.answer else ()

    @property
    def thread(self) -> Optional[str]:
        """The thread the note's button opens: its first thread tag, or None."""
        return self.threads[0] if self.threads else None

    def in_thread(self, thread: str) -> bool:
        """Carries ``thread``'s tag; compared without case, as Anki compares tags."""
        wanted = thread.casefold()
        return any(own.casefold() == wanted for own in self.threads)

    @property
    def has_conversation(self) -> bool:
        """Its card gets the 💬 button: it is in a thread, or lists follow-ups."""
        return self.thread is not None or bool(self.follow_ups)


@dataclass(frozen=True)
class ThreadSpec:
    """The tag prefixes and field names a collection's threads are written with."""

    thread_prefix: str = DEFAULT_THREAD_PREFIX
    step_prefix: str = DEFAULT_STEP_PREFIX
    part_prefix: str = DEFAULT_PART_PREFIX
    question_field: str = DEFAULT_QUESTION_FIELD
    answer_field: str = DEFAULT_ANSWER_FIELD
    fallback_field: str = DEFAULT_FALLBACK_FIELD
    follow_ups_field: str = DEFAULT_FOLLOW_UPS_FIELD
    key_phrases_field: str = DEFAULT_KEY_PHRASES_FIELD
    mock_field: str = DEFAULT_MOCK_FIELD
    rubric_field: str = DEFAULT_RUBRIC_FIELD
    parts_field: str = DEFAULT_PARTS_FIELD

    @classmethod
    def from_settings(cls, settings: Any) -> ThreadSpec:
        """The spec ``settings`` (a ``ConversationViewSettings``) describes; blank reads as default."""
        return cls(
            thread_prefix=_read(settings, "thread_prefix", DEFAULT_THREAD_PREFIX),
            step_prefix=_read(settings, "step_prefix", DEFAULT_STEP_PREFIX),
            part_prefix=_read(settings, "part_prefix", DEFAULT_PART_PREFIX),
            question_field=_read(settings, "question_field", DEFAULT_QUESTION_FIELD),
            answer_field=_read(settings, "answer_field", DEFAULT_ANSWER_FIELD),
            fallback_field=_read(settings, "fallback_field", DEFAULT_FALLBACK_FIELD),
        )

    def with_fields(self, entry: Any) -> ThreadSpec:
        """This spec, reading the fields ``entry`` (one note type's entry) names.

        The tags are the same on every note type; which field holds the question and which the
        answer is not. A blank or missing name reads as its default, as in
        :meth:`from_settings`.
        """
        return replace(
            self,
            question_field=_read(entry, "question_field", DEFAULT_QUESTION_FIELD),
            answer_field=_read(entry, "answer_field", DEFAULT_ANSWER_FIELD),
            fallback_field=_read(entry, "fallback_field", DEFAULT_FALLBACK_FIELD),
            follow_ups_field=_read(entry, "follow_ups_field", DEFAULT_FOLLOW_UPS_FIELD),
            key_phrases_field=_read(
                entry, "key_phrases_field", DEFAULT_KEY_PHRASES_FIELD
            ),
            mock_field=_read(entry, "mock_field", DEFAULT_MOCK_FIELD),
            rubric_field=_read(entry, "rubric_field", DEFAULT_RUBRIC_FIELD),
            parts_field=_read(entry, "parts_field", DEFAULT_PARTS_FIELD),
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
        mock = bool(strip_markup(fields.get(self.mock_field, "")))
        return ThreadNote(
            note_id=note_id,
            threads=self._values(tags, self.thread_prefix),
            step=self._first_number(tags, self.step_prefix),
            part=self._first_number(tags, self.part_prefix),
            question=strip_markup(fields.get(self.question_field, "")),
            answer=answer,
            follow_ups=items(strip_markup(fields.get(self.follow_ups_field, ""))),
            key_phrases=items(strip_markup(fields.get(self.key_phrases_field, ""))),
            mock=mock,
            rubric=(
                items(strip_markup(fields.get(self.rubric_field, ""))) if mock else ()
            ),
            parts=_parts(fields.get(self.parts_field, "")),
            bar=HiringBar.of_tags(tags),
        )

    def lists_follow_ups(self, fields: Mapping[str, str]) -> bool:
        """Whether a note's stored ``fields`` list follow-ups (cheap: no full read)."""
        return bool(strip_markup(fields.get(self.follow_ups_field, "")).strip())

    def thread_tag(self, thread: str) -> str:
        """The tag that puts a note in ``thread`` (``thread::mock-01``)."""
        return self.thread_prefix + thread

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
class LoadRequest:
    """A ``omnia:thread_view:load:<note id>:<side>`` message from the reviewer page."""

    note_id: int
    side: str

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Optional[LoadRequest]:
        """The request in ``data`` (the web injector's ``{"args": [...]}``), or None.

        The page is a trust boundary: a note id that is not a whole number is refused, and a
        side the page did not send, or sent wrong, reads as the question side (it hides more).
        """
        args = data.get("args")
        if not isinstance(args, list) or not args or not isinstance(args[0], str):
            return None
        if not (args[0].isascii() and args[0].isdigit()):
            return None
        return cls(int(args[0]), normalize_side(args[1] if len(args) > 1 else None))
