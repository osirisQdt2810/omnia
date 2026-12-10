"""What one render made: broken, a blank front, the answer still shown (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering import RenderOutcome

# What Anki 25.09 renders in a card's place (checked against its backend).
_SYNTAX = (
    "Front template has a problem:<br>Missing '{{/Front}}'<br><a href='https://docs."
    "ankiweb.net/templates/errors.html#template-syntax-error'>More information</a>"
)
_BLANK = (
    "<div>The front of this card is blank.<br><a href='https://docs.ankiweb.net/"
    "templates/errors.html#front-of-card-is-blank'>More information</a></div>"
)


class TestBroken:
    def test_a_template_error_on_either_side_is_broken(self):
        assert RenderOutcome(_SYNTAX, "ok").broken
        assert RenderOutcome("ok", _SYNTAX).broken
        assert RenderOutcome(raised=True).broken

    def test_a_card_that_rendered_is_not(self):
        assert not RenderOutcome("resilient", "resilient<hr>able").broken
        # Anki's blank-front message is a blank front, not a broken template.
        assert not RenderOutcome(_BLANK, _BLANK).broken


class TestBlankFront:
    def test_anki_saying_so_or_only_a_typing_box_is_blank(self):
        assert RenderOutcome(_BLANK).blank_front
        assert RenderOutcome("<div> </div>\n[[type:Word]]").blank_front

    def test_a_picture_or_a_sound_is_something_to_see(self):
        assert not RenderOutcome('<img src="a.png">').blank_front
        assert not RenderOutcome("[anki:play:q:0]").blank_front
        assert not RenderOutcome("words").blank_front


class TestTheAnswerShown:
    def test_the_answer_left_in_the_front_is_found(self):
        answer = AnswerText("resilient")
        assert RenderOutcome("She was resilient.").shows_answer(answer)
        assert not RenderOutcome("She was _________.").shows_answer(answer)
        # The typing box names the field, not the answer.
        assert not RenderOutcome("x [[type:resilient]]").shows_answer(answer)
