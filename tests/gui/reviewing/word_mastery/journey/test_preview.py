"""The journey preview from Preview to Back: the page, the steps, Flip and Next (journey.preview).

Anki is faked through ``anki_compat``, the page by a recorder and the plan session by one: what
is checked is what the preview asks of them. Nothing is ever answered or graded: the session is
the plugin's preview session, tested on its own.
"""

from __future__ import annotations

import types
from typing import Any

import pytest

from omnia.core.system import anki_compat
from omnia.gui.reviewing.word_mastery.journey.fsrs import Scheduling
from omnia.gui.reviewing.word_mastery.journey.preview import JourneyPreview
from omnia.plugins.reviewing.word_mastery.overlay.preview import FLIP_MESSAGE
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

_FIELDS = {
    "Front": "<b>resilient</b>",
    "Back": "able to recover quickly",
    "Example": "She was resilient after the loss.",
}
_ASKING = TemplateSpec(
    "Card 2", answer_field="Front", front_swaps=(SwapPair("Back", "Example"),)
)


class _View:
    """The page: what it was told to show, and whether it was let go."""

    def __init__(self, parent: Any, **handlers: Any) -> None:
        self.parent = parent
        self.handlers = handlers
        self.web = "the card view"
        self.shown: list[dict[str, Any]] = []
        self.cleaned = False
        self.fails: Any = None

    def show_step(self, **words: Any) -> None:
        self.shown.append(words)

    def cleanup(self) -> None:
        self.cleaned = True
        if self.fails is not None:
            raise self.fails


class _Session:
    def __init__(self) -> None:
        self.plans: list = []
        self.ended = 0
        self.fails: Any = None

    def show(self, card: Any, plan: Any) -> None:
        self.plans.append((card.id, plan))

    def end(self) -> None:
        self.ended += 1
        if self.fails is not None:
            raise self.fails


class _Anki:
    """``anki_compat`` as the preview meets it; every side drawn and every typed read."""

    def __init__(self, monkeypatch) -> None:
        self.sides: list[tuple[int, bool, Any]] = []
        self.typed: Any = "resilent"
        self.stopped = 0
        self.side_fails: Any = None
        self.tips: list[str] = []
        self.basics: Any = {
            "desired_retention": 0.9,
            "maximum_interval": 36500,
            "learning_steps": [1.0],
        }
        monkeypatch.setattr(anki_compat, "card_note_fields", lambda c: dict(_FIELDS))
        monkeypatch.setattr(anki_compat, "show_card_side", self._side)
        monkeypatch.setattr(
            anki_compat, "read_typed_answer", lambda web, then: then(self.typed)
        )
        monkeypatch.setattr(anki_compat, "stop_card_audio", self._stop)
        monkeypatch.setattr(anki_compat, "effective_deck_id", lambda card: 1)
        monkeypatch.setattr(anki_compat, "deck_option_basics", self._basics)
        monkeypatch.setattr(anki_compat, "card_fsrs_params", lambda card: [])
        monkeypatch.setattr(anki_compat, "show_tooltip", self.tips.append)

    def _side(self, web, card, *, answer, typed=None) -> None:
        if self.side_fails is not None:
            raise self.side_fails
        self.sides.append((card.id, answer, typed))

    def _stop(self) -> None:
        self.stopped += 1

    def _basics(self, deck_id):
        if isinstance(self.basics, Exception):
            raise self.basics
        return self.basics


@pytest.fixture
def anki(monkeypatch) -> _Anki:
    return _Anki(monkeypatch)


def _preview(spec=_ASKING, cards=(5, 9, 11)):
    """A preview over the cards given (ids), the session, and the ids each pick avoided."""
    queue = [types.SimpleNamespace(id=cid) for cid in cards]
    avoided: list[int] = []

    def pick(avoid: int):
        avoided.append(avoid)
        return queue.pop(0) if queue else None

    session = _Session()
    preview = JourneyPreview(
        policy=FormPolicy(),
        spec=spec,
        pick_card=pick,
        styles={"fill_blanks": "Fill blanks"},
        session=session,
        view_factory=_View,
    )
    return preview, session, avoided


class TestOpening:
    def test_it_covers_the_window_on_a_random_cards_first_review(self, anki):
        preview, session, _ = _preview()
        covered: list = []

        assert preview.open(covered.append, "window") is True

        (view,) = covered
        assert view.parent == "window"
        assert view.shown[0]["title"] == "resilient"
        assert view.shown[0]["info"].startswith("Review 1 · day 0 · a new card")
        assert view.shown[0]["why"] == "A new card → choice"
        card_id, plan = session.plans[0]
        assert (card_id, plan.reps, plan.form) == (5, 0, AnswerForm.CHOICE)
        assert anki.sides == [(5, False, None)]

    def test_nothing_is_shown_when_the_template_has_no_card(self, anki):
        preview, _, _ = _preview(cards=())
        covered: list = []

        assert preview.open(covered.append, "window") is False
        assert covered == []


