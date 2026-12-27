"""One free answer as a teacher is asked about it: :class:`NoteRequest`.

Prompts are for the model, so they stay English. The learner's words stand between markers and
are called data (:class:`~omnia.core.intelligence.providers.llm.Fence`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from string import Template
from typing import Any, Optional

from omnia.core.intelligence.providers.llm import Fence
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    VIETNAMESE,
    NoteStyle,
)

_SYSTEM = (
    "You are an experienced English teacher reading one practice answer. You are kind in "
    "what you say and strict in what you tick: when you hesitate, do not tick. "
    f"{Fence.RULE} Reply with JSON only."
)
_FACTS_SYSTEM = (
    "You are an experienced teacher of the subject the question is about, reading one practice "
    "answer. You are kind in what you say and strict in what you tick: when you hesitate, do "
    "not tick. The checks are facts a full answer states; judge what is meant, not the wording, "
    f"and never the learner's English. {Fence.RULE} Reply with JSON only."
)
_TRANSCRIPT = (
    "The learner spoke: this is a speech-to-text transcript. Ignore punctuation, casing and "
    "likely recognition slips, and do not comment on pronunciation or pauses."
)
#: What "fix" asks for: one thing, or up to three.
_FIX = {
    1: "the ONE change that would help most, in one or two short sentences. Quote the words you mean.",
    3: "up to three changes that would help, the most useful first, one short sentence each; fewer when there is less to fix. Quote the words you mean.",
}
_FACTS_FIX = {
    1: "the ONE thing that matters most: a mistake in it, or a fact it leaves out, in one or two short sentences.",
    3: "up to three things, the most important first, one short sentence each: a mistake in it, or a fact it leaves out; fewer when there is less to fix.",
}
_FIX_JSON = {1: '"..."', 3: '["...", "..."]'}
_IN_VIETNAMESE = """
Write "good" and "fix" in Vietnamese, as a Vietnamese teacher speaks to an adult learner. Words you quote from the answer, and words you tell the learner to use, stay in English there. "quote" and "better" are in English, all of them."""
_REPLY = """Reply with this JSON only:
{"checks": [{"met": true, "quote": "the learner's exact words that show it"}], "good": "...", "fix": $fix, "better": "..."}
- "checks": one entry for each check above, in the same order. "met" is true only when the answer does it; "quote" is then a short stretch copied from the answer word for word, else "". For a check about what the answer leaves out ("No figures"), quote the first words of the sentence you looked at.
- "good": one short sentence on what works in THIS answer.
- "fix": $asked
- "better": one or two sentences of the learner's own answer said better. Keep their idea and as many of their words as you can, in natural English of the kind the exercise asks for: spoken, written, or short notes. Put ** around the words you changed or added.
Use simple words. Never give a band, a mark or a score."""
_FACTS_REPLY = """Reply with this JSON only:
{"checks": [{"met": true, "quote": "the learner's exact words that show it"}], "good": "...", "fix": $fix, "better": "..."}
- "checks": one entry for each fact above, in the same order. "met" is true only when the answer states that fact, in any words, and says nothing against it; "quote" is then a short stretch copied from the answer word for word, else "".
- "good": one short sentence on what THIS answer gets right.
- "fix": $asked
- "better": the learner's own answer, corrected and completed, in at most three sentences. Keep as many of their words as you can. Put ** around what you changed or added.
Use simple words. Take every fact you add from the facts above and the full answer, and nothing else. Never give a mark or a score."""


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
        facts: The checks are facts of a subject, not things good English does.
        full: An answer that states them all, so nothing has to be made up to complete one.
        style: The language of the note, and how many things to fix it names.
    """

    question: str
    checks: tuple[str, ...]
    text: str
    role: str = ""
    context: str = ""
    spoken: bool = False
    facts: bool = False
    full: str = ""
    style: NoteStyle = field(default_factory=NoteStyle)

    @classmethod
    def of(
        cls, asked: Mapping[str, Any], style: Optional[NoteStyle] = None
    ) -> NoteRequest:
        """The request whoever asks the card's questions hands over, in the card's ``style``."""
        return cls(
            question=str(asked.get("question") or ""),
            checks=tuple(str(check) for check in asked.get("checks") or ()),
            text=str(asked.get("text") or ""),
            role=str(asked.get("role") or ""),
            context=str(asked.get("context") or ""),
            spoken=asked.get("spoken") is True,
            facts=asked.get("facts") is True,
            full=str(asked.get("full") or ""),
            style=style or NoteStyle(),
        )

    def system(self) -> str:
        """Who the model is, and how it treats the learner's text."""
        return _FACTS_SYSTEM if self.facts else _SYSTEM

    def prompt(self) -> str:
        """The question, the answer, the checks and the JSON to reply with."""
        told = (
            ("EXERCISE", self.role),
            ("SITUATION", self.context),
            ("QUESTION", self.question),
        )
        lines = [f"{name}: {words}" for name, words in told if words]
        if self.full:
            lines += [f"A FULL ANSWER (yours to know, never to quote): {self.full}"]
        lines += [f"LENGTH: {len(self.text.split())} words", ""]
        if self.spoken:
            lines += [_TRANSCRIPT, ""]
        lines += [*Fence.around(Fence.clean(self.text)), ""]
        lines += ["FACTS A FULL ANSWER STATES:" if self.facts else "CHECKS:"]
        lines += [f"{at}. {check}" for at, check in enumerate(self.checks, start=1)]
        return "\n".join([*lines, "", self._reply()])

    def _reply(self) -> str:
        """What the JSON holds, in the note's language and length."""
        reply, asked = (_FACTS_REPLY, _FACTS_FIX) if self.facts else (_REPLY, _FIX)
        fixes = self.style.fixes
        words = Template(reply).substitute(fix=_FIX_JSON[fixes], asked=asked[fixes])
        return words + (_IN_VIETNAMESE if self.style.language == VIETNAMESE else "")
