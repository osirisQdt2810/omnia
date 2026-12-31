"""What makes two phrases one question for Phrase Check (:class:`CacheKey`).

A correction is stored against exactly what produced it: the phrase, the mode, the language
the explanations were asked in, and the language it was corrected into. Change any of those and it
is a different question with a different right answer — the same sentence corrected for speech is
not the one corrected for writing, an explanation in English is not one in Vietnamese, and a phrase
corrected into English is not one translated into French.

Kept on the Anki side rather than in each clipper (the owner's decision): a phrase corrected in
the web clipper is already there when the desktop one asks, and there is one thing to clear rather
than three. The answers themselves are kept by the shared
:class:`~omnia.core.intelligence.answers.AnswerCache`, in :data:`STORE_FILENAME`.

Pure: stdlib only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

#: The file's name under ``user_files/``. Dotted so it sorts away from anything a user might go
#: looking for: it is scratch, and deleting it costs nothing but the next few LLM calls.
STORE_FILENAME = ".phrase_check_cache.json"


@dataclass(frozen=True)
class CacheKey:
    """Exactly what a stored correction was the answer to."""

    text: str
    mode: str
    language: str
    #: The pinned model, when the user set one. Part of the question because a stronger model
    #: is asked for precisely when the current answers are not good enough: without this,
    #: switching to one keeps handing back the cheap model's work for up to a month, with
    #: nothing on screen to say why and no way past it but the per-phrase refresh.
    model: str = ""
    #: What the phrase is corrected INTO. The same phrase gives a different answer per target.
    target_language: str = "English"

    def digest(self) -> str:
        """A stable, short id for this question.

        Hashed rather than stored verbatim: a phrase can be a paragraph, and a five-hundred
        character key makes the stored map unreadable.

        Normalised by :func:`_normalise`, which collapses whitespace and drops punctuation at
        the ENDS. Case and inner punctuation stay: they are part of what is being corrected, so
        "i went" and "I went", or "lets go" and "let\'s go", are genuinely different questions.
        """
        raw = (
            f"{self.mode} {self.language} {self.target_language} {self.model} "
            f"{_normalise(self.text)}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


#: Punctuation that carries no question of its own when it sits at the very start or end of a
#: selection. Dragging over a sentence catches the full stop about half the time, and a comma or
#: a quote whenever the phrase was mid-sentence — none of which changes what is being asked, and
#: all of which used to cost a second LLM call and a second, possibly different, answer.
#:
#: ``?`` and ``!`` are deliberately NOT here. They change what the sentence IS — "you are coming"
#: and "you are coming?" are a statement and a question, and a corrector judging the wrong one is
#: wrong about everything that follows.
#:
#: Neither are the APOSTROPHES, for the same reason one step further in: a trailing ``'`` is a
#: possessive. ``that hat is the boys'`` and ``that hat is the boys`` differ by the correction
#: itself, exactly as ``lets`` and ``let's`` do, and collapsing them hands one the other's
#: answer. Double quotes cover the ragged-selection case that actually happens.
_EDGE_PUNCTUATION = '.,;:\u2026"\u201c\u201d()[]'


def _normalise(text: str) -> str:
    """The comparable form of a selected phrase.

    Whitespace collapsed, and :data:`_EDGE_PUNCTUATION` stripped from both ends — repeatedly,
    so a selection that caught ``a quote and a stop."`` is the same question as without them.
    Everything else is left exactly as written, including case and any punctuation inside.
    """
    return " ".join((text or "").split()).strip(_EDGE_PUNCTUATION + " ")
