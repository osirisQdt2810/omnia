"""One free answer as a teacher is asked about it: :class:`NoteRequest`.

Prompts are for the model, so they stay English. The learner's words stand between markers and
are called data (:class:`~omnia.core.intelligence.providers.llm.Fence`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from omnia.core.intelligence.providers.llm import Fence

_SYSTEM = (
    "You are an experienced English teacher reading one practice answer. You are kind in "
    "what you say and strict in what you tick: when you hesitate, do not tick. "
    f"{Fence.RULE} Reply with JSON only."
)
_TRANSCRIPT = (
    "The learner spoke: this is a speech-to-text transcript. Ignore punctuation, casing and "
    "likely recognition slips, and do not comment on pronunciation or pauses."
)
_REPLY = """Reply with this JSON only:
{"checks": [{"met": true, "quote": "the learner's exact words that show it"}], "good": "...", "fix": "...", "better": "..."}
- "checks": one entry for each check above, in the same order. "met" is true only when the answer does it; "quote" is then a short stretch copied from the answer word for word, else "". For a check about what the answer leaves out ("No figures"), quote the first words of the sentence you looked at.
- "good": one short sentence on what works in THIS answer.
- "fix": the ONE change that would help most, in one or two short sentences. Quote the words you mean.
- "better": one or two sentences of the learner's own answer said better. Keep their idea and as many of their words as you can, in natural English of the kind the exercise asks for: spoken, written, or short notes. Put ** around the words you changed or added.
Use simple words. Never give a band, a mark or a score."""


@dataclass(frozen=True)
class NoteRequest:
    """What the model is told.

    Attributes:
        question: What was asked.
        checks: What a good answer does, in order.
        text: What the learner said or wrote.
        role: What the question is in its exercise ("IELTS Speaking Part 1").
        context: The situation of the lesson.
        spoken: It was said, not typed.
    """

    question: str
    checks: tuple[str, ...]
    text: str
    role: str = ""
    context: str = ""
    spoken: bool = False

    @classmethod
    def of(cls, asked: Mapping[str, Any]) -> NoteRequest:
        """The request whoever asks the card's questions hands over."""
        return cls(
            question=str(asked.get("question") or ""),
            checks=tuple(str(check) for check in asked.get("checks") or ()),
            text=str(asked.get("text") or ""),
            role=str(asked.get("role") or ""),
            context=str(asked.get("context") or ""),
            spoken=asked.get("spoken") is True,
        )

    @staticmethod
    def system() -> str:
        """Who the model is, and how it treats the learner's text."""
        return _SYSTEM

    def prompt(self) -> str:
        """The question, the answer, the checks and the JSON to reply with."""
        told = (
            ("EXERCISE", self.role),
            ("SITUATION", self.context),
            ("QUESTION", self.question),
        )
        lines = [f"{name}: {words}" for name, words in told if words]
        lines += [f"LENGTH: {len(self.text.split())} words", ""]
        if self.spoken:
            lines += [_TRANSCRIPT, ""]
        lines += [*Fence.around(Fence.clean(self.text)), "", "CHECKS:"]
        lines += [f"{at}. {check}" for at, check in enumerate(self.checks, start=1)]
        return "\n".join([*lines, "", _REPLY])
