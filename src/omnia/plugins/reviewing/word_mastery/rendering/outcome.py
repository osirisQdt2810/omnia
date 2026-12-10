"""What one render of a card made: whether it broke, and whether its front shows anything.

Pure: no ``aqt``/``anki`` imports. Anki does not raise for a template it cannot render: it
renders a message in the card's place, with a link to its manual's errors page. A template
error (a field the copy names that the note type lacks, a section left open) links to
``errors.html#template-syntax-error``; a front with nothing on it links to
``errors.html#front-of-card-is-blank``. :class:`RenderOutcome` reads those, so the setup check's
trial render (:class:`~..stages.render_trial.RenderTrial`) and the reviewer's renderer judge a
render the same way. A script error inside the card's own template cannot be seen from here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask

_ERRORS_PAGE = "templates/errors.html"
_BLANK_FRONT = "errors.html#front-of-card-is-blank"
_TYPE_BOX = re.compile(r"\[\[type:[^\]]*\]\]")
# Content that shows without text: a picture, a sound, a video, a drawing.
_SHOWS = re.compile(r"<(?:img|video|audio|svg|canvas)\b|\[anki:play:|\[sound:", re.I)


@dataclass(frozen=True)
class RenderOutcome:
    """One render's two sides, as Anki returned them.

    Attributes:
        question: The rendered front (``[[type:…]]`` and ``[anki:play:…]`` marks in place).
        answer: The rendered back.
        raised: The render raised instead of returning.
    """

    question: str = ""
    answer: str = ""
    raised: bool = False

    @property
    def broken(self) -> bool:
        """The render failed, or Anki rendered its template-error message on either side."""
        if self.raised:
            return True
        return any(
            _ERRORS_PAGE in side and _BLANK_FRONT not in side
            for side in (self.question, self.answer)
        )

    @property
    def blank_front(self) -> bool:
        """The front shows nothing but, at most, a typing box."""
        if _BLANK_FRONT in self.question:
            return True
        shown = _TYPE_BOX.sub("", self.question)
        return not _SHOWS.search(shown) and not strip_markup(shown).strip()

    def shows_answer(self, answer: AnswerText) -> bool:
        """The front still names ``answer`` in its text (it was not hidden)."""
        return AnswerMask().finds(_TYPE_BOX.sub("", self.question), answer)
