"""Pure text logic of the answer overlay: what the answer is, its hint, its options.

No ``aqt``/``anki`` imports. The overlay (:mod:`..overlay.builder`) asks any note type a question built
from three of its fields, so everything here works on the PLAIN text of a field
(:func:`omnia.core.language.notes.strip_markup` has already run) and never on markup.

* :class:`AnswerText` — the answer a learner must recall: how a typed attempt is compared with
  it, which other spellings count as "the answer", and its letter hint (``g___ u_``).
* :class:`CueMasker` — hides the answer inside a hint field that happens to contain it, in any
  inflection ("gave up" in a hint for "give up", "l'homme" in a hint for "homme").
* :class:`PhraseCue` — hides a list of key phrases inside the answer itself, for a cued card
  whose answer is a sentence ("I s___ w___ t__ u___ b___, then …").
* :class:`ChoiceList` — reads a field of wrong options, in the three shapes people write them.
* :class:`DistractorPool` — when no options are written, picks wrong answers from the other
  notes of the same note type, the most confusable first.
* :class:`ScopedPool` — the same, scoped by two more fields of each note: wrong options from
  the same group (a section) first, never from the same distinct value (a topic).

Everything random is SEEDED: the same card on the same review shows the same options in the
same order, however often it is redrawn, while the next review changes them.

- ``text``: :class:`AnswerText` and the plain-text helpers every part shares (normalizing,
  word counts, the seeded order).
- ``cues``: :class:`CueMasker` and :class:`PhraseCue`, hiding the answer inside a hint or key
  phrases inside the answer.
- ``choices``: :class:`ChoiceList`, a field of written wrong options.
- ``distractors``: :class:`DistractorPool` and :class:`ScopedPool`, wrong options picked from
  the other notes.
- ``hints``: :class:`HintMaker`, the cue styles a hint is drawn in, and their penalties.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz.choices import (
    ChoiceList,
)
from omnia.plugins.reviewing.word_mastery.quiz.cues import (
    CueMasker,
    PhraseCue,
)
from omnia.plugins.reviewing.word_mastery.quiz.distractors import (
    DistractorPool,
    ScopedPool,
)
from omnia.plugins.reviewing.word_mastery.quiz.hints import (
    DEFAULT_PENALTIES,
    MIN_HINT_LETTERS,
    RANDOM,
    CuePenalties,
    HintMaker,
    HintStyle,
)
from omnia.plugins.reviewing.word_mastery.quiz.text import (
    DISTRACTOR_COUNT,
    SENTENCE_WORDS,
    AnswerText,
    is_sentence,
    normalize,
    seeded_order,
    word_count,
)

__all__ = [
    "DEFAULT_PENALTIES",
    "DISTRACTOR_COUNT",
    "MIN_HINT_LETTERS",
    "RANDOM",
    "SENTENCE_WORDS",
    "AnswerText",
    "ChoiceList",
    "CueMasker",
    "CuePenalties",
    "DistractorPool",
    "HintMaker",
    "HintStyle",
    "PhraseCue",
    "ScopedPool",
    "is_sentence",
    "normalize",
    "seeded_order",
    "word_count",
]
