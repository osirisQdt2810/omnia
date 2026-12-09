"""The answer hidden in a swapped-in field's HTML (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering import AnswerMask

_MASK = AnswerMask()


class TestApply:
    def test_every_letter_of_the_answer_in_the_text(self):
        out = _MASK.apply("She was <b>resilient</b> after it.", AnswerText("resilient"))
        assert out == "She was <b>_________</b> after it."

    def test_tags_attributes_entities_and_sounds_are_untouched(self):
        html = '<span title="resilient">resilient&nbsp;[sound:resilient.mp3]</span>'
        out = _MASK.apply(html, AnswerText("resilient"))
        assert (
            out == '<span title="resilient">_________&nbsp;[sound:resilient.mp3]</span>'
        )

    def test_inflected_forms(self):
        out = _MASK.apply("He gave up smoking.", AnswerText("give up"))
        assert out == "He ____ __ smoking."

    def test_finds(self):
        assert _MASK.finds("<i>resilient</i>", AnswerText("resilient"))
        assert not _MASK.finds("nothing here", AnswerText("resilient"))
        assert _MASK.apply("x", AnswerText("")) == "x"