class TestNext:
    def test_it_walks_the_reviews_then_starts_another_notes_journey(self, anki):
        preview, session, avoided = _preview()
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]

        while not view.shown[-1]["last"]:
            preview.next()
        reviews = len(view.shown)
        preview.next()

        assert [plan.reps for _cid, plan in session.plans[:reviews]] == list(
            range(reviews)
        )
        assert session.plans[reviews][0] == 9 and session.plans[reviews][1].reps == 0
        assert avoided == [0, 5]  # the next note is never the one just shown
        assert view.shown[reviews]["info"].startswith("Review 1 ")
        assert view.shown[reviews - 1]["replay"] is False

    def test_the_templates_only_card_is_offered_again_as_a_replay(self, anki):
        only = types.SimpleNamespace(id=5)
        preview = JourneyPreview(
            policy=FormPolicy(),
            spec=_ASKING,
            pick_card=lambda _avoid: only,
            styles={},
            session=_Session(),
            view_factory=_View,
        )
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]

        while not view.shown[-1]["last"]:
            preview.next()

        assert view.shown[-1]["replay"] is True
        preview.next()
        assert view.shown[-1]["info"].startswith("Review 1 ")

    def test_after_the_last_review_a_card_not_found_then_is_picked_again(self, anki):
        found = [None, None, types.SimpleNamespace(id=9)]
        preview = JourneyPreview(
            policy=FormPolicy(),
            spec=_ASKING,
            pick_card=lambda avoid: (
                types.SimpleNamespace(id=5) if avoid == 0 else found.pop(0)
            ),
            styles={},
            session=_Session(),
            view_factory=_View,
        )
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]
        while not view.shown[-1]["last"]:
            preview.next()

        preview.next()  # the pick at the last review and this one find none
        said = list(anki.tips)
        preview.next()  # found now

        assert said == ["No card of this template to preview."]
        assert view.shown[-1]["info"].startswith("Review 1 ")
        assert anki.sides[-1][0] == 9

    def test_a_review_that_cannot_be_drawn_closes_the_preview_with_a_word(self, anki):
        preview, session, _ = _preview()
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]
        anki.side_fails = RuntimeError("a card_will_show hook failed")

        preview.next()

        assert covered == [view, None] and view.cleaned and session.ended == 1
        assert anki.tips == ["The preview could not be shown (see the log)."]
        preview.next()  # closed: nothing more happens
        assert len(view.shown) == 2

    def test_the_presets_learning_steps_are_simulated(self, anki):
        preview, session, _ = _preview()
        preview.open(lambda _v: None, "window")
        preview.next()

        # One learning step: Good on the new card graduates it.
        assert session.plans[1][1].form is AnswerForm.CUE

    def test_a_preset_that_cannot_be_read_simulates_with_the_defaults(
        self, anki, monkeypatch
    ):
        anki.basics = RuntimeError("no collection")
        used: list = []
        original = JourneyPreview._scheduling

        def spy(card):
            used.append(original(card))
            return used[-1]

        monkeypatch.setattr(JourneyPreview, "_scheduling", staticmethod(spy))
        preview, _, _ = _preview()
        preview.open(lambda _v: None, "window")

        assert used == [Scheduling()]


class TestFlip:
    def test_the_back_compares_what_was_typed_with_the_answer(self, anki):
        preview, _, _ = _preview()
        preview.open(lambda _v: None, "window")

        preview.flip()
        preview.flip()

        assert anki.sides[1:] == [
            (5, True, ("resilient", "resilent")),
            (5, False, None),
        ]

    def test_nothing_typed_shows_the_back_as_written(self, anki):
        anki.typed = None
        preview, _, _ = _preview()
        preview.open(lambda _v: None, "window")

        preview.flip()

        assert anki.sides[-1] == (5, True, None)

    def test_a_self_asking_card_turns_over_without_a_box(self, anki):
        preview, _, _ = _preview(spec=TemplateSpec("Recall"))
        preview.open(lambda _v: None, "window")
        anki.typed = AssertionError("a self-asking card has no box to read")

        preview.flip()

        assert anki.sides[-1] == (5, True, None)

    def test_a_typed_answer_read_for_an_earlier_review_is_dropped(
        self, anki, monkeypatch
    ):
        pending: list = []
        monkeypatch.setattr(
            anki_compat, "read_typed_answer", lambda web, then: pending.append(then)
        )
        preview, _, _ = _preview()
        preview.open(lambda _v: None, "window")

        preview.flip()
        preview.next()
        pending[0]("resilent")

        assert [answer for _cid, answer, _typed in anki.sides] == [False, False]

    @pytest.mark.parametrize("message", [FLIP_MESSAGE, "ans"])
    def test_the_cards_own_turn_over_turns_it_once(self, anki, message):
        preview, _, _ = _preview()
        covered: list = []
        preview.open(covered.append, "window")
        on_message = covered[0].handlers["on_message"]

        on_message(message)
        on_message(message)

        assert [answer for _cid, answer, _typed in anki.sides] == [False, True]


class TestBack:
    def test_it_puts_the_settings_back_and_lets_everything_go(self, anki):
        preview, session, _ = _preview()
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]

        preview.close()
        preview.close()

        assert covered == [view, None]
        assert view.cleaned and session.ended == 1 and anki.stopped == 1

    def test_the_settings_come_back_whatever_the_cleanup_raises(self, anki):
        preview, session, _ = _preview()
        covered: list = []
        preview.open(covered.append, "window")
        view = covered[0]
        session.fails = RuntimeError("the plan would not end")
        view.fails = RuntimeError("the webview would not go")

        preview.close()

        assert covered == [view, None]
        assert view.cleaned and session.ended == 1
